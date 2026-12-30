"""Agency MBS Pass-Through PSA Prepayment, WAL & Negative Convexity Engine."""

from .engine import (
    MBSAnalytics,
    MBSPoolSpec,
    analyze_agency_mbs,
    psa_cpr_at_month,
    simulate_mbs_cashflows,
)
from .lm_studio import MBSDeskMemo, build_mbs_prompt, generate_mbs_memo
from .report import render_mbs_report_html

__all__ = [
    "MBSPoolSpec",
    "MBSAnalytics",
    "psa_cpr_at_month",
    "simulate_mbs_cashflows",
    "analyze_agency_mbs",
    "MBSDeskMemo",
    "build_mbs_prompt",
    "generate_mbs_memo",
    "render_mbs_report_html",
]
