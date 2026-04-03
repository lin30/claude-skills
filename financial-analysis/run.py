#!/usr/bin/env python3
"""
财务分析技能入口
当通过 Skill 工具调用时执行此文件
"""

import sys
import os

# 添加 src 到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from analyze import main as analyze_main

if __name__ == "__main__":
    # 如果有参数，使用第一个参数作为股票名称
    stock_name = sys.argv[1] if len(sys.argv) > 1 else None

    if stock_name:
        # 直接调用分析逻辑
        analyze_main(stock_name)
    else:
        # 显示帮助
        print("财务分析技能 - 基于张新民教授'八看'分析框架")
        print("用法: python run.py <股票名称或代码>")
