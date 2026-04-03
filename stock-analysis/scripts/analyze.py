#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票综合分析 - 同时调用财务分析和技术分析

用法:
    uv run scripts/analyze.py 贵州茅台
    uv run scripts/analyze.py 600519
"""

# /// script
# requires-python = ">=3.11"
# dependencies = [
# ]
# ///

import sys
import os
import subprocess
from pathlib import Path
from datetime import datetime


def get_skill_path(skill_name: str) -> Path:
    """
    获取 Skill 路径，支持多种环境

    优先级:
    1. 环境变量 CLAUDE_SKILLS_ROOT
    2. 相对于本脚本的 skills 目录
    3. 用户主目录下的 .claude/skills
    """
    # 1. 检查环境变量
    if env_root := os.getenv("CLAUDE_SKILLS_ROOT"):
        root = Path(env_root)
    # 2. 相对于脚本目录
    elif script_dir := Path(__file__).parent.parent.parent:
        root = script_dir
    # 3. 用户主目录
    else:
        root = Path.home() / ".claude" / "skills"

    skill_path = root / skill_name
    if not skill_path.exists():
        raise FileNotFoundError(f"Skill not found: {skill_path}")
    return skill_path


def run_analysis(script_path: Path, stock_name: str, timeout: int = 120) -> tuple[str, bool]:
    """
    运行分析脚本

    Args:
        script_path: 脚本路径
        stock_name: 股票名称/代码
        timeout: 超时时间（秒）

    Returns:
        (输出内容, 是否成功)
    """
    try:
        result = subprocess.run(
            ["uv", "run", str(script_path), stock_name],
            capture_output=True,
            text=True,
            timeout=timeout
        )
        if result.returncode == 0:
            return result.stdout, True
        else:
            error_msg = result.stderr or "未知错误"
            return f"⚠️ 分析失败: {error_msg}", False
    except subprocess.TimeoutExpired:
        return "⚠️ 分析超时（网络问题或数据过大）", False
    except FileNotFoundError:
        return "⚠️ 未找到 uv 命令，请先安装 uv", False
    except Exception as e:
        return f"⚠️ 执行异常: {e}", False


def generate_summary(stock_name: str, financial_ok: bool, technical_ok: bool) -> str:
    """生成综合建议摘要"""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    status_icons = {
        "financial": "✅" if financial_ok else "❌",
        "technical": "✅" if technical_ok else "❌"
    }

    summary = f"""
{'=' * 60}
📊 {stock_name} 综合分析摘要
{'=' * 60}

## 分析完成时间
{timestamp}

## 分析维度
{status_icons['financial']} 财务分析：基于张新民"八看"框架
{status_icons['technical']} 技术分析：基于威科夫量价理论

## 综合建议
"""

    if financial_ok and technical_ok:
        summary += """
✅ 两个维度分析均成功完成

**投资决策时请综合考虑：**
1. **基本面优先**: 财务健康是长期投资的基础
2. **技术面择时**: 选择合适的买卖时机
3. **风险控制**: 单只股票仓位不超过 20%
4. **趋势为王**: 顺势而为，不逆势操作

**详细分析请查看上方报告**
"""
    else:
        missing = []
        if not financial_ok:
            missing.append("财务分析")
        if not technical_ok:
            missing.append("技术分析")

        summary += f"""
⚠️ 部分分析失败: {', '.join(missing)}

**可能原因：**
- 股票代码/名称输入错误
- 网络连接问题
- 数据源暂时不可用

**建议：**
1. 确认股票代码/名称是否正确
2. 检查网络连接
3. 稍后重试

**可用的分析结果已显示在上方**
"""

    summary += f"\n{'=' * 60}\n"
    return summary


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("用法: uv run scripts/analyze.py <股票名称或代码>")
        print("示例: uv run scripts/analyze.py 贵州茅台")
        print("      uv run scripts/analyze.py 600519")
        sys.exit(1)

    stock_name = sys.argv[1]

    print(f"\n🔍 开始综合分析: {stock_name}")
    print(f"⏰ 开始时间: {datetime.now().strftime('%H:%M:%S')}")

    # 获取脚本路径
    try:
        financial_root = get_skill_path("financial-analysis")
        technical_root = get_skill_path("technical-analysis")
        financial_script = financial_root / "scripts" / "analyze.py"
        technical_script = technical_root / "scripts" / "analyze.py"
    except FileNotFoundError as e:
        print(f"❌ {e}")
        sys.exit(1)

    # 运行财务分析
    print("\n" + "=" * 60)
    print("📊 财务分析（张新民八看）")
    print("=" * 60)
    financial_output, financial_ok = run_analysis(financial_script, stock_name, timeout=120)
    print(financial_output)

    # 运行技术分析
    print("\n" + "=" * 60)
    print("📈 技术分析（威科夫量价）")
    print("=" * 60)
    technical_output, technical_ok = run_analysis(technical_script, stock_name, timeout=60)
    print(technical_output)

    # 生成综合摘要
    summary = generate_summary(stock_name, financial_ok, technical_ok)
    print(summary)

    # 返回码
    sys.exit(0 if (financial_ok and technical_ok) else 1)


if __name__ == "__main__":
    main()
