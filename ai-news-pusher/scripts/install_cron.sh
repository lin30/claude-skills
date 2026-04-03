#!/bin/bash
# 安装定时任务 - macOS launchd
# 每天早上8点执行

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
MAIN_SCRIPT="$SCRIPT_DIR/main.py"
PLIST_NAME="com.claude.ai-news-pusher"
PLIST_PATH="$HOME/Library/LaunchAgents/$PLIST_NAME.plist"

# 检查uv是否安装
if ! command -v uv &> /dev/null; then
    echo "错误: uv 未安装，请先安装 uv"
    echo "安装命令: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# 获取uv的完整路径
UV_PATH="$(which uv)"

# 创建launchd plist文件
cat > "$PLIST_PATH" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>$PLIST_NAME</string>
    <key>ProgramArguments</key>
    <array>
        <string>$UV_PATH</string>
        <string>run</string>
        <string>--directory</string>
        <string>$PROJECT_DIR</string>
        <string>$MAIN_SCRIPT</string>
    </array>
    <key>WorkingDirectory</key>
    <string>$PROJECT_DIR</string>
    <key>StandardOutPath</key>
    <string>$PROJECT_DIR/logs/stdout.log</string>
    <key>StandardErrorPath</key>
    <string>$PROJECT_DIR/logs/stderr.log</string>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>8</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    <key>RunAtLoad</key>
    <false/>
</dict>
</plist>
EOF

# 创建日志目录
mkdir -p "$PROJECT_DIR/logs"

# 加载launchd任务
launchctl load "$PLIST_PATH" 2>/dev/null || {
    echo "提示: 任务可能已经加载，尝试先卸载..."
    launchctl unload "$PLIST_PATH" 2>/dev/null || true
    launchctl load "$PLIST_PATH"
}

echo "✓ 定时任务安装成功"
echo "  - 配置文件: $PLIST_PATH"
echo "  - 执行时间: 每天早上 8:00"
echo "  - 日志目录: $PROJECT_DIR/logs/"
echo ""
echo "管理命令:"
echo "  查看状态: launchctl list $PLIST_NAME"
echo "  立即执行: launchctl start $PLIST_NAME"
echo "  停止任务: launchctl stop $PLIST_NAME"
echo "  卸载任务: $SCRIPT_DIR/uninstall_cron.sh"
