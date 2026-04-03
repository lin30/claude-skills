# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "httpx>=0.25.0",
#     "feedparser>=6.0.0",
#     "pyyaml>=6.0.0",
#     "zhipuai>=2.1.0",
# ]
# ///
"""
AI资讯推送工具 - 主入口

用法:
    uv run main.py              # 正常执行（推送到飞书）
    uv run main.py --dry-run    # 预览模式（不推送）
    uv run main.py --local      # 输出到本地文件
    uv run main.py --test       # 发送测试消息
"""

import argparse
import sys
from pathlib import Path

import yaml

# 添加脚本目录到路径
script_dir = Path(__file__).parent
if str(script_dir) not in sys.path:
    sys.path.insert(0, str(script_dir))

from ai_processor import AIProcessor, ProcessedNewsItem
from fetcher import fetch_all
from filter import FilterConfig, NewsFilter
from formatter import NewsFormatter
from notifier import create_notifier


def load_config(config_path: Path | None = None) -> dict:
    """加载配置文件"""
    if config_path is None:
        config_path = script_dir.parent / "config" / "config.yaml"

    if not config_path.exists():
        # 尝试加载示例配置
        example_path = config_path.with_suffix(".yaml.example")
        if example_path.exists():
            print(f"配置文件不存在，使用示例配置: {example_path}")
            config_path = example_path
        else:
            print("配置文件不存在，使用默认配置")
            return get_default_config()

    with open(config_path) as f:
        return yaml.safe_load(f) or {}


def get_default_config() -> dict:
    """获取默认配置"""
    return {
        "notifier": {"type": "console", "feishu_webhook": ""},
        "fetch": {
            "sources": ["huggingface_papers", "github_trending", "hackernews"],
            "max_items_per_source": 5,
        },
        "filter": {
            "keywords": ["ai", "llm", "gpt", "machine learning", "deep learning"],
            "exclude_keywords": ["crypto", "nft"],
            "max_items_per_category": 5,
            "max_total_items": 20,
        },
        "cache": {"max_age_days": 7},
    }


def main():
    parser = argparse.ArgumentParser(description="AI资讯推送工具")
    parser.add_argument("--dry-run", action="store_true", help="预览模式，不实际推送")
    parser.add_argument("--local", action="store_true", help="输出到本地文件")
    parser.add_argument("--test", action="store_true", help="发送测试消息")
    parser.add_argument("--no-ai", action="store_true", help="跳过AI处理，直接推送原始内容")
    parser.add_argument("--config", type=str, help="指定配置文件路径")
    args = parser.parse_args()

    # 加载配置
    config_path = Path(args.config) if args.config else None
    config = load_config(config_path)

    # 创建推送器
    if args.dry_run:
        notifier = create_notifier("console")
    elif args.local:
        notifier = create_notifier("local")
    else:
        notifier_type = config.get("notifier", {}).get("type", "console")
        if notifier_type == "feishu":
            webhook_url = config.get("notifier", {}).get("feishu_webhook", "")
            if not webhook_url:
                print("错误: 未配置飞书Webhook，请编辑 config/config.yaml")
                print("提示: 使用 --dry-run 预览，或使用 --local 保存到本地")
                sys.exit(1)
            notifier = create_notifier("feishu", webhook_url=webhook_url)
        else:
            notifier = create_notifier(notifier_type)

    # 测试模式
    if args.test:
        print("发送测试消息...")
        if hasattr(notifier, "send_test"):
            notifier.send_test()
        else:
            notifier.send("🔔 AI资讯推送工具测试消息")
        return

    # 获取新闻
    print("=" * 50)
    print("开始获取AI资讯...")
    print("=" * 50)

    fetch_config = config.get("fetch", {})
    sources = fetch_config.get("sources")
    limit_per_source = fetch_config.get("max_items_per_source", 5)

    items = fetch_all(sources=sources, limit_per_source=limit_per_source)
    print(f"\n获取到 {len(items)} 条原始新闻")

    # 过滤
    filter_config = FilterConfig(
        keywords=config.get("filter", {}).get("keywords", []),
        exclude_keywords=config.get("filter", {}).get("exclude_keywords", []),
        max_items_per_category=config.get("filter", {}).get("max_items_per_category", 5),
        max_total_items=config.get("filter", {}).get("max_total_items", 20),
        cache_max_age_days=config.get("cache", {}).get("max_age_days", 7),
    )

    cache_dir = script_dir.parent / "cache"
    news_filter = NewsFilter(filter_config, cache_dir=cache_dir)

    filtered = news_filter.filter(items)
    print(f"过滤后 {len(filtered)} 条新闻")

    if not filtered:
        print("\n没有新的资讯需要推送")
        return

    # AI 处理（翻译和总结）
    processed: list[ProcessedNewsItem] | list[Any]
    if not args.no_ai:
        print("\n" + "=" * 50)
        print("AI 处理中...")
        print("=" * 50)

        try:
            ai_processor = AIProcessor(provider="zhipu")
            processed = ai_processor.process_items(filtered)
            print(f"\nAI 处理完成，共 {len(processed)} 条资讯")
        except Exception as e:
            print(f"\n⚠️ AI 处理失败: {e}")
            print("使用原始内容继续...")
            processed = filtered
    else:
        processed = filtered
        print("\n跳过 AI 处理")

    # 格式化
    formatter = NewsFormatter()

    # 根据推送类型选择格式
    notifier_type = config.get("notifier", {}).get("type", "console")
    use_ai_format = not args.no_ai and isinstance(processed[0], ProcessedNewsItem)

    if notifier_type == "feishu" and not args.dry_run:
        # 飞书使用卡片格式
        if use_ai_format:
            message = formatter.format_processed_feishu_card(processed)
        else:
            message = formatter.format_feishu_card(processed)
        content_type = "json"
    elif args.local:
        # 本地使用Markdown格式
        if use_ai_format:
            message = formatter.format_processed_markdown(processed)
        else:
            message = formatter.format_markdown(processed)
        content_type = "markdown"
    else:
        # 控制台使用文本格式
        message = formatter.format_text(processed)
        content_type = "text"

    # 推送
    print("\n" + "=" * 50)
    print("推送资讯...")
    print("=" * 50)

    success = notifier.send(message, content_type)

    if success and not args.dry_run:
        # 标记为已发送
        news_filter.mark_as_sent(filtered)
        print(f"\n✓ 推送完成，共 {len(processed)} 条资讯")
    elif args.dry_run:
        print(f"\n✓ 预览完成，共 {len(processed)} 条资讯（未实际推送）")
    else:
        print("\n✗ 推送失败")
        sys.exit(1)


if __name__ == "__main__":
    main()
