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
from .lm_studio import (
    DEFAULT_LM_STUDIO_URL,
    build_committee_prompt,
    generate_lm_studio_chair_summary,
    list_lm_studio_models,
)
from .report import render_committee_memo_html

__all__ = [
    "AssetDossier",
    "RiskPolicy",
    "AgentOpinion",
    "CommitteeDecision",
    "DEFAULT_LM_STUDIO_URL",
    "fundamental_agent",
    "technical_agent",
    "sentiment_macro_agent",
    "convene_committee",
    "build_sample_dossiers",
    "load_dossiers_csv",
    "run_committee_session",
    "list_lm_studio_models",
    "build_committee_prompt",
    "generate_lm_studio_chair_summary",
    "render_committee_memo_html",
]
