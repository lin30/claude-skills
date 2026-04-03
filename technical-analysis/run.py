#!/usr/bin/env python3
"""
技术面分析技能入口
当通过 Skill 工具调用时执行此文件
"""

import sys
import os

# 添加 scripts 到路径
scripts_dir = os.path.join(os.path.dirname(__file__), 'scripts')
sys.path.insert(0, scripts_dir)

from analyze import main as analyze_main

if __name__ == "__main__":
    # 如果有参数，使用第一个参数作为股票代码
    stock_code = sys.argv[1] if len(sys.argv) > 1 else None

    if stock_code:
        # 直接调用分析逻辑
        analyze_main(stock_code)
    else:
        # 显示帮助
        print("技术面分析技能 - 基于威科夫量价理论")
        print("用法: python run.py <股票代码>")
