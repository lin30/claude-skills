# 财务分析技能开发经验总结

## 项目概述

**技能名称**: financial-analysis
**版本**: 1.0.0
**功能**: 分析 A 股上市公司财务报表，基于张新民"八看"框架
**开发时间**: 2025-01

---

## 一、技能架构设计

### 1.1 目录结构

```
~/.claude/skills/financial-analysis/
├── SKILL.md              # 技能说明文档
├── skill.yaml            # 技能元数据配置
├── scripts/
│   └── analyze.py        # 主入口脚本
└── IMPROVEMENTS.md       # 改进建议文档

/Users/lau/Documents/trae_projects/financial-analysis/
├── src/
│   ├── __init__.py
│   ├── data_loader.py    # 数据加载模块
│   ├── data_processor.py # 数据处理模块
│   ├── analysis_engine.py # 本地 LLM 分析引擎
│   └── industry_comparison.py # 行业对比模块
├── .env                  # 环境变量配置
└── requirements.txt      # Python 依赖
```

### 1.2 设计原则

1. **技能与项目分离**
   - 技能目录仅包含入口配置
   - 原项目代码保持独立
   - 通过 `sys.path.insert()` 动态加载

2. **双模式分析**
   - 优先使用当前对话模型（Claude）
   - 本地 LLM（Ollama）作为备选
   - 数据摘要模式供模型分析

3. **智能缓存**
   - 基于财报日期生成缓存文件名
   - 避免重复调用 LLM
   - 支持缓存失效机制

---

## 二、核心功能实现

### 2.1 数据获取（AkShare）

**优势**：
- 免费、无需注册
- 数据源丰富（新浪财经、东方财富等）
- API 简单易用

**关键代码**：
```python
import akshare as ak

# 获取股票代码
symbol = ak.stock_zh_a_spot_em()
symbol = symbol[symbol['名称'] == company_name]['代码'].values[0]

# 获取财务数据
balance_sheet = ak.stock_balance_sheet_by_yearly_em(symbol=symbol)
income_statement = ak.stock_profit_sheet_by_yearly_em(symbol=symbol)
cash_flow = ak.stock_cash_flow_sheet_by_yearly_em(symbol=symbol)
forecast = ak.stock_forecast_em(symbol=symbol)
```

**注意事项**：
- API 返回数据的列名可能变化
- 需要处理网络超时和重试
- 数据格式需要清洗（去掉逗号、转换单位）

### 2.2 行业对比功能

**三层策略**：

```
1. 招股书提取（巨潮资讯 API）
   ├─ 优点：官方披露，最准确
   ├─ 缺点：需要 PDF 解析
   └─ 限制：老牌公司可能无招股书

2. 申万行业分类（akshare）
   ├─ 优点：数据准确，API 稳定
   ├─ 缺点：需要行业代码映射
   └─ 实现：ak.index_component_sw()

3. 预定义列表（兜底）
   └─ 仅作为最后手段
```

**关键技术点**：

1. **巨潮资讯 API 请求头**：
```python
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'application/json, text/javascript, */*; q=0.01',
    'Referer': 'http://www.cninfo.com.cn/new/disclosure/stock',
    'X-Requested-With': 'XMLHttpRequest'
}
```

2. **PDF 解析**（pdfplumber）：
```python
import pdfplumber
import re

with pdfplumber.open(pdf_path) as pdf:
    for page in pdf.pages:
        text = page.extract_text()
        # 正则提取：公司名称(股票代码)
        matches = re.findall(r'([^\s（(]+)[（(]([\d]{6})[）)]', text)
```

3. **申万行业映射**：
```python
mapping = {
    "半导体": "801080",
    "白酒": "801120",
    "医药": "801150",
    # ... 70+ 关键词
}
```

### 2.3 财务指标计算

**核心公式**：
```python
# ROE = 归母净利润 / 所有者权益
ROE = net_income_parent / equity

# ROA = 净利润 / 资产总计
ROA = net_income / total_assets

# 资产负债率 = 负债合计 / 资产总计
debt_ratio = total_liabilities / total_assets

# 净利率 = 净利润 / 营业收入
net_margin = net_income / revenue
```

---

## 三、开发经验与教训

### 3.1 成功经验

#### 1. 技能与项目分离
**问题**：直接在技能目录复制代码会导致重复维护
**解决**：使用 `sys.path.insert()` 动态加载原项目
```python
PROJECT_PATH = Path.home() / "Documents" / "trae_projects" / "financial-analysis"
sys.path.insert(0, str(PROJECT_PATH))
from src import data_loader, data_processor
```

#### 2. 数据来源标注
**问题**：用户不知道数据从哪里来
**解决**：在所有输出中明确标注数据来源
```python
return {
    "data_source": "数据来源：AkShare (新浪财经)",
    "update_time": f"数据截至：{latest_date}",
    ...
}
```

#### 3. 优雅的错误处理
**问题**：网络请求失败会导致整个流程崩溃
**解决**：多层降级策略
```python
try:
    # 方案1
    result = method1()
except:
    try:
        # 方案2
        result = method2()
    except:
        # 方案3（兜底）
        result = fallback()
```

### 3.2 遇到的问题

#### 问题1：巨潮资讯 API 500 错误
**现象**：
```
500 Server Error: 500 for url: http://www.cninfo.com.cn/new/hisAnnouncement/query
```

**原因**：
1. 缺少必要的 HTTP 请求头
2. 代理环境限制

**解决**：
```python
# 添加完整的请求头
headers = {
    'User-Agent': 'Mozilla/5.0 ...',
    'Referer': 'http://www.cninfo.com.cn/new/disclosure/stock',
    'X-Requested-With': 'XMLHttpRequest'
}
```

#### 问题2：行业代码匹配失败
**现象**：某些公司无法匹配到申万行业代码

**原因**：行业名称不一致（如"半导体" vs "电子"）

**解决**：扩展关键词映射，从12个增加到70+个

#### 问题3：JSON 序列化失败
**现象**：
```
TypeError: Object of type DataFrame is not JSON serializable
```

**原因**：pandas DataFrame 不能直接序列化为 JSON

**解决**：
1. 使用 `df.to_dict('records')`
2. 或者不使用 `--json` 选项

### 3.3 优化建议

#### 1. 添加缓存机制
```python
import hashlib
import pickle

def cache_key(symbol, date):
    return hashlib.md5(f"{symbol}_{date}".encode()).hexdigest()

def save_cache(key, data):
    with open(f"/tmp/cache_{key}.pkl", "wb") as f:
        pickle.dump(data, f)

def load_cache(key):
    try:
        with open(f"/tmp/cache_{key}.pkl", "rb") as f:
            return pickle.load(f)
    except:
        return None
```

#### 2. 并发获取数据
```python
from concurrent.futures import ThreadPoolExecutor

def get_multiple_stocks(symbols):
    with ThreadPoolExecutor(max_workers=5) as executor:
        results = executor.map(get_financial_data, symbols)
    return list(results)
```

#### 3. 添加进度条
```python
from tqdm import tqdm

for stock in tqdm(stocks, desc="获取财务数据"):
    get_financial_data(stock)
```

---

## 四、技能配置要点

### 4.1 SKILL.md

**关键点**：
- 触发短语要明确
- 参数说明要清晰
- 示例要实用

```markdown
## 使用方式
分析 [公司名称] 的财务报表
分析 [公司名称] 财报

## 示例
- 分析贵州茅台的财务报表
- 分析比亚迪财报
```

### 4.2 skill.yaml

```yaml
name: financial-analysis
description: 分析 A 股上市公司财务报表
version: 1.0.0
author: Claude
arguments:
  - name: company
    description: 公司名称
    required: true
```

**注意**：
- `description` 要简洁但信息完整
- `version` 遵循语义化版本规范

---

## 五、报告生成策略

### 5.1 报告存储

**目录结构**：
```
~/Documents/financial-reports-skills/
├── 瑞芯微_603893_财务分析报告.md
├── 贵州茅台_600519_财务分析报告.md
└── ...
```

**文件命名**：
```
{公司名称}_{股票代码}_财务分析报告.md
```

### 5.2 报告去重

**策略**：
1. 检查是否已存在报告
2. 比较数据日期（财报日期）
3. 如果日期相同，直接输出旧报告
4. 如果日期更新，生成新报告

**实现**：
```python
import os
from datetime import datetime

def get_existing_report(symbol):
    report_dir = Path.home() / "Documents" / "financial-reports-skills"
    for file in report_dir.glob(f"*_{symbol}_*.md"):
        # 提取日期并比较
        ...
```

---

## 六、后续改进方向

### 6.1 功能增强

1. **更多财务指标**
   - 毛利率
   - 流动比率、速动比率
   - 存货周转率、应收账款周转率
   - 杜邦分析

2. **图表生成**
   - 收入利润趋势图
   - 毛利率趋势图
   - 资产负债率图
   - 现金流图

3. **估值数据**
   - PE、PB
   - 市值
   - 行业估值对比

### 6.2 技术优化

1. **异步请求**
   - 使用 `aiohttp` 替代 `requests`
   - 提升数据获取速度

2. **数据库缓存**
   - 使用 SQLite 存储历史数据
   - 减少重复请求

3. **配置文件**
   - 支持用户自定义行业映射
   - 支持自定义分析模板

---

## 七、最佳实践总结

### 7.1 开发流程

1. **先规划后编码**
   - 明确功能需求
   - 设计数据流
   - 列出关键函数

2. **渐进式开发**
   - 先实现核心功能
   - 再添加辅助功能
   - 最后优化体验

3. **充分测试**
   - 测试边界情况
   - 测试错误处理
   - 测试不同公司

### 7.2 代码规范

1. **函数职责单一**
   - 每个函数只做一件事
   - 函数名清晰表达意图

2. **错误处理完善**
   - 捕获特定异常
   - 提供有用的错误信息
   - 有合理的降级方案

3. **注释适度**
   - 关键逻辑必须有注释
   - 复杂算法需要说明
   - 避免无意义的注释

### 7.3 用户体验

1. **进度反馈**
   - 显示当前正在做什么
   - 显示进度百分比
   - 预估剩余时间

2. **错误提示友好**
   - 说明问题原因
   - 提供解决建议
   - 避免技术术语

3. **输出格式统一**
   - 使用一致的格式
   - 数据来源清晰
   - 便于复制粘贴

---

## 八、参考资源

### 8.1 数据源

- **AkShare**: https://akshare.akfamily.xyz/
- **巨潮资讯**: http://www.cninfo.com.cn/
- **申万行业**: 31个一级行业，124个二级行业

### 8.2 技术文档

- **张新民"八看"框架**: 财务报表分析经典方法论
- **pdfplumber**: PDF 文本提取
- **pandas**: 数据处理

### 8.3 相关技能

- zlibrary-downloader: 电子书下载
- notebooklm-upload: 笔记上传

---

## 九、总结

### 9.1 核心价值

1. **自动化分析**：从手动查数据到自动生成报告
2. **行业对比**：从单一公司到行业视角
3. **数据透明**：明确标注数据来源和更新时间

### 9.2 适用场景

- 投资研究
- 行业分析
- 公司调研
- 学习财务分析

### 9.3 局限性

1. 数据依赖第三方 API
2. 分析框架固定（张新民八看）
3. 需要网络连接

---

*文档版本: v1.0*
*更新日期: 2025-01-27*
*作者: Claude*
