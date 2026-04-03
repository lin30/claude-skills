import json
import os

def load_data():
    try:
        with open("macro_data.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        print("Error: macro_data.json not found. Run fetch_macro.py first.")
        return None

def analyze_macro(data):
    if not data:
        print("Error: No data to analyze.")
        return
        
    china = data.get("china_macro") or {}
    us = data.get("us_macro") or {}
    poly = data.get("polymarket") or {}
    
    # === TALEB CIRCUIT BREAKERS ===
    # Check for Data Anomalies (Simple Z-Score simulation)
    # In production, use historical rolling stats

    # 1. M1 Scissors Anomaly
    scissors = china.get("m1_m2_scissors", -10.0)
    if abs(scissors) > 30.0: # Extreme value check
        print("CRITICAL WARNING: M1 Scissors data anomaly detected. Circuit Breaker Triggered.")
        scissors = -10.0 # Force defensive default
        china["m1_m2_scissors_delta"] = 0.0 # Reset delta

    # 2. Social Financing Analysis (新增增长率判断)
    social_financing = china.get("social_financing", 0)
    social_yoy = china.get("social_financing_yoy", 0)  # 需要从 fetch_macro 添加
    social_mom = china.get("social_financing_mom", 0)     # 需要从 fetch_macro 添加

    # 社融健康状况评估
    social_health = "Neutral"
    if social_financing > 10000:  # 月度万亿级别
        social_health = "Strong (Expansionary)"
    elif social_yoy > 20:  # 同比增长超20%
        social_health = "Recovering (Growth)"
    elif social_yoy < -30:  # 同比下降超30%
        social_health = "Weak (Contraction)"
    else:
        social_health = "Stable"
        
    # 2. Polymarket Black Swan (Simulated parsing)
    geo_risk = "Low"
    geo_warning = "No major immediate threats detected on prediction markets."

    high_risk_markets = poly.get("high_risk_markets", [])
    if high_risk_markets:
        top_risk = high_risk_markets[0]
        top_risk_prob = top_risk.get('yes_prob', 0)

        # 调整阈值：40% 以上视为"迫在眉睫"，20-40% 为结构性风险
        if top_risk_prob > 0.40:
            geo_risk = "Critical"
            geo_warning = f"CRITICAL: Market '{top_risk.get('title')}' shows {(top_risk_prob*100):.1f}% probability! Immediate threat."
        elif top_risk_prob > 0.20:
            geo_risk = "Moderate"
            geo_warning = f"WARNING: Market '{top_risk.get('title')}' shows {(top_risk_prob*100):.1f}% probability. Structural risk."
        else:
            geo_risk = "Low"
            geo_warning = f"Low probability geopolitical event: {(top_risk_prob*100):.1f}%."
    elif not poly.get("geo_markets"):
         geo_warning = "WARNING: Polymarket data unavailable. Flying blind on geopolitical risk."

    # Fed Liquidity Sentiment (NEW)
    fed_liquidity_signal = "Neutral"
    fed_liquidity_note = "No strong Fed signals."

    fed_markets = poly.get("fed_liquidity_markets", [])
    if fed_markets:
        # 计算降息概率加权平均
        total_volume = sum(m.get("volume", 0) for m in fed_markets)
        weighted_prob = sum(m.get("yes_prob", 0) * m.get("volume", 1) for m in fed_markets) / max(total_volume, 1)

        if weighted_prob > 0.60:
            fed_liquidity_signal = "High (Likely Rate Cut)"
            fed_liquidity_note = f"Prediction markets show {(weighted_prob*100):.1f}% probability of rate cut. Bullish for equities."
        elif weighted_prob > 0.40:
            fed_liquidity_signal = "Moderate"
            fed_liquidity_note = f"Prediction markets show {(weighted_prob*100):.1f}% probability of rate cut."
        else:
            fed_liquidity_signal = "Low (Tight Policy)"
            fed_liquidity_note = f"Prediction markets show {(weighted_prob*100):.1f}% probability of rate cut. Bearish for equities."
         
    # ==============================
    
    # 1. China Internal Engine (M1 - M2 Scissors & Delta)
    scissors = china.get("m1_m2_scissors", -10.0)
    scissors_delta = china.get("m1_m2_scissors_delta", 0.0)
    
    internal_engine = "Weak"
    engine_desc = ""
    
    # Ray Dalio Logic: Look for "Improvement" not just absolute level
    if scissors > 0:
        internal_engine = "Strong (Bullish)"
        engine_desc = "Capital flowing into real economy"
    elif scissors > -2.0 and scissors_delta > 0.5:
        internal_engine = "Turning Point (Buy)"
        engine_desc = "Liquidity trap breaking, strong improvement"
    elif scissors_delta > 1.0:
         internal_engine = "Recovering"
         engine_desc = "Fast improvement from low base"
    else:
        internal_engine = "Weak (Liquidity Trap)"
        engine_desc = "Money stuck in deposits"
        
    # === SOROS SURPRISE INDEX ===
    m1_actual = china.get("m1_yoy", -5.0)
    m1_consensus = china.get("m1_consensus", -3.0)
    
    surprise_gap = m1_actual - m1_consensus
    surprise_status = "Neutral"
    
    if surprise_gap > 1.0:
        surprise_status = "Positive Surprise (Bullish)"
    elif surprise_gap < -1.0:
        surprise_status = "Negative Surprise (Bearish)"
        # Downgrade internal engine if surprise is very negative
        if internal_engine == "Recovering":
             internal_engine = "Weak (Disappointing)"
    
    # 2. China Equity Risk Premium (ERP)
    # Formula: 1/PE - 10Y Yield
    pe = china.get("pe_ttm", 0.0)
    cn_10y = china.get("cn_10y_yield", 2.3)
    
    erp_status = "Neutral"
    erp_value = 0.0
    
    if pe > 0:
        earnings_yield = (1 / pe) * 100
        erp_value = earnings_yield - cn_10y
        
        # Historical Rule of Thumb for A-shares:
        # ERP > 3.0% -> High Value (Bottom area)
        # ERP < 0.5% -> Expensive (Top area)
        if erp_value > 3.0:
            erp_status = "High Value (Undervalued)"
        elif erp_value < 1.0:
            erp_status = "Expensive (Overvalued)"
        else:
            erp_status = "Fair Value"
            
    # 3. US External Pump (USD/CNY & Fed Cut)
    usd_cny = us.get("usd_cny", 7.2)
    external_pressure = "High"
    if usd_cny < 7.1:
        external_pressure = "Low (Good for inflows)"
    elif usd_cny > 7.28:
        external_pressure = "Critical (Capital Outflow Risk)"
    else:
        external_pressure = "Moderate"

    # 4. Final Decision Matrix (Updated with Dalio's Feedback & Fed Liquidity Signal)
    weather = "震荡市(结构性)"
    position_limit = "50%"
    narrative = "红利低波 + 出海链"

    # === TALEB BLACK SWAN OVERRIDE ===
    # Critical: 迫在眉睫的突发事件（>40%），激进避险
    # Moderate: 结构性风险（20-40%），适度防御
    if geo_risk == "Critical":
        weather = "雷暴天(黑天鹅预警)"
        position_limit = "10%"
        narrative = "避险 (黄金/美元)"
        geo_warning = "CRITICAL: Polymarket signals imminent geopolitical event."
    elif geo_risk == "Moderate":
        # 结构性风险，适度降低仓位和选择防御性板块
        if position_limit == "100%":
            position_limit = "60%"
        elif position_limit == "80%":
            position_limit = "50%"
        elif position_limit == "70%":
            position_limit = "40%"
        elif position_limit == "60%":
            position_limit = "30%"

        # 叙事调整为防御性
        if "科技成长" in narrative:
            narrative = "红利低波 + 国防军工"
        elif "券商" in narrative:
            narrative = "红利低波 + 黄金"
        geo_warning = "WARNING: Structural geopolitical risk present. Reduce exposure."
    elif internal_engine in ["Strong (Bullish)", "Turning Point (Buy)"] and external_pressure == "Low":
        # Fed 降息预期增强会推升仓位上限
        if fed_liquidity_signal == "High (Likely Rate Cut)":
            weather = "艳阳天(主升浪+流动性宽松)"
            position_limit = "100%"
            narrative = "券商 + 科技成长 (全攻)"
        else:
            weather = "艳阳天(主升浪)"
            position_limit = "80%"  # 无明确降息信号时稍微保守
            narrative = "券商 + 科技成长"
    elif internal_engine == "Recovering" and external_pressure != "Critical":
        # Check ERP before going all-in
        if erp_status == "Expensive (Overvalued)":
            weather = "多云(估值高企)"
            position_limit = "40%"
            narrative = "止盈 / 调仓"
        else:
            weather = "多云转晴(右侧确认中)"
            position_limit = "70%"
            narrative = "核心资产 + 顺周期"
    elif erp_status == "High Value (Undervalued)" and internal_engine != "Weak (Liquidity Trap)":
        # Bottom Fishing Logic
        weather = "阴天(左侧布局)"
        position_limit = "60%"
        narrative = "超跌反弹 (创业板/科创)"
    elif internal_engine == "Weak (Liquidity Trap)" and external_pressure == "Critical":
        weather = "雷暴天(空仓)"
        position_limit = "0%"
        narrative = "现金为王 / 黄金"
    elif internal_engine == "Weak" and external_pressure == "Moderate":
        weather = "阴雨天(防御)"
        position_limit = "30%"
        narrative = "水电/煤炭/银行 (高股息)"
        
    # Construct JSON Output
    decision = {
        "macro_weather": weather,
        "internal_engine_status": f"{internal_engine} (Delta: {scissors_delta:.2f}%)",
        "soros_surprise": f"Gap: {surprise_gap:.2f}% ({surprise_status})",
        "equity_risk_premium": f"{erp_value:.2f}% ({erp_status})",
        "fed_liquidity_signal": f"{fed_liquidity_signal}",
        "fed_liquidity_note": fed_liquidity_note,
        "max_position_limit": position_limit,
        "narrative_focus": narrative,
        "polymarket_warning": geo_warning,
        "action_allowance": {
            "can_use_canslim": True if "艳阳天" in weather or "多云转晴" in weather else False,
            "must_use_dividend_screener": True if weather in ["阴雨天(防御)", "震荡市(结构性)", "雷暴天(空仓)"] else False
        }
    }
    
    # Generate Markdown Report
    report = f"""# 🧠 宏观推演报告 (Macro Thesis v3.0 - Soros/Taleb Edition)

## 1. 核心数据快照
- **M1-M2 剪刀差**: {scissors:.2f}% (Delta: {scissors_delta:+.2f}%)
  - *状态*: {internal_engine}
- **Soros 惊奇指数**: M1 Actual {m1_actual}% vs Consensus {m1_consensus}% (Gap: {surprise_gap:+.2f}%)
- **A股风险溢价 (ERP)**: {erp_value:.2f}% ({erp_status})
- **Fed 流动性信号**: {fed_liquidity_signal}
  - *备注*: {fed_liquidity_note}
- **社融增量**: {china.get('social_financing', 'N/A')}
- **USD/CNY**: {usd_cny:.4f} ({external_pressure})
- **10Y US Treasury**: {us.get('us_10y_yield', 'N/A')}%

## 2. 灵魂反思 <criticism>
<criticism>
- **预期差 (Reflexivity)**: 市场预期的 M1 增速为 {m1_consensus}%，实际为 {m1_actual}%。{surprise_status}。
- **内部发动机**: 当前 M1 剪刀差为 {scissors:.2f}%，环比变化 {scissors_delta:+.2f}%。{engine_desc}。
- **估值水位**: A股当前的 ERP 为 {erp_value:.2f}%，处于 {erp_status} 区间。
- **社融活力**: 月度增量 {china.get('social_financing', 'N/A')} 亿元，同比 {china.get('social_financing_yoy', 'N/A'):+.1f}%。状态：{social_health}。
- **流动性拐点**: Fed 流动性信号为 {fed_liquidity_signal}。{fed_liquidity_note}
- **地缘政治风险**: {geo_warning}
</criticism>

## 3. 宏观决断 JSON
```json
{json.dumps(decision, indent=4, ensure_ascii=False)}
```
"""
    
    # Save Outputs
    with open("macro_decision.json", "w") as f:
        json.dump(decision, f, indent=4, ensure_ascii=False)
        
    with open("macro_report.md", "w") as f:
        f.write(report)
        
    print("Analysis complete. Generated macro_decision.json and macro_report.md")

if __name__ == "__main__":
    data = load_data()
    analyze_macro(data)
