from datetime import datetime, timedelta, timezone

from supabase import create_client
import pandas as pd
import os
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set")

supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)

def get_latest_database_time():
    response = supabase_client.table("history").select("date").order("date", desc=True).limit(1).execute()
    
    if response.data:
        latest_time_str = response.data[0]["date"]
        latest_time = datetime.fromisoformat(latest_time_str)
        
        return latest_time
    else:
        print("Database is empty. Defaulting to approx 3 years ago (1000 days)")
        return datetime.now(timezone.utc) - timedelta(days=1000)


def insert_history(rows: list[dict]) -> int:
    #insert history data that isn't in the database yet
    if not rows:
        print("APIs didn't have new data.")
        return 0
    try:
        data = supabase_client.table("history").upsert(rows).execute()
        return len(data.data)
    except Exception as e:
        print(e)
        return 0


def insert_forecast(rows: list) -> int:
    #insert forecast data to database. If the data overlaps, favor the latest forecast data
    try:
        data = supabase_client.table("forecast").upsert(rows).execute()
        return len(data.data)
    except Exception as e:
        print(e)
        return 0


def load_history(start_time: str, end_time: str) -> pd.DataFrame:
    try:
        response = supabase_client.table("history").select("*").gte("date", start_time).lte("date", end_time).order("date", desc=False).execute()
        df = pd.DataFrame(response.data)
        if not df.empty:
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values("date")
            df.set_index('date', inplace=True)
            return df
    except Exception as e:
        print(e)
        return pd.DataFrame()