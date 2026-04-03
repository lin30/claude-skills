#!/usr/bin/env python3
"""
ECharts图表配置生成器
"""

from typing import List, Dict
from datetime import datetime
from collections import Counter


def generate_echarts_options(comments_data: List[Dict]) -> Dict[str, dict]:
    """
    生成所有ECharts图表配置

    Args:
        comments_data: 评论数据（包含情感分析结果）

    Returns:
        {
            'sentiment_pie': 情感饼图配置,
            'time_trend': 时间趋势配置,
            'keywords_bar': 关键词柱状图配置,
            'likes_dist': 点赞分布配置,
        }
    """
    return {
        'sentiment_pie': _sentiment_pie(comments_data),
        'time_trend': _time_trend(comments_data),
        'keywords_bar': _keywords_bar(comments_data),
        'likes_dist': _likes_dist(comments_data),
    }


def _sentiment_pie(comments_data: List[Dict]) -> dict:
    """生成情感比例饼图配置"""
    positive = sum(1 for c in comments_data if c.get('sentiment') == '正面')
    negative = sum(1 for c in comments_data if c.get('sentiment') == '负面')
    neutral = sum(1 for c in comments_data if c.get('sentiment') == '中性')

    return {
        'title': {'text': '情感分布', 'left': 'center'},
        'tooltip': {'trigger': 'item', 'formatter': '{b}: {c} ({d}%)'},
        'legend': {'orient': 'vertical', 'left': 'left'},
        'series': [{
            'type': 'pie',
            'radius': '50%',
            'data': [
                {'value': positive, 'name': '正面', 'itemStyle': {'color': '#22c55e'}},
                {'value': negative, 'name': '负面', 'itemStyle': {'color': '#ef4444'}},
                {'value': neutral, 'name': '中性', 'itemStyle': {'color': '#94a3b8'}},
            ],
            'emphasis': {
                'itemStyle': {
                    'shadowBlur': 10,
                    'shadowOffsetX': 0,
                    'shadowColor': 'rgba(0, 0, 0, 0.5)'
                }
            }
        }]
    }


def _time_trend(comments_data: List[Dict]) -> dict:
    """生成评论时间趋势配置"""
    # 按小时统计
    hour_count = Counter()
    for c in comments_data:
        time_str = c.get('time', '')
        if ' ' in time_str:
            hour = time_str.split(' ')[1][:2]  # 获取小时
            hour_count[f"{hour}:00"] += 1

    hours = sorted(hour_count.keys())
    counts = [hour_count[h] for h in hours]

    return {
        'title': {'text': '评论时间分布', 'left': 'center'},
        'tooltip': {'trigger': 'axis'},
        'xAxis': {
            'type': 'category',
            'data': hours[-24:] if len(hours) > 24 else hours,  # 最多显示24小时
        },
        'yAxis': {'type': 'value'},
        'series': [{
            'type': 'line',
            'data': counts[-24:] if len(counts) > 24 else counts,
            'smooth': True,
            'areaStyle': {'opacity': 0.3},
            'itemStyle': {'color': '#3b82f6'},
        }]
    }


def _keywords_bar(comments_data: List[Dict]) -> dict:
    """生成关键词柱状图配置"""
    # 从topics中提取关键词
    all_topics = []
    for c in comments_data:
        all_topics.extend(c.get('topics', []))

    topic_count = Counter(all_topics)
    top_topics = topic_count.most_common(15)

    words = [t[0] for t in top_topics]
    counts = [t[1] for t in top_topics]

    return {
        'title': {'text': '热门话题 TOP 15', 'left': 'center'},
        'tooltip': {'trigger': 'axis', 'axisPointer': {'type': 'shadow'}},
        'xAxis': {
            'type': 'category',
            'data': words,
            'axisLabel': {'rotate': 45, 'interval': 0},
        },
        'yAxis': {'type': 'value'},
        'series': [{
            'type': 'bar',
            'data': counts,
            'itemStyle': {
                'color': {
                    'type': 'linear',
                    'x': 0, 'y': 0, 'x2': 0, 'y2': 1,
                    'colorStops': [
                        {'offset': 0, 'color': '#8b5cf6'},
                        {'offset': 1, 'color': '#3b82f6'},
                    ]
                }
            }
        }]
    }


def _likes_dist(comments_data: List[Dict]) -> dict:
    """生成点赞数分布配置"""
    # 分段统计
    ranges = ['0', '1-10', '11-50', '51-100', '100+']
    counts = [0, 0, 0, 0, 0]

    for c in comments_data:
        likes = c.get('likes', 0)
        if likes == 0:
            counts[0] += 1
        elif likes <= 10:
            counts[1] += 1
        elif likes <= 50:
            counts[2] += 1
        elif likes <= 100:
            counts[3] += 1
        else:
            counts[4] += 1

    return {
        'title': {'text': '点赞数分布', 'left': 'center'},
        'tooltip': {'trigger': 'axis', 'axisPointer': {'type': 'shadow'}},
        'xAxis': {'type': 'category', 'data': ranges},
        'yAxis': {'type': 'value'},
        'series': [{
            'type': 'bar',
            'data': counts,
            'itemStyle': {'color': '#f59e0b'},
        }]
    }
