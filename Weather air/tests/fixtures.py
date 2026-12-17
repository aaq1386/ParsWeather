"""Offline fixtures: sample API payloads, HTML pages and a fake transport."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from ParsWeather.exceptions import NetworkError

GEOCODING = {"results": [{"id": 112931, "name": "Tehran", "latitude": 35.69439, "longitude": 51.42151,
                          "elevation": 1180.0, "country_code": "IR", "timezone": "Asia/Tehran",
                          "population": 7153309, "country": "Iran", "admin1": "Tehran"}]}


def _hours(start: datetime, n: int) -> List[str]:
    return [(start + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(n)]


def forecast_payload() -> Dict[str, Any]:
    times = _hours(datetime(2026, 12, 16), 48)
    n = len(times)
    return {
        "timezone": "Asia/Tehran",
        "current_units": {"temperature_2m": "°C", "wind_speed_10m": "km/h", "precipitation": "mm",
                          "pressure_msl": "hPa", "relative_humidity_2m": "%", "visibility": "m"},
        "daily_units": {"precipitation_sum": "mm"},
        "current": {"time": "2026-12-16T14:30", "temperature_2m": 9.4, "relative_humidity_2m": 41,
                    "apparent_temperature": 7.1, "is_day": 1, "precipitation": 0.0, "weather_code": 2,
                    "cloud_cover": 55, "pressure_msl": 1021.3, "wind_speed_10m": 11.2,
                    "wind_direction_10m": 280, "wind_gusts_10m": 24.1,
                    "dew_point_2m": -3.2, "visibility": 24140.0, "uv_index": 2.5},
        "hourly": {"time": times, "temperature_2m": [float(i) for i in range(n)],
                   "relative_humidity_2m": [50] * n, "apparent_temperature": [float(i) - 1 for i in range(n)],
                   "precipitation_probability": [10] * n, "precipitation": [0.0] * n,
                   "weather_code": [3] * n, "wind_speed_10m": [8.0] * n},
        "daily": {"time": ["2026-12-16", "2026-12-17", "2026-12-18"], "weather_code": [2, 61, 71],
                  "temperature_2m_max": [11.0, 8.0, 3.0], "temperature_2m_min": [2.0, 1.0, -3.0],
                  "apparent_temperature_max": [9.0, 6.0, 0.0], "apparent_temperature_min": [0.0, -1.0, -6.0],
                  "sunrise": ["2026-12-16T07:02", "2026-12-17T07:03", "2026-12-18T07:03"],
                  "sunset": ["2026-12-16T16:58", "2026-12-17T16:58", "2026-12-18T16:59"],
                  "uv_index_max": [2.5, 1.0, 1.2], "precipitation_sum": [0.0, 4.2, 6.0],
                  "precipitation_probability_max": [5, 80, 90], "wind_speed_10m_max": [18.0, 22.0, 30.0],
                  "wind_gusts_10m_max": [35.0, 40.0, 55.0],
                  "daylight_duration": [35760.0, 35700.0, 35640.0], "sunshine_duration": [28000.0, 9000.0, 3600.0],
                  "precipitation_hours": [0.0, 6.0, 9.0], "snowfall_sum": [0.0, 0.0, 4.5],
                  "wind_direction_10m_dominant": [280, 90, 10]},
    }


def air_quality_payload() -> Dict[str, Any]:
    times = _hours(datetime(2026, 12, 16), 48)
    aqi = [60] * 24 + [160] * 24
    aqi[10] = 130  # day-1 peak
    return {
        "current": {"time": "2026-12-16T14:30", "us_aqi": 87, "european_aqi": 55, "pm10": 40.0,
                    "pm2_5": 28.5, "carbon_monoxide": 400.0, "nitrogen_dioxide": 30.0,
                    "sulphur_dioxide": 9.0, "ozone": 50.0, "dust": 3.0},
        "hourly": {"time": times, "us_aqi": aqi, "pm10": [40.0] * 48, "pm2_5": [20.0] * 48,
                   "dust": [None] * 24 + [5.0] * 24},
    }


FORECAST_HTML = """
<div class="temp">12°</div><div class="real-feel">RealFeel® 9°</div>
<a class="base-map-cta card static-radar-map-recommended"><img data-src="https://img.example/radar.png"></a>
<a class="local-forecast-summary"><h2>Cloudy and cold</h2><p>Rain arrives tomorrow.</p></a>
<div class="sunrise-sunset__item"><span class="sunrise-sunset__phrase">9 ساعت</span>
 <div class="sunrise-sunset__times">
  <div class="sunrise-sunset__times-item"><span class="sunrise-sunset__times-label">طلوع</span>
   <span class="sunrise-sunset__times-value">7:02</span></div>
  <div class="sunrise-sunset__times-item"><span class="sunrise-sunset__times-label">غروب</span>
   <span class="sunrise-sunset__times-value">16:58</span></div></div></div>
<a data-slug="dust-dander"><span class="health-activities__item__name">Dust &amp; Dander</span>
 <span class="health-activities__item__category">High</span></a>
"""

HEALTH_HTML = """
<a class="index-list-card"><div class="index-name">Running</div><div class="index-status-text">Good</div></a>
<a class="index-list-card"><div class="index-name">Hiking</div><div class="index-status-text">Fair</div></a>
"""

AIR_HTML = """
<div class="aq-number-wrapper"><div class="aq-number">87</div><div class="aq-unit">AQI</div></div>
<h3 class="air-quality-data"><p class="category-text">Moderate</p><p class="statement">Sensitive people limit exertion.</p></h3>
<div class="air-quality-pollutant"><h3>PM2.5</h3><div class="pollutant-concentration">28 μg/m³</div><div class="statement">Moderate</div></div>
"""

KEY_URL = "https://www.accuweather.com/en/ir/tehran/210841/weather-forecast/210841"


class FakeHttp:
    """Maps URL fragments to canned responses; records every call."""

    def __init__(self, routes: Optional[Dict[str, Any]] = None, fail: Optional[List[str]] = None) -> None:
        self.routes: Dict[str, Any] = {
            "geocoding-api": GEOCODING,
            "api.open-meteo.com/v1/forecast": forecast_payload(),
            "air-quality-api": air_quality_payload(),
            "web-api/autocomplete": [{"key": "210841", "country": {"id": "IR"}}],
            "/health-activities/": HEALTH_HTML,
            "/air-quality-index/": AIR_HTML,
            "/fa/ir/tehran": FORECAST_HTML,
        }
        self.routes.update(routes or {})
        self.fail = fail or []
        self.calls: List[str] = []

    def _lookup(self, url: str) -> Any:
        self.calls.append(url)
        if any(f in url for f in self.fail):
            raise NetworkError(f"simulated failure for {url}")
        for fragment, payload in self.routes.items():
            if fragment in url:
                return payload
        raise NetworkError(f"no route for {url}")

    def get_json(self, url: str, params: Optional[Dict[str, Any]] = None) -> Any:
        payload = self._lookup(url)
        return payload(params) if callable(payload) else payload

    def get_text(self, url: str, params: Optional[Dict[str, Any]] = None) -> str:
        return self._lookup(url)

    def resolve_redirect(self, url: str) -> str:
        self.calls.append(url)
        return KEY_URL
