# 财务分析技能改进建议

本文档总结了财务分析技能的改进建议，按优先级和复杂度分类。

---

## 当前状态

### 已实现功能 ✅

| 功能 | 描述 |
|------|------|
| 股票代码查询 | 根据公司名自动查找 A 股代码 |
| 三大报表获取 | 资产负债表、利润表、现金流量表 |
| 业绩预告获取 | 自动获取最新业绩预告 |
| 数据摘要生成 | 格式化的财务数据摘要 |
| 智能缓存 | 根据财报日期缓存报告 |
| 双模式分析 | 当前对话模型（优先）/ 本地 LLM（备选） |
| 数据来源说明 | 标明数据来源和更新时间 |

---

## 短期改进（P0-P1，易实施）

### P0 - 立即实施

#### 1. 数据来源说明 ✅ 已完成
- **复杂度**：低
- **效果**：提升数据透明度
- **实现**：在 analyze.py 中添加 data_source 和 update_time 字段

---

### P1 - 高优先级

#### 2. 新增 ROE/ROA 计算
```python
def calculate_roe(data: dict) -> float:
    """ROE = 归母净利润 / 所有者权益合计"""
    net_income = get_value(data, 'income_statement', '归母净利润', -1)
    equity = get_value(data, 'balance_sheet', '所有者权益合计', -1)
    return net_income / equity if equity else None

def calculate_roa(data: dict) -> float:
    """ROA = 净利润 / 资产总计"""
    net_income = get_value(data, 'income_statement', '净利润', -1)
    assets = get_value(data, 'balance_sheet', '资产总计', -1)
    return net_income / assets if assets else None
```

#### 3. 新增资产负债率计算
```python
def calculate_debt_ratio(data: dict) -> float:
    """资产负债率 = 负债合计 / 资产总计"""
    liabilities = get_value(data, 'balance_sheet', '负债合计', -1)
    assets = get_value(data, 'balance_sheet', '资产总计', -1)
    return liabilities / assets if assets else None
```

#### 4. 新增毛利率计算
```python
def calculate_gross_margin(data: dict) -> float:
    """毛利率 = (营业收入 - 营业成本) / 营业收入"""
    revenue = get_value(data, 'income_statement', '营业收入', -1)
    cost = get_value(data, 'income_statement', '营业成本', -1)
    return (revenue - cost) / revenue if revenue else None
```

#### 5. 新增净利率计算
```python
def calculate_net_margin(data: dict) -> float:
    """净利率 = 净利润 / 营业收入"""
    net_income = get_value(data, 'income_statement', '净利润', -1)
    revenue = get_value(data, 'income_statement', '营业收入', -1)
    return net_income / revenue if revenue else None
```

#### 6. 新增收入/利润增长率
```python
def calculate_growth_rate(data: dict, metric: str) -> float:
    """计算同比增长率"""
    current = get_value(data, 'income_statement', metric, 0)
    previous = get_value(data, 'income_statement', metric, 1)
    if previous and previous != 0:
        return (current - previous) / previous
    return None
```

#### 7. 估值数据（PE/PB）
```python
# 使用 akshare 获取实时行情
import akshare as ak

def get_valuation_data(symbol: str) -> dict:
    """获取 PE、PB 等估值数据"""
    stock_info = ak.stock_zh_a_spot_em()
    stock_data = stock_info[stock_info['代码'] == symbol]
    return {
        'pe': stock_data['市盈率-动态'].values[0],
        'pb': stock_data['市净率'].values[0],
        'market_cap': stock_data['总市值'].values[0]
    }
```

#### 8. 分红历史分析
```python
def get_dividend_history(symbol: str) -> dict:
    """获取分红历史"""
    # 使用 akshare 获取分红数据
    dividend_data = ak.stock_dividend_cninfo(symbol=symbol)
    # 计算分红率、股息率等
    return {
        'dividend_yield': ...,
        'payout_ratio': ...,
        'dividend_history': ...
    }
```

---

## 中期改进（P2，中等复杂度）

#### 9. 流动比率、速动比率
```python
def calculate_liquidity_ratios(data: dict) -> dict:
    """流动比率 = 流动资产 / 流动负债"""
    """速动比率 = (流动资产 - 存货) / 流动负债"""
    current_assets = get_value(data, 'balance_sheet', '流动资产合计', -1)
    current_liabilities = get_value(data, 'balance_sheet', '流动负债合计', -1)
    inventory = get_value(data, 'balance_sheet', '存货', -1)

    return {
        'current_ratio': current_assets / current_liabilities,
        'quick_ratio': (current_assets - inventory) / current_liabilities
    }
```

#### 10. 存货周转率、应收账款周转率
```python
def calculate_turnover_ratios(data: dict) -> dict:
    """存货周转率 = 营业成本 / 存货平均余额"""
    """应收账款周转率 = 营业收入 / 应收账款平均余额"""
    cogs = get_value(data, 'income_statement', '营业成本', -1)
    revenue = get_value(data, 'income_statement', '营业收入', -1)

    inventory_avg = (
        get_value(data, 'balance_sheet', '存货', -1) +
        get_value(data, 'balance_sheet', '存货', -2)
    ) / 2

    ar_avg = (
        get_value(data, 'balance_sheet', '应收账款', -1) +
        get_value(data, 'balance_sheet', '应收账款', -2)
    ) / 2

    return {
        'inventory_turnover': cogs / inventory_avg,
        'ar_turnover': revenue / ar_avg
    }
```

#### 11. 总资产周转率
```python
def calculate_asset_turnover(data: dict) -> float:
    """总资产周转率 = 营业收入 / 总资产平均余额"""
    revenue = get_value(data, 'income_statement', '营业收入', -1)
    assets_avg = (
        get_value(data, 'balance_sheet', '资产总计', -1) +
        get_value(data, 'balance_sheet', '资产总计', -2)
    ) / 2
    return revenue / assets_avg
```

#### 12. 杜邦分析（ROE 拆解）
```python
def dupont_analysis(data: dict) -> dict:
    """
    ROE = 销售净利率 × 总资产周转率 × 权益乘数
    """
    net_margin = calculate_net_margin(data)
    asset_turnover = calculate_asset_turnover(data)

    # 权益乘数 = 资产总计 / 所有者权益
    assets = get_value(data, 'balance_sheet', '资产总计', -1)
    equity = get_value(data, 'balance_sheet', '所有者权益合计', -1)
    equity_multiplier = assets / equity

    roe = net_margin * asset_turnover * equity_multiplier

    return {
        'roe': roe,
        'net_margin': net_margin,
        'asset_turnover': asset_turnover,
        'equity_multiplier': equity_multiplier
    }
```

#### 13. CAGR 计算
```python
def calculate_cagr(data: dict, metric: str, years: int = 3) -> float:
    """复合年增长率 = (期末值 / 期初值)^(1/n) - 1"""
    end_value = get_value(data, 'income_statement', metric, 0)
    start_value = get_value(data, 'income_statement', metric, years)

    if start_value and start_value > 0:
        return (end_value / start_value) ** (1 / years) - 1
    return None
```

#### 14. 行业对比数据
```python
def get_industry_peers(symbol: str) -> list:
    """获取同行业可比公司"""
    # 根据股票代码获取行业分类
    # 返回行业内其他公司列表
    ...

def compare_with_industry(symbol: str, data: dict) -> dict:
    """与行业平均水平对比"""
    peers = get_industry_peers(symbol)
    peer_data = [get_financial_summary(peer) for peer in peers]

    # 计算行业平均值
    industry_avg = {
        'roe': mean([p['roe'] for p in peer_data]),
        'roa': mean([p['roa'] for p in peer_data]),
        ...
    }

    return {
        'company': data,
        'industry_avg': industry_avg,
        'percentile': calculate_percentile(data, industry_avg)
    }
```

---

## 长期改进（P3，高复杂度）

#### 15. ROIC 计算
```python
def calculate_roic(data: dict) -> float:
    """
    ROIC = NOPAT / (股东权益 + 有息负债)
    NOPAT = 营业利润 × (1 - 税率)
    """
    operating_income = get_value(data, 'income_statement', '营业利润', -1)
    tax_rate = 0.25  # 假设税率25%

    nopat = operating_income * (1 - tax_rate)

    equity = get_value(data, 'balance_sheet', '所有者权益合计', -1)
    debt = get_value(data, 'balance_sheet', '短期借款', -1)
    invested_capital = equity + debt

    return nopat / invested_capital
```

#### 16. 图表生成（matplotlib）
```python
import matplotlib.pyplot as plt

def generate_charts(data: dict, symbol: str):
    """生成财务分析图表"""
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))

    # 收入利润趋势图
    axes[0, 0].plot(revenues, label='营业收入')
    axes[0, 0].plot(net_income, label='净利润')

    # 毛利率趋势图
    axes[0, 1].plot(gross_margins)

    # 资产负债率图
    axes[1, 0].plot(debt_ratios)

    # 现金流图
    axes[1, 1].bar(cash_flow_items)

    plt.savefig(f'{symbol}_analysis.png')
```

#### 17. 自定义分析模板
```python
# 支持用户自定义分析框架
ANALYSIS_TEMPLATES = {
    "zhang_xinmin": "张新民八看框架",
    "buffett": "巴菲特投资视角",
    "growth": "成长股分析",
    "value": "价值股分析"
}

def analyze_with_template(company: str, template: str):
    """使用指定模板分析"""
    ...
```

#### 18. 多公司对比
```python
def compare_companies(companies: list) -> dict:
    """同时分析多家公司并生成对比报告"""
    results = [analyze_company(c) for c in companies]

    # 生成对比表格
    comparison_table = {
        'company': [r['company'] for r in results],
        'roe': [r['roe'] for r in results],
        'roa': [r['roa'] for r in results],
        ...
    }

    return comparison_table
```

---

## 实施优先级建议

### 第一批（本周）
1. ✅ 数据来源说明
2. ROE/ROA 计算
3. 资产负债率计算
4. 毛利率/净利率计算

### 第二批（下周）
5. 收入/利润增长率
6. 估值数据（PE/PB）
7. 流动比率、速动比率

### 第三批（后续）
8. 杜邦分析
9. 周转率指标
10. CAGR 计算

---

## 关键文件

| 文件 | 说明 |
|------|------|
| `scripts/analyze.py` | 主脚本 |
| `src/financial_ratios.py` | **新建**：财务比率计算模块 |
| `src/valuation.py` | **新建**：估值数据模块 |
| `src/dupont_analysis.py` | **新建**：杜邦分析模块 |
| `src/industry_comparison.py` | **新建**：行业对比模块 |

---

## 依赖更新

```bash
# 可能需要新增的依赖
pip install akshare  # 获取实时行情
pip install matplotlib  # 图表生成
```

---

**文档版本**：v1.0
**更新日期**：2025-01-26
