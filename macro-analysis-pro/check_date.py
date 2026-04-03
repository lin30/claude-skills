import pandas as pd
try:
    s = pd.Series(['2025年01月份'])
    # Try parsing
    date = pd.to_datetime(s, format='%Y年%m月份')
    print("Parsed:", date)
except Exception as e:
    print("Error:", e)
