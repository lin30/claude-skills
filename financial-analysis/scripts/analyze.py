#!/usr/bin/env python3
"""
财务分析技能脚本
优先使用当前对话模型，本地 LLM 作为备选
"""

# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "akshare",
#   "pandas",
#   "python-dotenv",
#   "openai",
#   "tabulate",
#   "requests",
#   "pdfplumber",
# ]
# ///

import sys
import os
import json
import argparse
from pathlib import Path
from dotenv import load_dotenv

# 清除代理环境变量，确保直连国内金融接口（SOP 合规）
for var in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']:
    os.environ.pop(var, None)

# 添加技能内部 src 目录到 sys.path
SCRIPT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(SCRIPT_DIR))

# 加载环境变量（如果存在 .env 文件）
env_file = SCRIPT_DIR / ".env"
if env_file.exists():
    load_dotenv(env_file)
else:
    # 设置本地 LLM 默认配置（如果没有 .env 文件）
    os.environ.setdefault("OPENAI_API_KEY", "ollama")
    os.environ.setdefault("OPENAI_BASE_URL", "http://localhost:11434/v1")
    os.environ.setdefault("LLM_MODEL", "qwen2.5")

# 导入技能内部模块
from src import data_loader, data_processor

# 设置报告输出目录
REPORTS_DIR = Path.home() / "Documents" / "财务分析报告"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def get_financial_summary(company_name: str) -> dict:
    """
    获取财务数据摘要（供当前对话模型分析）

    Returns:
        dict: 包含公司信息和数据摘要的字典
    """
    # 1. 获取股票代码
    symbol = data_loader.get_stock_symbol(company_name)
    if not symbol:
        return {"error": f"无法找到公司: {company_name}"}

    # 2. 获取财务数据
    data = data_loader.get_financial_data(symbol)
    if not data:
        return {"error": f"无法获取财务数据: {company_name}"}

    # 3. 生成数据摘要
    summary = data_processor.process_financial_data(data)

    # 获取最新财报日期
    latest_date = "最新披露期"
    bs = data.get('balance_sheet')
    if bs is not None and not bs.empty and '报告日' in bs.columns:
        latest_date = str(bs.iloc[0]['报告日'])

    return {
        "company": company_name,
        "symbol": symbol,
        "summary": summary,
        "data_source": "数据来源：AkShare (新浪财经)",
        "update_time": f"数据截至：{latest_date}",
        "data": data  # 原始数据，供进一步分析
    }


def analyze_with_local_llm(company_name: str) -> str:
    """
    使用本地 LLM 进行分析（备选方案）
    """
    # 动态导入 analysis_engine（只在需要时导入）
    from src import analysis_engine

    # 修改缓存路径
    import src.analysis_engine as engine_module

    def patched_get_cache_path(company_name: str, data: dict) -> str:
        """重写缓存路径"""
        try:
            if not data:
                return None
            dates = []
            bs = data.get('balance_sheet')
            if bs is not None and not bs.empty and '报告日' in bs.columns:
                d = str(bs.iloc[0]['报告日']).replace('-', '')[0:8]
                dates.append(d)
            forecast = data.get('forecast')
            if forecast is not None and not forecast.empty and '报告日期' in forecast.columns:
                max_date = forecast['报告日期'].max()
                if max_date:
                    d = str(max_date).replace('-', '')[0:8]
                    dates.append(d)
            if not dates:
                return None
            latest_date = max(dates)
            return str(REPORTS_DIR / f"{company_name}_{latest_date}.md")
        except Exception as e:
            print(f"⚠️ 无法确定缓存路径: {e}")
        return None

    engine_module.get_cache_path = patched_get_cache_path

    # 获取数据
    symbol = data_loader.get_stock_symbol(company_name)
    if not symbol:
        return f"❌ 无法找到公司: {company_name}"

    data = data_loader.get_financial_data(symbol)
    if not data:
        return f"❌ 无法获取财务数据: {company_name}"

    # 调用本地 LLM
    return analysis_engine.analyze_company(company_name, symbol, data)


def main():
    parser = argparse.ArgumentParser(description="财务分析工具")
    parser.add_argument("company", help="公司名称")
    parser.add_argument("--local", action="store_true", help="使用本地 LLM（Ollama）")
    parser.add_argument("--json", action="store_true", help="输出 JSON 格式")

    args = parser.parse_args()

    if args.local:
        # 使用本地 LLM
        report = analyze_with_local_llm(args.company)
        print(report)
    else:
        # 返回数据摘要（供当前对话模型分析）
        result = get_financial_summary(args.company)

        if args.json:
            # 移除不可序列化的 data 字段（pandas DataFrame）
            json_result = {k: v for k, v in result.items() if k != 'data'}
            print(json.dumps(json_result, ensure_ascii=False, indent=2))
        else:
            if "error" in result:
                print(f"❌ {result['error']}")
            else:
                print(f"📊 {result['company']} ({result['symbol']}) 财务数据摘要\n")
                print(f"📌 {result['data_source']}")
                print(f"📅 {result['update_time']}\n")
                print(result['summary'])


if __name__ == "__main__":
    main()
