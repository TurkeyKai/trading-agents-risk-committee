# Multi-Agent Trading & Actuarial Risk Committee Simulator

[![CI](https://github.com/TurkeyKai/trading-agents-risk-committee/actions/workflows/ci.yml/badge.svg)](https://github.com/TurkeyKai/trading-agents-risk-committee/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-15803d.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)

> **Deterministic Multi-Agent Quant Desk with Hard Actuarial Risk-Veto Guardrails (English + 中文详解)**  
> Inspired by 2026's hottest GitHub multi-agent trading architectures (`TauricResearch/TradingAgents`, `virattt/ai-hedge-fund`) — simulates a complete 4-agent institutional investment floor (**Fundamental Analyst**, **Technical Strategist**, **Macro & Sentiment Agent**, and an independent **Actuarial Risk Manager** holding hard veto authority over drawdown, volatility, VIX stress haircuts, and 95% daily VaR budgets), outputting audited warm editorial HTML Decision Memos with zero external dependencies.  
> 参考 2026 年 GitHub 最火的多智能体量化投委会架构（`TradingAgents` / `ai-hedge-fund`）：零第三方依赖模拟由 **基本面分析师、技术动量策略师、宏观舆情研究员与独立精算风控官（拥有一票否决权）** 组成的 4 智能体投资委员会，对每笔候选仓位强制执行回撤红线、波动率上限、VIX 恐慌折价与 95% 单日 VaR 预算裁剪，并自动生成暖色调投委会决议备忘录。

---

## 1. Beginner Intuition & Architecture | 新手直觉与投委会架构

Why do real hedge funds and insurers never let a single indicator (or an unconstrained LLM agent!) size a trade alone?  
真实对冲基金和保险资管永远不会让单一信号直接下单，而是采用**“多空辩论 + 独立风控否决”**的制衡机制：

```text
Asset Dossier (Valuation + Momentum + Sentiment + Risk)
   ├──► Fundamental Analyst (40%)    ──► P/E, ROE, Debt/Equity score [-100, +100]
   ├──► Technical Strategist (35%)   ──► 60d Momentum, MA50, RSI-14 score [-100, +100]
   └──► Macro & Sentiment (25%)      ──► News Sentiment + VIX × Beta regime score
                    │
                    ▼
        PM Consensus & Proposed Weight (%)
                    │
                    ▼
   🛡️ Actuarial Risk Manager (Independent Veto Gate!)
        ├─ Drawdown Cap (> 35% 1Y MaxDD -> VETO!)
        ├─ Volatility Cap (> 65% Ann Vol -> VETO!)
        ├─ 95% Daily VaR Budget Cap (Trims oversized high-vol bets!)
        └─ Macro VIX >= 28 Stress Haircut (-35% size cut)
                    │
                    ▼
   Final Audited Verdict + Warm Editorial HTML Committee Memo
```

---

## 2. Step-by-Step Decision Walkthrough | 分步决议流程讲解

1. **Step 1 — Collect Specialist Pitches (`fundamental_agent`, `technical_agent`, `sentiment_macro_agent`)**:  
   Each analyst scores the asset independently in `[-100, +100]` with a human-readable rationale.
2. **Step 2 — Aggregate Portfolio Manager Consensus**:  
   $$\text{Consensus} = 0.40 \cdot S_{\text{fund}} + 0.35 \cdot S_{\text{tech}} + 0.25 \cdot S_{\text{macro}}$$
   Assets with `Consensus >= +18` receive a proposed allocation up to `max_single_weight_pct` (`20%`).
3. **Step 3 — Enforce Actuarial Risk-Manager Guardrails**:  
   - Even if a speculative stock (`MEME`) has glowing momentum & sentiment (`+70`), if its trailing drawdown (`54%`) or volatility (`82%`) breaches policy limits, the Risk Manager issues a hard **`VETOED` (`0%`)**.
   - High-volatility winners (`NVDA`) are automatically **trimmed** (`REDUCED_BUY`) so standalone 1-day 95% VaR stays strictly below `1.25%` of portfolio capital:
     $$w_{\max}^{\text{VaR}} = \frac{\text{VaR Budget \%}}{1.64485 \cdot \sigma_{\text{daily}}}$$
4. **Step 4 — Inspect the Warm HTML Committee Memo**:  
   Open `docs/sample_committee_memo.html` to compare **PM Proposed Allocation vs. Risk-Approved Weight** side by side with the full 4-agent audit trail.

---

## 3. Connect Your Local LM Studio on Mac/PC (100% Free & Private) | 接入本地 LM Studio 步骤

You can pair this deterministic Actuarial Risk Committee with any local model running in **LM Studio** (e.g., `Qwen2.5-7B-Instruct`, `Llama-3.1-8B`, `DeepSeek-R1-Distill`, or `Gemma-3`) so a local AI **Committee Chair** synthesizes the debate memo right inside your warm HTML report — with **zero API fees** and **zero data leaving your Mac**!

1. **Step 1 — Start LM Studio Local Server (启动 LM Studio 本地服务)**:  
   Open **LM Studio** → load any instruction model → open the **Developer / Local Server** tab → click **Start Server** (default OpenAI-compatible endpoint: `http://localhost:1234/v1`).
2. **Step 2 — Run the Committee with `--lm-studio` (一键调用本地大模型生成投委会主席总结)**:
   ```bash
   PYTHONPATH=src python3 -m risk_committee \
     --capital 100000 --vix 18 \
     --lm-studio --lm-studio-url http://localhost:1234/v1 --model local-model \
     --report docs/sample_committee_memo.html
   ```
   *(If LM Studio isn't running, the CLI gracefully falls back to a deterministic Chair Summary — never crashing CI or offline workflows!)*

---

## 4. Quick Start & Python API | 快速开始与代码调用

```bash
# Convene 4-agent committee under calm VIX=18 & export warm editorial HTML memo
PYTHONPATH=src python3 -m risk_committee --capital 100000 --vix 18 --report docs/sample_committee_memo.html

# Stress-test the exact same watchlist under a crisis VIX=32 regime!
PYTHONPATH=src python3 -m risk_committee --capital 100000 --vix 32 --report docs/stress_memo.html

# Or screen your own CSV watchlist
PYTHONPATH=src python3 -m risk_committee --csv my_watchlist.csv --report docs/my_memo.html

# Verify all 6 unit tests (approval, hard veto, VaR trim, VIX stress, CSV, SVG memo)
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

```python
from risk_committee import RiskPolicy, build_sample_dossiers, run_committee_session

decisions = run_committee_session(build_sample_dossiers(), RiskPolicy(portfolio_capital=250_000, macro_vix=20.0))
for d in decisions:
    print(d.ticker, d.verdict, f"{d.approved_weight_pct:.1f}%", d.risk_notes)
```

---

## 4. Project Structure | 目录结构
- `src/risk_committee/engine.py`: 4 specialist agents, weighted consensus engine, Actuarial Risk Manager veto/VaR trimmer & CSV loader.
- `src/risk_committee/report.py`: Warm editorial HTML Committee Memo & inline SVG proposed-vs-approved bar chart (`docs/sample_committee_memo.html`).
- `tests/test_committee.py`: 6 unit tests verifying approvals, hard vetoes, VaR trimming, VIX stress haircuts, CSV import & HTML memo rendering.
