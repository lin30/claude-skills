import akshare as ak
try:
    df = ak.macro_china_money_supply()
    print("Columns:", df.columns.tolist())
    print("Head:\n", df.head())
except Exception as e:
    print(e)
