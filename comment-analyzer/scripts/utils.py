#!/usr/bin/env python3
"""
工具函数
"""

import os
from pathlib import Path
from typing import Dict, Any
import yaml


def load_config(config_path: str = None) -> Dict[str, Any]:
    """
    加载配置文件（可选）

    优先使用环境变量，配置文件作为可选的降级选项。

    Args:
        config_path: 配置文件路径，默认为 ~/.claude/skills/comment-analyzer/config.yaml

    Returns:
        配置字典，文件不存在时返回空字典
    """
    if config_path is None:
        skill_dir = Path(__file__).parent.parent
        config_path = skill_dir / "config.yaml"

    # 配置文件是可选的，主要依赖环境变量
    if Path(config_path).exists():
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    # 返回空配置，让调用者使用环境变量
    return {}


def get_output_dir() -> Path:
    """
    获取输出目录

    Returns:
        输出目录路径
    """
    config = load_config()
    output_dir = config.get('output', {}).get('dir', '~/Documents/评论分析')
    output_path = Path(output_dir).expanduser()
    output_path.mkdir(parents=True, exist_ok=True)
    return output_path


def format_timestamp(ts) -> str:
    """
    格式化时间戳

    Args:
        ts: Unix时间戳（秒）或中文时间字符串（如"刚刚"、"5分钟前"）

    Returns:
        格式化的时间字符串
    """
    from datetime import datetime

    # 如果已经是字符串格式，直接返回
    if isinstance(ts, str):
        return ts

    # 如果是数字时间戳
    if ts and isinstance(ts, (int, float)):
        try:
            dt = datetime.fromtimestamp(ts)
            return dt.strftime('%Y-%m-%d %H:%M')
        except (ValueError, OSError):
            pass

    return '未知时间'


def truncate_text(text: str, max_length: int = 100) -> str:
    """
    截断文本

    Args:
        text: 原文本
        max_length: 最大长度

    Returns:
        截断后的文本
    """
    if len(text) <= max_length:
        return text
    return text[:max_length] + '...'


def format_number(num: int) -> str:
    """
    格式化数字（添加千分位）

    Args:
        num: 数字

    Returns:
        格式化后的字符串
    """
    return f"{num:,}"
