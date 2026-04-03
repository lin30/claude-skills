#!/usr/bin/env python3
"""
评论抓取模块
"""

from .base_fetcher import BaseFetcher
from .weibo_fetcher import WeiboFetcher

__all__ = ['BaseFetcher', 'WeiboFetcher']
