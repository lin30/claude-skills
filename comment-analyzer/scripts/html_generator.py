#!/usr/bin/env python3
"""
HTML报告生成器
"""

import os
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict

# 网络隔离（必须在最前面）
proxy_keys = [
    'http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY',
    'all_proxy', 'ALL_PROXY', 'socks_proxy', 'SOCKS_PROXY'
]
for key in proxy_keys:
    os.environ.pop(key, None)
os.environ['NO_PROXY'] = '*'
os.environ['no_proxy'] = '*'

import requests
_original_session_init = requests.Session.__init__
def _no_proxy_session_init(self, *args, **kwargs):
    _original_session_init(self, *args, **kwargs)
    self.trust_env = False
    self.proxies = {}
requests.Session.__init__ = _no_proxy_session_init

from jinja2 import Template

import sys
from pathlib import Path
SCRIPT_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR))

from visualizers import generate_wordcloud_from_keywords, generate_echarts_options


# ECharts 缓存路径
ECHARTS_CACHE_FILE = SCRIPT_DIR / 'echarts.min.js'
ECHARTS_URL = 'https://cdn.bootcdn.net/ajax/libs/echarts/5.4.3/echarts.min.js'


def _get_echarts_script() -> str:
    """获取 ECharts 脚本（优先从缓存读取）"""
    # 如果缓存存在，直接返回
    if ECHARTS_CACHE_FILE.exists():
        with open(ECHARTS_CACHE_FILE, 'r', encoding='utf-8') as f:
            return f'<script>{f.read()}</script>'

    # 否则尝试下载
    try:
        print("   正在下载 ECharts...")
        response = requests.get(ECHARTS_URL, timeout=10)
        response.raise_for_status()

        # 保存到缓存
        with open(ECHARTS_CACHE_FILE, 'w', encoding='utf-8') as f:
            f.write(response.text)

        return f'<script>{response.text}</script>'
    except Exception as e:
        # 下载失败，返回 CDN 引用
        print(f"   ⚠️ ECharts 下载失败: {e}，使用 CDN")
        return f'<script src="{ECHARTS_URL}"></script>'


def generate_html_report(
    comments_data: List[Dict],
    source_url: str,
    keywords: List[Dict],
    ai_summary: str,
    output_path: str = None
) -> str:
    """
    生成HTML报告

    Args:
        comments_data: 评论数据（包含情感分析结果）
        source_url: 来源URL
        keywords: 关键词列表
        ai_summary: AI分析摘要
        output_path: 输出路径，不传则使用默认路径

    Returns:
        生成的HTML文件路径
    """
    # 统计数据
    total_count = len(comments_data)
    positive_count = sum(1 for c in comments_data if c.get('sentiment') == '正面')
    negative_count = sum(1 for c in comments_data if c.get('sentiment') == '负面')
    neutral_count = sum(1 for c in comments_data if c.get('sentiment') == '中性')

    avg_score = int(sum(c.get('score', 50) for c in comments_data) / total_count) if total_count > 0 else 50
    avg_likes = int(sum(c.get('likes', 0) for c in comments_data) / total_count) if total_count > 0 else 0
    positive_ratio = int(positive_count / total_count * 100) if total_count > 0 else 0

    # 确定情感颜色
    if avg_score >= 60:
        sentiment_color = 'positive'
    elif avg_score <= 40:
        sentiment_color = 'negative'
    else:
        sentiment_color = 'neutral'

    # 生成词云
    print("📈 正在生成词云...")
    wordcloud_image = generate_wordcloud_from_keywords(keywords[:50])

    # 生成图表配置
    print("📊 正在生成图表...")
    chart_options = generate_echarts_options(comments_data)

    # 获取 ECharts 脚本
    echarts_script = _get_echarts_script()

    # 获取热门评论（按点赞排序）
    top_comments = sorted(comments_data, key=lambda x: x.get('likes', 0), reverse=True)[:20]
    for c in top_comments:
        if c.get('sentiment') == '正面':
            c['sentiment_color'] = 'positive'
            c['sentiment_label'] = '正面'
        elif c.get('sentiment') == '负面':
            c['sentiment_color'] = 'negative'
            c['sentiment_label'] = '负面'
        else:
            c['sentiment_color'] = 'neutral'
            c['sentiment_label'] = '中性'

    # 确定输出路径
    if output_path is None:
        from utils import get_output_dir
        output_dir = get_output_dir()
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_path = output_dir / f"weibo_analysis_{timestamp}.html"

    # 读取模板
    template_path = Path(__file__).parent / 'templates' / 'report_template.html'
    with open(template_path, 'r', encoding='utf-8') as f:
        template_content = f.read()

    template = Template(template_content)

    # 渲染HTML
    html_content = template.render(
        source_url=source_url,
        timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        total_count=total_count,
        avg_score=avg_score,
        avg_likes=avg_likes,
        positive_ratio=positive_ratio,
        positive_count=positive_count,
        sentiment_color=sentiment_color,
        wordcloud_image=wordcloud_image,
        top_comments=top_comments,
        ai_summary=ai_summary,
        echarts_script=echarts_script,
        sentiment_pie_option=json.dumps(chart_options['sentiment_pie'], ensure_ascii=False),
        time_trend_option=json.dumps(chart_options['time_trend'], ensure_ascii=False),
        keywords_bar_option=json.dumps(chart_options['keywords_bar'], ensure_ascii=False),
        likes_dist_option=json.dumps(chart_options['likes_dist'], ensure_ascii=False),
    )

    # 写入文件
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)

    return str(output_path)
