"""Warm editorial HTML & inline SVG memo generator for Trading Agents Risk Committee."""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Sequence

from .engine import CommitteeDecision, RiskPolicy


def render_committee_memo_html(
    decisions: Sequence[CommitteeDecision],
    policy: RiskPolicy | None = None,
    output_path: str | Path | None = None,
    chair_summary: str | None = None,
    used_lm_studio: bool = False,
) -> str:
    """Render a standalone warm editorial Investment Committee Decision Memo with SVG chart."""
    pol = policy or RiskPolicy()
    tot_alloc = sum(d.approved_weight_pct for d in decisions)
    tot_var = sum(d.est_daily_var_95 for d in decisions)
    vetoed_n = sum(1 for d in decisions if d.risk_vetoed)
    approved_n = sum(1 for d in decisions if d.approved_weight_pct > 0)

    # Horizontal SVG comparing Proposed vs Approved Weight (%)
    row_h = 38
    svg_w = 860
    svg_h = 46 + len(decisions) * row_h + 14
    max_w = max(25.0, max(max(d.proposed_weight_pct, d.approved_weight_pct) for d in decisions))
    bars = []
    for idx, d in enumerate(decisions):
        y = 38 + idx * row_h
        wp = (d.proposed_weight_pct / max_w) * 500.0
        wa = (d.approved_weight_pct / max_w) * 500.0
        col = "#15803d" if d.verdict == "APPROVE_BUY" else ("#d97706" if d.verdict == "REDUCED_BUY" else "#b91c1c")
        bars.append(
            f'<text x="12" y="{y + 18}" font-size="12" font-weight="700" fill="#431407">{d.ticker}</text>'
            f'<rect x="86" y="{y + 2}" width="{max(2.0, wp):.1f}" height="11" rx="4" fill="#fed7aa"/>'
            f'<rect x="86" y="{y + 16}" width="{max(2.0, wa):.1f}" height="12" rx="4" fill="{col}"/>'
            f'<text x="{96 + max(wp, wa):.1f}" y="{y + 18}" font-size="11" fill="#7c2d12">'
            f'PM Proposed {d.proposed_weight_pct:.1f}% → Risk Approved {d.approved_weight_pct:.1f}% (${d.approved_dollars:,.0f} · {d.verdict})</text>'
        )

    svg = (
        f'<svg viewBox="0 0 {svg_w} {svg_h}" style="width:100%;height:auto;display:block;'
        f'background:#fffdf9;border:1px solid #f0dfd0;border-radius:12px;">'
        f'<text x="12" y="22" font-size="13" font-weight="700" fill="#7c2d12">'
        f'PM Proposed Allocation (Apricot) vs Actuarial Risk-Approved Weight (Solid)</text>'
        + "".join(bars)
        + "</svg>"
    )

    badges = {
        "APPROVE_BUY": "background:#dcfce7;color:#166534",
        "REDUCED_BUY": "background:#fef3c7;color:#92400e",
        "VETOED": "background:#fee2e2;color:#991b1b",
        "AVOID": "background:#fee2e2;color:#991b1b",
        "HOLD_WATCH": "background:#f3e8ff;color:#6b21a8",
    }

    rows_html = []
    for d in decisions:
        f_op, t_op, m_op, r_op = d.opinions
        rows_html.append(
            f"<tr><td><b>{d.ticker}</b><br><span style='font-size:11px;color:#8b6b58'>{d.sector}</span></td>"
            f"<td>{f_op.score:+.0f}<br><span style='font-size:11px;color:#785a46'>{f_op.rationale}</span></td>"
            f"<td>{t_op.score:+.0f}<br><span style='font-size:11px;color:#785a46'>{t_op.rationale}</span></td>"
            f"<td>{m_op.score:+.0f}<br><span style='font-size:11px;color:#785a46'>{m_op.rationale}</span></td>"
            f"<td><b>{d.consensus_score:+.1f}</b></td>"
            f"<td>{d.approved_weight_pct:.1f}%<br><span style='font-size:11px;color:#8b6b58'>VaR ${d.est_daily_var_95:,.0f}</span></td>"
            f"<td><span style='padding:3px 8px;border-radius:999px;font-size:11px;font-weight:700;{badges[d.verdict]}'>{d.verdict}</span>"
            f"<br><span style='font-size:11px;color:#785a46'>{r_op.rationale}</span></td></tr>"
        )

    chair_card = ""
    if chair_summary:
        badge_txt = "LM Studio Local AI Active" if used_lm_studio else "Deterministic Fallback (LM Studio Offline)"
        badge_style = "background:#dcfce7;color:#166534" if used_lm_studio else "background:#fef3c7;color:#92400e"
        chair_card = (
            f'<div class="card"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">'
            f'<h2 style="margin:0;font-size:16px;color:#7c2d12">Committee Chair Executive Synthesis</h2>'
            f'<span style="padding:3px 10px;border-radius:999px;font-size:11px;font-weight:700;{badge_style}">{badge_txt}</span></div>'
            f'<div style="white-space:pre-wrap;line-height:1.6;font-size:13.5px;color:#3d2b1f">{escape(chair_summary)}</div></div>'
        )

    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Multi-Agent Trading &amp; Actuarial Risk Committee Memo</title>
<style>
body{{margin:0;padding:28px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
background:linear-gradient(155deg,#fdfaf5 0%,#fff4e6 55%,#fae8d0 100%);color:#3d2b1f}}
.wrap{{max-width:1080px;margin:0 auto}}.card{{background:#fffcf8;border:1px solid #efd8c2;border-radius:16px;
padding:20px 22px;margin-bottom:18px;box-shadow:0 8px 24px rgba(124,45,18,.06)}}
h1{{margin:0 0 6px;color:#7c2d12;font-size:26px}}.sub{{color:#785a46;font-size:14px;margin:0 0 14px}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:12px}}
.kpi{{background:#fff7ed;border:1px solid #fed7aa;border-radius:12px;padding:12px 14px}}
.kpi .lbl{{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:#9a3412}}
.kpi .val{{font-size:21px;font-weight:700;color:#431407;margin-top:4px}}
table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{text-align:left;padding:9px 8px;border-bottom:1px solid #f2e1d0;vertical-align:top}}
th{{color:#9a3412;font-size:11px;text-transform:uppercase;letter-spacing:.05em}}
</style></head><body><div class="wrap">
<div class="card">
  <h1>Multi-Agent Quant Investment &amp; Risk Committee Memo</h1>
  <p class="sub">4-Agent Consensus Debate (Fundamental · Technical · Macro/Sentiment · Actuarial Risk Veto) · Capital ${pol.portfolio_capital:,.0f} · VIX {pol.macro_vix:.1f}</p>
  <div class="kpis">
    <div class="kpi"><div class="lbl">Approved Positions</div><div class="val">{approved_n} / {len(decisions)}</div></div>
    <div class="kpi"><div class="lbl">Total Deployed Capital</div><div class="val">{tot_alloc:.1f}%</div></div>
    <div class="kpi"><div class="lbl">Risk-Vetoed Proposals</div><div class="val">{vetoed_n}</div></div>
    <div class="kpi"><div class="lbl">Sum of Standalone 95% VaR</div><div class="val">${tot_var:,.0f}/day</div></div>
  </div>
</div>
<div class="card">{svg}</div>
{chair_card}
<div class="card">
  <h2 style="margin:0 0 10px;font-size:16px;color:#7c2d12">Audited 4-Agent Debate Transcript &amp; Guardrail Verdicts</h2>
  <table><thead><tr><th>Asset</th><th>Fundamental (40%)</th><th>Technical (35%)</th><th>Macro/Sent (25%)</th><th>Consensus</th><th>Approved</th><th>Risk Verdict &amp; Audit Note</th></tr></thead>
  <tbody>{''.join(rows_html)}</tbody></table>
</div></div></body></html>"""

    if output_path is not None:
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(html, encoding="utf-8")
    return html
