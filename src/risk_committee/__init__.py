"""Multi-Agent Quantitative Investment & Actuarial Risk Committee Simulator."""

from .engine import (
    AgentOpinion,
    AssetDossier,
    CommitteeDecision,
    RiskPolicy,
    build_sample_dossiers,
    convene_committee,
    fundamental_agent,
    load_dossiers_csv,
    run_committee_session,
    sentiment_macro_agent,
    technical_agent,
)
from .report import render_committee_memo_html

__all__ = [
    "AssetDossier",
    "RiskPolicy",
    "AgentOpinion",
    "CommitteeDecision",
    "fundamental_agent",
    "technical_agent",
    "sentiment_macro_agent",
    "convene_committee",
    "build_sample_dossiers",
    "load_dossiers_csv",
    "run_committee_session",
    "render_committee_memo_html",
]
