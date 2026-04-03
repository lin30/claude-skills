#!/usr/bin/env python3
"""
关键词提取模块
"""

import re
from typing import List, Dict
from collections import Counter

import jieba
import jieba.analyse

# 设置jieba日志级别
import logging
jieba.setLogLevel(logging.INFO)


def extract_keywords(comments: List[str], topk: int = 50) -> List[Dict]:
    """
    使用jieba提取高频关键词

    Args:
        comments: 评论列表
        topk: 返回前K个关键词

    Returns:
        [{'word': '关键词', 'count': 次数, 'weight': 权重}, ...]
    """
    # 合并所有评论文本
    all_text = ' '.join(comments)

    # 使用TF-IDF提取关键词
    keywords = jieba.analyse.extract_tags(
        all_text,
        topK=topk,
        withWeight=True
    )

    # 统计词频
    word_count = Counter()
    for text in comments:
        words = jieba.cut(text)
        for word in words:
            if len(word) >= 2:  # 只统计2个字以上的词
                word_count[word] += 1

    # 合并结果
    result = []
    for word, weight in keywords:
        result.append({
            'word': word,
            'count': word_count.get(word, 0),
            'weight': round(weight, 4),
        })

    # 按词频排序
    result.sort(key=lambda x: x['count'], reverse=True)

    return result[:topk]


def extract_hashtags(comments: List[str]) -> List[Dict]:
    """
    提取微博话题标签 #xxx#

    Args:
        comments: 评论列表

    Returns:
        [{'tag': '#话题#', 'count': 次数}, ...]
    """
    tag_pattern = r'#([^#\s]+)#'
    tag_counter = Counter()

    for text in comments:
        tags = re.findall(tag_pattern, text)
        for tag in tags:
            tag_counter[f'#{tag}#'] += 1

    return [
        {'tag': tag, 'count': count}
        for tag, count in tag_counter.most_common(20)
    ]


def get_stopwords() -> set:
    """
    获取中文停用词

    Returns:
        停用词集合
    """
    return {
        '的', '了', '是', '在', '我', '有', '和', '就', '不', '人',
        '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去',
        '你', '会', '着', '没有', '看', '好', '自己', '这', '那', '什么',
        '转发', '微博', '评论', '哈哈', '哈哈哈', '啊啊', '嗯', '哦',
        '链接', 'http', 'www', 'com', 'cn', '回复', '@',
    }
