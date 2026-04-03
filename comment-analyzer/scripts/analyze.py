#!/usr/bin/env python3
"""
微博评论分析主入口
"""

import os
import sys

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

from pathlib import Path
from datetime import datetime
import webbrowser

# 添加scripts目录到Python路径
SCRIPT_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR))

from fetchers import WeiboFetcher
from fetchers.weibo_fetcher import get_mock_comments
from analyzers import LLMSentimentAnalyzer, extract_keywords
from html_generator import generate_html_report
from utils import load_config, get_output_dir


def main():
    """主函数"""
    # 获取URL参数
    if len(sys.argv) < 2:
        print("使用方法: python analyze.py <微博URL> [选项]")
        print()
        print("选项:")
        print("  --mock, -m        使用模拟数据")
        print("  --playwright, -b  使用浏览器获取Cookie")
        print("  --browser         直接使用浏览器抓取")
        print()
        print("示例:")
        print("  python analyze.py https://weibo.com/2803301701/5009920377302302")
        print("  python analyze.py https://weibo.com/xxx --playwright  # 首次使用，获取Cookie")
        print("  python analyze.py https://weibo.com/xxx --browser     # 直接用浏览器抓取")
        sys.exit(1)

    url = sys.argv[1]

    # 解析选项
    use_mock = '--mock' in sys.argv or '-m' in sys.argv
    use_playwright = '--playwright' in sys.argv or '-b' in sys.argv
    use_browser = '--browser' in sys.argv

    # 获取评论数量限制（默认1000，可以指定 --limit=500）
    limit = 1000  # 默认获取更多评论
    for arg in sys.argv:
        if arg.startswith('--limit='):
            try:
                limit = int(arg.split('=')[1])
            except:
                pass

    print("=" * 60)
    print("微博评论分析")
    print("=" * 60)
    print(f"📍 URL: {url}")
    print(f"📊 目标评论数: {limit}条")
    print()

    # 步骤1: 抓取评论
    print("📊 正在抓取评论...")

    if use_mock:
        print("   [模拟数据模式]")
        comments = get_mock_comments(50)
        print(f"✅ 已获取 {len(comments)} 条模拟评论")
    elif use_browser:
        # 使用Playwright直接抓取
        fetcher = WeiboFetcher()
        comments = fetcher.fetch_comments_with_playwright(url, limit=100)
        if not comments or len(comments) < 10:
            print("⚠️ 浏览器抓取失败，尝试使用模拟数据...")
            comments = get_mock_comments(30)
    else:
        # 使用API抓取
        config = load_config()
        cookie = config.get('weibo', {}).get('cookie', '')

        # 检查是否有保存的Cookie
        if not cookie and not use_playwright:
            skill_dir = Path(__file__).parent.parent
            cookie_file = skill_dir / "weibo_cookies.json"
            if cookie_file.exists():
                print("   📋 发现保存的Cookie")
                # 加载并格式化Cookie
                import json
                with open(cookie_file, 'r') as f:
                    saved_cookies = json.load(f)
                cookie = '; '.join([f"{c['name']}={c['value']}" for c in saved_cookies])

        fetcher = WeiboFetcher(cookie=cookie, use_playwright=use_playwright)
        comments = fetcher.fetch_comments(url, limit=limit)

        if not comments or len(comments) < 10:
            print("⚠️ API抓取失败，尝试使用浏览器模式...")
            fetcher = WeiboFetcher()
            comments = fetcher.fetch_comments_with_playwright(url, limit=limit)
            if not comments or len(comments) < 10:
                print("⚠️ 浏览器模式也失败，使用模拟数据演示...")
                comments = get_mock_comments(30)

    if not comments:
        print("❌ 没有可分析的评论")
        sys.exit(1)

    print()

    # 步骤2: 情感分析
    print("🤖 正在进行AI情感分析...")
    analyzer = LLMSentimentAnalyzer()
    comments_text = [c['content'] for c in comments]

    try:
        # 批量分析
        analysis_results = analyzer.analyze_batch(comments_text, batch_size=10)

        # 合并结果
        for i, comment in enumerate(comments):
            if i < len(analysis_results):
                result = analysis_results[i]
                comment['sentiment'] = result.get('sentiment', '中性')
                comment['score'] = result.get('score', 50)
                comment['topics'] = result.get('topics', [])

        print(f"✅ 情感分析完成")

    except Exception as e:
        print(f"⚠️ AI分析失败: {e}")
        print("   使用基础规则分析...")
        # 简单的情感分析
        for comment in comments:
            text = comment['content']
            positive_words = ['好', '棒', '支持', '赞', '优秀', '喜欢', '爱', '期待']
            negative_words = ['差', '不好', '反对', '失望', '烂', '讨厌']
            pos_count = sum(1 for w in positive_words if w in text)
            neg_count = sum(1 for w in negative_words if w in text)

            if pos_count > neg_count:
                comment['sentiment'] = '正面'
                comment['score'] = min(50 + pos_count * 10, 100)
            elif neg_count > pos_count:
                comment['sentiment'] = '负面'
                comment['score'] = max(50 - neg_count * 10, 0)
            else:
                comment['sentiment'] = '中性'
                comment['score'] = 50
            comment['topics'] = []

    print()

    # 步骤3: 关键词提取
    print("🔤 正在提取关键词...")
    keywords = extract_keywords(comments_text, topk=50)
    print(f"✅ 提取了 {len(keywords)} 个关键词")
    print()

    # 步骤4: AI摘要
    print("📝 正在生成AI分析摘要...")
    try:
        ai_summary = analyzer.generate_summary(comments)
        print("✅ AI摘要生成完成")
    except Exception as e:
        print(f"⚠️ AI摘要生成失败: {e}")
        ai_summary = "<p>分析摘要生成失败，请检查API配置。</p>"

    print()

    # 步骤5: 生成HTML报告
    print("📄 正在生成HTML报告...")
    output_path = generate_html_report(
        comments_data=comments,
        source_url=url,
        keywords=keywords,
        ai_summary=ai_summary
    )
    print(f"✅ 报告已保存: {output_path}")
    print()

    # 自动打开浏览器
    config = load_config()
    auto_open = config.get('output', {}).get('auto_open', True)
    if auto_open:
        print("🌐 正在打开浏览器...")
        webbrowser.open(f'file://{output_path}')

    print()
    print("=" * 60)
    print("分析完成！")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
