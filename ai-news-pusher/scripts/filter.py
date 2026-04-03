# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""
内容过滤模块 - 关键词过滤、去重、排序
"""

import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fetcher import NewsItem


@dataclass
class FilterConfig:
    """过滤配置"""

    keywords: list[str] = field(
        default_factory=lambda: [
            "ai",
            "llm",
            "gpt",
            "machine learning",
            "deep learning",
            "neural",
            "transformer",
            "nlp",
            "artificial intelligence",
            "人工智能",
            "大模型",
            "机器学习",
            "深度学习",
        ]
    )
    exclude_keywords: list[str] = field(default_factory=lambda: ["crypto", "nft", "区块链"])
    max_items_per_category: int = 5
    max_total_items: int = 20
    cache_max_age_days: int = 7


class NewsFilter:
    """新闻过滤器"""

    def __init__(self, config: FilterConfig, cache_dir: Path | None = None):
        self.config = config
        self.cache_dir = cache_dir or Path(__file__).parent.parent / "cache"
        self.cache_file = self.cache_dir / "sent_news.json"
        self._sent_urls: set[str] = self._load_cache()

    def _load_cache(self) -> set[str]:
        """加载已发送缓存"""
        if not self.cache_file.exists():
            return set()

        try:
            with open(self.cache_file) as f:
                data = json.load(f)

            # 清理过期缓存
            now = datetime.now(timezone.utc)
            max_age = timedelta(days=self.config.cache_max_age_days)

            valid_items = {}
            for url, timestamp_str in data.items():
                try:
                    timestamp = datetime.fromisoformat(timestamp_str)
                    if now - timestamp < max_age:
                        valid_items[url] = timestamp_str
                except (ValueError, TypeError):
                    continue

            # 保存清理后的缓存
            with open(self.cache_file, "w") as f:
                json.dump(valid_items, f)

            return set(valid_items.keys())
        except Exception as e:
            print(f"加载缓存失败: {e}")
            return set()

    def _save_cache(self):
        """保存缓存"""
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        with open(self.cache_file, "w") as f:
            json.dump({url: datetime.now(timezone.utc).isoformat() for url in self._sent_urls}, f)

    def _normalize_url(self, url: str) -> str:
        """标准化URL用于去重"""
        # 移除查询参数和fragment
        url = url.split("?")[0].split("#")[0]
        # 移除末尾斜杠
        url = url.rstrip("/")
        return url.lower()

    def _is_duplicate(self, item: NewsItem) -> bool:
        """检查是否重复"""
        normalized_url = self._normalize_url(item.url)
        return normalized_url in self._sent_urls

    def _matches_keywords(self, item: NewsItem) -> bool:
        """检查是否匹配关键词"""
        text = f"{item.title} {item.description or ''}".lower()

        # 检查排除词
        for keyword in self.config.exclude_keywords:
            if keyword.lower() in text:
                return False

        # 检查包含词（有些来源已经预过滤，这里不做强制要求）
        # 对于GitHub和HackerNews，它们的标题已经包含来源标识，所以不做关键词检查
        if item.source in ["GitHub Trending", "HackerNews"]:
            return True

        for keyword in self.config.keywords:
            if keyword.lower() in text:
                return True

        return True  # 默认通过

    def filter(self, items: list[NewsItem]) -> list[NewsItem]:
        """
        过滤新闻

        1. 去重
        2. 关键词过滤
        3. 按分类限制数量
        4. 按时间排序
        """
        # Step 1 & 2: 去重 + 关键词过滤
        filtered = []
        for item in items:
            if self._is_duplicate(item):
                continue
            if not self._matches_keywords(item):
                continue
            filtered.append(item)

        # Step 3: 按分类限制数量
        by_category: dict[str, list[NewsItem]] = defaultdict(list)
        for item in filtered:
            by_category[item.category].append(item)

        # 每个分类内按时间/热度排序
        result = []
        for category, cat_items in by_category.items():
            # 排序：优先有额外信息（star数、评论数）的，其次按时间
            cat_items.sort(
                key=lambda x: (
                    x.extra.get("stars", 0) if x.extra else 0,
                    x.extra.get("score", 0) if x.extra else 0,
                    x.published_at or datetime.min.replace(tzinfo=timezone.utc),
                ),
                reverse=True,
            )
            result.extend(cat_items[: self.config.max_items_per_category])

        # Step 4: 全局排序并限制总数
        result.sort(
            key=lambda x: x.published_at or datetime.min.replace(tzinfo=timezone.utc),
            reverse=True,
        )
        result = result[: self.config.max_total_items]

        return result

    def mark_as_sent(self, items: list[NewsItem]):
        """标记为已发送"""
        for item in items:
            normalized_url = self._normalize_url(item.url)
            self._sent_urls.add(normalized_url)
        self._save_cache()

    def get_stats(self) -> dict[str, Any]:
        """获取统计信息"""
        return {
            "cached_urls": len(self._sent_urls),
            "cache_file": str(self.cache_file),
        }


if __name__ == "__main__":
    # 测试
    from fetcher import fetch_all

    config = FilterConfig(max_items_per_category=3, max_total_items=10)
    news_filter = NewsFilter(config)

    items = fetch_all(limit_per_source=5)
    print(f"获取到 {len(items)} 条新闻")

    filtered = news_filter.filter(items)
    print(f"过滤后 {len(filtered)} 条新闻：")

    for item in filtered:
        print(f"  [{item.source}] {item.title}")
        print(f"    → {item.url}")
