---
name: stock-analysis
description: "综合分析股票的财务面和技术面，结合张新民八看财务框架和威科夫量价理论给出全面投资建议。Use when user asks to analyze stocks, evaluate stock investment value, identify buy/sell signals, or get comprehensive analysis reports including both fundamental and technical analysis"
---

# 股票综合分析

同时调用财务分析和技术分析，为用户提供股票的全面投资分析。

## 核心框架

- **财务分析**: 张新民"八看"框架 → 见 [张新民八看详解](references/zhang-xinmin-bakan.md)
- **技术分析**: 威科夫量价理论 → 见 [威科夫理论详解](references/wyckoff-theory.md)

## 执行流程

```
用户输入 → 获取股票代码 → 并行执行分析 → 综合建议
           (支持名称/代码)    (财务 + 技术)
```

### Step 1: 获取股票代码

用户可输入：
- 股票名称：`贵州茅台`、`比亚迪`、`宁德时代`
- 股票代码：`600519`、`002594`、`300750`

### Step 2: 执行分析

运行 `scripts/analyze.py <股票名称/代码>`

脚本会自动：
1. 调用 `financial-analysis` skill 获取财务数据
2. 调用 `technical-analysis` skill 获取技术分析
3. 生成综合建议摘要

### Step 3: 输出结果

输出包含：
- 财务分析报告（八看维度）
- 技术分析报告（量价分析）
- 综合投资建议

## 错误处理

| 错误 | 处理 |
|------|------|
| 股票代码无效 | 提示用户确认代码/名称 |
| 网络超时 | 单个分析超时后继续其他分析 |
| 数据缺失 | 显示可用数据，标注缺失部分 |

## 使用示例

```
分析贵州茅台
分析 600519
评估比亚迪的投资价值
```
