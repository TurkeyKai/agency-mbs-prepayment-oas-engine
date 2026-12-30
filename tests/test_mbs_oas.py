"""Unit tests for Agency MBS Prepayment & Negative Convexity Engine."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from mbs_oas import (
    MBSPoolSpec,
    analyze_agency_mbs,
    generate_mbs_memo,
    psa_cpr_at_month,
    render_mbs_report_html,
    simulate_mbs_cashflows,
)
from mbs_oas.cli import main as cli_main


class TestMBSOAS(unittest.TestCase):
    def test_psa_curve_ramps_to_6pct_at_month_30(self) -> None:
        self.assertAlmostEqual(psa_cpr_at_month(15, 100.0), 0.03, places=6)
        self.assertAlmostEqual(psa_cpr_at_month(30, 100.0), 0.06, places=6)
        self.assertAlmostEqual(psa_cpr_at_month(60, 200.0), 0.12, places=6)

    def test_faster_psa_strictly_shortens_wal(self) -> None:
        spec = MBSPoolSpec()
        _, wal_100, _ = simulate_mbs_cashflows(spec, 0.055, 100.0)
        _, wal_300, _ = simulate_mbs_cashflows(spec, 0.055, 300.0)
        self.assertLess(wal_300, wal_100)

    def test_at_the_money_refi_pool_exhibits_negative_convexity(self) -> None:
        ana = analyze_agency_mbs(MBSPoolSpec(wac=0.0625, pass_through_rate=0.055, market_yield=0.052, base_psa=180.0))
        self.assertGreater(ana.cpr_at_minus_100bp, ana.cpr_at_plus_100bp)
        self.assertLess(ana.effective_convexity, 0.0)

    def test_total_principal_repaid_equals_original_balance(self) -> None:
        spec = MBSPoolSpec(original_balance=500_000.0)
        _, _, sched = simulate_mbs_cashflows(spec, 0.055, 150.0)
        tot_p = sum(s + p for _, s, p in sched)
        self.assertAlmostEqual(tot_p, 500_000.0, delta=5.0)

    def test_invalid_psa_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            psa_cpr_at_month(0, 100.0)

    def test_warm_svg_report_renders(self) -> None:
        ana = analyze_agency_mbs(MBSPoolSpec())
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "mbs.html"
            html = render_mbs_report_html(ana, out)
            self.assertTrue(out.exists())
            self.assertIn("<svg", html)

    def test_lm_studio_live_mock_and_offline_fallback(self) -> None:
        ana = analyze_agency_mbs(MBSPoolSpec())
        fake_resp = MagicMock()
        fake_resp.read.return_value = json.dumps(
            {"model": "qwen2.5-7b", "choices": [{"message": {"content": "- Hedge negative convexity with swaptions."}}]}
        ).encode("utf-8")
        fake_resp.__enter__.return_value = fake_resp
        with patch("urllib.request.urlopen", return_value=fake_resp):
            live = generate_mbs_memo(ana, model="qwen2.5-7b")
        self.assertEqual(live.source, "lm_studio")
        self.assertIn("swaptions", live.memo_markdown)

        with patch("urllib.request.urlopen", side_effect=OSError("offline")):
            fb = generate_mbs_memo(ana)
        self.assertEqual(fb.source, "offline_fallback")
        self.assertIn("Prepayment Whip-Saw", fb.memo_markdown)

    def test_cli_with_lm_studio_flag(self) -> None:
        buf = io.StringIO()
        with patch("urllib.request.urlopen", side_effect=OSError("offline")), patch("sys.stdout", buf):
            rc = cli_main(["--lm-studio"])
        self.assertEqual(rc, 0)
        self.assertIn("MBS Desk Memo [offline_fallback", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
