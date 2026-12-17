"""Open-Meteo provider: geocoding, forecast and air quality (free, no API key)."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from .codes import aqi_category, degrees_to_compass, describe_weather_code
from .countries import country_name
from .exceptions import CityNotFoundError, ParseError
from .models import (AirQuality, AirQualityDay, CurrentWeather, DailyForecast,
                     HourlyForecast, Location)

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

MAX_FORECAST_DAYS = 16
MAX_AIR_QUALITY_DAYS = 7

_CURRENT = ("temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,"
            "weather_code,cloud_cover,pressure_msl,wind_speed_10m,wind_direction_10m,wind_gusts_10m,"
            "dew_point_2m,visibility,uv_index")
_HOURLY = ("temperature_2m,relative_humidity_2m,apparent_temperature,precipitation_probability,"
           "precipitation,weather_code,wind_speed_10m")
_DAILY = ("weather_code,temperature_2m_max,temperature_2m_min,apparent_temperature_max,"
          "apparent_temperature_min,sunrise,sunset,uv_index_max,precipitation_sum,"
          "precipitation_probability_max,wind_speed_10m_max,wind_gusts_10m_max,daylight_duration,"
          "sunshine_duration,precipitation_hours,snowfall_sum,wind_direction_10m_dominant")
_AQ_CURRENT = "us_aqi,european_aqi,pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone,dust"
_AQ_HOURLY = "us_aqi,pm10,pm2_5,dust"

_UNIT_PARAMS = {
    "metric": {"temperature_unit": "celsius", "wind_speed_unit": "kmh", "precipitation_unit": "mm"},
    "imperial": {"temperature_unit": "fahrenheit", "wind_speed_unit": "mph", "precipitation_unit": "inch"},
}


def _get(block: Dict[str, Any], key: str, index: int = 0) -> Any:
    column = block.get(key)
    return column[index] if isinstance(column, list) and index < len(column) else None


def _hours(seconds: Optional[float]) -> Optional[float]:
    return None if seconds is None else round(seconds / 3600, 2)


def _max(values: List[Optional[float]]) -> Optional[float]:
    present = [v for v in values if v is not None]
    return max(present) if present else None


def parse_forecast(data: Dict[str, Any], lang: str = "en"
                   ) -> Tuple[CurrentWeather, List[HourlyForecast], List[DailyForecast], Dict[str, str]]:
    """Turn a raw Open-Meteo forecast response into models (all available hours/days)."""
    cur = data.get("current")
    if not isinstance(cur, dict) or "time" not in cur:
        raise ParseError("Open-Meteo forecast response has no 'current' block")

    code = cur.get("weather_code")
    is_day = cur.get("is_day")
    current = CurrentWeather(
        time=cur["time"],
        temperature=cur.get("temperature_2m"),
        feels_like=cur.get("apparent_temperature"),
        humidity=cur.get("relative_humidity_2m"),
        pressure=cur.get("pressure_msl"),
        wind_speed=cur.get("wind_speed_10m"),
        wind_direction=cur.get("wind_direction_10m"),
        wind_compass=degrees_to_compass(cur.get("wind_direction_10m"), lang),
        wind_gusts=cur.get("wind_gusts_10m"),
        cloud_cover=cur.get("cloud_cover"),
        precipitation=cur.get("precipitation"),
        weather_code=code,
        condition=describe_weather_code(code, lang),
        is_day=None if is_day is None else bool(is_day),
        dew_point=cur.get("dew_point_2m"),
        visibility=cur.get("visibility"),
        uv_index=cur.get("uv_index"),
    )

    hourly_block = data.get("hourly") or {}
    times = hourly_block.get("time") or []
    start = next((i for i, t in enumerate(times) if t[:13] >= current.time[:13]), 0)
    hourly = []
    for i in range(start, len(times)):
        c = _get(hourly_block, "weather_code", i)
        hourly.append(HourlyForecast(
            time=times[i],
            temperature=_get(hourly_block, "temperature_2m", i),
            feels_like=_get(hourly_block, "apparent_temperature", i),
            humidity=_get(hourly_block, "relative_humidity_2m", i),
            precipitation_probability=_get(hourly_block, "precipitation_probability", i),
            precipitation=_get(hourly_block, "precipitation", i),
            wind_speed=_get(hourly_block, "wind_speed_10m", i),
            weather_code=c,
            condition=describe_weather_code(c, lang),
        ))

    daily_block = data.get("daily") or {}
    daily = []
    for i, date in enumerate(daily_block.get("time") or []):
        c = _get(daily_block, "weather_code", i)
        daily.append(DailyForecast(
            date=date,
            temp_max=_get(daily_block, "temperature_2m_max", i),
            temp_min=_get(daily_block, "temperature_2m_min", i),
            feels_like_max=_get(daily_block, "apparent_temperature_max", i),
            feels_like_min=_get(daily_block, "apparent_temperature_min", i),
            precipitation_sum=_get(daily_block, "precipitation_sum", i),
            precipitation_probability=_get(daily_block, "precipitation_probability_max", i),
            wind_speed_max=_get(daily_block, "wind_speed_10m_max", i),
            wind_gusts_max=_get(daily_block, "wind_gusts_10m_max", i),
            uv_index_max=_get(daily_block, "uv_index_max", i),
            sunrise=_get(daily_block, "sunrise", i),
            sunset=_get(daily_block, "sunset", i),
            weather_code=c,
            condition=describe_weather_code(c, lang),
            daylight_hours=_hours(_get(daily_block, "daylight_duration", i)),
            sunshine_hours=_hours(_get(daily_block, "sunshine_duration", i)),
            precipitation_hours=_get(daily_block, "precipitation_hours", i),
            snowfall_sum=_get(daily_block, "snowfall_sum", i),
            wind_direction_dominant=_get(daily_block, "wind_direction_10m_dominant", i),
            wind_compass_dominant=degrees_to_compass(_get(daily_block, "wind_direction_10m_dominant", i), lang),
        ))

    cu = data.get("current_units") or {}
    du = data.get("daily_units") or {}
    units = {
        "temperature": cu.get("temperature_2m", "°C"),
        "wind_speed": cu.get("wind_speed_10m", "km/h"),
        "precipitation": du.get("precipitation_sum", cu.get("precipitation", "mm")),
        "pressure": cu.get("pressure_msl", "hPa"),
        "humidity": cu.get("relative_humidity_2m", "%"),
        "visibility": cu.get("visibility", "m"),
    }
    return current, hourly, daily, units


def parse_air_quality(data: Dict[str, Any], lang: str = "en") -> Tuple[AirQuality, List[AirQualityDay]]:
    """Turn a raw Open-Meteo air-quality response into the current reading and daily maxima."""
    cur = data.get("current")
    if not isinstance(cur, dict) or "time" not in cur:
        raise ParseError("Open-Meteo air-quality response has no 'current' block")

    current = AirQuality(
        time=cur["time"],
        us_aqi=cur.get("us_aqi"),
        european_aqi=cur.get("european_aqi"),
        category=aqi_category(cur.get("us_aqi"), lang),
        pm2_5=cur.get("pm2_5"),
        pm10=cur.get("pm10"),
        carbon_monoxide=cur.get("carbon_monoxide"),
        nitrogen_dioxide=cur.get("nitrogen_dioxide"),
        sulphur_dioxide=cur.get("sulphur_dioxide"),
        ozone=cur.get("ozone"),
        dust=cur.get("dust"),
    )

    hourly = data.get("hourly") or {}
    by_date: Dict[str, List[int]] = {}
    for i, t in enumerate(hourly.get("time") or []):
        by_date.setdefault(t[:10], []).append(i)

    def peak(key: str, idx: List[int]) -> Optional[float]:
        return _max([_get(hourly, key, i) for i in idx])

    days = []
    for date, idx in by_date.items():
        aqi = peak("us_aqi", idx)
        days.append(AirQualityDay(date=date, us_aqi_max=aqi, category=aqi_category(aqi, lang),
                                  pm2_5_max=peak("pm2_5", idx), pm10_max=peak("pm10", idx),
                                  dust_max=peak("dust", idx)))
    return current, days


class OpenMeteo:
    def __init__(self, http: Any, lang: str = "fa", units: str = "metric") -> None:
        if units not in _UNIT_PARAMS:
            raise ValueError("units must be 'metric' or 'imperial'")
        self._http = http
        self.lang = lang
        self.units = units

    def search_raw(self, query: str, count: int = 1, country_code: Optional[str] = None,
                   language: Optional[str] = None) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {"name": query, "count": count, "language": language or self.lang,
                                  "format": "json"}
        if country_code:
            params["countryCode"] = country_code.upper()
        data = self._http.get_json(GEOCODING_URL, params)
        return list((data or {}).get("results") or [])

    def to_location(self, r: Dict[str, Any]) -> Location:
        code = r.get("country_code")
        return Location(name=r["name"], latitude=r["latitude"], longitude=r["longitude"],
                        country=country_name(code, self.lang, r.get("country")), country_code=code,
                        region=r.get("admin1"), timezone=r.get("timezone"),
                        elevation=r.get("elevation"), population=r.get("population"))

    def geocode(self, query: str, count: int = 1, country_code: Optional[str] = None) -> List[Location]:
        results = self.search_raw(query, count, country_code)
        if not results:
            raise CityNotFoundError(f"No location found for {query!r}")
        return [self.to_location(r) for r in results]

    def forecast(self, location: Location) -> Tuple[CurrentWeather, List[HourlyForecast],
                                                     List[DailyForecast], Dict[str, str]]:
        # One request always fetches everything; callers slice. This lets current(),
        # hourly() and daily() share a single cached response.
        params = {"latitude": location.latitude, "longitude": location.longitude,
                  "current": _CURRENT, "hourly": _HOURLY, "daily": _DAILY,
                  "timezone": "auto", "forecast_days": MAX_FORECAST_DAYS,
                  **_UNIT_PARAMS[self.units]}
        return parse_forecast(self._http.get_json(FORECAST_URL, params), self.lang)

    def air_quality(self, location: Location) -> Tuple[AirQuality, List[AirQualityDay]]:
        params = {"latitude": location.latitude, "longitude": location.longitude,
                  "current": _AQ_CURRENT, "hourly": _AQ_HOURLY, "timezone": "auto",
                  "forecast_days": MAX_AIR_QUALITY_DAYS}
        return parse_air_quality(self._http.get_json(AIR_QUALITY_URL, params), self.lang)
