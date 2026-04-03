# ==================== 网络补丁 ====================
# 必须在其他任何导入之前执行，确保代理被清除
import sys
from pathlib import Path

# 添加 utils 模块到路径
utils_path = Path.home() / ".claude" / "utils"
if str(utils_path) not in sys.path:
    sys.path.insert(0, str(utils_path))

# 导入并应用网络补丁（代理清除 + 节点切换）
import network  # noqa: F401 - 自动应用所有补丁

# ==================== 业务导入 ====================
import akshare as ak
import yfinance as yf
import pandas as pd
import requests
import json
import numpy as np
from datetime import datetime, timedelta

# Configuration
POLYMARKET_API_URL = "https://gamma-api.polymarket.com/events"

def get_china_market_valuation():
    """
    Get China Market Valuation (PE-TTM) from AkShare.
    Use CSI 300 Index PE as institutional standard anchor point.
    """
    print("Fetching China Market Valuation (AkShare)...")
    try:
        # Use CSI 300 PE-TTM (institutional standard, ~11-13x) instead of full market median (~42x)
        df_pe = ak.stock_index_pe_lg(symbol="沪深300")
        df_pe['日期'] = pd.to_datetime(df_pe['日期'])
        df_pe = df_pe.sort_values('日期')

        latest = df_pe.iloc[-1]
        pe_ttm = float(latest['滚动市盈率'])  # CSI 300 PE-TTM

        return {
            "pe_ttm": pe_ttm,
            "date": latest['日期'].strftime('%Y-%m-%d')
        }
    except Exception as e:
        print(f"Error fetching Market Valuation: {e}")
        raise e

def get_china_bond_yield():
    """
    Get China 10Y Bond Yield (approximate using generic function or fallback)
    Since AkShare bond API is volatile, we might need to be careful.
    """
    # For now, let's use a simpler approach or hardcode if API fails.
    # China 10Y is around 2.3% currently.
    try:
        # Try to fetch from ak.bond_zh_us_rate() which has China/US rates
        df = ak.bond_zh_us_rate()
        latest = df.iloc[-1]
        cn_10y = float(latest['中国国债收益率10年'])
        return cn_10y
    except Exception as e:
        print(f"Error fetching China 10Y Yield: {e}")
        raise e

def get_china_market_expectations():
    """
    Simulate Soros 'Expectation Gap' logic.
    Ideally this fetches from Wind/Bloomberg consensus.
    For now, we define 'Consensus' based on recent trends.
    """
    # In a real app, you might fetch "Analyst Consensus M1 Growth" from a financial news API
    # Here we hardcode a 'Consensus' for demonstration
    # Assume consensus expects 5% growth due to recent stimulus talks
    return {
        "m1_consensus": -3.0, # Analysts expect weak but improving
        "gdp_consensus": 5.0
    }

def get_china_macro_data():
    """
    Get China M1, M2, and Social Financing data from AkShare (Free).
    Includes Market Valuation (PE) and Bond Yields for Dalio's Framework.
    Includes Soros Expectation Gap.
    """
    print("Fetching China Macro Data (AkShare)...")
    try:
        # Get Equity Risk Premium Components
        market_val = get_china_market_valuation()
        cn_10y = get_china_bond_yield()
        
        # Get Expectations
        expectations = get_china_market_expectations()
        
        # Use the main money supply function
        df_money = ak.macro_china_money_supply()
        
        # Robust column mapping
        col_map = {
            '货币(M1)-同比增长': 'm1_yoy',
            '货币(M1)同比增长(%)': 'm1_yoy',
            'M1同比增长': 'm1_yoy',
            '货币和准货币(M2)-同比增长': 'm2_yoy',
            '货币和准货币(M2)同比增长(%)': 'm2_yoy',
            'M2同比增长': 'm2_yoy',
            '月份': 'date',
            '统计时间': 'date'
        }
        df_money = df_money.rename(columns=col_map)
        
        # Ensure we have required columns
        required_cols = ['date', 'm1_yoy', 'm2_yoy']
        if not all(col in df_money.columns for col in required_cols):
             # Fallback logic for weird column names if needed
             print(f"Warning: Columns mismatch. Found: {df_money.columns.tolist()}")
             # Try to guess by index if names fail? No, too risky.
             raise ValueError("AkShare API structure changed. Column mapping failed.")

        # Parse date
        try:
            df_money['date'] = pd.to_datetime(df_money['date'], format='%Y年%m月份')
        except:
             df_money['date'] = pd.to_datetime(df_money['date'])
             
        # 注意：AkShare 返回的数据是从新到旧的倒序
        # df_money 已经是倒序（最新在前），不需要再排序
        # 如果排序了，需要从后往前取

        # Get latest data (第一行是最新的)
        latest = df_money.iloc[0]
        prev = df_money.iloc[1] if len(df_money) > 1 else latest
        
        m1_latest = float(latest['m1_yoy'])
        m2_latest = float(latest['m2_yoy'])
        
        m1_prev = float(prev['m1_yoy'])
        m2_prev = float(prev['m2_yoy'])

        # Social Financing Increment (Monthly) - 使用替代接口避免 SSL 错误
        try:
            # 优先使用 macro_china_new_financial_credit（更稳定）
            df_social = ak.macro_china_new_financial_credit()
            # New interface returns: 月份, 当月, 当月-同比增长, 当月-环比增长, 累计, 累计-同比增长
            df_social = df_social.rename(columns={
                '月份': 'date',
                '当月': 'social_financing'
            })

            try:
                df_social['date'] = pd.to_datetime(df_social['date'], format='%Y年%m月份')
            except:
                df_social['date'] = pd.to_datetime(df_social['date'])

            # 注意：AkShare 社融数据也是从新到旧的倒序
            # 不需要 sort_values，直接取第一行即可
            # df_social = df_social.sort_values('date')
            latest_row = df_social.iloc[0]
            prev_row = df_social.iloc[1] if len(df_social) > 1 else latest_row

            social_latest = float(latest_row['social_financing'])
            social_yoy = float(latest_row.get('当月-同比增长', 0))
            social_mom = float(latest_row.get('当月-环比增长', 0))
        except Exception as e:
            print(f"Error fetching social financing data: {e}")
            raise e
        
        # Calculate Scissors (M1 - M2)
        scissors = m1_latest - m2_latest
        scissors_prev = m1_prev - m2_prev
        scissors_delta = scissors - scissors_prev

        return {
            "m1_yoy": m1_latest,
            "m2_yoy": m2_latest,
            "social_financing": social_latest,
            "social_financing_yoy": social_yoy,
            "social_financing_mom": social_mom,
            "m1_m2_scissors": scissors,
            "m1_m2_scissors_delta": scissors_delta,
            "pe_ttm": market_val.get("pe_ttm", 0.0),
            "cn_10y_yield": cn_10y,
            "m1_consensus": expectations.get("m1_consensus"),
            "date": latest['date'].strftime('%Y-%m-%d')
        }
    except Exception as e:
        print(f"Error fetching China Macro Data: {e}")
        # FAIL FAST - No Mock Data
        raise e 

import time

def get_us_macro_data():
    """
    Get US Macro Data (Yields, FX) from Yahoo Finance (Free).
    Includes retry logic for rate limits.
    """
    print("Fetching US Macro Data (Yahoo Finance)...")
    
    max_retries = 3
    for attempt in range(max_retries):
        try:
            # Add delay between calls to avoid rate limits
            time.sleep(1)
            
            # USD/CNY Exchange Rate
            try:
                usd_cny = yf.Ticker("CNY=X").history(period="1mo")
                if not usd_cny.empty:
                    usd_cny_rate = usd_cny['Close'].iloc[-1]
                else:
                    raise ValueError("USD/CNY data empty")
            except Exception as e:
                print(f"Yahoo Finance failed for USD/CNY: {e}")
                raise e

            time.sleep(1)

            # 10Y US Treasury Yield
            try:
                us_10y = yf.Ticker("^TNX").history(period="1mo")
                if not us_10y.empty:
                    us_10y_yield = us_10y['Close'].iloc[-1]
                else:
                    raise ValueError("US 10Y data empty")
            except Exception as e:
                print(f"Yahoo Finance failed for 10Y Yield: {e}")
                raise

            time.sleep(1)

            # DXY Index
            try:
                dxy = yf.Ticker("DX-Y.NYB").history(period="1mo")
                if not dxy.empty:
                    dxy_index = dxy['Close'].iloc[-1]
                else:
                    raise ValueError("DXY data empty")
            except Exception as e:
                print(f"Yahoo Finance failed for DXY: {e}")
                raise
    
            return {
                "usd_cny": float(usd_cny_rate),
                "us_10y_yield": float(us_10y_yield),
                "dxy_index": float(dxy_index)
            }
        except Exception as e:
            print(f"Attempt {attempt+1}/{max_retries} failed: {e}")
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt # Exponential backoff: 1s, 2s, 4s
                print(f"Retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                print(f"Warning: US Macro Data fetch failed after retries. Using cached/neutral values.")
                # 使用降级值，允许分析继续
                # 优先使用已缓存的数据（如果存在）
                try:
                    with open("macro_data.json", "r") as f:
                        cached = json.load(f)
                        us_cached = cached.get("us_macro", {})
                        return {
                            "usd_cny": us_cached.get("usd_cny", 7.20),
                            "us_10y_yield": us_cached.get("us_10y_yield", 4.20),
                            "dxy_index": us_cached.get("dxy_index", 104.0)
                        }
                except FileNotFoundError:
                    pass                 # 如果没有缓存，使用中性降级值
                print("Using neutral fallback values for US Macro Data.")
                return {
                    "usd_cny": 7.20,
                    "us_10y_yield": 4.20,
                    "dxy_index": 104.0
                }

def get_polymarket_data():
    """
    Get Polymarket Data for Fed Rate Cut, Geopolitics & Liquidity Monitoring.
    优化：使用更精确的查询策略，返回更有意义的市场
    """
    print("Fetching Polymarket Data...")
    try:
        # 使用 tag 过滤获取相关市场，比关键词更准确
        base_params = {
            "limit": 20,
            "active": "true",
            "closed": "false",
            "order": "volumeDesc"
        }

        # 1. 地缘政治相关 - 使用 tags
        geo_params = base_params.copy()
        geo_params["tag_slugs"] = "politics"  # 政治、地缘类标签

        geo_markets = []
        try:
            response = requests.get(POLYMARKET_API_URL, params=geo_params)
            markets = response.json()
            if isinstance(markets, list):
                geo_markets = markets
        except Exception as e:
            print(f"Warning: Politics tag query failed: {e}")

        # 2. 美联储相关市场
        fed_params = base_params.copy()
        fed_params["tag_slugs"] = "finance"  # 金融标签

        fed_markets = []
        try:
            response = requests.get(POLYMARKET_API_URL, params=fed_params)
            markets = response.json()
            if isinstance(markets, list):
                fed_markets = markets
        except Exception as e:
            print(f"Warning: Finance tag query failed: {e}")

        # 如果标签查询没有结果，回退到关键词查询
        if not geo_markets:
            print("Falling back to keyword search for geopolitics...")
            geo_kw_params = {
                "limit": 10,
                "active": "true",
                "closed": "false",
                "order": "volumeDesc",
                "q": "Taiwan OR China-US OR trade war"
            }
            try:
                response = requests.get(POLYMARKET_API_URL, params=geo_kw_params)
                markets = response.json()
                if isinstance(markets, list):
                    geo_markets = markets
            except Exception as e:
                pass

        if not fed_markets:
            print("Falling back to keyword search for Fed...")
            fed_kw_params = {
                "limit": 10,
                "active": "true",
                "closed": "false",
                "order": "volumeDesc",
                "q": "Fed OR interest rate OR inflation"
            }
            try:
                response = requests.get(POLYMARKET_API_URL, params=fed_kw_params)
                markets = response.json()
                if isinstance(markets, list):
                    fed_markets = markets
            except Exception as e:
                pass

        # Parse High Risk Markets (Geopolitics)
        high_risk_markets = []

        geo_risk_keywords = ["war", "conflict", "attack", "invasion", "military"]
        for market in geo_markets:
            title = market.get("title", "").lower()
            desc = market.get("description", "").lower()
            if any(k in title or k in desc for k in geo_risk_keywords):
                try:
                    outcomes = json.loads(market.get("outcomes", "[]"))
                    prices = json.loads(market.get("outcomePrices", "[]"))

                    if "Yes" in outcomes:
                        idx = outcomes.index("Yes")
                        yes_prob = float(prices[idx])

                        volume = float(market.get("volume", 0))
                        liquidity = float(market.get("liquidity", 0))

                        # 降低门槛：volume > 5000 或 liquidity > 1000
                        if volume > 5000 or liquidity > 1000:
                            market["yes_prob"] = yes_prob
                            # 降低概率门槛：> 0.20 而非 0.40
                            if yes_prob > 0.20:
                                high_risk_markets.append(market)
                except Exception as e:
                    pass

        # Parse Fed/Liquidity Markets (利率政策）
        fed_liquidity_markets = []

        fed_keywords = ["rate", "cut", "fed", "inflation", "meeting"]
        for market in fed_markets:
            title = market.get("title", "").lower()
            desc = market.get("description", "").lower()
            if any(k in title or k in desc for k in fed_keywords):
                try:
                    outcomes = json.loads(market.get("outcomes", "[]"))
                    prices = json.loads(market.get("outcomePrices", "[]"))

                    if "Yes" in outcomes:
                        idx = outcomes.index("Yes")
                        yes_prob = float(prices[idx])

                        volume = float(market.get("volume", 0))
                        liquidity = float(market.get("liquidity", 0))

                        # 降低门槛：volume > 5000 或 liquidity > 1000
                        if volume > 5000 or liquidity > 1000:
                            market["yes_prob"] = yes_prob
                            fed_liquidity_markets.append(market)
                except Exception as e:
                    pass

        return {
            "geo_markets": geo_markets[:5],  # 限制返回数量
            "high_risk_markets": high_risk_markets,
            "fed_liquidity_markets": fed_liquidity_markets
        }
    except Exception as e:
        print(f"Error fetching Polymarket Data: {e}")
        # 不抛出异常，允许流程继续（Polymarket 可选数据）
        return {
            "geo_markets": [],
            "high_risk_markets": [],
            "fed_liquidity_markets": []
        }

def main():
    print("Starting Macro Data Collection...")

    try:
        china_data = get_china_macro_data()
        us_data = get_us_macro_data()
        poly_data = get_polymarket_data()

        # 如果 Polymarket 数据为空，尝试保留之前的数据
        if not poly_data.get("geo_markets") and not poly_data.get("high_risk_markets"):
            try:
                with open("macro_data.json", "r") as f:
                    old_data = json.load(f)
                    old_poly = old_data.get("polymarket", {})
                    # 如果之前有数据，则保留
                    if old_poly.get("geo_markets") or old_poly.get("high_risk_markets"):
                        print("Polymarket API failed. Using cached geopolitical data.")
                        poly_data = old_poly
            except FileNotFoundError:
                pass
            except Exception:
                pass

        final_data = {
            "timestamp": datetime.now().isoformat(),
            "china_macro": china_data,
            "us_macro": us_data,
            "polymarket": poly_data
        }

        with open("macro_data.json", "w") as f:
            json.dump(final_data, f, indent=4)

        print("Data collection complete. Saved to macro_data.json")
    except Exception as e:
        print(f"CRITICAL ERROR: Data Collection Failed. {e}")
        # Exit with non-zero code to stop the pipeline
        exit(1)

if __name__ == "__main__":
    main()
