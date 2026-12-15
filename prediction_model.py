import os.path
import pandas as pd
import xgboost as xgb
import numpy as np

""" Trains the XGBoost model """

def train_model(train_df: pd.DataFrame, test_df: pd.DataFrame):
    
    MODEL_FILENAME = "energy_price_xgboost.json"
    
    if os.path.exists(MODEL_FILENAME):
        print(f"Found existing model at {MODEL_FILENAME}")
        
        model = xgb.XGBRegressor()
        model.load_model(MODEL_FILENAME)
        
    else:
        X_train, y_train = create_features(train_df, label='price')
        X_test, y_test = create_features(test_df, label='price')
    
        model = xgb.XGBRegressor(
            n_estimators=1000,
            learning_rate=0.05,
            max_depth=3,
            subsample=0.8,
            colsample_bytree=0.75,
            early_stopping_rounds=50)

        mask = X_train.notnull().all(axis=1)
        X_train, y_train = X_train[mask], y_train[mask]
        
        model.fit(X_train, y_train,
                eval_set=[(X_train, y_train), (X_test, y_test)],
                verbose=False)
        
        model.save_model(MODEL_FILENAME)
        
    return model
        


def create_features(df: pd.DataFrame, label=None, history_df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Creates time series features from datetime index
    """
    df = df.copy()
    
    df['date'] = df.index
    df['dayofyear'] = df['date'].dt.dayofyear
    df['hour'] = df['date'].dt.hour
    df['dayofweek'] = df['date'].dt.dayofweek

    df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
    df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
    df['day_sin'] = np.sin(2 * np.pi * df['dayofyear'] / 365.25)
    df['day_cos'] = np.cos(2 * np.pi * df['dayofyear'] / 365.25)
    df['weekday_sin'] = np.sin(2 * np.pi * df['dayofweek'] / 6)
    df['weekday_cos'] = np.cos(2 * np.pi * df['dayofweek'] / 6)
    df['is_weekend'] = (df['dayofweek'] >= 5).astype(int)
    df['wind_temp_interaction'] = df['wind'] * df['temperature']

    if label:
        price_source = df['price']
        temp_source = df['temperature']
        wind_source = df['wind']
    else:
        combined = pd.concat([history_df, df]).sort_index()
        price_source = combined['price']
        temp_source = combined['temperature']
        wind_source = combined['wind']

    df['temp_24h_avg'] = temp_source.rolling(window=24).mean().reindex(df.index)
    df['wind_24h_avg'] = wind_source.rolling(window=24).mean().reindex(df.index)
    df['price_24h_ago'] = price_source.shift(24).reindex(df.index)
    df['price_48h_ago'] = price_source.shift(48).reindex(df.index)
    df['price_168h_ago'] = price_source.shift(168).reindex(df.index)
    df['price_7d_rolling_avg'] = price_source.shift(24).rolling(window=168).mean().reindex(df.index)
    
    X = df[['hour_sin', 'hour_cos', 'day_sin', 'day_cos',
            'weekday_sin', 'weekday_cos', 'is_weekend', 'price_24h_ago',
            'price_48h_ago', 'price_168h_ago', 'wind', 'temperature',
            'price_7d_rolling_avg', 'wind_temp_interaction', 'temp_24h_avg', 'wind_24h_avg']]
        
    if label:
        y = df[label]
        return X,y
    return X