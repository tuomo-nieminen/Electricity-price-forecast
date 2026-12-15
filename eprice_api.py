from datetime import datetime

import requests
import pandas as pd


def eprice_history(startime: datetime, endtime: datetime) -> pd.DataFrame:
    """
    Fetches historical electricity price data from sahkotin API
    :param startime: The beginning of the history window
    :param endtime: The end of the history window
    :return: Dataframe with datetime index (UTC) and electricity price column with hourly intervals
    """
    url =  "https://sahkotin.fi/prices"

    start_str = startime.strftime("%Y-%m-%dT%H:%M:%SZ")
    end_str = endtime.strftime("%Y-%m-%dT%H:%M:%SZ")

    params = {"fix" : "",
              "vat" : "",
              "start" : start_str,
              "end" : end_str}

    response = requests.get(url, params=params, timeout=10)

    response.raise_for_status()

    prices = response.json()['prices']

    df = pd.DataFrame(prices)

    df['date'] = pd.to_datetime(df['date'])
    df.set_index('date', inplace=True)

    df.rename(columns={'value': 'price'}, inplace=True)

    df.index = df.index.tz_convert('UTC')

    df = df.ffill()

    return df