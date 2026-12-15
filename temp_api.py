from datetime import datetime

import requests
import pandas as pd


def temp_forecast() -> pd.DataFrame:
    """
    Fetches temperature forecast data for Helsinki from Open-Meteo API
    :return: dataframe with datetime index (UTC) and temperature column with hourly intervals
    """
    forecast_url = "https://api.open-meteo.com/v1/forecast?latitude=60.1695&longitude=24.9354&hourly=temperature_2m&timezone=GMT&forecast_days=2"

    forecast_r = requests.get(forecast_url)
    forecast_r.raise_for_status()
    df_weather = process_data(forecast_r)
    return df_weather



def temp_history(startdate: datetime, endate: datetime) -> pd.DataFrame:
    """
    Fetches historical temperature data from Open-Meteo API
    :param startdate: The beginning of the history window
    :param endate: The end of the history window
    :return: Dataframe with datetime index (UTC) and temperature column with hourly intervals
    """
    history_url = "https://archive-api.open-meteo.com/v1/archive"


    start_str = startdate.strftime("%Y-%m-%d")
    end_str = endate.strftime("%Y-%m-%d")

    params = {"latitude" : "60.1695",
              "longitude" : "24.9354",
              "start_date" : start_str,
              "end_date" : end_str,
              "hourly" : "temperature_2m",
              "timezone" : "GMT"}

    history_r = requests.get(history_url, params=params, timeout=10)
    history_r.raise_for_status()
    df_history = process_data(history_r)
    return df_history


def process_data(response) -> pd.DataFrame:
    """
    Makes a dataframe of given data and processes it
    :param response: API response data
    :return: Dataframe with datetime index (UTC) and temperature column with hourly intervals
    """
    temperature = response.json()['hourly']

    df_temp = pd.DataFrame(temperature)

    df_temp['time'] = pd.to_datetime(df_temp['time'])

    df_temp['time'] = df_temp['time'].dt.tz_localize('UTC')

    # Set time as index and rename columns
    df_temp.set_index('time', inplace=True)
    df_temp.rename(columns={'temperature_2m': 'temperature'}, inplace=True)
    df_temp.index.name = 'date'

    df_temp = df_temp.ffill()

    return df_temp