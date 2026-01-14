import requests
import pandas as pd

baseurl = "https://data.fingrid.fi/api/datasets/"



def fingrid_data(data_id, api_key, start_time, end_time, pagesize):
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


    end_str = end_time.strftime("%Y-%m-%dT%H:%M:%SZ")
    start_str = start_time.strftime("%Y-%m-%dT%H:%M:%SZ")


    params = {"startTime" : start_str,
            "endTime" : end_str,
            "pageSize" : pagesize}

    response = requests.get(baseurl + data_id + "/data", headers=headers, params=params)

    response.raise_for_status()

    data = response.json()

    df = pd.DataFrame(data['data'])

    df['startTime'] = pd.to_datetime(df['startTime'])
    df.set_index('startTime', inplace=True)

    df.rename(columns={'value': 'wind'}, inplace=True)

    hourly_df = df[['wind']].resample('1h').mean()

    hourly_df = hourly_df.ffill()

    return hourly_df