#!/usr/bin/env python3
"""
LLM情感分析器
使用Claude API进行评论情感分析
"""

import os
import json
from typing import List, Dict, Optional
import anthropic

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from utils import load_config


class LLMSentimentAnalyzer:
    """使用LLM进行情感分析"""

    def __init__(self, api_key: str = None, model: str = None):
        """
        初始化分析器

        Args:
            api_key: Claude API密钥，不传则自动从环境变量或配置文件读取
            model: 模型名称
        """
        config = load_config()
        llm_config = config.get('llm', {})

        # 优先级：直接传入 > Claude Code环境变量 > 标准环境变量 > 配置文件
        self.api_key = (
            api_key or
            os.getenv('ANTHROPIC_AUTH_TOKEN') or  # Claude Code使用的环境变量
            os.getenv('ANTHROPIC_API_KEY') or     # 标准环境变量
            llm_config.get('api_key', '')         # 配置文件（降级）
        )

        # 模型配置 - 优先使用环境变量
        self.model = (
            model or
            os.getenv('ANTHROPIC_DEFAULT_SONNET_MODEL') or
            llm_config.get('model', 'glm-4.7')
        )
        self.max_tokens = llm_config.get('max_tokens', 4000)

        # API基础URL - 支持自定义（如智谱AI）
        self.base_url = os.getenv('ANTHROPIC_BASE_URL')

        if not self.api_key:
            raise ValueError(
                "未找到API密钥！\n"
                "请确保Claude Code已正确配置API设置。"
            )

        # 初始化客户端，支持自定义base_url
        if self.base_url:
            self.client = anthropic.Anthropic(
                api_key=self.api_key,
                base_url=self.base_url
            )
        else:
            self.client = anthropic.Anthropic(api_key=self.api_key)

    def analyze_single(self, text: str) -> Dict:
        """
        分析单条评论

        Args:
            text: 评论内容

        Returns:
            {
                'sentiment': '正面/负面/中性',
                'score': 0-100,
                'topics': ['话题1', '话题2'],
                'reasoning': '分析理由'
            }
        """
        prompt = f"""分析这条微博评论的情感倾向，返回JSON格式：

评论内容：{text}

请分析：
1. sentiment: 情感倾向，只能是 "正面"、"负面" 或 "中性" 三个值之一
2. score: 情感得分 0-100（0=极度负面，50=中性，100=极度正面）
3. topics: 相关话题或关键词列表（提取2-4个）
4. reasoning: 简短分析理由（不超过20字）

只返回JSON，不要其他内容："""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}]
            )

            result_text = response.content[0].text.strip()

            # 移除markdown代码块标记
            if result_text.startswith('```'):
                result_text = result_text.split('```')[1]
                if result_text.startswith('json'):
                    result_text = result_text[4:]

            result = json.loads(result_text)

            return {
                'sentiment': result.get('sentiment', '中性'),
                'score': int(result.get('score', 50)),
                'topics': result.get('topics', []),
                'reasoning': result.get('reasoning', ''),
            }

        except Exception as e:
            # 失败时返回中性
            return {
                'sentiment': '中性',
                'score': 50,
                'topics': [],
                'reasoning': '分析失败',
            }

    def analyze_batch(self, comments: List[str], batch_size: int = 10) -> List[Dict]:
        """
        批量分析评论

        Args:
            comments: 评论列表
            batch_size: 每批处理的数量

        Returns:
            分析结果列表
        """
        results = []

        for i in range(0, len(comments), batch_size):
            batch = comments[i:i + batch_size]

            # 合并批次请求以节省API调用
            batch_prompt = self._create_batch_prompt(batch)

            try:
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=self.max_tokens,
                    messages=[{"role": "user", "content": batch_prompt}]
                )

                result_text = response.content[0].text.strip()

                # 移除markdown标记
                if result_text.startswith('```'):
                    result_text = result_text.split('```')[1]
                    if result_text.startswith('json'):
                        result_text = result_text[4:]

                batch_results = json.loads(result_text)

                if isinstance(batch_results, list):
                    results.extend(batch_results)
                else:
                    # 单个结果
                    results.append(batch_results)

                print(f"   已分析 {len(results)}/{len(comments)} 条...")

            except Exception as e:
                print(f"   ⚠️ 批次分析失败: {e}")
                # 对失败的批次使用单个分析
                for comment in batch:
                    results.append(self.analyze_single(comment))

        return results

    def _create_batch_prompt(self, comments: List[str]) -> str:
        """创建批量分析提示词"""
        comments_text = "\n".join([
            f"{i+1}. {comment}"
            for i, comment in enumerate(comments)
        ])

        return f"""分析以下{len(comments)}条微博评论的情感倾向，返回JSON数组格式：

{comments_text}

对每条评论分析：
1. sentiment: 情感倾向（正面/负面/中性）
2. score: 情感得分0-100
3. topics: 相关关键词列表（2-4个）

返回格式：[{{"sentiment": "...", "score": 90, "topics": ["..."]}}, ...]

只返回JSON数组："""

    def generate_summary(self, comments_data: List[Dict]) -> str:
        """
        生成整体分析摘要

        Args:
            comments_data: 包含情感分析结果的评论列表

        Returns:
            HTML格式的分析摘要
        """
        total = len(comments_data)
        if total == 0:
            return "<p>暂无评论数据</p>"

        # 统计
        positive = sum(1 for c in comments_data if c.get('sentiment') == '正面')
        negative = sum(1 for c in comments_data if c.get('sentiment') == '负面')
        neutral = sum(1 for c in comments_data if c.get('sentiment') == '中性')

        avg_score = sum(c.get('score', 50) for c in comments_data) / total

        # 收集所有话题
        all_topics = []
        for c in comments_data:
            all_topics.extend(c.get('topics', []))

        from collections import Counter
        top_topics = [t for t, c in Counter(all_topics).most_common(10)]

        # 使用LLM生成深度分析
        summary = self._llm_summary({
            'total': total,
            'positive': positive,
            'negative': negative,
            'neutral': neutral,
            'avg_score': avg_score,
            'top_topics': top_topics,
        })

        return summary

    def _llm_summary(self, stats: Dict) -> str:
        """使用LLM生成分析摘要"""
        prompt = f"""基于以下微博评论统计数据，生成一段深度分析摘要（200字以内，使用HTML格式，使用<p>和<strong>标签）：

统计数据：
- 总评论数：{stats['total']}条
- 正面评论：{stats['positive']}条（{stats['positive']/stats['total']*100:.1f}%）
- 负面评论：{stats['negative']}条（{stats['negative']/stats['total']*100:.1f}%）
- 中性评论：{stats['neutral']}条
- 平均情感得分：{stats['avg_score']:.1f}/100
- 热门话题：{', '.join(stats['top_topics'][:5])}

请分析：
1. 整体情感倾向和用户态度
2. 核心关注话题
3. 可能存在的争议点

返回HTML格式："""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )

            return response.content[0].text.strip()

        except Exception as e:
            # 失败时返回简单摘要
            pos_ratio = stats['positive'] / stats['total'] * 100
            if pos_ratio > 60:
                sentiment_text = "整体情感倾向积极正面"
            elif pos_ratio > 40:
                sentiment_text = "情感态度较为平衡"
            else:
                sentiment_text = "整体情感倾向较为负面"

            return f"<p>{sentiment_text}，平均情感得分为<strong>{stats['avg_score']:.1f}</strong>分。</p>"
