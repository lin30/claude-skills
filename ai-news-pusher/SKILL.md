# AI资讯推送工具

每日自动搜集AI相关资讯并推送到飞书或本地文件。

## 功能

- **多信息源聚合**：HuggingFace Papers、GitHub Trending、HackerNews AI
- **智能过滤**：关键词过滤、去重、热度排序
- **灵活推送**：支持飞书Webhook和本地Markdown文件
- **定时执行**：支持macOS launchd定时任务

## 使用方法

### 手动执行

```bash
# 正常执行（推送到飞书）
cd ~/.claude/skills/ai-news-pusher
uv run scripts/main.py

# 预览模式（不推送，只打印）
uv run scripts/main.py --dry-run

# 输出到本地文件
uv run scripts/main.py --local
```

### 配置定时任务

```bash
# 安装定时任务（每天早上8点执行）
./scripts/install_cron.sh

# 卸载定时任务
./scripts/uninstall_cron.sh
```

## 配置

首次使用需要创建配置文件：

```bash
cp config/config.yaml.example config/config.yaml
# 编辑 config/config.yaml，填入飞书Webhook地址
```

### 飞书Webhook获取

1. 创建飞书群聊
2. 群设置 → 群机器人 → 添加自定义机器人
3. 复制Webhook地址到配置文件

## 信息源

| 来源 | 类型 | 更新频率 |
|------|------|---------|
| HuggingFace Papers | 论文 | 每日 |
| GitHub Trending AI | 开源项目 | 每日 |
| HackerNews AI | 技术讨论 | 实时 |

## 目录结构

```
ai-news-pusher/
├── SKILL.md                 # 本文件
├── scripts/
│   ├── main.py              # 主入口
│   ├── fetcher.py           # 新闻获取
│   ├── filter.py            # 内容过滤
│   ├── formatter.py         # 消息格式化
│   └── notifier.py          # 推送模块
├── cache/
│   └── sent_news.json       # 去重缓存
└── config/
    └── config.yaml          # 用户配置
```
