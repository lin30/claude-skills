---
name: macro-analysis-pro
description: Professional macro thesis generator analyzing China/US economic factors (M1-M2剪刀差, US Treasury yields, USDCNY) and Polymarket sentiment for A-share investment decisions. Outputs detailed macro_report.md and actionable macro_decision.json. Use when user asks about 宏观分析, 宏观推演, 经济周期, 投资时钟, macro thesis, or needs comprehensive macro regime analysis for investment positioning.
---

# 宏观推演分析 (Macro Analysis Pro)

## Overview

A professional macro thesis generator that analyzes US and China macroeconomic factors to determine the current macro regime and generate actionable investment constraints. The tool combines Ray Dalio's framework with Polymarket prediction market data to detect "black swan" risks.

## Methodology

### Ray Dalio Framework

**Internal Engine (中国内部动力)**:
- **M1-M2 剪刀差**: Measures the gap between narrow (M1) and broad (M2) money supply
  - Positive gap (> 0%): Money flowing into economy (Expansionary)
  - Negative gap (< 0%): Money stuck in deposits (Liquidity Trap)
- **M1 Surprises**: Compare actual M1 growth vs market consensus

**External Pump (美国外部动力)**:
- **10Y US Treasury Yield**: Global risk-free rate benchmark
- **USD/CNY Exchange Rate**: Capital flow pressure indicator

### Soros Reflexivity

- **惊奇指数**: Gap between actual economic data and market expectations
  - Positive Surprise: Bullish signal (data beats expectations)
  - Negative Surprise: Bearish signal (data misses expectations)

### Polymarket Sentiment

- Integrates prediction market data to detect "black swan" risks
- Monitors high-liquidity bets on geopolitical events, Fed surprises

## Data Sources

| Category | Source | Indicators | Cost |
|----------|--------|------------|------|
| China | AkShare | M1, M2, Social Financing | Free |
| US | Yahoo Finance | 10Y Treasury Yield, FX | Free |
| Global | Polymarket | Prediction market sentiment | Free API |

## Output Format

### 1. macro_report.md (Detailed Analysis)

```markdown
# 宏观推演报告

## 1. 核心数据快照
- M1-M2 剪刀差: X.XX% (Delta: +/-Y.YY%)
- Soros 惊奇指数: M1 Actual X.X% vs Consensus Y.Y% (Gap: +Z.Z%)
- A股风险溢价 (ERP): X.XX% (Valuation Level)
- 社融增量: X.XX
- USD/CNY: X.XXXX (Moderate/High/Low)
- 10Y US Treasury: X.X%

## 2. 灵魂反思 <criticism>
[分析预期差、内部发动机状态、估值水位、黑天鹅监测]

## 3. 宏观决断 JSON
```json
{
    "macro_weather": "牛市/熊市/震荡市(结构性)",
    "internal_engine_status": "Strong/Weak/Moderate (Delta: X.XX%)",
    "soros_surprise": "Gap: X.XX% (Positive/Negative Surprise)",
    "equity_risk_premium": "X.XX% (Cheap/Fair/Expensive)",
    "max_position_limit": "XX%",
    "narrative_focus": "推荐投资主线",
    "polymarket_warning": "黑天鹅风险提示",
    "action_allowance": {
        "can_use_canslim": true/false,
        "must_use_dividend_screener": true/false
    }
}
```
```

### 2. macro_decision.json (Actionable Constraints)

```json
{
    "macro_weather": "震荡市(结构性)",
    "internal_engine_status": "Weak (Liquidity Trap) (Delta: 0.60%)",
    "soros_surprise": "Gap: 7.90% (Positive Surprise (Bullish))",
    "equity_risk_premium": "0.54% (Expensive (Overvalued))",
    "max_position_limit": "50%",
    "narrative_focus": "红利低波 + 出海链",
    "polymarket_warning": "No major immediate threats detected on prediction markets.",
    "action_allowance": {
        "can_use_canslim": false,
        "must_use_dividend_screener": true
    }
}
```

## Installation & Usage

### Installation

```bash
cd ~/.claude/skills/macro-analysis-pro
pip install -r requirements.txt
```

### Running the Analysis

```bash
cd ~/.claude/skills/macro-analysis-pro
python main.py
```

The tool will:
1. **Step 1**: Fetch macro data from all sources
2. **Step 2**: Analyze data and generate thesis
3. **Output**: `src/macro_report.md` and `src/macro_decision.json`

## Decision Framework

### Macro Weather Categories

| Weather | Condition | Position Limit | Strategy |
|---------|-----------|----------------|----------|
| 牛市 | Internal Strong + Positive Surprise + Cheap | 80-100% | Aggressive Growth |
| 熊市 | Internal Weak + Negative Surprise + Expensive | 0-20% | Defensive/Cash |
| 震荡市(结构性) | Mixed Signals | 30-60% | Selective/Narrative-driven |

### Valuation Assessment (A-share ERP)

| ERP Level | Interpretation | Positioning |
|-----------|---------------|-------------|
| < 3% | Expensive (Overvalued) | Caution |
| 3-5% | Fair Value | Normal |
| > 5% | Cheap (Undervalued) | Opportunity |

### Action Allowance Logic

| Flag | Meaning | When True |
|------|---------|----------|
| `can_use_canslim` | Growth strategies allowed |牛市/结构性牛市 |
| `must_use_dividend_screener` | Dividend strategies required | 熊市/高估值环境 |

## Example Queries

**宏观周期分析:**
- "当前宏观环境如何分析"
- "M1-M2 剪刀差对股市有什么影响"
- "美债收益率对A股的影响"
- "宏观推演分析"
- "投资时钟在哪个位置"

**投资决策:**
- "当前适合什么投资策略"
- "现在应该加仓还是减仓"
- "宏观投资建议"
- "风险溢价分析"

**市场环境评估:**
- "现在是牛市还是熊市"
- "宏观天气判断"
- "黑天鹅风险监测"
- "预期差分析"

**综合分析:**
- "生成宏观推演报告"
- "macro thesis"
- "宏观投资决策框架"
