import sys
import os
import requests.exceptions
import pandas as pd
import pmdarima as pm
from dotenv import load_dotenv
from sqlalchemy import create_engine
import temp_api
from fingrid_api import fingrid_data
from eprice_api import eprice_history
from datetime import datetime, timedelta, timezone

load_dotenv()

FINGRID_KEY = os.getenv('FINGRID_KEY')
FG_FORECAST_ID = os.getenv('FINGRID_FORECAST')
FG_HISTORY_ID = os.getenv('FINGRID_HISTORY')
DB_USER = os.getenv('MYSQL_USER')
DB_PASSWORD = os.getenv('MYSQL_KEY')
DB_HOST = os.getenv('MYSQL_HOST')
DB_NAME = os.getenv('MYSQL_DATABASE')
HISTORY_DAYS = 90               #How many days of historical data for training the model
FUTURE_STEPS = 72               #Forecast length in hours

def main():
    """
    Extracts historical and forecast data with API functions.
    Trains auto_arima model with the data and makes a forecast for the energy prices.
    Exports the forecast to MySQL database.
    """
    time_now = datetime.now(timezone.utc)

    starttime_forecast = time_now
    endtime_forecast = time_now + timedelta(hours=FUTURE_STEPS)

    starttime_history = time_now - timedelta(days=HISTORY_DAYS)
    endtime_history = time_now

    #Data extraction from API functions
    try:
        #pagesize: 10 000 to get the full 90-day history
        df_wind_history = fingrid_data(FG_HISTORY_ID, FINGRID_KEY, starttime_history, endtime_history, 10000)
        df_price_history = eprice_history(starttime_history, endtime_history)
        df_temp_history = temp_api.temp_history(starttime_history, endtime_history)

        df_temp_forecast = temp_api.temp_forecast()
        df_wind_forecast = fingrid_data(FG_FORECAST_ID, FINGRID_KEY, starttime_forecast, endtime_forecast, 1000)
    except requests.exceptions.Timeout:
        print("ERROR: One of the APIs timed out.")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"ERROR: API request failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"UNEXPECTED ERROR: {e}")
        sys.exit(1)

    #Convert windpower MW -> GW, easier for arima
    df_wind_history['wind'] = df_wind_history['wind'] / 1000
    df_wind_forecast['wind'] = df_wind_forecast['wind'] / 1000

    df = df_price_history.join([df_temp_history, df_wind_history], how='inner')


    exog = df[['wind', 'temperature']]
    endog = df['price']

    model = pm.auto_arima(y=endog,
                        X=exog,
                        m=24,                #24h seasonality
                        seasonal=True,
                        start_P=0, start_Q=0,
                        max_P=1, max_Q=1,
                        d=None,
                        test='adf', stepwise=True, trace=True, error_action='ignore', suppress_warnings=True)

    exog_forecast = pd.merge(df_wind_forecast, df_temp_forecast, left_index=True, right_index=True, how='inner')

    forecast = model.predict(n_periods=FUTURE_STEPS, X=exog_forecast)

    predicted_prices = pd.DataFrame(forecast, index=exog_forecast.index, columns=['price'])

    #Export results to MySQL
    engine = create_engine(f"mysql+mysqlconnector://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}")
    predicted_prices.to_sql('predictions', con=engine, if_exists='replace', index=True)

if __name__ =="__main__":
    main()