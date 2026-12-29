"""Zero-dependency LM Studio local OpenAI-compatible client (http://localhost:1234/v1)."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Sequence

from .engine import CommitteeDecision, RiskPolicy

DEFAULT_LM_STUDIO_URL = "http://localhost:1234/v1"


def list_lm_studio_models(base_url: str = DEFAULT_LM_STUDIO_URL, timeout: float = 3.0) -> list[str]:
    """Query LM Studio's /v1/models endpoint to discover loaded local models."""
    url = f"{base_url.rstrip('/')}/models"
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return [m["id"] for m in payload.get("data", []) if "id" in m]


def build_committee_prompt(decisions: Sequence[CommitteeDecision], policy: RiskPolicy) -> str:
    """Build a concise, grounded prompt summarizing deterministic 4-agent scores for LM Studio."""
    lines = [
        f"Portfolio Capital: ${policy.portfolio_capital:,.0f} | Macro VIX: {policy.macro_vix:.1f}",
        "4-Agent Quantitative & Actuarial Risk Committee Summary:",
    ]
    for d in decisions:
        lines.append(
            f"- {d.ticker} ({d.sector}): Consensus={d.consensus_score:+.1f}, "
            f"Proposed={d.proposed_weight_pct:.1f}% -> Approved={d.approved_weight_pct:.1f}% "
            f"(${d.approved_dollars:,.0f}, 95% VaR=${d.est_daily_var_95:,.0f}), "
            f"Verdict={d.verdict} | Risk={'; '.join(d.risk_notes)}"
        )
    lines.append(
        "\nAs Chair of the Investment Committee, write a concise 3-bullet executive memo (English + brief Chinese takeaway) "
        "explaining: (1) top approved risk-adjusted convictions, (2) why vetoed/trimmed positions were blocked by actuarial guardrails, "
        "and (3) one key macro/volatility watchpoint. Do not override any Risk Manager vetoes."
    )
    return "\n".join(lines)


def generate_lm_studio_chair_summary(
    decisions: Sequence[CommitteeDecision],
    policy: RiskPolicy,
    base_url: str = DEFAULT_LM_STUDIO_URL,
    model: str = "local-model",
    timeout: float = 25.0,
) -> tuple[str, bool]:
    """Call LM Studio local /v1/chat/completions for an executive memo, falling back cleanly if offline.

    Returns (summary_text, used_live_lm_studio).
    """
    prompt = build_committee_prompt(decisions, policy)
    url = f"{base_url.rstrip('/')}/chat/completions"
    body = json.dumps({
        "model": model,
        "temperature": 0.2,
        "max_tokens": 350,
        "messages": [
            {
                "role": "system",
                "content": "You are a disciplined Chief Investment Officer & Actuarial Risk Committee Chair. Be concise, quantitative, and never override hard VaR/drawdown vetoes.",
            },
            {"role": "user", "content": prompt},
        ],
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer lm-studio"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"].strip()
        if content:
            return content, True
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError):
        pass

    # Deterministic offline fallback when LM Studio server is not running
    approved = [d.ticker for d in decisions if d.approved_weight_pct > 0]
    vetoed = [d.ticker for d in decisions if d.risk_vetoed]
    fallback = (
        f"[Offline Deterministic Chair Summary — start LM Studio Local Server at {base_url} for live local AI synthesis] "
        f"Approved positions: {', '.join(approved) or 'None'}. "
        f"Actuarial Risk Manager vetoed: {', '.join(vetoed) or 'None'}. "
        f"Current macro VIX={policy.macro_vix:.1f}; all approved positions respect the {policy.max_position_var_95_pct:.2f}% 1-day 95% VaR guardrail."
    )
    return fallback, False
