# Energy price forecast

Automated ETL pipeline for predicting energy prices in Finland using XGBoost

Project provides a 24-hour forecast for electricity prices by taking into account windpower generation forecast and temperature forecast.

![Electricity Price Forecast Dashboard](images/dashboard.png)

### Data extraction
- Collects historical windpower, temperature and energy prices from different API's (Fingrid, Open-Meteo, Sahkotin.fi)
- Fetches windpower and temperature forecast from Fingrid API and Open-Meteo API

### Time-Series modeling
- Uses XGBoost with windpower, temperature, lagged prices, and cyclical calendar features (hour, weekday, season)
- Trains on historical hours and predicts the next 24 hours from Fingrid and Open-Meteo forecasts

### Database integration
- Stores the 24h hourly forecast in a Supabase database

### Visualization
- Uses PowerBI dashboard to visualise forecast
    - 24h forecast graph
    - Highest and lowest price for the next 24 hours
    - Average price for each day


## Roadmap
- Forecast could be more accurate, energy price depends on more variables than windpower and temperature. Also could use more complex models.
- Error handling could be done more sensibly. For example trying to fetch the data again if it fails on the first try
- Should not train the model every time it runs. Make a seperate script for model training that runs for example weekly
- The previous predictions would be good to store in a database to compare it to realized prices
- Make the structure better by using Classes
