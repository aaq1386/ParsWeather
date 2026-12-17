"""ParsWeather: weather and air quality for Iran and the world."""
from .client import ParsWeather
from .exceptions import CityNotFoundError, NetworkError, ParsWeatherError, ParseError
from .legacy import WeatherForecast
from .models import (AccuWeatherData, AirQuality, AirQualityDay, CurrentWeather,
                     DailyForecast, HourlyForecast, Location, WeatherReport)

__version__ = "2.1.0"

__all__ = [
    "ParsWeather", "WeatherForecast",
    "Location", "CurrentWeather", "HourlyForecast", "DailyForecast",
    "AirQuality", "AirQualityDay", "AccuWeatherData", "WeatherReport",
    "ParsWeatherError", "NetworkError", "CityNotFoundError", "ParseError",
]
