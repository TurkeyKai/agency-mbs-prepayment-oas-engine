"""Zero-dependency local LM Studio Agency MBS & Negative Convexity Desk Brief."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from .engine import MBSAnalytics


@dataclass(frozen=True)
class MBSDeskMemo:
    """Structured MBS desk review memo."""

    source: str
    model: str
    memo_markdown: str


def build_mbs_prompt(ana: MBSAnalytics) -> str:
    """Build a concise Securitized Products / MBS desk prompt."""
    s = ana.spec
    return (
        "You are an Agency MBS Portfolio Manager reviewing a 30Y Pass-Through Pool.\n"
        f"WAC={s.wac:.2%} | Pass-Through={s.pass_through_rate:.2%} | Market Yield={s.market_yield:.2%} | Base PSA={s.base_psa:.0f}%.\n"
        f"Price={ana.price_pct_par:.2f}% par | WAL={ana.wal_years:.2f}Y | EffDur={ana.effective_duration:.2f} | "
        f"EffConv={ana.effective_convexity:+.1f} | CPR(-100bp)={ana.cpr_at_minus_100bp:.1%} vs CPR(+100bp)={ana.cpr_at_plus_100bp:.1%}.\n\n"
        "Give 3 concise bullets covering: (1) negative convexity & embedded homeowner call option, "
        "(2) contraction vs extension risk asymmetry, and (3) convexity hedging (swaptions / Treasuries)."
    )


def _offline_memo(ana: MBSAnalytics, model: str, reason: str) -> MBSDeskMemo:
    conv_tag = "NEGATIVE_CONVEXITY_ACTIVE" if ana.effective_convexity < 0 else "POSITIVE_CONVEXITY"
    md = (
        f"### Agency MBS Securitized Desk Brief (`{conv_tag}` · Offline Fallback)\n"
        f"- **Valuation & WAL**: Pool prices at **{ana.price_pct_par:.2f}% par** with WAL **{ana.wal_years:.2f}Y**, "
        f"Effective Duration **{ana.effective_duration:.2f}**, and Effective Convexity **{ana.effective_convexity:+.1f}**.\n"
        f"- **Prepayment Whip-Saw**: A -100 bp rate rally accelerates seasoned CPR to **{ana.cpr_at_minus_100bp:.1%}** (contraction risk), "
        f"whereas a +100 bp sell-off slows CPR to **{ana.cpr_at_plus_100bp:.1%}** (extension risk).\n"
        "- **Hedging**: Hedge short prepayment convexity with receiver/payer swaptions or dynamically rebalance Treasury duration when mortgage spreads widen.\n"
        f"- *Note: Local LM Studio server unavailable ({reason}); deterministic MBS desk memo used.*"
    )
    return MBSDeskMemo(source="offline_fallback", model=model, memo_markdown=md)


def generate_mbs_memo(
    ana: MBSAnalytics,
    base_url: str = "http://localhost:1234/v1",
    model: str = "local-model",
    timeout: float = 15.0,
) -> MBSDeskMemo:
    """Query local LM Studio server with graceful deterministic fallback."""
    endpoint = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": 380,
        "messages": [
            {"role": "system", "content": "You are a securitized products & Agency MBS strategist. Be concise."},
            {"role": "user", "content": build_mbs_prompt(ana)},
        ],
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer lm-studio"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"].strip()
        if not content:
            return _offline_memo(ana, model, "empty completion")
        return MBSDeskMemo(source="lm_studio", model=str(body.get("model") or model), memo_markdown=content)
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError) as exc:
        return _offline_memo(ana, model, str(exc))
