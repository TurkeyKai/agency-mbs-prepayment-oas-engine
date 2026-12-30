"""Warm editorial HTML + inline SVG report for Agency MBS Pass-Through Engine."""

from __future__ import annotations

from pathlib import Path

from .engine import MBSAnalytics


def render_mbs_report_html(ana: MBSAnalytics, output_path: str | Path | None = None) -> str:
    """Render standalone warm SVG stacked bar chart of Scheduled vs. Prepayment Principal."""
    sched = ana.annual_principal_schedule[:15]
    w, h, pad_l, pad_r, pad_t, pad_b = 760, 260, 62, 24, 28, 40
    max_p = max(s + p for _, s, p in sched) * 1.15
    step = (w - pad_l - pad_r) / len(sched)
    bars = []
    for i, (yr, sp, pp) in enumerate(sched):
        x = pad_l + i * step + 6
        bw = max(12.0, step - 12)
        h_s = (sp / max_p) * (h - pad_t - pad_b)
        h_p = (pp / max_p) * (h - pad_t - pad_b)
        bars.append(
            f'<rect x="{x:.1f}" y="{h-pad_b-h_s:.1f}" width="{bw:.1f}" height="{h_s:.1f}" fill="#7c2d12"/>'
            f'<rect x="{x:.1f}" y="{h-pad_b-h_s-h_p:.1f}" width="{bw:.1f}" height="{h_p:.1f}" rx="3" fill="#ea580c"/>'
            f'<text x="{x+bw/2:.1f}" y="{h-pad_b+16:.1f}" font-size="10" text-anchor="middle" fill="#6b4c3b">Y{yr}</text>'
        )
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Agency MBS PSA Prepayment Report</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#fffaf4;color:#2c1d13;margin:0;padding:32px}}
.wrap{{max-width:920px;margin:0 auto;background:#fffdf9;border:1px solid #efd8c2;border-radius:16px;padding:28px}}
h1{{margin:0 0 6px;color:#7c2d12}} .sub{{color:#6b4c3b;margin:0 0 20px}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:20px}}
.kpi{{background:#fff7ed;border:1px solid #fed7aa;border-radius:12px;padding:14px}}
.kpi .lbl{{font-size:12px;color:#9a3412;text-transform:uppercase}} .kpi .val{{font-size:19px;font-weight:700;margin-top:4px}}
</style></head><body><div class="wrap">
<h1>Agency MBS Pass-Through PSA Prepayment &amp; Negative Convexity</h1>
<p class="sub">WAC {ana.spec.wac:.2%} · Pass-Through {ana.spec.pass_through_rate:.2%} · Base {ana.spec.base_psa:.0f}% PSA · First 15 Years Principal Cash Flows</p>
<div class="grid">
  <div class="kpi"><div class="lbl">Price (% Par)</div><div class="val">{ana.price_pct_par:.2f}%</div></div>
  <div class="kpi"><div class="lbl">WAL (Years)</div><div class="val">{ana.wal_years:.2f}Y</div></div>
  <div class="kpi"><div class="lbl">Effective Duration</div><div class="val">{ana.effective_duration:.2f}</div></div>
  <div class="kpi"><div class="lbl">Effective Convexity</div><div class="val">{ana.effective_convexity:+.1f}</div></div>
</div>
<svg viewBox="0 0 {w} {h}" width="100%" style="background:#fffaf2;border:1px solid #f1dfce;border-radius:12px">
  {"".join(bars)}
  <text x="{pad_l+10}" y="{pad_t+12}" font-size="11" fill="#ea580c">■ Unscheduled Prepayments (SMM/PSA)</text>
  <text x="{pad_l+250}" y="{pad_t+12}" font-size="11" fill="#7c2d12">■ Scheduled Amortization</text>
</svg>
</div></body></html>
"""
    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
    return html
