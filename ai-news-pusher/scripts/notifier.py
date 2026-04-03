# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "httpx>=0.25.0",
# ]
# ///
"""
推送模块 - 支持飞书Webhook和本地文件
"""

import os
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any

# 清除代理设置
for var in ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "all_proxy"]:
    os.environ.pop(var, None)
os.environ["no_proxy"] = "*"
os.environ["NO_PROXY"] = "*"

import httpx


class Notifier(ABC):
    """推送器接口"""

    @abstractmethod
    def send(self, message: str | dict[str, Any], content_type: str = "text") -> bool:
        """
        发送消息

        Args:
            message: 消息内容（文本或字典）
            content_type: 内容类型 (text, markdown, json)

        Returns:
            是否发送成功
        """
        pass


class FeishuNotifier(Notifier):
    """飞书Webhook推送"""

    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    def send(self, message: str | dict[str, Any], content_type: str = "text") -> bool:
        """
        发送飞书消息

        Args:
            message: 消息内容
                - str: 文本消息
                - dict: 飞书消息卡片或富文本
            content_type: 内容类型
                - text: 纯文本
                - card: 消息卡片
                - post: 富文本
        """
        if not self.webhook_url:
            print("飞书Webhook未配置")
            return False

        try:
            if isinstance(message, dict):
                # 直接发送字典格式的飞书消息
                payload = message
            elif content_type == "markdown":
                # 飞书不支持直接的Markdown，转换为富文本
                payload = {
                    "msg_type": "post",
                    "content": {
                        "post": {
                            "zh_cn": {
                                "title": "AI Daily",
                                "content": [[{"tag": "text", "text": message}]],
                            }
                        }
                    },
                }
            else:
                # 纯文本消息
                payload = {
                    "msg_type": "text",
                    "content": {"text": message},
                }

            response = httpx.post(
                self.webhook_url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30,
            )
            response.raise_for_status()

            result = response.json()
            if result.get("code") == 0 or result.get("StatusCode") == 0:
                print("✓ 飞书消息发送成功")
                return True
            else:
                print(f"✗ 飞书消息发送失败: {result}")
                return False

        except Exception as e:
            print(f"✗ 飞书消息发送异常: {e}")
            return False

    def send_test(self) -> bool:
        """发送测试消息"""
        return self.send("🔔 AI资讯推送工具测试消息")


class LocalNotifier(Notifier):
    """本地文件推送（用于调试或备份）"""

    def __init__(self, output_dir: Path | None = None):
        self.output_dir = output_dir or Path(__file__).parent.parent / "output"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def send(self, message: str | dict[str, Any], content_type: str = "text") -> bool:
        """写入本地文件"""
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            ext = "md" if content_type in ["markdown", "md"] else "txt"
            filename = f"ai-daily-{today}.{ext}"
            filepath = self.output_dir / filename

            content = message if isinstance(message, str) else str(message)

            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)

            print(f"✓ 本地文件写入成功: {filepath}")
            return True

        except Exception as e:
            print(f"✗ 本地文件写入失败: {e}")
            return False


class ConsoleNotifier(Notifier):
    """控制台输出（用于预览）"""

    def send(self, message: str | dict[str, Any], content_type: str = "text") -> bool:
        """打印到控制台"""
        print("\n" + "=" * 60)
        print("预览输出：")
        print("=" * 60)

        if isinstance(message, dict):
            import json

            print(json.dumps(message, indent=2, ensure_ascii=False))
        else:
            print(message)

        print("=" * 60 + "\n")
        return True


def create_notifier(notifier_type: str, **kwargs) -> Notifier:
    """
    创建推送器

    Args:
        notifier_type: 类型 (feishu, local, console)
        **kwargs: 额外参数
            - feishu: webhook_url
            - local: output_dir
    """
    if notifier_type == "feishu":
        webhook_url = kwargs.get("webhook_url", "")
        if not webhook_url:
            raise ValueError("飞书推送需要提供 webhook_url")
        return FeishuNotifier(webhook_url)
    elif notifier_type == "local":
        output_dir = kwargs.get("output_dir")
        return LocalNotifier(Path(output_dir) if output_dir else None)
    elif notifier_type == "console":
        return ConsoleNotifier()
    else:
        raise ValueError(f"未知的推送类型: {notifier_type}")


if __name__ == "__main__":
    # 测试
    import sys

    # 测试控制台输出
    console = ConsoleNotifier()
    console.send("测试消息")

    # 测试本地文件
    local = LocalNotifier()
    local.send("# 测试标题\n\n测试内容", content_type="markdown")

    # 测试飞书（需要配置webhook）
    if len(sys.argv) > 1:
        webhook_url = sys.argv[1]
        print(f"\n测试飞书推送: {webhook_url[:30]}...")
        feishu = FeishuNotifier(webhook_url)
        feishu.send_test()
