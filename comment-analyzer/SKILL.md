---
name: comment-analyzer
description: "微博评论抓取与深度分析，生成可视化HTML报告。Use when user asks to analyze weibo comments, analyze social media comments, or requests sentiment analysis from weibo posts"
---

# 微博评论分析

自动抓取微博评论并进行AI深度分析，生成可视化HTML报告。

**自动使用Claude Code的API配置（智谱AI），开箱即用！**

## 功能特点

- **自动抓取**：给定微博URL，自动抓取所有评论
- **AI分析**：使用LLM进行情感分析、观点提取
- **完整可视化**：生成包含词云、图表、热门评论的HTML报告
- **深度洞察**：分析用户情绪、核心话题、争议观点

## 分析维度

### 1. 情感分析
- 正面/负面/中性评论比例
- 情感得分趋势
- 情感关键词提取

### 2. 内容分析
- 高频关键词提取
- 话题标签聚合
- 核心观点总结

### 3. 互动分析
- 点赞数分布
- 热门评论排行
- 用户活跃度

### 4. 可视化报告
- 情感比例饼图
- 评论时间趋势图
- 词云图
- 关键词柱状图
- 点赞分布直方图

## 使用方式

分析 [微博URL] 的评论
分析微博 [URL] 的评论
抓取并分析 [微博URL] 的评论

## 使用示例

命令行直接调用：

```bash
# 首次使用 - 获取Cookie（会打开浏览器登录）
python3 ~/.claude/skills/comment-analyzer/scripts/analyze.py https://weibo.com/xxx --playwright

# 后续使用 - 自动使用保存的Cookie
python3 ~/.claude/skills/comment-analyzer/scripts/analyze.py https://weibo.com/xxx

# 测试模式 - 使用模拟数据
python3 ~/.claude/skills/comment-analyzer/scripts/analyze.py https://weibo.com/xxx --mock
```

在 Claude Code 中：

- 分析 https://weibo.com/2803301701/5009920377302302 的评论
- 分析微博 https://weibo.com/xxx 的评论

## 前置要求

### 安装依赖

```bash
pip3 install requests beautifulsoup4 lxml jieba wordcloud matplotlib jinja2 anthropic pandas numpy pyyaml playwright
playwright install chromium
```

**说明**：本技能自动使用Claude Code的API配置（智谱AI），无需单独配置API密钥。

### 抓取模式

支持三种评论抓取模式：

| 模式 | 命令选项 | 说明 |
|------|----------|------|
| 模拟数据 | `--mock` / `-m` | 使用预设模拟数据，用于测试 |
| 浏览器Cookie | `--playwright` / `-b` | 首次使用：启动浏览器登录获取Cookie |
| 浏览器抓取 | `--browser` | 直接使用浏览器抓取评论 |

**推荐流程**：
1. 首次使用：运行 `--playwright` 模式登录微博，Cookie会自动保存
2. 后续使用：直接运行即可，自动使用保存的Cookie
3. Cookie失效时：再次使用 `--playwright` 模式更新

## 输出说明

分析完成后将：

1. 在终端显示分析进度
2. 生成HTML报告到 `~/Documents/评论分析/` 目录
3. 自动在浏览器中打开报告

## 注意事项

- 自动使用Claude Code的API配置，无需单独配置密钥
- 每分析100条评论约消耗少量API tokens
- 建议首次使用时先少量评论测试
- 微博评论抓取可能受平台限制，推荐使用 `--playwright` 模式获取Cookie
- Cookie会保存在 `~/.claude/skills/comment-analyzer/weibo_cookies.json`
