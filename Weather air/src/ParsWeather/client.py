"""High-level client: Open-Meteo as the core data source, AccuWeather as enrichment."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Union

from . import havajanah
from .accuweather import AccuWeather
from .exceptions import CityNotFoundError, ParsWeatherError
from .http import HttpClient
from .models import (AccuWeatherData, AirQuality, AirQualityDay, CurrentWeather,
                     DailyForecast, HourlyForecast, Location, WeatherReport)
from .countries import normalize
from .openmeteo import MAX_AIR_QUALITY_DAYS, MAX_FORECAST_DAYS, OpenMeteo
from .places import candidates, english_hint_split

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
        accuweather: opt in to the AccuWeather scraping layer. It is off by default because
            AccuWeather blocks automated requests (HTTP 403) from many networks.
        country_code: optional ISO country code (e.g. ``"IR"``) to bias city search.
        http: custom transport (see :class:`ParsWeather.http.HttpClient`).
    """

    def __init__(self, *, lang: str = "fa", units: str = "metric", accuweather: bool = False,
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
    def _resolve(self, query: str, count: int) -> List[Location]:
        text = query.strip()
        if not text:
            raise CityNotFoundError("Empty city name")
        for name, code in candidates(text, self.country_code):
            results = self._om.search_raw(name, count, code)
            if results:
                return [self._om.to_location(r) for r in results]
        # "Paris Texas" / "Springfield Missouri": last word(s) as country or region hint (English data)
        for city, hint in english_hint_split(text):
            matches = [r for r in self._om.search_raw(city, 10, None, language="en")
                       if hint in {str(r.get("country", "")).lower(), str(r.get("admin1", "")).lower(),
                                   str(r.get("country_code", "")).lower()}]
            if matches:
                return [self._om.to_location(r) for r in matches[:count]]
        raise CityNotFoundError(f"No location found for {text!r}")

    def locate(self, city: City) -> Location:
        """Resolve a city name (Persian or English, optionally followed by a country) to a :class:`Location`."""
        if isinstance(city, Location):
            return city
        key = normalize(city)
        if key not in self._locations:
            if len(self._locations) >= 2000:
                self._locations.clear()
            self._locations[key] = self._resolve(city, 1)[0]
        return self._locations[key]

    def search(self, query: str, count: int = 5) -> List[Location]:
        """Return several matching locations (useful for letting a user choose)."""
        return self._resolve(query, count)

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
