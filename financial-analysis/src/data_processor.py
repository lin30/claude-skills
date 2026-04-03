import pandas as pd
from typing import Dict, Optional, List

def format_value(val):
    """格式化数值，保留两位小数，亿为单位"""
    try:
        if pd.isna(val) or val == '' or val is None:
            return "-"
        val = float(val)
        return f"{val / 100000000:.2f} 亿"
    except:
        return str(val)

def get_comparison_columns(df: pd.DataFrame) -> List[str]:
    """
    智能选择需要对比的日期列。
    逻辑：
    1. 必须包含最近 3 年的年报 (1231)。
    2. 如果有比最近年报更晚的季报 (0331/0630/0930)，也加入。
    """
    if df is None or df.empty or '报告日' not in df.columns:
        return []

    dates = df['报告日'].astype(str).unique().tolist()
    # 排序：最新日期在前
    dates.sort(reverse=True)

    selected_dates = []

    # 1. 找年报
    annual_dates = [d for d in dates if d.endswith('1231')]
    selected_dates.extend(annual_dates[:3]) # 取最近 3 年

    # 2. 找最新季报 (如果它比最近年报还新)
    if dates and annual_dates:
        latest_report = dates[0]
        latest_annual = annual_dates[0]

        if latest_report > latest_annual:
            selected_dates.insert(0, latest_report)
    elif dates:
        # 如果没有年报，就取最近的几个
        selected_dates = dates[:4]

    # 去重并保持顺序
    final_dates = []
    seen = set()
    for d in selected_dates:
        if d not in seen:
            final_dates.append(d)
            seen.add(d)

    return final_dates

def process_financial_data(data: Dict[str, pd.DataFrame]) -> str:
    """
    处理财务数据，提取关键指标，并生成 LLM 可读的文本摘要。
    包含：业绩预告、最新季报、最近三年年报。
    """
    if not data:
        return "无财务数据"

    bs = data.get('balance_sheet') # 资产负债表
    is_ = data.get('income_statement') # 利润表
    cf = data.get('cash_flow') # 现金流量表
    forecast = data.get('forecast', pd.DataFrame()) # 业绩预告

    if bs is None or bs.empty:
        return "数据不足，无法进行完整分析。"

    # 确定要展示的日期列
    target_dates = get_comparison_columns(bs)

    summary = f"### 财务报表摘要\n\n"

    # --- 1. 业绩预告部分 ---
    if not forecast.empty:
        summary += "**📊 最新业绩预告**\n\n"
        # 简单展示预告内容
        cols_to_show = ['报告日期', '业绩变动', '业绩变动幅度', '预告净利润变动幅度(%)', '预告净利润(元)']
        # 过滤存在的列
        valid_cols = [c for c in cols_to_show if c in forecast.columns]
        if valid_cols:
            summary += forecast[valid_cols].to_markdown(index=False) + "\n\n"

    # --- 2. 历史财务数据部分 (表格) ---
    summary += f"**📉 历史财务数据 (单位: 亿元)**\n\n"

    # 表头
    headers = ["项目"] + target_dates
    summary += "| " + " | ".join(headers) + " |\n"
    summary += "|---" + "|---" * len(target_dates) + "|\n"

    # 辅助函数：根据日期获取数据
    def get_val_by_date(df, col_names, target_date):
        if df is None or df.empty or '报告日' not in df.columns:
            return "-"

        # 找到对应列名
        actual_col = next((c for c in col_names if c in df.columns), None)
        if not actual_col:
            return "-"

        # 筛选日期
        row = df[df['报告日'].astype(str) == target_date]
        if not row.empty:
            return format_value(row.iloc[0][actual_col])
        return "-"

    # 关键指标映射
    key_metrics = [
        ("资产总计", bs, ["资产总计", "资产总额"]),
        ("货币资金", bs, ["货币资金"]),
        ("应收账款", bs, ["应收账款"]),
        ("存货", bs, ["存货"]),
        ("固定资产", bs, ["固定资产", "固定资产净额"]),
        ("在建工程", bs, ["在建工程"]),
        ("负债合计", bs, ["负债合计", "负债总额"]),
        ("流动负债合计", bs, ["流动负债合计"]),
        ("短期借款", bs, ["短期借款"]),
        ("应付账款", bs, ["应付账款"]),
        ("合同负债", bs, ["合同负债", "预收款项"]),
        ("所有者权益合计", bs, ["所有者权益(或股东权益)合计", "股东权益合计", "所有者权益合计"]),

        ("营业收入", is_, ["营业收入", "营业总收入"]),
        ("营业成本", is_, ["营业成本", "营业总成本"]),
        ("销售费用", is_, ["销售费用"]),
        ("管理费用", is_, ["管理费用"]),
        ("研发费用", is_, ["研发费用"]),
        ("财务费用", is_, ["财务费用"]),
        ("净利润", is_, ["净利润"]),
        ("归母净利润", is_, ["归属于母公司股东的净利润", "归属于母公司所有者的净利润", "归母净利润"]),

        ("经营活动现金流净额", cf, ["经营活动产生的现金流量净额"]),
        ("投资活动现金流净额", cf, ["投资活动产生的现金流量净额"]),
        ("筹资活动现金流净额", cf, ["筹资活动产生的现金流量净额"]),
        ("购建固定资产等支付的现金", cf, ["购建固定资产、无形资产和其他长期资产所支付的现金", "购建固定资产、无形资产和其他长期资产支付的现金"])
    ]

    for name, df_source, cols in key_metrics:
        row_str = f"| {name} "
        for date in target_dates:
            val = get_val_by_date(df_source, cols, date)
            row_str += f"| {val} "
        row_str += "|"
        summary += row_str + "\n"

    return summary

if __name__ == "__main__":
    # 测试代码
    import data_loader
    symbol = data_loader.get_stock_symbol("贵州茅台")
    if symbol:
        data = data_loader.get_financial_data(symbol)
        print(process_financial_data(data))
