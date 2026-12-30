"""Pure-Python Agency MBS Pass-Through Amortization, PSA Prepayment & Negative Convexity Engine."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MBSPoolSpec:
    """30-year fixed-rate Agency MBS pass-through pool specification."""

    original_balance: float = 1_000_000.0
    wac: float = 0.0625            # Weighted Average Coupon paid by borrowers
    pass_through_rate: float = 0.055  # Net coupon to MBS investors (after servicing/g-fee)
    wam_months: int = 360
    base_psa: float = 150.0        # 150% PSA baseline speed
    market_yield: float = 0.055    # Current secondary-market yield


@dataclass(frozen=True)
class MBSAnalytics:
    """Agency MBS valuation, WAL, and rate-sensitive Effective Duration / Negative Convexity."""

    spec: MBSPoolSpec
    price_pct_par: float
    wal_years: float
    effective_duration: float
    effective_convexity: float
    cpr_at_minus_100bp: float
    cpr_at_plus_100bp: float
    annual_principal_schedule: list[tuple[int, float, float]]  # (year, scheduled_prin, prepay_prin)


def psa_cpr_at_month(month: int, psa_speed: float) -> float:
    """Standard PSA curve: ramps linearly to 6% CPR at month 30 for 100% PSA, then flat."""
    if month < 1 or psa_speed < 0:
        raise ValueError("Month must be >= 1 and psa_speed >= 0.")
    base_100 = 0.06 * min(1.0, month / 30.0)
    return min(0.85, base_100 * (psa_speed / 100.0))


def _dynamic_psa_speed(base_psa: float, wac: float, market_yield: float) -> float:
    """Refinancing-incentive S-curve: falling yields spike PSA (contraction risk); rising yields slow PSA (extension risk)."""
    incentive_bps = (wac - market_yield) * 1e4
    # Smooth refinancing multiplier anchored at ~1.0 when incentive = +75bps
    if incentive_bps >= 75.0:
        mult = 1.0 + 1.8 * min(1.5, (incentive_bps - 75.0) / 150.0)
    else:
        mult = max(0.35, 1.0 - 0.55 * min(1.2, (75.0 - incentive_bps) / 150.0))
    return base_psa * mult


def simulate_mbs_cashflows(spec: MBSPoolSpec, market_yield: float, psa_speed: float) -> tuple[float, float, list[tuple[int, float, float]]]:
    """Project monthly scheduled principal, prepayments, and interest; returns (price_pct_par, WAL, annual_prin)."""
    if spec.original_balance <= 0 or spec.wam_months < 12:
        raise ValueError("Pool balance and WAM must be positive.")
    bal = spec.original_balance
    r_wac = spec.wac / 12.0
    r_pt = spec.pass_through_rate / 12.0
    y_m = market_yield / 12.0

    pv = 0.0
    weighted_prin = 0.0
    tot_prin = 0.0
    ann_sched: dict[int, float] = {}
    ann_prep: dict[int, float] = {}

    for m in range(1, spec.wam_months + 1):
        if bal <= 1e-4:
            break
        rem = spec.wam_months - m + 1
        f = (1.0 + r_wac) ** rem
        pmt = bal * (r_wac * f) / (f - 1.0)
        borrower_int = bal * r_wac
        sched_prin = min(bal, max(0.0, pmt - borrower_int))
        cpr = psa_cpr_at_month(m, psa_speed)
        smm = 1.0 - (1.0 - cpr) ** (1.0 / 12.0)
        prepay = max(0.0, (bal - sched_prin) * smm)
        if m == spec.wam_months:
            prepay = max(0.0, bal - sched_prin)

        inv_int = bal * r_pt
        prin_cf = sched_prin + prepay
        tot_cf = inv_int + prin_cf
        pv += tot_cf / ((1.0 + y_m) ** m)
        weighted_prin += (m / 12.0) * prin_cf
        tot_prin += prin_cf

        yr = (m - 1) // 12 + 1
        ann_sched[yr] = ann_sched.get(yr, 0.0) + sched_prin
        ann_prep[yr] = ann_prep.get(yr, 0.0) + prepay
        bal -= prin_cf

    price_pct = (pv / spec.original_balance) * 100.0
    wal = weighted_prin / max(tot_prin, 1e-9)
    schedule = [(yr, round(ann_sched[yr], 2), round(ann_prep[yr], 2)) for yr in sorted(ann_sched)]
    return price_pct, wal, schedule


def analyze_agency_mbs(spec: MBSPoolSpec, bump_bps: float = 50.0) -> MBSAnalytics:
    """Compute price, WAL, Effective Duration, and Negative Convexity under rate-sensitive PSA shifts."""
    dy = bump_bps / 1e4
    psa_0 = _dynamic_psa_speed(spec.base_psa, spec.wac, spec.market_yield)
    psa_dn = _dynamic_psa_speed(spec.base_psa, spec.wac, spec.market_yield - dy)
    psa_up = _dynamic_psa_speed(spec.base_psa, spec.wac, spec.market_yield + dy)

    p0, wal, sched = simulate_mbs_cashflows(spec, spec.market_yield, psa_0)
    p_dn, _, _ = simulate_mbs_cashflows(spec, spec.market_yield - dy, psa_dn)
    p_up, _, _ = simulate_mbs_cashflows(spec, spec.market_yield + dy, psa_up)

    eff_dur = (p_dn - p_up) / (2.0 * p0 * dy)
    eff_conv = (p_dn + p_up - 2.0 * p0) / (p0 * dy * dy)

    cpr_dn = psa_cpr_at_month(30, _dynamic_psa_speed(spec.base_psa, spec.wac, spec.market_yield - 0.01))
    cpr_up = psa_cpr_at_month(30, _dynamic_psa_speed(spec.base_psa, spec.wac, spec.market_yield + 0.01))

    return MBSAnalytics(
        spec=spec,
        price_pct_par=round(p0, 3),
        wal_years=round(wal, 2),
        effective_duration=round(eff_dur, 3),
        effective_convexity=round(eff_conv, 2),
        cpr_at_minus_100bp=round(cpr_dn, 4),
        cpr_at_plus_100bp=round(cpr_up, 4),
        annual_principal_schedule=sched,
    )
