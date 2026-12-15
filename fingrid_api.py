from datetime import timedelta, datetime

import requests
import pandas as pd

baseurl = "https://data.fingrid.fi/api/datasets/"



def fingrid_data(data_id: str, api_key: str, start_time: datetime, end_time: datetime, pagesize: int) -> pd.DataFrame:
    """
    Fetches windpower data from fingrid API
    :param data_id: Id for the data on Fingrid website
    :param api_key: Personal fingrid API key
    :param start_time: The beginning of the time window
    :param end_time: The end of the time window
    :param pagesize: The number of records to return per API call. Set high enough to avoid truncation
    :return: Dataframe with datetime index (UTC) and windpower column, resampled to hourly intervals
    """

    headers = {"x-api-key": api_key}

    frames = []
    days_per_call = 180
    max_loops = 10
    loop_count = 0
    
    while loop_count < max_loops:
        loop_start_time = start_time + loop_count * timedelta(days=days_per_call)
        loop_end_time = min(loop_start_time + timedelta(days=days_per_call), end_time)
        
        end_str = loop_end_time.strftime("%Y-%m-%dT%H:%M:%SZ")
        start_str = loop_start_time.strftime("%Y-%m-%dT%H:%M:%SZ")
        
        params = {"startTime": start_str,
                  "endTime": end_str,
                  "pageSize": pagesize}
        
        response = requests.get(baseurl + data_id + "/data", headers=headers, params=params, timeout=10)

        response.raise_for_status()

        data = response.json()

        frames.append(pd.DataFrame(data['data']))
        
        if loop_end_time == end_time:
            break
        
        loop_count += 1
        
    
    df = pd.concat(frames, ignore_index=True)

    df['startTime'] = pd.to_datetime(df['startTime'])
    df.set_index('startTime', inplace=True)

    df.rename(columns={'value': 'wind'}, inplace=True)

    hourly_df = df[['wind']].resample('h').mean()
    hourly_df.index.name = 'date'
    hourly_df = hourly_df.ffill()

    return hourly_df