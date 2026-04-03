#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "akshare",
#     "pandas",
#     "numpy",
# ]
# ///

"""
股票技术面分析脚本
基于威科夫量价理论，综合多个技术指标进行分析
"""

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

# ==================== 导入其他模块 ====================
import argparse
import json
from datetime import datetime
from typing import Dict, Optional

import akshare as ak
import pandas as pd
import numpy as np


# ==================== 工具函数 ====================

def is_hk_code(code: str) -> bool:
    """判断是否为港股代码"""
    # 支持格式：1024.HK, 01024, HK01024
    return '.HK' in code.upper() or (code.isdigit() and len(code) == 5)


def normalize_hk_code(code: str) -> str:
    """标准化港股代码为5位数字"""
    code = code.upper().replace('.HK', '').replace('HK', '')
    # 补齐5位
    return code.zfill(5)


def get_stock_symbol(name: str) -> tuple[Optional[str], str]:
    """
    根据公司名称或代码获取股票代码和市场类型

    Args:
        name: 公司名称或代码

    Returns:
        (股票代码, 市场类型) 如 ('600519', 'CN') 或 ('01024', 'HK')
    """
    import time

    def retry_request(func, max_retries=3, delay=2):
        """重试机制"""
        for attempt in range(max_retries):
            try:
                return func()
            except Exception as e:
                if attempt < max_retries - 1:
                    print(f"⚠️ 连接中断，{delay}秒后重试 ({attempt + 1}/{max_retries})...")
                    time.sleep(delay)
                else:
                    raise e
        return None

    try:
        # 检查是否为港股代码
        if is_hk_code(name):
            return normalize_hk_code(name), 'HK'

        # 如果输入是6位数字，直接作为A股代码
        if name.isdigit() and len(name) == 6:
            return name, 'CN'

        # 尝试港股名称查询
        try:
            def get_hk_data():
                # 使用更轻量的接口获取港股代码列表
                try:
                    hk_spot = ak.stock_hk_spot_em()
                except:
                    # 如果实时行情失败，尝试使用其他接口
                    return None, None

                result = hk_spot[hk_spot['名称'] == name]
                if not result.empty:
                    code = result.iloc[0]['代码']
                    return normalize_hk_code(code), 'HK'

                # 模糊匹配
                result = hk_spot[hk_spot['名称'].str.contains(name, na=False)]
                if not result.empty:
                    code = result.iloc[0]['代码']
                    return normalize_hk_code(code), 'HK'
                return None, None

            hk_result = retry_request(get_hk_data)
            if hk_result[0] is not None:
                return hk_result
        except:
            pass

        # A股名称查询
        def get_a_data():
            # 优先使用更轻量的 stock_info_a_code_name 接口
            try:
                stock_info = ak.stock_info_a_code_name()
                # 这个接口返回的列名是 'code' 和 'name'
                if 'name' in stock_info.columns:
                    # 精确匹配
                    result = stock_info[stock_info['name'] == name]
                    if not result.empty:
                        return result.iloc[0]['code'], 'CN'
                    # 模糊匹配
                    result = stock_info[stock_info['name'].str.contains(name, na=False)]
                    if not result.empty:
                        return result.iloc[0]['code'], 'CN'
            except:
                # 如果失败，回退到 stock_zh_a_spot_em
                stock_info = ak.stock_zh_a_spot_em()
                result = stock_info[stock_info['名称'] == name]
                if not result.empty:
                    return result.iloc[0]['代码'], 'CN'
                # 模糊匹配
                result = stock_info[stock_info['名称'].str.contains(name, na=False)]
                if not result.empty:
                    return result.iloc[0]['代码'], 'CN'
            return None, None

        a_result = retry_request(get_a_data)
        if a_result[0] is not None:
            return a_result

        return None, 'UNKNOWN'
    except Exception as e:
        print(f"❌ 获取股票代码失败: {e}")
        return None, 'ERROR'


def get_stock_data(symbol: str, market: str = 'CN', period: int = 120) -> Optional[pd.DataFrame]:
    """
    获取股票历史数据（支持A股和港股）- 使用降级机制

    Args:
        symbol: 股票代码
        market: 市场类型 ('CN'=A股, 'HK'=港股)
        period: 获取天数（默认120个交易日）

    Returns:
        包含OHLCV数据的DataFrame，失败返回None
    """
    try:
        # 使用 a-share-data 统一数据获取器（支持多源降级）
        fetcher = DataFetcher(cache_dir=None, cache_ttl_hours=24)

        # 获取股票历史数据
        # a-share-data 使用 history 方法获取K线数据
        result = fetcher.fetch_history(
            symbol=symbol,
            period='daily',
            start_date=None,
            end_date=None
        )

        if not result.success or not result.data:
            print(f"❌ 数据获取失败: {result.errors if result.errors else '未知错误'}")
            return None

        # a-share-data 返回列表格式
        # 需要转换为DataFrame
        data_list = result.data if isinstance(result.data, list) else []
        if not data_list:
            print(f"❌ 返回空数据")
            return None

        df = pd.DataFrame(data_list)

        if df.empty:
            print(f"❌ 返回空数据")
            return None

        print(f"✅ 数据获取成功 (数据源: {result.meta.get('source', '未知')}, 缓存: {'是' if result.meta.get('cache_hit', False) else '否'})")

        # 标准化列名为英文（a-share-data 格式可能不同）
        # 需要根据实际返回的字段进行调整
        # 这里先打印列名进行调试
        print(f"📋 数据列: {df.columns.tolist()}")

        # 根据实际列名进行标准化
        column_map = {}
        for col in df.columns:
            col_lower = col.lower()
            if '日期' in col or 'date' in col_lower:
                column_map[col] = 'date'
            elif '开盘' in col or 'open' in col_lower:
                column_map[col] = 'open'
            elif '收盘' in col or 'close' in col_lower:
                column_map[col] = 'close'
            elif '最高' in col or 'high' in col_lower:
                column_map[col] = 'high'
            elif '最低' in col or 'low' in col_lower:
                column_map[col] = 'low'
            elif '成交量' in col or 'volume' in col_lower:
                column_map[col] = 'volume'
            elif '成交额' in col or 'amount' in col_lower:
                column_map[col] = 'amount'
            elif '振幅' in col or 'amplitude' in col_lower:
                column_map[col] = 'amplitude'
            elif '涨跌幅' in col or 'pct_change' in col_lower:
                column_map[col] = 'pct_change'
            elif '涨跌额' in col or 'change' in col_lower:
                column_map[col] = 'change'
            elif '换手率' in col or 'turnover' in col_lower:
                column_map[col] = 'turnover'
            elif '股票代码' in col or 'code' in col_lower:
                column_map[col] = 'code'

        if column_map:
            df = df.rename(columns=column_map)

        # 确保日期列存在
        if 'date' not in df.columns:
            # 尝试查找可能的日期列
            date_col = None
            for col in df.columns:
                if any(keyword in col.lower() for keyword in ['date', '日期', 'time', '时间']):
                    date_col = col
                    break
            if date_col:
                df.rename(columns={date_col: 'date'}, inplace=True)
            else:
                print(f"⚠️ 数据格式异常，缺少日期列，当前列: {df.columns.tolist()}")
                return None

        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        df = df.tail(period).reset_index(drop=True)

        print(f"✅ 数据获取成功: {len(df)}条记录")
        return df

    except ImportError:
        print(f"❌ akshare 未安装，请运行: pip install akshare")
        return None
    except Exception as e:
        print(f"❌ 数据获取失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def calculate_indicators(df: pd.DataFrame) -> Dict:
    """
    计算技术指标

    Args:
        df: 包含OHLCV的DataFrame

    Returns:
        包含所有技术指标的字典
    """
    close = df['close'].values
    high = df['high'].values
    low = df['low'].values
    volume = df['volume'].values

    # MA20
    ma20 = pd.Series(close).rolling(20).mean()

    # MACD
    ema12 = pd.Series(close).ewm(span=12, adjust=False).mean()
    ema26 = pd.Series(close).ewm(span=26, adjust=False).mean()
    dif = ema12 - ema26
    dea = dif.ewm(span=9, adjust=False).mean()
    macd = (dif - dea) * 2

    # RSI (14周期)
    delta = pd.Series(close).diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = gain.rolling(14).mean()
    avg_loss = loss.rolling(14).mean()
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))

    # 布林带 (20周期, 2倍标准差)
    sma20 = pd.Series(close).rolling(20).mean()
    std20 = pd.Series(close).rolling(20).std()
    upper = sma20 + 2 * std20
    lower = sma20 - 2 * std20

    # 成交量均线 (5日、20日)
    vol_ma5 = pd.Series(volume).rolling(5).mean()
    vol_ma20 = pd.Series(volume).rolling(20).mean()

    return {
        'ma20': ma20,
        'dif': dif,
        'dea': dea,
        'macd': macd,
        'rsi': rsi,
        'upper': upper,
        'lower': lower,
        'sma20': sma20,
        'vol_ma5': vol_ma5,
        'vol_ma20': vol_ma20,
    }


# ==================== 威科夫分析引擎 ====================

def wyckoff_supply_demand(df: pd.DataFrame, indicators: Dict) -> Dict:
    """
    威科夫供需分析

    判断当前市场供需状态
    """
    latest = df.iloc[-1]
    prev = df.iloc[-2]

    price_change = (latest['close'] - prev['close']) / prev['close']
    vol_change = (latest['volume'] - prev['volume']) / prev['volume'] if prev['volume'] > 0 else 0

    # 供需判断逻辑
    if price_change > 0.02 and vol_change > 0.2:
        status = "强势需求"
        desc = "放量上涨，买盘积极，需求强劲"
    elif price_change > 0.01 and vol_change > 0:
        status = "温和需求"
        desc = "量价齐升，买盘温和"
    elif price_change > 0 and vol_change < -0.2:
        status = "量价背离（需求不足）"
        desc = "价涨量缩，买盘不足，需警惕"
    elif price_change < -0.02 and vol_change > 0.3:
        status = "恐慌性抛售"
        desc = "放量下跌，恐慌盘涌出"
    elif price_change < -0.01 and vol_change > 0:
        status = "供应占优"
        desc = "放量下跌，卖压沉重"
    elif price_change < 0 and vol_change < -0.3:
        status = "抛压衰竭"
        desc = "缩量下跌，卖盘枯竭，可能接近底部"
    else:
        status = "多空平衡"
        desc = "震荡整理，多空双方力量均衡"

    return {
        'status': status,
        'description': desc,
        'price_change': f"{price_change*100:.2f}%",
        'vol_change': f"{vol_change*100:.2f}%"
    }


def wyckoff_effort_result(df: pd.DataFrame, indicators: Dict) -> Dict:
    """
    威科夫努力vs结果分析

    检测量价背离情况
    """
    # 取最近5天数据
    recent = df.tail(5)

    price_high = recent['close'].max()
    price_low = recent['close'].min()
    price_change = (recent.iloc[-1]['close'] - recent.iloc[0]['close']) / recent.iloc[0]['close']

    # 成交量趋势
    vol_avg_first = recent.head(2)['volume'].mean()
    vol_avg_last = recent.tail(2)['volume'].mean()
    vol_trend = (vol_avg_last - vol_avg_first) / vol_avg_first if vol_avg_first > 0 else 0

    # 努力vs结果判断
    if abs(price_change) < 0.01 and vol_trend > 0.3:
        status = "努力无结果（警示）"
        desc = "成交量放大但价格变动不大，可能是主力在出货或吸筹，需关注后续方向选择"
    elif price_change > 0.02 and vol_trend > 0.2:
        status = "努力有结果（上涨）"
        desc = "放量上涨，买盘转化有效，趋势健康"
    elif price_change < -0.02 and vol_trend > 0.2:
        status = "努力有结果（下跌）"
        desc = "放量下跌，抛压有效，下跌趋势确立"
    elif price_change > 0.02 and vol_trend < -0.2:
        status = "无量上涨（警惕）"
        desc = "缩量上涨，买盘不足，上涨难以持续"
    elif price_change < -0.02 and vol_trend < -0.2:
        status = "无量下跌（关注）"
        desc = "缩量下跌，抛压衰竭，可能接近底部"
    else:
        status = "正常配合"
        desc = "量价配合正常"

    return {
        'status': status,
        'description': desc
    }


def wyckoff_trend_position(df: pd.DataFrame, indicators: Dict) -> Dict:
    """
    趋势位置分析（基于MA20）
    """
    latest = df.iloc[-1]
    ma20 = indicators['ma20'].iloc[-1]

    # 股价与MA20的距离
    distance = (latest['close'] - ma20) / ma20 * 100

    # MA20方向
    ma20_prev = indicators['ma20'].iloc[-2]
    ma20_trend = (ma20 - ma20_prev) / ma20_prev * 100

    if latest['close'] > ma20 and ma20_trend > 0:
        status = "上升趋势中"
        desc = f"股价位于MA20上方（+{distance:.2f}%），MA20向上，处于上升趋势"
    elif latest['close'] > ma20 and ma20_trend < 0:
        status = "反弹中"
        desc = f"股价位于MA20上方（+{distance:.2f}%），但MA20向下，可能只是反弹"
    elif latest['close'] < ma20 and ma20_trend < 0:
        status = "下降趋势中"
        desc = f"股价位于MA20下方（{distance:.2f}%），MA20向下，处于下降趋势"
    else:
        status = "底部整理"
        desc = f"股价位于MA20下方（{distance:.2f}%），但MA20走平，可能在底部蓄势"

    return {
        'status': status,
        'description': desc,
        'distance': f"{distance:.2f}%",
        'ma20_trend': f"{ma20_trend:.2f}%"
    }


def detect_smart_money(df: pd.DataFrame, indicators: Dict) -> Dict:
    """
    识别主力资金动向
    """
    # 计算平均成交量
    vol_avg = df['volume'].mean()
    vol_std = df['volume'].std()
    vol_latest = df.iloc[-1]['volume']

    # 异常放量判断（超过均值+2倍标准差）
    is_unusual_vol = vol_latest > (vol_avg + 2 * vol_std)

    # 最近3天累计涨跌幅
    recent_3_change = (df.iloc[-1]['close'] - df.iloc[-4]['close']) / df.iloc[-4]['close'] if len(df) >= 4 else 0

    # 主力动向判断
    if is_unusual_vol and recent_3_change > 0.05:
        status = "主力流入"
        desc = "异常放量上涨，可能有大资金介入"
    elif is_unusual_vol and recent_3_change < -0.05:
        status = "主力流出"
        desc = "异常放量下跌，可能有大资金出货"
    elif vol_latest > vol_avg * 1.5 and df.iloc[-1]['close'] > df.iloc[-1]['open']:
        status = "积极吸筹"
        desc = "放量收阳，可能主力在吸筹"
    elif vol_latest > vol_avg * 1.5 and df.iloc[-1]['close'] < df.iloc[-1]['open']:
        status = "积极出货"
        desc = "放量收阴，可能主力在出货"
    elif vol_latest < vol_avg * 0.7:
        status = "观望为主"
        desc = "成交量萎缩，主力观望，市场缺乏方向"
    else:
        status = "正常交易"
        desc = "成交量正常，未发现明显主力异动"

    return {
        'status': status,
        'description': desc
    }


# ==================== 技术指标验证 ====================

def analyze_ma20(df: pd.DataFrame, indicators: Dict) -> Dict:
    """MA20分析"""
    latest = df.iloc[-1]
    ma20 = indicators['ma20'].iloc[-1]

    position = "上方" if latest['close'] > ma20 else "下方"
    distance = abs(latest['close'] - ma20) / ma20 * 100

    # MA20斜率
    ma20_slope = (indicators['ma20'].iloc[-1] - indicators['ma20'].iloc[-5]) / indicators['ma20'].iloc[-5] * 100
    ma20_trend_str = '向上' if ma20_slope > 0 else '向下'

    return {
        'indicator': 'MA20',
        'value': f"{ma20:.2f}",
        'status': position,
        'interpretation': f"股价位于MA20{position}，距离{distance:.2f}%，MA20日趋势：{ma20_trend_str}"
    }


def analyze_macd(df: pd.DataFrame, indicators: Dict) -> Dict:
    """MACD分析"""
    dif = indicators['dif'].iloc[-1]
    dea = indicators['dea'].iloc[-1]
    macd = indicators['macd'].iloc[-1]

    # 判断金叉死叉
    prev_dif = indicators['dif'].iloc[-2]
    prev_dea = indicators['dea'].iloc[-2]

    if prev_dif <= prev_dea and dif > dea:
        signal = "金叉（买入信号）"
    elif prev_dif >= prev_dea and dif < dea:
        signal = "死叉（卖出信号）"
    elif dif > 0 and dea > 0:
        signal = "多头市场"
    elif dif < 0 and dea < 0:
        signal = "空头市场"
    else:
        signal = "震荡期"

    # 判断位置
    position = "零轴上方" if dif > 0 else "零轴下方"

    # 顶背离/底背离检测（简化版）
    recent_high = df['close'].tail(5).max()
    prev_high = df['close'].iloc[-10:-5].max() if len(df) >= 10 else recent_high

    return {
        'indicator': 'MACD',
        'value': f"DIF:{dif:.3f}",
        'status': signal,
        'interpretation': f"{signal}，位于{position}，{'多头占优' if dif > dea else '空头占优'}"
    }


def analyze_rsi(df: pd.DataFrame, indicators: Dict) -> Dict:
    """RSI分析"""
    rsi = indicators['rsi'].iloc[-1]

    if rsi > 70:
        status = "超买"
        interpretation = f"RSI={rsi:.1f}，进入超买区，短期可能回调"
    elif rsi < 30:
        status = "超卖"
        interpretation = f"RSI={rsi:.1f}，进入超卖区，关注反弹机会"
    elif rsi > 50:
        status = "强势"
        interpretation = f"RSI={rsi:.1f}，多头占优"
    else:
        status = "弱势"
        interpretation = f"RSI={rsi:.1f}，空头占优"

    return {
        'indicator': 'RSI',
        'value': f"{rsi:.1f}",
        'status': status,
        'interpretation': interpretation
    }


def analyze_boll(df: pd.DataFrame, indicators: Dict) -> Dict:
    """布林带分析"""
    latest = df.iloc[-1]
    upper = indicators['upper'].iloc[-1]
    lower = indicators['lower'].iloc[-1]
    sma20 = indicators['sma20'].iloc[-1]

    # 计算位置百分比
    position = (latest['close'] - lower) / (upper - lower) * 100 if upper != lower else 50

    if position >= 90:
        status = "接近上轨"
        interpretation = f"触及布林带上轨附近（{position:.0f}%），短期压力较大"
    elif position <= 10:
        status = "接近下轨"
        interpretation = f"触及布林带下轨附近（{position:.0f}%），可能形成支撑"
    elif position > 50:
        status = "中轨上方"
        interpretation = f"位于布林带中轨上方（{position:.0f}%），偏强势"
    else:
        status = "中轨下方"
        interpretation = f"位于布林带中轨下方（{position:.0f}%），偏弱势"

    return {
        'indicator': '布林带',
        'value': f"{lower:.2f} - {upper:.2f}",
        'status': status,
        'interpretation': interpretation
    }


# ==================== 综合判断 ====================

def generate_recommendation(df: pd.DataFrame, wyckoff: Dict, indicators_data: Dict) -> Dict:
    """
    生成综合建议

    Returns:
        {
            'action': '买入/持有/卖出/观望',
            'logic': '分析逻辑',
            'risk': '风险提示'
        }
    """
    latest = df.iloc[-1]
    ma20 = wyckoff['trend_position']['status']
    supply = wyckoff['supply_demand']['status']
    effort = wyckoff['effort_result']['status']
    smart_money = wyckoff['smart_money']['status']

    # 买入信号
    bullish_signals = 0
    bearish_signals = 0

    # 计数多头信号
    if '上升' in ma20:
        bullish_signals += 1
    elif '下降' in ma20:
        bearish_signals += 1

    if '需求' in supply and '背离' not in supply:
        bullish_signals += 1
    elif '供应' in supply or '抛售' in supply:
        bearish_signals += 1

    if '上涨' in effort and '警惕' not in effort and '无量' not in effort:
        bullish_signals += 1
    elif '下跌' in effort or '警惕' in effort:
        bearish_signals += 1

    if '流入' in smart_money or '吸筹' in smart_money:
        bullish_signals += 1
    elif '流出' in smart_money or '出货' in smart_money:
        bearish_signals += 1

    # 综合判断
    if bullish_signals >= 3:
        action = "买入"
        logic = "多项技术指标显示多头信号，威科夫分析确认需求占优，主力资金流入"
        risk = "注意成交量是否持续放大，关注MA20支撑"
    elif bullish_signals == 2:
        action = "持有"
        logic = "技术指标偏向多头，建议持有观察"
        risk = "关注后续量能配合，若成交量萎缩需警惕"
    elif bearish_signals >= 3:
        action = "卖出"
        logic = "多项技术指标显示空头信号，威科夫分析确认供应占优，建议规避风险"
        risk = "下跌趋势中，不建议抄底，等待企稳信号"
    elif bearish_signals == 2:
        action = "减仓"
        logic = "技术指标偏向空头，建议降低仓位"
        risk = "关注是否有企稳迹象，不要盲目抄底"
    else:
        action = "观望"
        logic = "多空信号不明确，威科夫分析显示市场处于平衡状态"
        risk = "等待明确的趋势信号后再做决策"

    return {
        'action': action,
        'logic': logic,
        'risk': risk
    }


# ==================== 报告生成 ====================

def generate_report(name: str, symbol: str, df: pd.DataFrame, indicators: Dict, market: str = 'CN') -> str:
    """生成完整分析报告"""

    # 市场标识
    market_label = "港股" if market == 'HK' else "A股"

    # 威科夫分析
    wyckoff = {
        'supply_demand': wyckoff_supply_demand(df, indicators),
        'effort_result': wyckoff_effort_result(df, indicators),
        'trend_position': wyckoff_trend_position(df, indicators),
        'smart_money': detect_smart_money(df, indicators),
    }

    # 技术指标分析
    tech_indicators = {
        'ma20': analyze_ma20(df, indicators),
        'macd': analyze_macd(df, indicators),
        'rsi': analyze_rsi(df, indicators),
        'boll': analyze_boll(df, indicators),
    }

    # 综合建议
    recommendation = generate_recommendation(df, wyckoff, tech_indicators)

    # 生成报告
    report = f"""# {name} ({symbol}) 技术面分析报告

**分析时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**数据周期**：近120个交易日
**市场类型**：{market_label}

---

## 📊 威科夫量价分析

### 供需分析
**状态**：{wyckoff['supply_demand']['status']}

{wyckoff['supply_demand']['description']}

- 价格变动：{wyckoff['supply_demand']['price_change']}
- 成交量变化：{wyckoff['supply_demand']['vol_change']}

### 努力vs结果
**状态**：{wyckoff['effort_result']['status']}

{wyckoff['effort_result']['description']}

### 趋势位置（MA20）
**状态**：{wyckoff['trend_position']['status']}

{wyckoff['trend_position']['description']}

- 股价距MA20：{wyckoff['trend_position']['distance']}
- MA20趋势：{wyckoff['trend_position']['ma20_trend']}

### 主力动向
**状态**：{wyckoff['smart_money']['status']}

{wyckoff['smart_money']['description']}

---

## 📈 技术指标验证

| 指标 | 数值 | 状态 | 解读 |
|------|------|------|------|
| **{tech_indicators['ma20']['indicator']}** | {tech_indicators['ma20']['value']} | {tech_indicators['ma20']['status']} | {tech_indicators['ma20']['interpretation']} |
| **{tech_indicators['macd']['indicator']}** | {tech_indicators['macd']['value']} | {tech_indicators['macd']['status']} | {tech_indicators['macd']['interpretation']} |
| **{tech_indicators['rsi']['indicator']}** | {tech_indicators['rsi']['value']} | {tech_indicators['rsi']['status']} | {tech_indicators['rsi']['interpretation']} |
| **{tech_indicators['boll']['indicator']}** | {tech_indicators['boll']['value']} | {tech_indicators['boll']['status']} | {tech_indicators['boll']['interpretation']} |

---

## 🎯 综合结论

### 操作建议
**{recommendation['action']}**

### 核心逻辑
{recommendation['logic']}

### 风险提示
{recommendation['risk']}

---

*数据来源：AkShare (东方财富) | 分析框架：威科夫量价理论*
"""

    return report


# ==================== 主函数 ====================

def main():
    parser = argparse.ArgumentParser(description="基于威科夫理论的股票技术面分析（支持A股和港股）")
    parser.add_argument("stock", help="股票名称或代码（支持港股：1024.HK 或 快手）")

    args = parser.parse_args()

    print(f"🔍 正在分析：{args.stock}")
    print()

    # 1. 获取股票代码和市场类型
    symbol, market = get_stock_symbol(args.stock)
    if not symbol:
        print(f"❌ 未找到股票：{args.stock}")
        return

    market_label = "港股" if market == 'HK' else "A股"
    print(f"✅ 已定位：{args.stock} ({symbol}) - {market_label}")
    print()

    # 2. 获取历史数据
    df = get_stock_data(symbol, market=market, period=120)
    if df is None or df.empty:
        print(f"❌ 无法获取数据")
        return

    currency = "港元" if market == 'HK' else "元"
    print(f"✅ 已获取数据：{len(df)}个交易日")
    print(f"   最新收盘价：{df.iloc[-1]['close']:.2f} {currency}")
    print()

    # 3. 计算技术指标
    indicators = calculate_indicators(df)

    # 4. 生成分析报告
    report = generate_report(args.stock, symbol, df, indicators, market)

    print(report)


if __name__ == "__main__":
    main()
