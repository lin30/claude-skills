#!/bin/bash
# 卸载定时任务

set -e

PLIST_NAME="com.claude.ai-news-pusher"
PLIST_PATH="$HOME/Library/LaunchAgents/$PLIST_NAME.plist"

if [ ! -f "$PLIST_PATH" ]; then
    echo "定时任务未安装"
    exit 0
fi

# 停止并卸载
launchctl stop "$PLIST_NAME" 2>/dev/null || true
launchctl unload "$PLIST_PATH" 2>/dev/null || true

# 删除plist文件
rm -f "$PLIST_PATH"

echo "✓ 定时任务已卸载"
