"""Typed, immutable result objects. Every model can be turned into a plain dict with ``to_dict()``."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple


class _Model:
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)  # type: ignore[call-overload]


@dataclass(frozen=True)
class Location(_Model):
    name: str
    latitude: float
    longitude: float
    country: Optional[str] = None
    country_code: Optional[str] = None
    region: Optional[str] = None
    timezone: Optional[str] = None
    elevation: Optional[float] = None
    population: Optional[int] = None

    @property
    def display_name(self) -> str:
        parts = [self.name, self.region, self.country]
        seen = []
        for p in parts:
            if p and p not in seen:
                seen.append(p)
        return ", ".join(seen)


@dataclass(frozen=True)
class CurrentWeather(_Model):
    time: str
    temperature: Optional[float]
    feels_like: Optional[float]
    humidity: Optional[float]
    pressure: Optional[float]
    wind_speed: Optional[float]
    wind_direction: Optional[float]
    wind_compass: Optional[str]
    wind_gusts: Optional[float]
    cloud_cover: Optional[float]
    precipitation: Optional[float]
    weather_code: Optional[int]
    condition: Optional[str]
    is_day: Optional[bool]
    dew_point: Optional[float] = None
    visibility: Optional[float] = None
    uv_index: Optional[float] = None


@dataclass(frozen=True)
class HourlyForecast(_Model):
    time: str
    temperature: Optional[float]
    feels_like: Optional[float]
    humidity: Optional[float]
    precipitation_probability: Optional[float]
    precipitation: Optional[float]
    wind_speed: Optional[float]
    weather_code: Optional[int]
    condition: Optional[str]


@dataclass(frozen=True)
class DailyForecast(_Model):
    date: str
    temp_max: Optional[float]
    temp_min: Optional[float]
    feels_like_max: Optional[float]
    feels_like_min: Optional[float]
    precipitation_sum: Optional[float]
    precipitation_probability: Optional[float]
    wind_speed_max: Optional[float]
    wind_gusts_max: Optional[float]
    uv_index_max: Optional[float]
    sunrise: Optional[str]
    sunset: Optional[str]
    weather_code: Optional[int]
    condition: Optional[str]
    daylight_hours: Optional[float] = None
    sunshine_hours: Optional[float] = None
    precipitation_hours: Optional[float] = None
    snowfall_sum: Optional[float] = None
    wind_direction_dominant: Optional[float] = None
    wind_compass_dominant: Optional[str] = None


@dataclass(frozen=True)
class AirQuality(_Model):
    time: str
    us_aqi: Optional[float]
    european_aqi: Optional[float]
    category: Optional[str]
    pm2_5: Optional[float]
    pm10: Optional[float]
    carbon_monoxide: Optional[float]
    nitrogen_dioxide: Optional[float]
    sulphur_dioxide: Optional[float]
    ozone: Optional[float]
    dust: Optional[float]


@dataclass(frozen=True)
class AirQualityDay(_Model):
    """Daily worst-case values, aggregated from hourly data."""
    date: str
    us_aqi_max: Optional[float]
    category: Optional[str]
    pm2_5_max: Optional[float]
    pm10_max: Optional[float]
    dust_max: Optional[float]


@dataclass(frozen=True)
class AccuWeatherData(_Model):
    """Extras scraped from AccuWeather. Fields that could not be found are None
    and their names are listed in ``missing``."""
    url: str
    temperature: Optional[str] = None
    real_feel: Optional[str] = None
    radar_image_url: Optional[str] = None
    local_forecast_title: Optional[str] = None
    local_forecast_text: Optional[str] = None
    sun_times: Dict[str, Dict[str, str]] = field(default_factory=dict)
    dust_dander: Optional[Dict[str, str]] = None
    health_activities: Dict[str, str] = field(default_factory=dict)
    aqi: Optional[Dict[str, Optional[str]]] = None
    pollutants: Dict[str, Dict[str, str]] = field(default_factory=dict)
    missing: Tuple[str, ...] = ()


@dataclass(frozen=True)
class WeatherReport(_Model):
    location: Location
    units: Dict[str, str]
    current: CurrentWeather
    hourly: List[HourlyForecast]
    daily: List[DailyForecast]
    air_quality: Optional[AirQuality] = None
    air_quality_daily: List[AirQualityDay] = field(default_factory=list)
    accuweather: Optional[AccuWeatherData] = None
    warnings: List[str] = field(default_factory=list)
