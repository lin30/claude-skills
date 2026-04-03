import os
from openai import OpenAI
from .data_processor import process_financial_data

def get_analysis_prompt(company_name: str, symbol: str, data_summary: str) -> str:
    return f"""
你是一位精通张新民教授"八看"财务报表分析框架的资深财务专家。
请根据以下提供的 {company_name} ({symbol}) **近三年及最新一期**的财务数据，撰写一份深度的财务分析报告。

### 数据概览
{data_summary}

### 分析要求
请严格按照张新民老师的"八看"框架进行分析，**重点关注长期趋势的变化**。逻辑严密，语言专业且通俗易懂：

**重要提示**:
*   如果提供了【业绩预告】或【最新季报】，请将其纳入分析，与历史数据进行对比，预判全年业绩走向。
*   在进行关键数据对比时（如近三年收入、净利润、现金流对比），**请务必使用表格展示数据**，使对比一目了然。

1.  **看战略（资产总额与结构）**：
    *   分析近三年资产总额的变化趋势，判断企业的扩张与收缩战略。
    *   分析"经营资产"与"投资资产"的比例变化。
2.  **看效益（利润质量）**：
    *   分析近三年毛利率的走势，判断产品竞争力是增强还是减弱。
    *   重点看"核心利润"的连续性。
3.  **看资源（资源配置）**：
    *   分析企业资源的投向，是长期投向产能还是金融资产。
4.  **看现金流（造血能力）**：
    *   分析"经营活动现金流净额"的三年趋势。
    *   对比"经营现金流"与"净利润"的匹配度，判断利润含金量的稳定性。
5.  **看风险（现金流引进与流出）**：
    *   分析筹资与投资活动的匹配情况。
6.  **看股东权益（谁在投资）**：
    *   分析股东权益的增长动力。
7.  **看负债（谁在买单）**：
    *   分析负债结构的变化趋势。
    *   关注"合同负债"的连续变化，判断市场地位的演变。
8.  **综合评价与结论**：
    *   总结该企业的财务健康状况。
    *   给出明确的结论：这是一家好公司吗？未来趋势如何？

### 输出格式
请使用 Markdown 格式输出，小标题加粗。
"""

def get_cache_path(company_name: str, data: dict) -> str:
    """根据最新财报日期或业绩预告日期生成缓存文件路径"""
    try:
        if not data:
            return None

        dates = []

        # 1. 检查最新财报日期
        bs = data.get('balance_sheet')
        if bs is not None and not bs.empty and '报告日' in bs.columns:
            # 确保是字符串并清理
            d = str(bs.iloc[0]['报告日']).replace('-', '')[0:8]
            dates.append(d)

        # 2. 检查最新业绩预告日期
        forecast = data.get('forecast')
        if forecast is not None and not forecast.empty and '报告日期' in forecast.columns:
            # 找到最新的预告日期
            # 注意：预告日期可能是 "2024-12-31" 格式
            max_date = forecast['报告日期'].max()
            if max_date:
                d = str(max_date).replace('-', '')[0:8]
                dates.append(d)

        if not dates:
            return None

        # 取最新的日期作为版本号 (确保能捕捉到最新的信息变动)
        latest_date = max(dates)

        # 确保目录存在
        if not os.path.exists("reports"):
            os.makedirs("reports")

        return f"reports/{company_name}_{latest_date}.md"

    except Exception as e:
        print(f"⚠️ 无法确定缓存路径: {e}")
    return None

def analyze_company(company_name: str, symbol: str, data: dict):
    """
    调用 LLM 进行分析，支持本地文件缓存
    """
    # 0. 检查缓存
    cache_path = get_cache_path(company_name, data)
    if cache_path and os.path.exists(cache_path):
        print(f"✅ 发现本地缓存报告，跳过 AI 生成。")
        print(f"📂 读取文件: {cache_path}")
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            print(f"⚠️ 读取缓存失败: {e}，将重新生成。")

    # 1. 准备数据摘要
    data_summary = process_financial_data(data)

    # 2. 准备 Prompt
    prompt = get_analysis_prompt(company_name, symbol, data_summary)

    # 3. 调用 LLM
    # 获取配置，支持本地模型
    api_key = os.getenv("OPENAI_API_KEY", "ollama") # 本地模型通常不需要 Key，默认给一个
    base_url = os.getenv("OPENAI_BASE_URL", "http://localhost:11434/v1") # 默认为 Ollama 地址
    model_name = os.getenv("LLM_MODEL", "qwen2.5") # 默认使用 qwen2.5，用户可修改

    try:
        client = OpenAI(api_key=api_key, base_url=base_url)

        print(f"正在调用 LLM 分析 {company_name} 的财务报表...")
        print(f"📡 接口地址: {base_url}")
        print(f"🤖 使用模型: {model_name}")

        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": "你是一位专业的财务分析师，擅长张新民教授的财务报表分析方法。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
        )

        content = response.choices[0].message.content

        # 4. 保存缓存
        if cache_path:
            try:
                with open(cache_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                print(f"💾 报告已保存至: {cache_path}")
            except Exception as e:
                print(f"⚠️ 缓存保存失败: {e}")

        return content

    except Exception as e:
        return f"❌ LLM 调用失败: {e}\n💡 提示: 请确保你已安装 Ollama 并拉取了模型 (e.g. 'ollama pull {model_name}')，且 Ollama 服务正在运行。"
