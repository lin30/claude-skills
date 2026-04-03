# Claude Code Skills

> A股投资分析 + 社交媒体洞察 + 资讯聚合 — 一套面向中国投资者的 Claude Code 技能集

## Skills 一览

### 投资分析

| Skill | 说明 |
|-------|------|
| **stock-analysis** | 股票综合分析 — 张新民八看财务框架 + 威科夫量价理论，一键出完整投研报告 |
| **financial-analysis** | A股财务深度分析 — 基于张新民教授"八看"分析框架 |
| **technical-analysis** | 技术面分析 — 威科夫量价理论，支持A股和港股 |
| **macro-analysis-pro** | 宏观推演 — Ray Dalio 理论 + 中国宏观指标（M1-M2剪刀差/美债/汇率）|

### 社交媒体 & 资讯

| Skill | 说明 |
|-------|------|
| **comment-analyzer** | 微博评论分析 — AI 情感分析 + 可视化 HTML 报告 |
| **ai-news-pusher** | AI 资讯推送 — HuggingFace/GitHub/HN 聚合 + 飞书推送 |

## 安装方法

```bash
# 克隆仓库
git clone https://github.com/lin30/claude-skills.git

# 按需安装到 Claude Code skills 目录
cp -r claude-skills/stock-analysis ~/.claude/skills/
cp -r claude-skills/financial-analysis ~/.claude/skills/
# ... 选择你需要的 skill
```

## 依赖说明

- **投资类 skills** 依赖 `akshare`、`tushare`，统一使用 `uv` 管理依赖
- **评论分析** 依赖 `playwright` 浏览器自动化 + 智谱 AI
- **资讯推送** 依赖飞书 Webhook（可选）
- API Key 通过环境变量或 `.env` 文件配置，不会硬编码

## License

MIT
