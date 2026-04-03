#!/usr/bin/env python3
"""
词云生成器
"""

import os
import base64
from io import BytesIO
from typing import List, Dict

import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from wordcloud import WordCloud


def generate_wordcloud_base64(
    text: str,
    width: int = 800,
    height: int = 600,
    bg_color: str = 'white',
    colormap: str = 'viridis'
) -> str:
    """
    生成词云并返回base64编码

    Args:
        text: 输入文本
        width: 图片宽度
        height: 图片高度
        bg_color: 背景颜色
        colormap: 颜色方案

    Returns:
        base64编码的图片
    """
    # 查找中文字体
    font_path = _get_chinese_font()

    try:
        # 创建词云
        wc = WordCloud(
            font_path=font_path,
            width=width,
            height=height,
            background_color=bg_color,
            colormap=colormap,
            max_words=100,
            relative_scaling=0.5,
            min_font_size=10,
        ).generate(text)

        # 转换为base64
        img = wc.to_image()
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()

        return f"data:image/png;base64,{img_str}"

    except Exception as e:
        print(f"⚠️ 词云生成失败: {e}")
        # 返回空白图片
        return ""


def generate_wordcloud_from_keywords(
    keywords: List[Dict],
    width: int = 800,
    height: int = 600
) -> str:
    """
    从关键词列表生成词云

    Args:
        keywords: [{'word': '词', 'count': 次数}, ...]
        width: 图片宽度
        height: 图片高度

    Returns:
        base64编码的图片
    """
    # 构建频率字典
    freq_dict = {k['word']: k['count'] for k in keywords}

    # 查找中文字体
    font_path = _get_chinese_font()

    try:
        wc = WordCloud(
            font_path=font_path,
            width=width,
            height=height,
            background_color='white',
            colormap='viridis',
            max_words=100,
        ).generate_from_frequencies(freq_dict)

        img = wc.to_image()
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()

        return f"data:image/png;base64,{img_str}"

    except Exception as e:
        print(f"⚠️ 词云生成失败: {e}")
        return ""


def _get_chinese_font() -> str:
    """
    获取系统中文字体路径

    Returns:
        字体路径
    """
    # macOS系统字体
    macos_fonts = [
        '/System/Library/Fonts/PingFang.ttc',
        '/System/Library/Fonts/STHeiti Light.ttc',
        '/System/Library/Fonts/STSong.ttc',
        '/Library/Fonts/Arial Unicode.ttf',
    ]

    for font_path in macos_fonts:
        if os.path.exists(font_path):
            return font_path

    # Linux系统字体
    linux_fonts = [
        '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
        '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf',
    ]

    for font_path in linux_fonts:
        if os.path.exists(font_path):
            return font_path

    # Windows系统字体
    if os.name == 'nt':
        return 'C:\\Windows\\Fonts\\msyh.ttc'  # 微软雅黑

    # 默认返回None，让wordcloud使用默认字体
    return None
