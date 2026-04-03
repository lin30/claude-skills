# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""
消息格式化模块 - 支持飞书消息卡片和本地Markdown
"""

from collections import defaultdict
from datetime import datetime
from typing import Any

from ai_processor import ProcessedNewsItem
from fetcher import NewsItem


class NewsFormatter:
    """消息格式化器"""

    CATEGORY_EMOJI = {
        "tech": "📚",
        "coding": "💻",
        "application": "🚀",
    }

    CATEGORY_NAME = {
        "tech": "技术动态",
        "coding": "编程相关",
        "application": "应用案例",
    }

    def __init__(self):
        pass

    def format_processed_markdown(self, items: list[ProcessedNewsItem]) -> str:
        """格式化处理后的资讯为Markdown（包含AI摘要和关键点）"""
        if not items:
            return "# 🤖 AI Daily\n\n今日暂无新资讯"

        today = datetime.now().strftime("%Y-%m-%d")
        lines = [f"# 🤖 AI Daily - {today}", ""]

        # 按分类分组
        by_category: dict[str, list[ProcessedNewsItem]] = defaultdict(list)
        for item in items:
            by_category[item.original.category].append(item)

        for category in ["tech", "coding", "application"]:
            cat_items = by_category.get(category, [])
            if not cat_items:
                continue

            emoji = self.CATEGORY_EMOJI.get(category, "📌")
            name = self.CATEGORY_NAME.get(category, category)
            lines.append(f"## {emoji} {name} ({len(cat_items)})")
            lines.append("")

            for item in cat_items:
                # 使用处理后的中文标题
                title = item.title_cn or item.original.title
                lines.append(f"### {title}")

                # 为什么重要
                if item.why_important:
                    lines.append(f"**重要性**: {item.why_important}")

                # 摘要
                if item.summary:
                    lines.append(f"> {item.summary}")

                # 关键点
                if item.key_points:
                    lines.append("**关键点**:")
                    for point in item.key_points:
                        lines.append(f"- {point}")

                # 来源链接
                lines.append(f"→ [{item.original.url}]({item.original.url})")
                lines.append("")

        lines.append("---")
        lines.append(f"共 {len(items)} 条资讯 | 由 ai-news-pusher + Claude 生成")

        return "\n".join(lines)

    def format_processed_feishu_card(self, items: list[ProcessedNewsItem]) -> dict[str, Any]:
        """格式化处理后的资讯为飞书卡片（包含AI摘要和关键点）"""
        today = datetime.now().strftime("%Y-%m-%d")

        if not items:
            return {
                "msg_type": "interactive",
                "card": {
                    "header": {
                        "title": {"tag": "plain_text", "content": "🤖 AI Daily"},
                        "template": "blue",
                    },
                    "elements": [
                        {
                            "tag": "div",
                            "text": {"tag": "plain_text", "content": "今日暂无新资讯"},
                        }
                    ],
                },
            }

        # 构建卡片元素
        elements = []

        # 按分类分组
        by_category: dict[str, list[ProcessedNewsItem]] = defaultdict(list)
        for item in items:
            by_category[item.original.category].append(item)

        for category in ["tech", "coding", "application"]:
            cat_items = by_category.get(category, [])
            if not cat_items:
                continue

            emoji = self.CATEGORY_EMOJI.get(category, "📌")
            name = self.CATEGORY_NAME.get(category, category)

            # 分类标题
            elements.append(
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": f"**{emoji} {name} ({len(cat_items)})**",
                    },
                }
            )

            # 每条新闻
            for item in cat_items:
                title = item.title_cn or item.original.title
                if len(title) > 60:
                    title = title[:57] + "..."

                # 构建内容
                content_parts = []
                if item.why_important:
                    content_parts.append(f"*重要性*: {item.why_important}")
                if item.summary:
                    content_parts.append(f"*摘要*: {item.summary}")
                if item.key_points:
                    content_parts.append("*关键点*:")
                    for point in item.key_points[:3]:  # 最多3个关键点
                        content_parts.append(f"  • {point}")

                content_text = "\n".join(content_parts) if content_parts else ""

                # 标题和链接按钮
                elements.append(
                    {
                        "tag": "div",
                        "text": {
                            "tag": "lark_md",
                            "content": f"**{title}**",
                        },
                    }
                )

                if content_text:
                    elements.append(
                        {
                            "tag": "div",
                            "text": {
                                "tag": "lark_md",
                                "content": content_text,
                            },
                        }
                    )

                elements.append(
                    {
                        "tag": "action",
                        "actions": [
                            {
                                "tag": "button",
                                "text": {"tag": "plain_text", "content": "查看原文"},
                                "type": "primary",
                                "url": item.original.url,
                            }
                        ],
                    }
                )

            # 分类间分隔
            elements.append({"tag": "hr"})

        # 底部统计
        elements.append(
            {
                "tag": "note",
                "elements": [
                    {
                        "tag": "plain_text",
                        "content": f"共 {len(items)} 条资讯 | {today} | AI处理: Claude",
                    }
                ],
            }
        )

        return {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": "🤖 AI Daily"},
                    "template": "blue",
                },
                "elements": elements,
            },
        }

    def format_markdown(self, items: list[NewsItem]) -> str:
        """格式化为Markdown"""
        if not items:
            return "# AI Daily\n\n今日暂无新资讯"

        today = datetime.now().strftime("%Y-%m-%d")
        lines = [f"# 🤖 AI Daily - {today}", ""]

        # 按分类分组
        by_category: dict[str, list[NewsItem]] = defaultdict(list)
        for item in items:
            by_category[item.category].append(item)

        for category in ["tech", "coding", "application"]:
            cat_items = by_category.get(category, [])
            if not cat_items:
                continue

            emoji = self.CATEGORY_EMOJI.get(category, "📌")
            name = self.CATEGORY_NAME.get(category, category)
            lines.append(f"## {emoji} {name} ({len(cat_items)})")
            lines.append("")

            for item in cat_items:
                lines.append(f"### {item.title}")
                if item.description:
                    lines.append(f"> {item.description}")
                lines.append(f"→ [{item.url}]({item.url})")
                lines.append("")

        lines.append("---")
        lines.append(f"共 {len(items)} 条资讯 | 由 ai-news-pusher 生成")

        return "\n".join(lines)

    def format_text(self, items: list[NewsItem]) -> str:
        """格式化为纯文本（用于飞书文本消息）"""
        if not items:
            return "🤖 AI Daily\n\n今日暂无新资讯"

        today = datetime.now().strftime("%Y-%m-%d")
        lines = [f"🤖 AI Daily - {today}", ""]

        # 按分类分组
        by_category: dict[str, list[NewsItem]] = defaultdict(list)
        for item in items:
            by_category[item.category].append(item)

        for category in ["tech", "coding", "application"]:
            cat_items = by_category.get(category, [])
            if not cat_items:
                continue

            emoji = self.CATEGORY_EMOJI.get(category, "📌")
            name = self.CATEGORY_NAME.get(category, category)
            lines.append(f"{emoji} {name} ({len(cat_items)})")

            for item in cat_items:
                lines.append(f"• {item.title}")
                lines.append(f"  → {item.url}")

            lines.append("")

        lines.append("---")
        lines.append(f"共 {len(items)} 条资讯")

        return "\n".join(lines)

    def format_feishu_card(self, items: list[NewsItem]) -> dict[str, Any]:
        """
        格式化为飞书消息卡片

        飞书卡片消息格式文档：https://open.feishu.cn/document/ukTMukTMukTM/ucTM5YjL3ETO24yNxkjN
        """
        today = datetime.now().strftime("%Y-%m-%d")

        if not items:
            return {
                "msg_type": "interactive",
                "card": {
                    "header": {
                        "title": {"tag": "plain_text", "content": "🤖 AI Daily"},
                        "template": "blue",
                    },
                    "elements": [
                        {
                            "tag": "div",
                            "text": {"tag": "plain_text", "content": "今日暂无新资讯"},
                        }
                    ],
                },
            }

        # 构建卡片元素
        elements = []

        # 按分类分组
        by_category: dict[str, list[NewsItem]] = defaultdict(list)
        for item in items:
            by_category[item.category].append(item)

        for category in ["tech", "coding", "application"]:
            cat_items = by_category.get(category, [])
            if not cat_items:
                continue

            emoji = self.CATEGORY_EMOJI.get(category, "📌")
            name = self.CATEGORY_NAME.get(category, category)

            # 分类标题
            elements.append(
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": f"**{emoji} {name} ({len(cat_items)})**",
                    },
                }
            )

            # 每条新闻
            for item in cat_items:
                title_text = item.title
                # 飞书卡片限制单行文本长度
                if len(title_text) > 80:
                    title_text = title_text[:77] + "..."

                elements.append(
                    {
                        "tag": "action",
                        "actions": [
                            {
                                "tag": "button",
                                "text": {"tag": "plain_text", "content": title_text},
                                "type": "default",
                                "url": item.url,
                            }
                        ],
                    }
                )

            # 分类间分隔
            elements.append({"tag": "hr"})

        # 底部统计
        elements.append(
            {
                "tag": "note",
                "elements": [
                    {
                        "tag": "plain_text",
                        "content": f"共 {len(items)} 条资讯 | {today}",
                    }
                ],
            }
        )

        return {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": "🤖 AI Daily"},
                    "template": "blue",
                },
                "elements": elements,
            },
        }

    def format_feishu_post(self, items: list[NewsItem]) -> dict[str, Any]:
        """
        格式化为飞书富文本消息（备选方案）

        更简单的格式，兼容性更好
        """
        today = datetime.now().strftime("%Y-%m-%d")

        if not items:
            return {
                "msg_type": "post",
                "content": {
                    "post": {
                        "zh_cn": {
                            "title": "🤖 AI Daily",
                            "content": [[{"tag": "text", "text": "今日暂无新资讯"}]],
                        }
                    }
                },
            }

        # 构建富文本内容
        content = []

        # 按分类分组
        by_category: dict[str, list[NewsItem]] = defaultdict(list)
        for item in items:
            by_category[item.category].append(item)

        for category in ["tech", "coding", "application"]:
            cat_items = by_category.get(category, [])
            if not cat_items:
                continue

            emoji = self.CATEGORY_EMOJI.get(category, "📌")
            name = self.CATEGORY_NAME.get(category, category)

            # 分类标题
            content.append([{"tag": "text", "text": f"\n{emoji} {name} ({len(cat_items)})\n"}])

            # 每条新闻
            for item in cat_items:
                title = item.title
                if len(title) > 60:
                    title = title[:57] + "..."

                content.append(
                    [
                        {"tag": "text", "text": f"• {title}\n"},
                        {"tag": "a", "text": "查看链接", "href": item.url},
                        {"tag": "text", "text": "\n"},
                    ]
                )

        # 底部
        content.append([{"tag": "text", "text": f"\n---\n共 {len(items)} 条资讯 | {today}"}])

        return {
            "msg_type": "post",
            "content": {
                "post": {
                    "zh_cn": {
                        "title": "🤖 AI Daily",
                        "content": content,
                    }
                }
            },
        }


if __name__ == "__main__":
    # 测试
    from fetcher import fetch_all
    from filter import FilterConfig, NewsFilter

    formatter = NewsFormatter()

    config = FilterConfig(max_items_per_category=3, max_total_items=10)
    news_filter = NewsFilter(config)

    items = fetch_all(limit_per_source=5)
    filtered = news_filter.filter(items)

    print("=" * 60)
    print("Markdown 格式：")
    print("=" * 60)
    print(formatter.format_markdown(filtered))

    print("\n" + "=" * 60)
    print("文本格式：")
    print("=" * 60)
    print(formatter.format_text(filtered))
