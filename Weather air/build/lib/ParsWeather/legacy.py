"""Backward-compatible ``WeatherForecast`` API from ParsWeather 1.x.

Old code such as ``from ParsWeather import WeatherForecast as wf`` keeps working.
Differences from 1.x: numbers come from Open-Meteo (stable), AccuWeather is used
only where it is the only source, and errors are still returned as Persian
messages (not raised), as before. New code should use :class:`ParsWeather.ParsWeather`.
"""
from __future__ import annotations

import functools
import random
import time
import warnings
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import havajanah
from .accuweather import AccuWeather
from .client import ParsWeather
from .exceptions import ParsWeatherError

_client: Optional[ParsWeather] = None


def _c() -> ParsWeather:
    global _client
    if _client is None:
        warnings.warn("WeatherForecast is the legacy API; use ParsWeather.ParsWeather instead.",
                      DeprecationWarning, stacklevel=3)
        _client = ParsWeather(lang="fa")
    return _client


def _safe(func: Callable[..., Any]) -> Callable[..., Any]:
    """Legacy behaviour: return a Persian error message instead of raising."""
    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return func(*args, **kwargs)
        except ParsWeatherError as exc:
            return f"خطا: {exc}"
    return wrapper


def _deg(value: Optional[float]) -> Optional[str]:
    return None if value is None else f"{value:g}°"


class WeatherForecast:
    @classmethod
    @_safe
    def get_GEO(cls, city_name: str) -> str:
        loc = _c().locate(city_name)
        return AccuWeather(_c()._http).location_key(loc.name, loc.country_code)

    @classmethod
    @_safe
    def get_temperature(cls, city_name: str) -> Optional[str]:
        return _deg(_c().current(city_name).temperature)

    @classmethod
    @_safe
    def get_realfeel(cls, city_name: str) -> Optional[str]:
        try:
            real_feel = _c().accuweather_data(city_name).real_feel
        except ParsWeatherError:
            real_feel = None
        return real_feel or _deg(_c().current(city_name).feels_like)

    @classmethod
    @_safe
    def get_wind(cls, city_name: str) -> str:
        cur = _c().current(city_name)
        return f"{cur.wind_speed:g} km/h {cur.wind_compass or ''}".strip()

    @classmethod
    @_safe
    def get_air_quality(cls, city_name: str) -> Optional[str]:
        return _c().air_quality(city_name).category

    @classmethod
    @_safe
    def get_air_quality_aqi(cls, city_name: str) -> Tuple[Any, ...]:
        aq = _c().air_quality(city_name)
        return (None if aq.us_aqi is None else f"{aq.us_aqi:g}", "US AQI", aq.category, "")

    @classmethod
    @_safe
    def get_weather_forecast_air_aqi(cls, city_name: str) -> List[Dict[str, Any]]:
        from datetime import date
        days = _c().air_quality_forecast(city_name, 5)
        return [{"day_of_week": date.fromisoformat(d.date).strftime("%A"), "date": d.date,
                 "aqi": d.us_aqi_max} for d in days]

    @classmethod
    @_safe
    def get_dust_dander_data(cls, city_name: str) -> Any:
        return _c().accuweather_data(city_name).dust_dander or "داده‌ها پیدا نشدند"

    @classmethod
    @_safe
    def get_weather_forecast(cls, city_name: str) -> List[Dict[str, Any]]:
        return [{"تاریخ": d.date, "دمای بالا": _deg(d.temp_max), "دمای پایین": _deg(d.temp_min),
                 "وضعیت آب و هوا": d.condition} for d in _c().daily(city_name, 7)]

    @classmethod
    @_safe
    def get_radar_image_link(cls, city_name: str) -> str:
        url = _c().accuweather_data(city_name).radar_image_url
        if not url:
            return "تصویر رادار یافت نشد."
        return f"{url}?t={int(time.time())}_{random.randint(1000, 9999)}"

    @classmethod
    @_safe
    def get_sun_times(cls, city_name: str) -> Any:
        try:
            sun = _c().accuweather_data(city_name).sun_times
        except ParsWeatherError:
            sun = {}
        if sun:
            return sun
        today = _c().daily(city_name, 1)[0]
        return {"خورشید": {"طلوع": today.sunrise, "غروب": today.sunset}}

    @classmethod
    @_safe
    def get_forecast_details(cls, city_name: str) -> Tuple[str, str]:
        data = _c().accuweather_data(city_name)
        return data.local_forecast_title or "خبر ندارم", data.local_forecast_text or ""

    @classmethod
    @_safe
    def get_title(cls, city_name: str) -> str:
        return _c().locate(city_name).display_name

    @classmethod
    @_safe
    def get_health_activities(cls, city_name: str) -> Any:
        items = _c().accuweather_data(city_name).health_activities
        return [f"{k}: {v}" for k, v in items.items()] or "هیچ اطلاعاتی یافت نشد."

    @classmethod
    @_safe
    def get_pollutant_info(cls, city_name: str) -> Any:
        return _c().accuweather_data(city_name).pollutants or "اطلاعاتی یافت نشد."

    @classmethod
    @_safe
    def get_daily_weather_info(cls, city_name: str, target_date: str) -> Any:
        """``target_date`` is ``"MM/DD"``, e.g. ``"12/25"``."""
        for d in _c().daily(city_name, 16):
            if d.date[5:].replace("-", "/") == target_date:
                return {"تاریخ": target_date, "دمای بالا": _deg(d.temp_max), "دمای پایین": _deg(d.temp_min),
                        "احتمال بارش": None if d.precipitation_probability is None else f"{d.precipitation_probability:g}%",
                        "وضعیت هوا": d.condition,
                        "سرعت باد": None if d.wind_speed_max is None else f"{d.wind_speed_max:g} km/h"}
        return "تاریخ موردنظر یافت نشد."

    @classmethod
    @_safe
    def download_specific_image(cls, url: str = havajanah.HOME_URL) -> str:
        return havajanah.animated_satellite_url(_c()._http, url)

    @classmethod
    @_safe
    def get_earth_satellite_image_url(cls) -> str:
        return havajanah.earth_satellite_image_url(_c()._http)
