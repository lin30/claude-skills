import akshare as ak
try:
    print("Fetching A-share PE data...")
    # This interface returns market valuation
    df = ak.stock_a_ttm_lyr()
    print("Columns:", df.columns.tolist())
    print("Head:\n", df.head())
except Exception as e:
    print(f"Error 1: {e}")
    
try:
    print("Fetching CSI 300 PE...")
    # Try another interface for index valuation
    df = ak.index_value_name_funddb() # This might need specific index name
    print("Columns:", df.columns.tolist())
    print("Head:\n", df.head())
except Exception as e:
    print(f"Error 2: {e}")
