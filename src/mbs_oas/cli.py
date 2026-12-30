"""CLI entrypoint for Agency MBS Prepayment & Negative Convexity Engine."""

from __future__ import annotations

import argparse
from typing import Sequence

from .engine import MBSPoolSpec, analyze_agency_mbs
from .lm_studio import generate_mbs_memo
from .report import render_mbs_report_html


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mbs-oas", description="Agency MBS PSA Prepayment & Negative Convexity Engine.")
    parser.add_argument("--wac", type=float, default=0.0625)
    parser.add_argument("--yield-rate", type=float, default=0.055)
    parser.add_argument("--psa", type=float, default=150.0)
    parser.add_argument("--report", type=str, default=None)
    parser.add_argument("--lm-studio", action="store_true")
    parser.add_argument("--lm-studio-url", type=str, default="http://localhost:1234/v1")
    parser.add_argument("--model", type=str, default="local-model")
    args = parser.parse_args(argv)

    ana = analyze_agency_mbs(MBSPoolSpec(wac=args.wac, market_yield=args.yield_rate, base_psa=args.psa))
    print(
        f"Agency MBS: Price={ana.price_pct_par:.2f}%, WAL={ana.wal_years:.2f}Y, "
        f"EffDur={ana.effective_duration:.2f}, EffConv={ana.effective_convexity:+.1f}"
    )
    if args.lm_studio:
        memo = generate_mbs_memo(ana, base_url=args.lm_studio_url, model=args.model)
        print(f"\n--- MBS Desk Memo [{memo.source} / {memo.model}] ---\n{memo.memo_markdown}")
    if args.report:
        render_mbs_report_html(ana, args.report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
