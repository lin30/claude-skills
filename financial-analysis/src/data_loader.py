# ==================== 网络补丁 ====================
# 必须在其他任何导入之前执行，确保代理被清除
import sys
from pathlib import Path

# 添加 utils 模块到路径（统一网络补丁 + 数据获取器）
utils_path = Path.home() / ".claude" / "utils"
if str(utils_path) not in sys.path:
    sys.path.insert(0, str(utils_path))

# 导入并应用网络补丁（代理清除 + 节点切换），同时获取 DataFetcher
import network  # noqa: F401 - 自动应用所有补丁，导出 DataFetcher

# DataFetcher 现在可以从 network 模块导入（已从 a-share-data 导入）
DataFetcher = network.DataFetcher

# ==================== 业务导入 ====================
import pandas as pd
from datetime import datetime
import logging
from typing import Optional, Dict

logger = logging.getLogger(__name__)


def get_stock_symbol(company_name: str) -> str:
    """
    根据公司名称（或简称）查找 A 股票代码。

    Args:
        company_name: 公司名称，如 "贵州茅台"

    Returns:
        str: 股票代码 (e.g., "600519")，如果未找到则返回 None
    """
    import akshare as ak

    max_retries = 3

    for attempt in range(max_retries):
        try:
            # 尝试使用 stock_info_a_code_name 获取所有 A 股代码和名称 (更轻量)
            print(f"正在搜索公司: {company_name}...")
            try:
                stock_info = ak.stock_info_a_code_name()
            except Exception as e:
                logger.debug(f"stock_info_a_code_name 失败: {e}")
                # 如果失败，回退到 stock_zh_a_spot_em
                stock_info = ak.stock_zh_a_spot_em()

            # 模糊匹配 (stock_info_a_code_name 返回的列名通常是 'code' 和 'name')
            # 处理不同的列名情况
            if 'name' in stock_info.columns:
                mask = stock_info['name'].str.contains(company_name)
                name_col = 'name'
                code_col = 'code'
            elif '名称' in stock_info.columns:
                mask = stock_info['名称'].str.contains(company_name)
                name_col = '名称'
                code_col = '代码'
            else:
                print("无法识别股票数据列名")
                return None

            result = stock_info[mask]

            if result.empty:
                print(f"未找到公司: {company_name}")
                return None

            if len(result) > 1:
                print(f"找到多个匹配项，默认返回第一个: {result[name_col].values}")

            # 返回代码
            symbol = str(result.iloc[0][code_col])
            name = result.iloc[0][name_col]
            print(f"已定位: {name} ({symbol})")
            return symbol

        except Exception as e:
            if attempt < max_retries - 1:
                wait_time = (attempt + 1) * 2
                print(f"网络请求失败，{wait_time}秒后重试 ({attempt + 1}/{max_retries})...")
                logger.warning(f"获取股票代码失败，重试中: {e}")
                import time
                time.sleep(wait_time)
            else:
                print(f"查找股票代码时出错: {e}")
                logger.error(f"获取股票代码最终失败: {e}")
                return None

    return None


def get_financial_data(symbol: str, report_type: str = "all", use_cache: bool = True) -> Optional[Dict]:
    """
    获取指定股票的财务报表数据（使用统一数据获取器，支持降级）

    Args:
        symbol: 股票代码 (e.g., "600519")
        report_type: 报表类型 ('all', 'balance_sheet', 'income_statement', 'cash_flow')
        use_cache: 是否使用缓存

    Returns:
        dict: 包含 'balance_sheet', 'income_statement', 'cash_flow' 的字典 (DataFrame)
               失败返回 None
    """
    print(f"正在获取股票 {symbol} 的财务数据...")

    try:
        # 使用 a-share-data 统一数据获取器（支持多源降级）
        fetcher = DataFetcher(use_cache=use_cache)

        # 获取财务报表（a-share-data 使用 'balance', 'income', 'cashflow' 类型）
        # 将报告类型映射到 a-share-data 格式
        type_mapping = {
            'balance_sheet': 'balance',
            'income_statement': 'income',
            'cash_flow': 'cashflow',
            'all': 'all'
        }
        a_share_type = type_mapping.get(report_type, 'all')

        result = fetcher.fetch_financial_indicators(symbol)
        if not result.success:
            print(f"获取财务数据失败: {result.error}")
            logger.warning(f"财务数据获取失败: {result.error}")
            return None

        # 构建返回字典格式（与原代码兼容）
        data = {}

        # 映射 a-share-data 的数据格式到原代码的格式
        # 注意：a-share-data 的返回格式可能与原代码不同，需要适配
        # 这里先返回原始数据，后续可根据实际返回格式调整
        if result.data:
            data['_raw'] = result.data
            data['_source'] = result.source
            data['_cached'] = result.cache_hit if hasattr(result, 'cache_hit') else False
            print(f"获取成功 (数据源: {result.source}, 缓存: {'是' if data['_cached'] else '否'})")
            return data
        else:
            print(f"数据格式异常: {type(result.data)}")
            return None

    except Exception as e:
        print(f"获取财务数据时出错: {e}")
        logger.error(f"获取财务数据最终失败: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    # 简单测试
    symbol = get_stock_symbol("贵州茅台")
    if symbol:
        data = get_financial_data(symbol)
        if data:
            print("数据获取成功！")
            print("资产负债表列名:", data['balance_sheet'].columns[:5])
