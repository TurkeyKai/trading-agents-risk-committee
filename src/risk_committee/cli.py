"""CLI entrypoint for Multi-Agent Quant & Actuarial Risk Committee Simulator."""

from __future__ import annotations

import argparse
from typing import Sequence

from .engine import RiskPolicy, build_sample_dossiers, load_dossiers_csv, run_committee_session
from .lm_studio import DEFAULT_LM_STUDIO_URL, generate_lm_studio_chair_summary
from .report import render_committee_memo_html


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="risk-committee",
        description="Zero-dependency Multi-Agent Quant Investment & Actuarial Risk Committee Simulator (LM Studio ready).",
    )
    parser.add_argument("--csv", default=None, help="Optional candidate asset dossiers CSV path")
    parser.add_argument("--capital", type=float, default=100_000.0, help="Portfolio capital in $ (default: 100000)")
    parser.add_argument("--vix", type=float, default=18.0, help="Current macro VIX level (default: 18.0)")
    parser.add_argument("--lm-studio", action="store_true", help="Call local LM Studio server for Chair Executive Memo")
    parser.add_argument("--lm-studio-url", default=DEFAULT_LM_STUDIO_URL, help="LM Studio OpenAI-compatible base URL")
    parser.add_argument("--model", default="local-model", help="Loaded LM Studio model identifier")
    parser.add_argument("--report", default=None, help="Output path for warm editorial HTML memo")
    args = parser.parse_args(argv)

    policy = RiskPolicy(portfolio_capital=args.capital, macro_vix=args.vix)
    dossiers = load_dossiers_csv(args.csv) if args.csv else build_sample_dossiers()
    decisions = run_committee_session(dossiers, policy)

    print(f"=== Multi-Agent Quant Risk Committee (Capital=${policy.portfolio_capital:,.0f}, VIX={policy.macro_vix:.1f}) ===")
    for dec in decisions:
        print(
            f"  {dec.ticker:6s} | Consensus={dec.consensus_score:+5.1f} | "
            f"Proposed={dec.proposed_weight_pct:4.1f}% -> Approved={dec.approved_weight_pct:4.1f}% "
            f"(${dec.approved_dollars:8,.0f}, VaR=${dec.est_daily_var_95:5,.0f}) | {dec.verdict}"
        )

    chair_summary: str | None = None
    used_live = False
    if args.lm_studio:
        chair_summary, used_live = generate_lm_studio_chair_summary(
            decisions, policy, base_url=args.lm_studio_url, model=args.model
        )
        mode = "LM Studio LIVE" if used_live else "Offline Fallback"
        print(f"\n--- Committee Chair Synthesis ({mode}) ---\n{chair_summary}")

    if args.report:
        render_committee_memo_html(
            decisions,
            policy,
            args.report,
            chair_summary=chair_summary,
            used_lm_studio=used_live,
        )
        print(f"Saved HTML committee memo to {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
