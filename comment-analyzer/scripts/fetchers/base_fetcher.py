#!/usr/bin/env python3
"""
评论抓取基础类
"""

import os
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import time
import requests

# 网络隔离（必须在最前面）
proxy_keys = [
    'http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY',
    'all_proxy', 'ALL_PROXY', 'socks_proxy', 'SOCKS_PROXY'
]
for key in proxy_keys:
    os.environ.pop(key, None)
os.environ['NO_PROXY'] = '*'
os.environ['no_proxy'] = '*'

# Monkey patch requests
_original_session_init = requests.Session.__init__
def _no_proxy_session_init(self, *args, **kwargs):
    _original_session_init(self, *args, **kwargs)
    self.trust_env = False
    self.proxies = {}
requests.Session.__init__ = _no_proxy_session_init


class BaseFetcher(ABC):
    """评论抓取基础类"""

    def __init__(self, cookie: str = None):
        """
        初始化抓取器

        Args:
            cookie: 可选的Cookie，用于需要登录的接口
        """
        self.session = requests.Session()
        self.cookie = cookie

        # 设置默认请求头
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        })

        if cookie:
            self.session.headers.update({'Cookie': cookie})

    @abstractmethod
    def fetch_comments(self, url: str, limit: int = 100) -> List[Dict]:
        """
        抓取评论

        Args:
            url: 内容URL
            limit: 最大抓取数量

        Returns:
            评论列表，每条评论包含：
            - id: 评论ID
            - content: 评论内容
            - author: 作者昵称
            - likes: 点赞数
            - time: 发布时间
            - reply_to: 回复的评论ID（如果有）
        """
        pass

    def _make_request(
        self,
        url: str,
        params: dict = None,
        headers: dict = None,
        max_retries: int = 3
    ) -> Optional[requests.Response]:
        """
        发送HTTP请求（带重试）

        Args:
            url: 请求URL
            params: 查询参数
            headers: 额外的请求头
            max_retries: 最大重试次数

        Returns:
            Response对象，失败返回None
        """
        for attempt in range(max_retries):
            try:
                if headers:
                    original_headers = self.session.headers.copy()
                    self.session.headers.update(headers)

                response = self.session.get(
                    url,
                    params=params,
                    timeout=15
                )

                if headers:
                    self.session.headers = original_headers

                if response.status_code == 200:
                    return response
                elif response.status_code == 418:
                    # 触发反爬，需要更长的等待
                    time.sleep(5)
                else:
                    time.sleep(1)

            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # 指数退避
                else:
                    print(f"请求失败: {e}")

        return None

    def _extract_post_id(self, url: str) -> Optional[str]:
        """
        从URL中提取帖子ID

        Args:
            url: 帖子URL

        Returns:
            帖子ID，无法提取返回None
        """
        import re
        # 匹配微博URL中的帖子ID
        # 格式: https://weibo.com/123456/xxxxx
        match = re.search(r'/(\d+)/([a-zA-Z0-9]+)', url)
        if match:
            return match.group(2)
        return None
