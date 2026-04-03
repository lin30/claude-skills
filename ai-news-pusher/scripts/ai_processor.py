# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "zhipuai>=2.1.0",
# ]
# ///
"""
AI资讯处理模块 - 使用大模型翻译、总结和提炼资讯内容
"""

import os
from dataclasses import dataclass
from typing import Any

from fetcher import NewsItem


@dataclass
class ProcessedNewsItem:
    """处理后的新闻条目"""
    original: NewsItem
    title_cn: str | None = None  # 中文标题
    summary: str | None = None  # 中文摘要
    key_points: list[str] | None = None  # 关键点
    why_important: str | None = None  # 为什么重要

    def to_dict(self) -> dict:
        return {
            "original": self.original.to_dict(),
            "title_cn": self.title_cn,
            "summary": self.summary,
            "key_points": self.key_points,
            "why_important": self.why_important,
        }


class AIProcessor:
    """大模型资讯处理器 - 支持智谱 API"""

    def __init__(self, api_key: str | None = None, provider: str = "zhipu"):
        """
        初始化处理器

        Args:
            api_key: API Key，如果不提供则从环境变量读取
            provider: 提供商，支持 "zhipu"（智谱）
        """
        self.provider = provider

        if provider == "zhipu":
            self.api_key = api_key or os.environ.get("ZHIPUAI_API_KEY")
            if not self.api_key:
                raise ValueError(
                    "ZHIPUAI_API_KEY 未设置。请设置环境变量或传入 api_key 参数。"
                )
        else:
            raise ValueError(f"不支持的提供商: {provider}")

    def process_items(self, items: list[NewsItem]) -> list[ProcessedNewsItem]:
        """
        处理新闻列表

        Args:
            items: 原始新闻列表

        Returns:
            处理后的新闻列表
        """
        if not items:
            return []

        results = []
        for item in items:
            try:
                processed = self._process_single(item)
                results.append(processed)
                print(f"  ✓ 已处理: {item.title[:50]}...")
            except Exception as e:
                print(f"  ✗ 处理失败: {item.title[:50]}... - {e}")
                # 即使失败也保留原始内容
                results.append(ProcessedNewsItem(original=item))

        return results

    def _process_single(self, item: NewsItem) -> ProcessedNewsItem:
        """处理单条新闻"""
        # 构建提示词
        prompt = self._build_prompt(item)

        # 调用大模型
        response = self._call_llm(prompt)

        # 解析结果
        return self._parse_response(item, response)

    def _build_prompt(self, item: NewsItem) -> str:
        """构建处理提示词"""
        prompt = f"""请分析以下AI资讯，用中文输出结果：

标题: {item.title}
链接: {item.url}
"""

        if item.description:
            prompt += f"描述: {item.description}\n"

        # 如果有额外信息（如GitHub的star数等）
        if item.extra:
            extra_info = []
            if "stars" in item.extra:
                extra_info.append(f"Star数: {item.extra['stars']}")
            if "language" in item.extra:
                extra_info.append(f"语言: {item.extra['language']}")
            if "score" in item.extra:
                extra_info.append(f"评分: {item.extra['score']}")
            if "comments" in item.extra:
                extra_info.append(f"评论数: {item.extra['comments']}")
            if extra_info:
                prompt += f"额外信息: {', '.join(extra_info)}\n"

        prompt += """
请按以下格式输出（保持格式一致）：

【中文标题】
[翻译的中文标题]

【摘要】
[用中文简要概括内容，不超过100字]

【关键点】
• [关键点1]
• [关键点2]
• [关键点3]

【为什么重要】
[用一句话说明这条资讯的重要性，不超过50字]
"""

        return prompt

    def _call_llm(self, prompt: str) -> str:
        """调用智谱 API"""
        try:
            from zhipuai import ZhipuAI
        except ImportError:
            raise ImportError("请先安装 zhipuai: pip install zhipuai")

        client = ZhipuAI(api_key=self.api_key)

        response = client.chat.completions.create(
            model="glm-4",
            messages=[
                {"role": "user", "content": prompt},
            ],
        )

        return response.choices[0].message.content

    def _parse_response(self, item: NewsItem, response: str) -> ProcessedNewsItem:
        """解析大模型响应"""
        # 默认值
        title_cn = None
        summary = None
        key_points = []
        why_important = None

        # 简单的解析逻辑
        lines = response.split("\n")
        current_section = None
        content_buffer = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 检测章节标题
            if line.startswith("【中文标题】"):
                current_section = "title"
                content_buffer = []
            elif line.startswith("【摘要】"):
                if content_buffer:
                    title_cn = " ".join(content_buffer).strip()
                current_section = "summary"
                content_buffer = []
            elif line.startswith("【关键点】"):
                if content_buffer:
                    summary = " ".join(content_buffer).strip()
                current_section = "key_points"
                key_points = []
            elif line.startswith("【为什么重要】"):
                current_section = "important"
                content_buffer = []
            else:
                # 处理内容
                if current_section == "title":
                    content_buffer.append(line)
                elif current_section == "summary":
                    content_buffer.append(line)
                elif current_section == "key_points":
                    if line.startswith("•") or line.startswith("-"):
                        key_points.append(line[1:].strip())
                    elif line.startswith("1.") or line.startswith("2.") or line.startswith("3."):
                        key_points.append(line.split(".", 1)[1].strip())
                elif current_section == "important":
                    content_buffer.append(line)

        # 处理最后一个section
        if content_buffer and current_section == "important":
            why_important = " ".join(content_buffer).strip()

        # 如果解析失败，使用原始值
        if not title_cn:
            title_cn = item.title

        return ProcessedNewsItem(
            original=item,
            title_cn=title_cn,
            summary=summary or item.description,
            key_points=key_points,
            why_important=why_important,
        )


# 快捷函数
def process_news(items: list[NewsItem], api_key: str | None = None) -> list[ProcessedNewsItem]:
    """快捷处理函数"""
    processor = AIProcessor(api_key)
    return processor.process_items(items)


if __name__ == "__main__":
    # 测试
    test_item = NewsItem(
        title="[HN] OpenAI announces GPT-5 with improved reasoning capabilities",
        url="https://example.com/gpt5",
        source="HackerNews",
        category="tech",
        description="OpenAI has announced the release of GPT-5, featuring improved reasoning and reduced hallucinations.",
        extra={"score": 456, "comments": 123},
    )

    print("测试 AI 处理模块...")
    print("=" * 60)
    print(f"原始标题: {test_item.title}")
    print("=" * 60)

    processor = AIProcessor()
    result = processor._process_single(test_item)

    print(f"\n中文标题: {result.title_cn}")
    print(f"摘要: {result.summary}")
    print(f"关键点: {result.key_points}")
    print(f"重要性: {result.why_important}")

    def process_items(self, items: list[NewsItem]) -> list[ProcessedNewsItem]:
        """
        处理新闻列表

        Args:
            items: 原始新闻列表

        Returns:
            处理后的新闻列表
        """
        if not items:
            return []

        results = []
        for item in items:
            try:
                processed = self._process_single(item)
                results.append(processed)
                print(f"  ✓ 已处理: {item.title[:50]}...")
            except Exception as e:
                print(f"  ✗ 处理失败: {item.title[:50]}... - {e}")
                # 即使失败也保留原始内容
                results.append(ProcessedNewsItem(original=item))

        return results

    def _process_single(self, item: NewsItem) -> ProcessedNewsItem:
        """处理单条新闻"""
        # 构建提示词
        prompt = self._build_prompt(item)

        # 调用大模型
        response = self._call_claude(prompt)

        # 解析结果
        return self._parse_response(item, response)

    def _build_prompt(self, item: NewsItem) -> str:
        """构建处理提示词"""
        prompt = f"""请分析以下AI资讯，用中文输出结果：

标题: {item.title}
链接: {item.url}
"""

        if item.description:
            prompt += f"描述: {item.description}\n"

        # 如果有额外信息（如GitHub的star数等）
        if item.extra:
            extra_info = []
            if "stars" in item.extra:
                extra_info.append(f"Star数: {item.extra['stars']}")
            if "language" in item.extra:
                extra_info.append(f"语言: {item.extra['language']}")
            if "score" in item.extra:
                extra_info.append(f"评分: {item.extra['score']}")
            if "comments" in item.extra:
                extra_info.append(f"评论数: {item.extra['comments']}")
            if extra_info:
                prompt += f"额外信息: {', '.join(extra_info)}\n"

        prompt += """
请按以下格式输出（保持格式一致）：

【中文标题】
[翻译的中文标题]

【摘要】
[用中文简要概括内容，不超过100字]

【关键点】
• [关键点1]
• [关键点2]
• [关键点3]

【为什么重要】
[用一句话说明这条资讯的重要性，不超过50字]
"""

        return prompt

    def _call_claude(self, prompt: str) -> str:
        """调用Claude API"""
        try:
            import anthropic
        except ImportError:
            raise ImportError("请先安装 anthropic: pip install anthropic")

        client = anthropic.Anthropic(api_key=self.api_key)

        message = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1000,
            messages=[
                {"role": "user", "content": prompt},
            ],
        )

        return message.content[0].text

    def _parse_response(self, item: NewsItem, response: str) -> ProcessedNewsItem:
        """解析大模型响应"""
        # 默认值
        title_cn = None
        summary = None
        key_points = []
        why_important = None

        # 简单的解析逻辑
        lines = response.split("\n")
        current_section = None
        content_buffer = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 检测章节标题
            if line.startswith("【中文标题】"):
                current_section = "title"
                content_buffer = []
            elif line.startswith("【摘要】"):
                if content_buffer:
                    title_cn = " ".join(content_buffer).strip()
                current_section = "summary"
                content_buffer = []
            elif line.startswith("【关键点】"):
                if content_buffer:
                    summary = " ".join(content_buffer).strip()
                current_section = "key_points"
                key_points = []
            elif line.startswith("【为什么重要】"):
                current_section = "important"
                content_buffer = []
            else:
                # 处理内容
                if current_section == "title":
                    content_buffer.append(line)
                elif current_section == "summary":
                    content_buffer.append(line)
                elif current_section == "key_points":
                    if line.startswith("•") or line.startswith("-"):
                        key_points.append(line[1:].strip())
                    elif line.startswith("1.") or line.startswith("2.") or line.startswith("3."):
                        key_points.append(line.split(".", 1)[1].strip())
                elif current_section == "important":
                    content_buffer.append(line)

        # 处理最后一个section
        if content_buffer and current_section == "important":
            why_important = " ".join(content_buffer).strip()

        # 如果解析失败，使用原始值
        if not title_cn:
            title_cn = item.title

        return ProcessedNewsItem(
            original=item,
            title_cn=title_cn,
            summary=summary or item.description,
            key_points=key_points,
            why_important=why_important,
        )


# 快捷函数
def process_news(items: list[NewsItem], api_key: str | None = None) -> list[ProcessedNewsItem]:
    """快捷处理函数"""
    processor = AIProcessor(api_key)
    return processor.process_items(items)


if __name__ == "__main__":
    # 测试
    test_item = NewsItem(
        title="[HN] OpenAI announces GPT-5 with improved reasoning capabilities",
        url="https://example.com/gpt5",
        source="HackerNews",
        category="tech",
        description="OpenAI has announced the release of GPT-5, featuring improved reasoning and reduced hallucinations.",
        extra={"score": 456, "comments": 123},
    )

    print("测试 AI 处理模块...")
    print("=" * 60)
    print(f"原始标题: {test_item.title}")
    print("=" * 60)

    processor = AIProcessor()
    result = processor._process_single(test_item)

    print(f"\n中文标题: {result.title_cn}")
    print(f"摘要: {result.summary}")
    print(f"关键点: {result.key_points}")
    print(f"重要性: {result.why_important}")
