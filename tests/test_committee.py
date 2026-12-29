"""Unit tests for Multi-Agent Quant Investment & Actuarial Risk Committee."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from risk_committee import (
    AssetDossier,
    RiskPolicy,
    build_sample_dossiers,
    convene_committee,
    load_dossiers_csv,
    render_committee_memo_html,
    run_committee_session,
)


class TestTradingAgentsRiskCommittee(unittest.TestCase):
    def test_high_quality_insurer_gets_approved_buy(self) -> None:
        mfc = AssetDossier("MFC", "Life Insurance", 44.2, 11.4, 16.5, 0.38, 12.8, 59.0, True, 0.55, 19.5, 11.2, 0.85)
        dec = convene_committee(mfc)
        self.assertEqual(dec.verdict, "APPROVE_BUY")
        self.assertFalse(dec.risk_vetoed)
        self.assertGreater(dec.approved_weight_pct, 5.0)
        self.assertEqual(len(dec.opinions), 4)

    def test_risk_manager_vetoes_excessive_vol_and_drawdown_despite_bullish_hype(self) -> None:
        meme = AssetDossier("MEME", "Speculative", 18.4, 20.0, 25.0, 0.40, 35.0, 65.0, True, 0.90, 82.0, 54.0, 2.20)
        dec = convene_committee(meme)
        self.assertTrue(dec.risk_vetoed)
        self.assertEqual(dec.approved_weight_pct, 0.0)
        self.assertEqual(dec.verdict, "VETOED")

    def test_var_budget_trims_high_volatility_position_automatically(self) -> None:
        nvda = AssetDossier("NVDA", "Semiconductors", 138.0, 26.0, 65.0, 0.25, 22.0, 64.0, True, 0.75, 55.0, 24.0, 1.65)
        pol = RiskPolicy(portfolio_capital=100_000.0, max_position_var_95_pct=0.75)
        dec = convene_committee(nvda, pol)
        self.assertEqual(dec.verdict, "REDUCED_BUY")
        self.assertLess(dec.approved_weight_pct, dec.proposed_weight_pct)
        self.assertLessEqual(dec.est_daily_var_95, 750.5)

    def test_high_vix_stress_regime_cuts_position_sizes(self) -> None:
        msft = AssetDossier("MSFT", "Tech", 448.0, 25.0, 34.0, 0.30, 12.0, 58.0, True, 0.65, 22.0, 14.0, 1.05)
        calm = convene_committee(msft, RiskPolicy(macro_vix=15.0))
        stress = convene_committee(msft, RiskPolicy(macro_vix=32.0))
        self.assertLess(stress.approved_weight_pct, calm.approved_weight_pct)

    def test_csv_loader_round_trip(self) -> None:
        csv_body = (
            "ticker,sector,price,pe_ratio,roe_pct,debt_to_equity,ret_60d_pct,rsi_14,above_ma50,news_sentiment,ann_vol_pct,max_dd_1y_pct,beta_to_spy\n"
            "RY.TO,Banks,172.5,13.8,15.2,0.72,6.2,54.0,true,0.35,16.0,9.4,0.78\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "dossiers.csv"
            p.write_text(csv_body, encoding="utf-8")
            loaded = load_dossiers_csv(p)
            self.assertEqual(len(loaded), 1)
            decs = run_committee_session(loaded)
            self.assertEqual(decs[0].ticker, "RY.TO")

    def test_warm_svg_committee_memo_generation(self) -> None:
        pol = RiskPolicy(portfolio_capital=100_000.0, macro_vix=18.0)
        decs = run_committee_session(build_sample_dossiers(), pol)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "memo.html"
            html = render_committee_memo_html(decs, pol, out)
            self.assertTrue(out.exists())
            self.assertIn("<svg", html)
            self.assertIn("VETOED", html)


if __name__ == "__main__":
    unittest.main()
