#!/usr/bin/env python3
"""
微博评论抓取器
支持 Playwright 浏览器自动化
"""

import os
import re
import time
import json
from typing import List, Dict, Optional
import requests

# 网络隔离
proxy_keys = [
    'http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY',
    'all_proxy', 'ALL_PROXY', 'socks_proxy', 'SOCKS_PROXY'
]
for key in proxy_keys:
    os.environ.pop(key, None)
os.environ['NO_PROXY'] = '*'
os.environ['no_proxy'] = '*'

_original_session_init = requests.Session.__init__
def _no_proxy_session_init(self, *args, **kwargs):
    _original_session_init(self, *args, **kwargs)
    self.trust_env = False
    self.proxies = {}
requests.Session.__init__ = _no_proxy_session_init

from .base_fetcher import BaseFetcher
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from utils import format_timestamp


class WeiboFetcher(BaseFetcher):
    """微博评论抓取器 - 支持 Playwright"""

    def __init__(self, cookie: str = None, use_playwright: bool = False):
        """
        初始化抓取器

        Args:
            cookie: 可选的Cookie字符串
            use_playwright: 是否使用Playwright浏览器获取Cookie
        """
        super().__init__(cookie)
        self.api_base = "https://m.weibo.cn/api"
        self.use_playwright = use_playwright
        self.browser_cookies = None

        if use_playwright:
            self._init_playwright()

    def _init_playwright(self):
        """初始化Playwright并获取Cookie"""
        try:
            from playwright.sync_api import sync_playwright

            print("🌐 正在启动浏览器...")

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)
                context = browser.new_context()
                page = context.new_page()

                print("📱 请在浏览器中登录微博...")
                print("   登录完成后，按回车键继续...")

                # 访问微博登录页
                page.goto("https://weibo.com/login.php")

                # 等待用户登录
                input("   按回车键继续...")

                # 获取Cookie
                cookies = context.cookies()
                self.browser_cookies = self._convert_playwright_cookies(cookies)

                print(f"✅ 已获取 {len(cookies)} 个Cookie")

                # 保存Cookie到文件供后续使用
                self._save_cookies(cookies)

                browser.close()

                # 更新session的cookies
                if self.browser_cookies:
                    self.session.headers.update({
                        'Cookie': self._format_cookie(self.browser_cookies)
                    })

        except ImportError:
            print("⚠️ 未安装Playwright，使用API模式")
            print("   安装: pip3 install playwright && playwright install chromium")
        except Exception as e:
            print(f"⚠️ Playwright初始化失败: {e}")

    def _check_cookie_valid(self) -> bool:
        """检测Cookie是否有效"""
        try:
            # 使用一个简单的API测试Cookie
            test_url = f"{self.api_base}/container/getIndex"
            headers = {
                'Referer': 'https://m.weibo.cn/',
            }
            response = self._make_request(test_url, headers=headers)

            if response and response.status_code == 200:
                data = response.json()
                if data.get('ok') == 1:
                    return True
            return False
        except Exception:
            return False

    def _save_cookies(self, cookies: list):
        """保存Cookie到文件"""
        try:
            skill_dir = Path(__file__).parent.parent
            cookie_file = skill_dir / "weibo_cookies.json"

            with open(cookie_file, 'w') as f:
                json.dump(cookies, f)

            print(f"💾 Cookie已保存到: {cookie_file}")
        except Exception as e:
            print(f"⚠️ 保存Cookie失败: {e}")

    def _load_cookies(self) -> Optional[list]:
        """从文件加载Cookie"""
        try:
            skill_dir = Path(__file__).parent.parent
            cookie_file = skill_dir / "weibo_cookies.json"

            if cookie_file.exists():
                with open(cookie_file, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return None

    def _convert_playwright_cookies(self, cookies: list) -> List[Dict]:
        """转换Playwright Cookie格式"""
        result = []
        for c in cookies:
            result.append({
                'name': c['name'],
                'value': c['value'],
                'domain': c['domain'],
                'path': c['path'],
            })
        return result

    def _format_cookie(self, cookies: List[Dict]) -> str:
        """格式化Cookie为字符串"""
        return '; '.join([f"{c['name']}={c['value']}" for c in cookies])

    def fetch_comments(self, url: str, limit: int = 100) -> List[Dict]:
        """
        抓取微博评论

        Args:
            url: 微博URL (如 https://weibo.com/2803301701/5009920377302302)
            limit: 最大抓取数量

        Returns:
            评论列表
        """
        # 提取帖子ID
        post_id = self._extract_weibo_id(url)
        if not post_id:
            # 尝试另一种格式
            post_id = self._extract_post_id(url)

        if not post_id:
            print(f"❌ 无法从URL提取微博ID: {url}")
            return []

        print(f"📝 微博ID: {post_id}")
        print(f"📊 正在抓取评论（目标: {limit}条）...")

        # 检测Cookie有效性
        if self.cookie:
            if not self._check_cookie_valid():
                print("   ⚠️ Cookie可能已过期，将继续尝试...")
                print("   💡 如获取评论较少，可使用 --playwright 选项更新Cookie")
        else:
            print("   💡 提示：使用 --playwright 登录微博可获取更多评论")

        comments = []
        max_id = 0  # 第一页不传 max_id
        page_count = 0
        max_pages = 50  # 限制最大页数，防止无限循环

        while len(comments) < limit and page_count < max_pages:
            page_comments, next_max_id = self._fetch_page(post_id, max_id)

            if not page_comments:
                # 如果返回了 next_max_id，可能是临时错误，继续尝试
                if next_max_id > 0:
                    max_id = next_max_id
                    page_count += 1
                    time.sleep(1)
                    continue
                break

            comments.extend(page_comments)
            page_count += 1

            # 显示进度
            print(f"   已获取 {len(comments)} 条评论...")

            # 使用API返回的 next_max_id
            max_id = next_max_id

            # 如果max_id为0，说明没有更多评论了
            if max_id == 0:
                break

            # 请求间隔
            time.sleep(0.5)

        print(f"✅ 共获取 {len(comments)} 条评论")
        return comments[:limit]

    def fetch_comments_with_playwright(self, url: str, limit: int = 100) -> List[Dict]:
        """
        使用Playwright直接抓取页面评论（绕过API限制）

        Args:
            url: 微博URL
            limit: 最大抓取数量

        Returns:
            评论列表
        """
        try:
            from playwright.sync_api import sync_playwright

            print("🌐 正在启动浏览器抓取评论...")
            comments = []

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"
                )

                # 尝试加载保存的Cookie
                saved_cookies = self._load_cookies()
                if saved_cookies:
                    context.add_cookies(saved_cookies)
                    print(f"📋 已加载 {len(saved_cookies)} 个保存的Cookie")
                elif self.cookie:
                    # 解析Cookie字符串
                    cookie_list = []
                    for item in self.cookie.split(';'):
                        if '=' in item:
                            name, value = item.strip().split('=', 1)
                            cookie_list.append({
                                'name': name,
                                'value': value,
                                'domain': '.weibo.cn',
                                'path': '/',
                            })
                    context.add_cookies(cookie_list)

                page = context.new_page()

                # 设置额外的请求头
                page.set_extra_http_headers({
                    'Accept': 'application/json, text/plain, */*',
                    'Referer': 'https://m.weibo.cn/',
                })

                # 访问页面
                page.goto(url, wait_until="networkidle")

                # 等待评论加载
                time.sleep(2)

                # 尝试从页面API获取评论
                post_id = self._extract_weibo_id(url)
                if post_id:
                    api_url = f"https://m.weibo.cn/api/comments/show?id={post_id}&page=1"

                    # 使用page的fetch来请求API（会带上Cookie）
                    response = page.request.get(api_url)

                    if response.status == 200:
                        try:
                            data = response.json()
                            if data.get('ok') == 1:
                                raw_comments = data.get('data', {}).get('data', [])
                                comments = self._parse_comments(raw_comments)

                                # 翻页获取更多评论
                                max_id = 0
                                page_count = 0
                                max_pages = 100  # 增加最大页数限制

                                while len(comments) < limit and page_count < max_pages:
                                    # 从 API 响应中获取下一页的 max_id
                                    comments_data = data.get('data', {})
                                    max_id = comments_data.get('max_id', 0)

                                    # 如果 API 没有返回 max_id，从评论中提取
                                    if max_id == 0 and comments:
                                        max_id = comments[-1].get('id', 0)

                                    if max_id == 0:
                                        print(f"   ✅ 已获取所有可用评论")
                                        break

                                    api_url = f"https://m.weibo.cn/api/comments/show?id={post_id}&max_id={max_id}&max_id_type=0"
                                    response = page.request.get(api_url)

                                    if response.status != 200:
                                        print(f"   ⚠️ 请求失败: status={response.status}")
                                        break

                                    data = response.json()
                                    if data.get('ok') != 1:
                                        print(f"   ⚠️ API返回错误: {data.get('msg', '未知')}")
                                        break

                                    raw_comments = data.get('data', {}).get('data', [])
                                    if not raw_comments:
                                        print(f"   ✅ 没有更多评论了")
                                        break

                                    new_comments = self._parse_comments(raw_comments)
                                    comments.extend(new_comments)
                                    page_count += 1
                                    print(f"   已获取 {len(comments)} 条评论...")

                                    time.sleep(0.3)  # 稍微加快速度
                        except Exception as e:
                            print(f"   ⚠️ API解析失败: {e}")

                browser.close()

            print(f"✅ 共获取 {len(comments)} 条评论")
            return comments[:limit]

        except ImportError:
            print("⚠️ 未安装Playwright")
            print("   安装: pip3 install playwright && playwright install chromium")
            return []
        except Exception as e:
            print(f"⚠️ Playwright抓取失败: {e}")
            return []

    def _extract_weibo_id(self, url: str) -> Optional[str]:
        """从微博URL提取ID"""
        # 匹配多种微博URL格式
        patterns = [
            r'/(\d+)/([a-zA-Z0-9]+)',  # https://weibo.com/123456/xxxxx
            r'weibo\.cn/(\d+)/([a-zA-Z0-9]+)',  # https://weibo.cn/123456/xxxxx
            r'id=([a-zA-Z0-9]+)',  # 包含id参数
        ]

        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                # 返回匹配的最后一组（帖子ID）
                return match.group(match.lastindex)

        return None

    def _fetch_page(self, post_id: str, max_id: int = 0) -> tuple[List[Dict], int]:
        """
        抓取单页评论

        Args:
            post_id: 帖子ID
            max_id: 分页参数

        Returns:
            (评论列表, 下一页的max_id)
        """
        url = f"{self.api_base}/comments/show"
        params = {
            'id': post_id,
        }

        # 第一页使用 page=1，后续使用 max_id 分页
        if max_id > 0:
            params['max_id'] = str(max_id)
            params['max_id_type'] = '0'
        else:
            params['page'] = 1

        # 添加必要的请求头
        headers = {
            'Referer': f'https://m.weibo.cn/detail/{post_id}',
            'X-Requested-With': 'XMLHttpRequest',
        }

        response = self._make_request(url, params=params, headers=headers)

        if not response:
            return [], 0

        try:
            data = response.json()
            if data.get('ok') != 1:
                msg = data.get('msg', '未知错误')
                print(f"   ⚠️ API返回错误: {msg}")
                return [], 0

            comments_data = data.get('data', {})
            raw_comments = comments_data.get('data', [])

            # 从API响应中获取下一页的 max_id
            next_max_id = comments_data.get('max_id', 0)

            # 如果API没有返回 max_id，尝试从评论中提取
            if next_max_id == 0 and raw_comments:
                next_max_id = raw_comments[-1].get('id', 0)

            return self._parse_comments(raw_comments), next_max_id

        except Exception as e:
            print(f"   ⚠️ 解析评论失败: {e}")
            return [], 0

    def _parse_comments(self, raw_comments: list) -> List[Dict]:
        """
        解析评论数据

        Args:
            raw_comments: 原始评论数据

        Returns:
            解析后的评论列表
        """
        comments = []

        for item in raw_comments:
            try:
                # 提取基本信息
                comment_id = item.get('id', '')
                text = item.get('text', '')

                # 清理HTML标签
                text = self._clean_html(text)

                # 提取作者信息
                user = item.get('user', {})
                author = user.get('screen_name', '匿名用户')

                # 点赞数
                likes = item.get('like_counts', 0)

                # 时间
                created_at = item.get('created_at', '')

                # 回复信息
                reply_to_id = item.get('reply_id', '')

                # 如果有子评论，也添加进来
                sub_comments = item.get('comments', [])
                for sub in sub_comments:
                    sub_text = self._clean_html(sub.get('text', ''))
                    sub_user = sub.get('user', {}).get('screen_name', '匿名用户')
                    comments.append({
                        'id': sub.get('id', ''),
                        'content': sub_text,
                        'author': sub_user,
                        'likes': sub.get('like_counts', 0),
                        'time': format_timestamp(sub.get('created_at', 0)),
                        'reply_to': comment_id,
                    })

                comments.append({
                    'id': comment_id,
                    'content': text,
                    'author': author,
                    'likes': likes,
                    'time': format_timestamp(created_at),
                    'reply_to': reply_to_id,
                })

            except Exception as e:
                continue

        return comments

    def _clean_html(self, text: str) -> str:
        """
        清理HTML标签和表情

        Args:
            text: 原文本

        Returns:
            清理后的文本
        """
        import re
        # 移除HTML标签
        text = re.sub(r'<[^>]+>', '', text)
        # 移除微博表情格式 <img ... alt="[微笑]" ...>
        text = re.sub(r'\[([^\]]+)\]', r'\1', text)
        return text.strip()


# 模拟数据，用于测试
def get_mock_comments(count: int = 20) -> List[Dict]:
    """
    生成模拟评论数据

    Args:
        count: 评论数量

    Returns:
        模拟评论列表
    """
    mock_data = [
        {"content": "完全同意！这个观点太准确了", "author": "用户A", "likes": 156, "sentiment": "positive"},
        {"content": "说的太对了，支持支持！", "author": "用户B", "likes": 89, "sentiment": "positive"},
        {"content": "确实如此，深有同感", "author": "用户C", "likes": 67, "sentiment": "positive"},
        {"content": "这个分析很到位", "author": "用户D", "likes": 45, "sentiment": "positive"},
        {"content": "期待后续发展", "author": "用户E", "likes": 34, "sentiment": "positive"},
        {"content": "不太认同这个观点", "author": "用户F", "likes": 23, "sentiment": "negative"},
        {"content": "感觉不是这样吧", "author": "用户G", "likes": 18, "sentiment": "negative"},
        {"content": "有道理，但也有待商榷", "author": "用户H", "likes": 12, "sentiment": "neutral"},
        {"content": "继续关注", "author": "用户I", "likes": 8, "sentiment": "neutral"},
        {"content": "转发微博", "author": "用户J", "likes": 5, "sentiment": "neutral"},
        {"content": "哈哈哈太搞笑了", "author": "用户K", "likes": 78, "sentiment": "positive"},
        {"content": "确实值得思考", "author": "用户L", "likes": 56, "sentiment": "positive"},
        {"content": "反对！这不是事实", "author": "用户M", "likes": 45, "sentiment": "negative"},
        {"content": "理性看待吧", "author": "用户N", "likes": 33, "sentiment": "neutral"},
        {"content": "加油加油！", "author": "用户O", "likes": 28, "sentiment": "positive"},
        {"content": "有点失望", "author": "用户P", "likes": 22, "sentiment": "negative"},
        {"content": "希望能越来越好", "author": "用户Q", "likes": 19, "sentiment": "positive"},
        {"content": "不确定怎么看待", "author": "用户R", "likes": 11, "sentiment": "neutral"},
        {"content": "支持到底！", "author": "用户S", "likes": 67, "sentiment": "positive"},
        {"content": "这个不太好吧", "author": "用户T", "likes": 15, "sentiment": "negative"},
    ]

    from datetime import datetime
    import random

    comments = []
    for i in range(min(count, len(mock_data))):
        data = mock_data[i % len(mock_data)]
        comments.append({
            'id': f'mock_{i}',
            'content': data['content'],
            'author': data['author'],
            'likes': data['likes'] + random.randint(-5, 10),
            'time': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'reply_to': '',
        })

    return comments
