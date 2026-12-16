"""High-level client: Open-Meteo as the core data source, AccuWeather as enrichment."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Union

from . import havajanah
from .accuweather import AccuWeather
from .exceptions import ParsWeatherError
from .http import HttpClient
from .models import (AccuWeatherData, AirQuality, AirQualityDay, CurrentWeather,
                     DailyForecast, HourlyForecast, Location, WeatherReport)
from .openmeteo import MAX_AIR_QUALITY_DAYS, MAX_FORECAST_DAYS, OpenMeteo

City = Union[str, Location]


def _check_range(name: str, value: int, upper: int) -> int:
    if not 1 <= value <= upper:
        raise ValueError(f"{name} must be between 1 and {upper}")
    return value


class ParsWeather:
    """Weather client.

    Open-Meteo provides the structured data (current, hourly, daily, air quality).
    AccuWeather adds RealFeel, radar image, local summary, health activities and
    pollutant text. If AccuWeather is unavailable, ``report()`` still succeeds and
    explains what is missing in ``report.warnings``.

    Args:
        lang: ``"fa"`` or ``"en"`` for condition and category texts.
        units: ``"metric"`` (°C, km/h, mm) or ``"imperial"`` (°F, mph, inch).
        accuweather: set False to use Open-Meteo only.
        country_code: optional ISO country code (e.g. ``"IR"``) to bias city search.
        http: custom transport (see :class:`ParsWeather.http.HttpClient`).
    """

    def __init__(self, *, lang: str = "fa", units: str = "metric", accuweather: bool = True,
                 country_code: Optional[str] = None, http: Any = None, timeout: float = 10.0,
                 retries: int = 3, cache_ttl: float = 300.0) -> None:
        if lang not in ("fa", "en"):
            raise ValueError("lang must be 'fa' or 'en'")
        self.lang = lang
        self.units = units
        self.country_code = country_code
        self._http = http or HttpClient(timeout=timeout, retries=retries, cache_ttl=cache_ttl)
        self._om = OpenMeteo(self._http, lang=lang, units=units)
        self._accu: Optional[AccuWeather] = AccuWeather(self._http) if accuweather else None
        self._locations: Dict[str, Location] = {}

    # ------------------------------------------------------------------ locations
    def locate(self, city: City) -> Location:
        """Resolve a city name (English or Persian) to a :class:`Location`."""
        if isinstance(city, Location):
            return city
        key = city.strip().lower()
        if key not in self._locations:
            self._locations[key] = self._om.geocode(city.strip(), 1, self.country_code)[0]
        return self._locations[key]

    def search(self, query: str, count: int = 5) -> List[Location]:
        """Return several matching locations (useful for letting a user choose)."""
        return self._om.geocode(query.strip(), count, self.country_code)

    # ------------------------------------------------------------------ Open-Meteo
    def current(self, city: City) -> CurrentWeather:
        return self._om.forecast(self.locate(city))[0]

    def hourly(self, city: City, hours: int = 24) -> List[HourlyForecast]:
        _check_range("hours", hours, MAX_FORECAST_DAYS * 24)
        return self._om.forecast(self.locate(city))[1][:hours]

    def daily(self, city: City, days: int = 7) -> List[DailyForecast]:
        _check_range("days", days, MAX_FORECAST_DAYS)
        return self._om.forecast(self.locate(city))[2][:days]

    def air_quality(self, city: City) -> AirQuality:
        return self._om.air_quality(self.locate(city))[0]

    def air_quality_forecast(self, city: City, days: int = 5) -> List[AirQualityDay]:
        _check_range("days", days, MAX_AIR_QUALITY_DAYS)
        return self._om.air_quality(self.locate(city))[1][:days]

    # ------------------------------------------------------------------ AccuWeather
    def accuweather_data(self, city: City) -> AccuWeatherData:
        """AccuWeather extras. Unlike ``report()``, errors are raised here."""
        if self._accu is None:
            raise ParsWeatherError("AccuWeather is disabled (accuweather=False)")
        location = self.locate(city)
        return self._accu.fetch(location.name, location.country_code)

    # ------------------------------------------------------------------ satellite
    def satellite_animation_url(self) -> str:
        return havajanah.animated_satellite_url(self._http)

    def earth_image_url(self) -> str:
        return havajanah.earth_satellite_image_url(self._http)

    # ------------------------------------------------------------------ combined
    def report(self, city: City, days: int = 7, hours: int = 24, air_quality_days: int = 5) -> WeatherReport:
        """Everything in one object. Only Open-Meteo forecast data is mandatory."""
        _check_range("days", days, MAX_FORECAST_DAYS)
        _check_range("hours", hours, MAX_FORECAST_DAYS * 24)
        _check_range("air_quality_days", air_quality_days, MAX_AIR_QUALITY_DAYS)

        location = self.locate(city)
        current, hourly, daily, units = self._om.forecast(location)
        warnings: List[str] = []

        air: Optional[AirQuality] = None
        air_days: List[AirQualityDay] = []
        try:
            air, all_air_days = self._om.air_quality(location)
            air_days = all_air_days[:air_quality_days]
        except ParsWeatherError as exc:
            warnings.append(f"Air quality unavailable: {exc}")

        accu: Optional[AccuWeatherData] = None
        if self._accu is not None:
            try:
                accu = self._accu.fetch(location.name, location.country_code)
                if accu.missing:
                    warnings.append("AccuWeather fields not found: " + ", ".join(accu.missing))
            except ParsWeatherError as exc:
                warnings.append(f"AccuWeather unavailable: {exc}")

        return WeatherReport(location=location, units=units, current=current,
                             hourly=hourly[:hours], daily=daily[:days], air_quality=air,
                             air_quality_daily=air_days, accuweather=accu, warnings=warnings)
