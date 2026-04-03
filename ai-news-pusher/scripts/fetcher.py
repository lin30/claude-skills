# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "httpx>=0.25.0",
#     "feedparser>=6.0.0",
# ]
# ///
"""
新闻获取模块 - 从多个信息源获取AI相关资讯
"""

import os
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

# 清除代理设置（必须在导入httpx之前）
for var in ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "all_proxy"]:
    os.environ.pop(var, None)
os.environ["no_proxy"] = "*"
os.environ["NO_PROXY"] = "*"

import feedparser
import httpx


@dataclass
class NewsItem:
    """新闻条目"""

    title: str
    url: str
    source: str  # 来源名称
    category: str  # 分类：tech, coding, application
    published_at: datetime | None = None
    description: str | None = None
    extra: dict[str, Any] | None = None  # 额外信息（如star数、评论数等）

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "url": self.url,
            "source": self.source,
            "category": self.category,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "description": self.description,
            "extra": self.extra,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "NewsItem":
        return cls(
            title=data["title"],
            url=data["url"],
            source=data["source"],
            category=data["category"],
            published_at=datetime.fromisoformat(data["published_at"]) if data.get("published_at") else None,
            description=data.get("description"),
            extra=data.get("extra"),
        )


class NewsSource(ABC):
    """新闻源接口"""

    @property
    @abstractmethod
    def name(self) -> str:
        """来源名称"""
        pass

    @property
    @abstractmethod
    def category(self) -> str:
        """分类：tech, coding, application"""
        pass

    @abstractmethod
    def fetch(self, limit: int = 10) -> list[NewsItem]:
        """获取新闻"""
        pass


class HuggingFacePapers(NewsSource):
    """HuggingFace Papers - AI论文"""

    name = "HuggingFace Papers"
    category = "tech"

    def __init__(self):
        self.rss_url = "https://huggingface.co/papers/rss"

    def fetch(self, limit: int = 10) -> list[NewsItem]:
        items = []
        try:
            response = httpx.get(self.rss_url, timeout=30, follow_redirects=True)
            feed = feedparser.parse(response.text)

            for entry in feed.entries[:limit]:
                # 解析发布时间
                published_at = None
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    published_at = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)

                items.append(
                    NewsItem(
                        title=f"[论文] {entry.title}",
                        url=entry.link,
                        source=self.name,
                        category=self.category,
                        published_at=published_at,
                        description=entry.get("summary", "")[:200] if entry.get("summary") else None,
                    )
                )
        except Exception as e:
            print(f"[{self.name}] 获取失败: {e}")

        return items


class GitHubTrendingAI(NewsSource):
    """GitHub Trending AI - AI相关热门项目"""

    name = "GitHub Trending"
    category = "coding"

    def __init__(self):
        self.api_url = "https://api.github.com/search/repositories"

    def fetch(self, limit: int = 10) -> list[NewsItem]:
        items = []
        try:
            # 搜索AI相关热门项目，按star排序
            params = {
                "q": "ai OR llm OR gpt OR machine-learning OR deep-learning stars:>100",
                "sort": "stars",
                "order": "desc",
                "per_page": limit,
            }
            headers = {"Accept": "application/vnd.github.v3+json"}

            response = httpx.get(self.api_url, params=params, headers=headers, timeout=30)
            response.raise_for_status()
            data = response.json()

            for repo in data.get("items", []):
                items.append(
                    NewsItem(
                        title=f"[GitHub] {repo['full_name']} ⭐ {self._format_count(repo['stargazers_count'])}",
                        url=repo["html_url"],
                        source=self.name,
                        category=self.category,
                        published_at=None,  # GitHub API不直接提供创建时间
                        description=repo.get("description", "")[:100] if repo.get("description") else None,
                        extra={
                            "stars": repo["stargazers_count"],
                            "language": repo.get("language"),
                            "forks": repo.get("forks_count"),
                        },
                    )
                )
        except Exception as e:
            print(f"[{self.name}] 获取失败: {e}")

        return items

    def _format_count(self, count: int) -> str:
        """格式化数字"""
        if count >= 1000:
            return f"{count / 1000:.1f}k"
        return str(count)


class HackerNewsAI(NewsSource):
    """HackerNews AI话题"""

    name = "HackerNews"
    category = "tech"

    def __init__(self):
        self.base_url = "https://hacker-news.firebaseio.com/v0"

    def fetch(self, limit: int = 10) -> list[NewsItem]:
        items = []
        try:
            # 获取Top故事ID
            response = httpx.get(f"{self.base_url}/topstories.json", timeout=15)
            story_ids = response.json()[:30]  # 只检查前30个，减少请求次数

            # AI相关关键词
            ai_keywords = [
                "ai",
                "llm",
                "gpt",
                "machine learning",
                "deep learning",
                "neural",
                "openai",
                "anthropic",
                "claude",
                "gemini",
                "transformer",
                "nlp",
                "artificial intelligence",
            ]

            # 使用 httpx 的连接池并发请求
            with httpx.Client(timeout=10) as client:
                for story_id in story_ids:
                    if len(items) >= limit:
                        break

                    try:
                        story_response = client.get(f"{self.base_url}/item/{story_id}.json")
                        story = story_response.json()

                        if not story or story.get("deleted") or story.get("dead"):
                            continue

                        title = story.get("title", "").lower()
                        url = story.get("url", "")

                        # 检查是否包含AI关键词
                        if any(kw in title for kw in ai_keywords):
                            # 解析发布时间
                            published_at = None
                            if story.get("time"):
                                published_at = datetime.fromtimestamp(story["time"], tz=timezone.utc)

                            items.append(
                                NewsItem(
                                    title=f"[HN] {story.get('title', '')}",
                                    url=url or f"https://news.ycombinator.com/item?id={story_id}",
                                    source=self.name,
                                    category=self.category,
                                    published_at=published_at,
                                    description=None,
                                    extra={
                                        "score": story.get("score", 0),
                                        "comments": story.get("descendants", 0),
                                    },
                                )
                            )
                    except Exception:
                        continue

        except Exception as e:
            print(f"[{self.name}] 获取失败: {e}")

        return items


class ProductHuntAI(NewsSource):
    """ProductHunt AI产品（通过RSS）"""

    name = "ProductHunt"
    category = "application"

    def __init__(self):
        # ProductHunt的RSS不太稳定，这里使用一个备选方案
        # 实际使用时可以考虑使用官方API
        self.rss_url = "https://www.producthunt.com/feed"

    def fetch(self, limit: int = 10) -> list[NewsItem]:
        items = []
        try:
            response = httpx.get(self.rss_url, timeout=30, follow_redirects=True)
            feed = feedparser.parse(response.text)

            ai_keywords = ["ai", "gpt", "llm", "artificial intelligence", "machine learning", "chatbot"]

            for entry in feed.entries[:50]:  # 检查前50个
                if len(items) >= limit:
                    break

                title = entry.title.lower()
                summary = entry.get("summary", "").lower()

                if any(kw in title or kw in summary for kw in ai_keywords):
                    published_at = None
                    if hasattr(entry, "published_parsed") and entry.published_parsed:
                        published_at = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)

                    items.append(
                        NewsItem(
                            title=f"[PH] {entry.title}",
                            url=entry.link,
                            source=self.name,
                            category=self.category,
                            published_at=published_at,
                            description=entry.get("summary", "")[:150] if entry.get("summary") else None,
                        )
                    )

        except Exception as e:
            print(f"[{self.name}] 获取失败: {e}")

        return items


def get_all_sources() -> list[NewsSource]:
    """获取所有可用的新闻源"""
    return [
        HuggingFacePapers(),
        GitHubTrendingAI(),
        HackerNewsAI(),
        ProductHuntAI(),
    ]


def fetch_all(sources: list[str] | None = None, limit_per_source: int = 5) -> list[NewsItem]:
    """
    从所有信息源获取新闻

    Args:
        sources: 指定信息源列表，None表示全部
        limit_per_source: 每个信息源的最大数量

    Returns:
        新闻列表
    """
    all_sources = get_all_sources()

    # 过滤指定的信息源
    if sources:
        source_names = {s.lower() for s in sources}
        all_sources = [s for s in all_sources if s.name.lower() in source_names or s.__class__.__name__.lower() in source_names]

    all_items = []
    for source in all_sources:
        print(f"正在获取 {source.name}...")
        items = source.fetch(limit=limit_per_source)
        all_items.extend(items)
        print(f"  获取到 {len(items)} 条")

    return all_items


if __name__ == "__main__":
    # 测试
    items = fetch_all(limit_per_source=3)
    print(f"\n共获取 {len(items)} 条新闻：")
    for item in items:
        print(f"  [{item.source}] {item.title}")
        print(f"    → {item.url}")
