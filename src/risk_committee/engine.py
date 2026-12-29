"""Multi-Agent Quantitative Investment & Actuarial Risk Committee Engine."""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class AssetDossier:
    """Fundamental, technical, sentiment, and risk profile for one candidate asset."""

    ticker: str
    sector: str
    price: float
    pe_ratio: float             # Forward P/E
    roe_pct: float              # Return on Equity (%)
    debt_to_equity: float       # Leverage ratio
    ret_60d_pct: float          # 60-day momentum (%)
    rsi_14: float               # 14-day RSI [0, 100]
    above_ma50: bool            # Price > 50d moving average
    news_sentiment: float       # [-1.0, +1.0]
    ann_vol_pct: float          # Annualized volatility (%)
    max_dd_1y_pct: float        # Trailing 1Y max drawdown (positive %, e.g. 18.5)
    beta_to_spy: float          # Market beta


@dataclass(frozen=True)
class RiskPolicy:
    """Hard institutional risk-manager veto guardrails."""

    portfolio_capital: float = 100_000.0
    max_single_weight_pct: float = 20.0
    max_position_var_95_pct: float = 1.25   # Max 1-day 95% VaR per position (% of portfolio)
    max_allowed_drawdown_pct: float = 35.0
    max_allowed_vol_pct: float = 65.0
    macro_vix: float = 18.0                 # Elevated VIX (>28) tightens risk budget


@dataclass(frozen=True)
class AgentOpinion:
    """Structured pitch submitted by a specialist analyst agent."""

    agent_name: str
    score: float        # [-100, +100]
    stance: str         # BULLISH / NEUTRAL / BEARISH
    rationale: str


@dataclass(frozen=True)
class CommitteeDecision:
    """Final audited investment committee decision with Risk-Manager veto trace."""

    ticker: str
    sector: str
    price: float
    opinions: list[AgentOpinion]
    consensus_score: float
    proposed_weight_pct: float
    approved_weight_pct: float
    approved_dollars: float
    est_daily_var_95: float
    risk_vetoed: bool
    risk_notes: list[str]
    verdict: str        # APPROVE_BUY / REDUCED_BUY / HOLD_WATCH / VETOED / AVOID


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _stance(score: float) -> str:
    return "BULLISH" if score >= 20.0 else ("BEARISH" if score <= -20.0 else "NEUTRAL")


def fundamental_agent(d: AssetDossier) -> AgentOpinion:
    """Evaluates valuation (P/E), profitability (ROE), and balance-sheet leverage."""
    val_pts = _clamp((28.0 - d.pe_ratio) * 2.2, -35.0, 35.0)
    roe_pts = _clamp((d.roe_pct - 12.0) * 2.4, -35.0, 40.0)
    lev_pts = _clamp((1.2 - d.debt_to_equity) * 20.0, -30.0, 25.0)
    score = round(_clamp(val_pts + roe_pts + lev_pts, -100.0, 100.0), 1)
    rationale = f"P/E={d.pe_ratio:.1f}x, ROE={d.roe_pct:.1f}%, D/E={d.debt_to_equity:.2f}x"
    return AgentOpinion("Fundamental Analyst", score, _stance(score), rationale)


def technical_agent(d: AssetDossier) -> AgentOpinion:
    """Evaluates 60d trend momentum, MA50 structure, and RSI overbought/oversold tension."""
    mom_pts = _clamp(d.ret_60d_pct * 2.4, -45.0, 45.0)
    ma_pts = 22.0 if d.above_ma50 else -22.0
    # Penalize extreme overbought (RSI > 78); reward constructive 45-68 trend or oversold bounce
    if d.rsi_14 > 78.0:
        rsi_pts = -25.0
    elif d.rsi_14 < 32.0:
        rsi_pts = 15.0
    else:
        rsi_pts = _clamp((d.rsi_14 - 50.0) * 0.9, -20.0, 20.0)
    score = round(_clamp(mom_pts + ma_pts + rsi_pts, -100.0, 100.0), 1)
    ma_lbl = "Above MA50" if d.above_ma50 else "Below MA50"
    rationale = f"60d Mom={d.ret_60d_pct:+.1f}%, RSI14={d.rsi_14:.1f}, {ma_lbl}"
    return AgentOpinion("Technical Strategist", score, _stance(score), rationale)


def sentiment_macro_agent(d: AssetDossier, policy: RiskPolicy) -> AgentOpinion:
    """Evaluates news sentiment combined with macro VIX regime & beta sensitivity."""
    sent_pts = _clamp(d.news_sentiment * 65.0, -65.0, 65.0)
    # High VIX penalizes high-beta assets and favors low-beta defensives
    vix_stress = max(0.0, policy.macro_vix - 20.0)
    macro_pts = _clamp(-vix_stress * (d.beta_to_spy - 0.6) * 2.0, -35.0, 25.0)
    score = round(_clamp(sent_pts + macro_pts, -100.0, 100.0), 1)
    rationale = f"Sentiment={d.news_sentiment:+.2f}, Beta={d.beta_to_spy:.2f}, VIX={policy.macro_vix:.1f}"
    return AgentOpinion("Macro & Sentiment Agent", score, _stance(score), rationale)


def convene_committee(d: AssetDossier, policy: RiskPolicy | None = None) -> CommitteeDecision:
    """Run full 4-agent investment committee debate with deterministic Actuarial Risk Manager veto."""
    pol = policy or RiskPolicy()
    if d.price <= 0 or d.ann_vol_pct <= 0:
        raise ValueError("price and ann_vol_pct must be strictly positive.")

    ops = [
        fundamental_agent(d),
        technical_agent(d),
        sentiment_macro_agent(d, pol),
    ]
    # Weighted PM consensus: 40% Fundamental, 35% Technical, 25% Macro/Sentiment
    consensus = round(0.40 * ops[0].score + 0.35 * ops[1].score + 0.25 * ops[2].score, 1)

    # Half-Kelly inspired sizing scaled by consensus conviction & inverse volatility
    daily_vol = (d.ann_vol_pct / 100.0) / math.sqrt(252.0)
    var_95_unit = 1.64485 * daily_vol  # 1-day 95% VaR per $1 invested

    if consensus >= 18.0:
        raw_w = min(pol.max_single_weight_pct, (consensus / 100.0) * 28.0)
    else:
        raw_w = 0.0

    # --- Agent 4: Actuarial Risk Manager Hard Guardrails ---
    risk_notes: list[str] = []
    vetoed = False
    approved_w = raw_w

    if d.max_dd_1y_pct > pol.max_allowed_drawdown_pct:
        vetoed = True
        risk_notes.append(f"VETO: 1Y MaxDD {d.max_dd_1y_pct:.1f}% > cap {pol.max_allowed_drawdown_pct:.1f}%")
    if d.ann_vol_pct > pol.max_allowed_vol_pct:
        vetoed = True
        risk_notes.append(f"VETO: Ann Vol {d.ann_vol_pct:.1f}% > cap {pol.max_allowed_vol_pct:.1f}%")

    if vetoed:
        approved_w = 0.0
    elif approved_w > 0.0:
        # Cap weight by single-position 95% daily VaR budget
        max_w_by_var = (pol.max_position_var_95_pct / 100.0) / max(var_95_unit, 1e-6) * 100.0
        if approved_w > max_w_by_var:
            risk_notes.append(
                f"TRIMMED: VaR budget caps weight {approved_w:.1f}% -> {max_w_by_var:.1f}%"
            )
            approved_w = max_w_by_var
        if pol.macro_vix >= 28.0:
            approved_w *= 0.65
            risk_notes.append(f"STRESS HAIRCUT: VIX={pol.macro_vix:.1f} >= 28 -> 35% size cut")

    if not risk_notes:
        risk_notes.append("PASSED: Within drawdown, volatility & 95% VaR guardrails")

    risk_score = -80.0 if vetoed else (15.0 if approved_w == raw_w and raw_w > 0 else -15.0 if approved_w < raw_w else 0.0)
    ops.append(AgentOpinion("Actuarial Risk Manager", risk_score, _stance(risk_score), "; ".join(risk_notes)))

    approved_dollars = pol.portfolio_capital * (approved_w / 100.0)
    est_var = approved_dollars * var_95_unit

    if vetoed and raw_w > 0:
        verdict = "VETOED"
    elif approved_w >= raw_w * 0.99 and approved_w > 0:
        verdict = "APPROVE_BUY"
    elif approved_w > 0:
        verdict = "REDUCED_BUY"
    elif consensus <= -20.0:
        verdict = "AVOID"
    else:
        verdict = "HOLD_WATCH"

    return CommitteeDecision(
        ticker=d.ticker.upper(),
        sector=d.sector,
        price=round(d.price, 2),
        opinions=ops,
        consensus_score=consensus,
        proposed_weight_pct=round(raw_w, 2),
        approved_weight_pct=round(approved_w, 2),
        approved_dollars=round(approved_dollars, 2),
        est_daily_var_95=round(est_var, 2),
        risk_vetoed=vetoed,
        risk_notes=risk_notes,
        verdict=verdict,
    )


def build_sample_dossiers() -> list[AssetDossier]:
    """Realistic 6-asset investment committee slate spanning insurers, mega-cap tech & high-vol speculative."""
    return [
        AssetDossier("MFC", "Life Insurance", 44.2, 11.4, 16.5, 0.38, 12.8, 59.0, True, 0.55, 19.5, 11.2, 0.85),
        AssetDossier("MSFT", "Cloud & AI", 448.0, 31.0, 34.5, 0.32, 9.4, 57.5, True, 0.62, 22.0, 14.8, 1.05),
        AssetDossier("NVDA", "Semiconductors", 138.0, 34.0, 68.0, 0.25, 18.5, 66.0, True, 0.70, 48.0, 26.5, 1.65),
        AssetDossier("RY.TO", "Canadian Banks", 172.5, 13.8, 15.2, 0.72, 6.2, 54.0, True, 0.35, 16.0, 9.4, 0.78),
        AssetDossier("MEME", "Speculative Biotech", 18.4, 48.0, 22.0, 0.90, 32.0, 68.0, True, 0.80, 82.0, 54.0, 2.20),
        AssetDossier("RETL", "Legacy Retail", 14.2, 42.0, 3.5, 2.85, -18.5, 36.0, False, -0.60, 44.0, 41.0, 1.40),
    ]


def load_dossiers_csv(path: str | Path) -> list[AssetDossier]:
    """Load candidate asset dossiers from CSV."""
    rows: list[AssetDossier] = []
    with Path(path).open("r", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            rows.append(
                AssetDossier(
                    ticker=r["ticker"].strip().upper(),
                    sector=r.get("sector", "Equity").strip(),
                    price=float(r["price"]),
                    pe_ratio=float(r["pe_ratio"]),
                    roe_pct=float(r["roe_pct"]),
                    debt_to_equity=float(r["debt_to_equity"]),
                    ret_60d_pct=float(r["ret_60d_pct"]),
                    rsi_14=float(r["rsi_14"]),
                    above_ma50=r["above_ma50"].strip().lower() in ("true", "1", "yes"),
                    news_sentiment=float(r["news_sentiment"]),
                    ann_vol_pct=float(r["ann_vol_pct"]),
                    max_dd_1y_pct=float(r["max_dd_1y_pct"]),
                    beta_to_spy=float(r["beta_to_spy"]),
                )
            )
    if not rows:
        raise ValueError(f"No valid dossiers found in {path}.")
    return rows


def run_committee_session(
    dossiers: Sequence[AssetDossier],
    policy: RiskPolicy | None = None,
) -> list[CommitteeDecision]:
    """Convene the 4-agent investment committee across a watchlist and rank by approved weight."""
    pol = policy or RiskPolicy()
    decisions = [convene_committee(d, pol) for d in dossiers]
    decisions.sort(key=lambda dec: (-dec.approved_weight_pct, -dec.consensus_score))
    return decisions
