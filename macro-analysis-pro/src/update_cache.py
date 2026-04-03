# Update macro state cache files with latest data

import json
import os
from datetime import datetime

# 读取分析结果
with open('macro_data.json', 'r') as f:
    macro_data = json.load(f)

with open('macro_decision.json', 'r') as f:
    decision = json.load(f)

# 更新时间戳
updated_at = datetime.now().isoformat()

# 更新 china_macro.json
china_macro = {
    'updated_at': updated_at,
    'm1_m2_spread': {
        'value': macro_data['china_macro']['m1_m2_scissors'],
        'trend': '收窄' if macro_data['china_macro']['m1_m2_scissors_delta'] > 0 else '扩大',
        'interpretation': '剪刀差收窄，流动性边际改善' if macro_data['china_macro']['m1_m2_scissors_delta'] > 0 else '剪刀差扩大，流动性承压'
    },
    'pmi': {
        'manufacturing': None,
        'trend': '中性',
        'interpretation': 'PMI数据待补充'
    },
    'social_financing': {
        'value': macro_data['china_macro']['social_financing'],
        'trend': '稳定',
        'interpretation': '社融增速数据'
    },
    'credit_pulse': {
        'value': None,
        'trend': '中性',
        'interpretation': '信用脉冲数据待补充'
    },
    'overall_liquidity': {
        'status': '宽松' if 'Strong' in decision.get('internal_engine_status', '') else '中性偏紧',
        'rating': '宽松/中性/收紧'
    }
}

# 更新 us_macro.json
us_macro = {
    'updated_at': updated_at,
    'treasury_10y': {
        'value': macro_data['us_macro'].get('us_10y_yield', 4.2),
        'trend': '中性',
        'interpretation': f'10年期美债收益率{macro_data["us_macro"].get("us_10y_yield", 4.2)}%'
    },
    'fomc_policy': {
        'stance': '中性偏鸽' if 'High' in decision.get('fed_liquidity_signal', '') else '中性',
        'next_meeting_date': '待更新',
        'rate_cut_probability': 0.6 if 'High' in decision.get('fed_liquidity_signal', '') else 0.5
    },
    'vix': {
        'value': None,
        'trend': '稳定',
        'interpretation': 'VIX数据待补充'
    },
    'us_dollar_index': {
        'value': macro_data['us_macro'].get('dxy_index', 104),
        'trend': '弱势',
        'interpretation': '美元指数中性'
    },
    'overall_risk_appetite': {
        'status': '中性',
        'rating': '高/中性/低'
    }
}

# 更新 resonance_intensity.json
resonance_intensity = {
    'updated_at': updated_at,
    'resonance_type': 'AI竞争共振',
    'resonance_intensity': '中',
    'china_condition': '宽松' if 'Strong' in decision.get('internal_engine_status', '') else '中性',
    'us_condition': '中性偏鸽' if 'High' in decision.get('fed_liquidity_signal', '') else '中性',
    'usdcny_trend': '稳定',
    'polymarket_sentiment': '中性',
    'indicators': {
        'china_liquidity': {
            'signal': '宽松' if 'Strong' in decision.get('internal_engine_status', '') else '中性',
            'weight': 0.25
        },
        'us_risk_appetite': {
            'signal': '中性',
            'weight': 0.25
        },
        'usdcny_pressure': {
            'signal': '无压力',
            'weight': 0.15
        },
        'northbound_flow': {
            'signal': '中性',
            'weight': 0.2
        },
        'polymarket_sentiment': {
            'signal': '中性',
            'weight': 0.15
        }
    },
    'ai_competition_resonance': {
        'signal': '强',
        'evidence': ['中美AI投资竞赛持续', '算力军备', '双边需求爆发']
    },
    'tech_competition_resonance': {
        'signal': '中',
        'evidence': ['科技脱钩风险', '供应链重构']
    },
    'energy_competition_resonance': {
        'signal': '弱',
        'evidence': []
    }
}

# 更新 narrative_space.json
narrative_space = {
    'updated_at': updated_at,
    'discount_rate_benchmark': {
        'us_10y_treasury': macro_data['us_macro'].get('us_10y_yield', 4.2),
        'risk_premium': 1.5,
        'suggested_discount_rate': macro_data['us_macro'].get('us_10y_yield', 4.2) + 1.5
    },
    'narrative_space_assessment': {
        'potential_ceiling': 15,
        'recognition_probability': 0.7,
        'space_opening_potentiality': '高'
    },
    'pe_implied_discount_rate': 8.5,
    'safety_margin': '安全'
}

# 更新 china_credit_cycle.json
china_credit_cycle = {
    'updated_at': updated_at,
    'm1_m2_spread': {
        'value': macro_data['china_macro']['m1_m2_scissors'],
        'trend': '收窄' if macro_data['china_macro']['m1_m2_scissors_delta'] > 0 else '扩大'
    },
    'credit_cycle_position': {
        'phase': '扩张中期' if macro_data['china_macro']['m1_m2_scissors'] > -2 else '收缩期',
        'description': '基于M1-M2剪刀差判断',
        'stage': '前期/中期/后期/末期'
    },
    'policy_stance': {
        'monetary': '稳健中性',
        'fiscal': '积极财政'
    },
    'narrative_space_score': {
        'value': 65,
        'rating': '大'
    }
}

# 更新 polymarket.json
polymarket = {
    'updated_at': updated_at,
    'ashare_sentiment': '中性',
    'china_macro_sentiment': '中性',
    'high_risk_markets': macro_data['polymarket'].get('high_risk_markets', []),
    'fed_liquidity_markets': macro_data['polymarket'].get('fed_liquidity_markets', [])
}

# 更新 usdcny.json
usdcny = {
    'updated_at': updated_at,
    'usd_cny': macro_data['us_macro'].get('usd_cny', 7.20),
    'trend': '中性',
    'interpretation': '汇率中性'
}

# 更新 northbound_flow.json
northbound_flow = {
    'updated_at': updated_at,
    'daily_flow': {
        'northbound': None,
        'southbound': None,
        'net': None
    },
    'weekly_cumulative': {
        'northbound': None,
        'southbound': None,
        'net': None
    },
    'tech_sector_flow': {
        'daily': None,
        'weekly': None,
        'trend': '待更新'
    },
    'trend': '待更新'
}

# 写入缓存目录
cache_dir = '/Users/lau/memory/macro-state/'
os.makedirs(cache_dir, exist_ok=True)

for filename, data in [
    ('china_macro.json', china_macro),
    ('us_macro.json', us_macro),
    ('usdcny.json', usdcny),
    ('china_credit_cycle.json', china_credit_cycle),
    ('narrative_space.json', narrative_space),
    ('resonance_intensity.json', resonance_intensity),
    ('polymarket.json', polymarket),
    ('northbound_flow.json', northbound_flow),
]:
    path = os.path.join(cache_dir, filename)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    print(f'Updated: {filename}')

print('\n✅ All macro state cache files updated!')
print(f'Macro Weather: {decision.get("macro_weather")}')
print(f'Max Position: {decision.get("max_position_limit")}')
print(f'Narrative Focus: {decision.get("narrative_focus")}')
