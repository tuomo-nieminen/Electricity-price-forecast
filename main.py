import sys
import os
import time

import requests.exceptions
import pandas as pd
from dotenv import load_dotenv

import database
from database import get_latest_database_time
import prediction_model
from temp_api import temp_history, temp_forecast
from fingrid_api import fingrid_data
from eprice_api import eprice_history
from datetime import datetime, timedelta, timezone

load_dotenv()

FINGRID_KEY = os.getenv('FINGRID_KEY')
FG_FORECAST_ID = os.getenv('FINGRID_FORECAST')
FG_HISTORY_ID = os.getenv('FINGRID_HISTORY')

if not FINGRID_KEY:
    raise ValueError("FINGRID_KEY must be set")

if not FG_FORECAST_ID:
    raise ValueError("FG_FORECAST_ID must be set")

if not FG_HISTORY_ID:
    raise ValueError("FG_HISTORY_ID must be set")


HISTORY_DAYS = 750               #How many days of historical data for training the model
FUTURE_STEPS = 24               #Forecast length in hours

def main():
    """
    Extracts historical and forecast data with API functions.
    Uses XGBoost model to make a forecast for the energy prices.
    Exports the forecast to Supabase database.
    """
    time_now = datetime.now(timezone.utc)

    starttime_forecast = time_now
    endtime_forecast = time_now + timedelta(hours=FUTURE_STEPS)

    starttime_history = get_latest_database_time()
    endtime_history = time_now
    
    split_date = time_now - timedelta(days=90)
    
    ml_starttime_history = time_now - timedelta(days=HISTORY_DAYS)

    #Data extraction from API functions
    MAX_RETRIES = 3
    RETRY_DELAY = 5
    
    print("Extracting data from APIs")
    for attempt in range(1, MAX_RETRIES+1):
        try:
            df_wind_history = fingrid_data(FG_HISTORY_ID, FINGRID_KEY, starttime_history, endtime_history, 20000)
            df_price_history = eprice_history(starttime_history, endtime_history)
            df_temp_history = temp_history(starttime_history, endtime_history)

            df_temp_forecast = temp_forecast()
            df_wind_forecast = fingrid_data(FG_FORECAST_ID, FINGRID_KEY, starttime_forecast, endtime_forecast, 1000)
            break
            
        except requests.exceptions.Timeout:
            print("ERROR: One of the APIs timed out.")
        except requests.exceptions.RequestException as e:
            print(f"ERROR: API request failed: {e}")
        except Exception as e:
            print(f"UNEXPECTED ERROR: {e}")
            sys.exit(1)
        
        if attempt  < MAX_RETRIES:
            print(f"Retrying in {RETRY_DELAY} seconds.")
            time.sleep(RETRY_DELAY)
        else:
            print("Exceeded maximum retries. Exiting script.")
            sys.exit(1)

    
    #Convert windpower MW -> GW
    df_wind_history['wind'] = df_wind_history['wind'] / 1000
    df_wind_forecast['wind'] = df_wind_forecast['wind'] / 1000

    X = df_price_history.join([df_temp_history, df_wind_history], how='inner')

    #store the history to database
    X_reset = X.reset_index()
    X_reset['date'] = X_reset['date'].dt.strftime('%Y-%m-%dT%H:%M:%SZ')
    history_dict = X_reset.to_dict(orient='records')
    database.insert_history(history_dict)
    
    X_train = database.load_history(ml_starttime_history, split_date)
    X_test = database.load_history(split_date, time_now)
    
    print("Training model")
    X_forecast_raw = pd.merge(df_wind_forecast, df_temp_forecast, left_index=True, right_index=True, how='inner')
    X_forecast = prediction_model.create_features(X_forecast_raw, history_df=X_test)

    print("Forecast features:")
    print(X_forecast.head())

    model = prediction_model.train_model(X_train, X_test)
    predicted_prices = model.predict(X_forecast)

    #Export results to Supabase
    forecast_results = []
    for date, price in zip(X_forecast.index, predicted_prices):
        forecast_results.append({
            "date": date.isoformat(),
            "price": float(price)
        })
    database.insert_forecast(forecast_results)
    print("Forecast exported to Supabase")

if __name__ =="__main__":
    main()