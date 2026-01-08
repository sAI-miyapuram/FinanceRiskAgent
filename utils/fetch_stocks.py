import pandas as pd
import requests
import os

def fetch_sp500():
    try:
        print("🌐 Fetching S&P 500 list...")
        url = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/master/data/constituents.csv"
        df = pd.read_csv(url)
        # Rename columns to standard ones if needed
        # Expected: Symbol, Name, Sector
        
        # Add a combined Label column for searchability
        df['label'] = df['Symbol'] + " - " + df['Security']
        
        output_path = os.path.join("utils", "stocks.csv")
        df.to_csv(output_path, index=False)
        print(f"✅ Successfully saved {len(df)} companies to {output_path}")
        return df
    except Exception as e:
        print(f"❌ Error fetching: {e}")
        # Fallback to a very minimal list if network fails
        return None

if __name__ == "__main__":
    if not os.path.exists("utils"):
        os.makedirs("utils")
    fetch_sp500()
