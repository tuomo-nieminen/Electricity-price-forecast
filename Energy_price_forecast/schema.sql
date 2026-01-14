CREATE DATABASE IF NOT EXISTS price_forecast;
USE price_forecast;

CREATE TABLE IF NOT EXISTS predictions (
	startTime DATETIME,
	price FLOAT
);
