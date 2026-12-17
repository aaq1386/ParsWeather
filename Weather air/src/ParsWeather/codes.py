"""Static lookup tables: WMO weather codes, AQI categories, wind directions."""
from __future__ import annotations

from typing import Optional

# WMO code -> (English, Persian)
WMO_CODES = {
    0: ("Clear sky", "آسمان صاف"),
    1: ("Mainly clear", "عمدتاً صاف"),
    2: ("Partly cloudy", "نیمه‌ابری"),
    3: ("Overcast", "ابری"),
    45: ("Fog", "مه"),
    48: ("Rime fog", "مه یخ‌زده"),
    51: ("Light drizzle", "نم‌نم باران ضعیف"),
    53: ("Moderate drizzle", "نم‌نم باران"),
    55: ("Dense drizzle", "نم‌نم باران شدید"),
    56: ("Light freezing drizzle", "نم‌نم باران یخ‌زده ضعیف"),
    57: ("Dense freezing drizzle", "نم‌نم باران یخ‌زده شدید"),
    61: ("Slight rain", "باران ضعیف"),
    63: ("Moderate rain", "باران متوسط"),
    65: ("Heavy rain", "باران شدید"),
    66: ("Light freezing rain", "باران یخ‌زده ضعیف"),
    67: ("Heavy freezing rain", "باران یخ‌زده شدید"),
    71: ("Slight snowfall", "بارش برف ضعیف"),
    73: ("Moderate snowfall", "بارش برف متوسط"),
    75: ("Heavy snowfall", "بارش برف شدید"),
    77: ("Snow grains", "دانه‌های برف"),
    80: ("Slight rain showers", "رگبار ضعیف"),
    81: ("Moderate rain showers", "رگبار متوسط"),
    82: ("Violent rain showers", "رگبار شدید"),
    85: ("Slight snow showers", "بارش تند برف ضعیف"),
    86: ("Heavy snow showers", "بارش تند برف شدید"),
    95: ("Thunderstorm", "رعد و برق"),
    96: ("Thunderstorm with slight hail", "رعد و برق با تگرگ ضعیف"),
    99: ("Thunderstorm with heavy hail", "رعد و برق با تگرگ شدید"),
}

# upper bound (inclusive) -> (English, Persian), US AQI scale
AQI_CATEGORIES = (
    (50, "Good", "پاک"),
    (100, "Moderate", "قابل قبول"),
    (150, "Unhealthy for sensitive groups", "ناسالم برای گروه‌های حساس"),
    (200, "Unhealthy", "ناسالم"),
    (300, "Very unhealthy", "بسیار ناسالم"),
    (float("inf"), "Hazardous", "خطرناک"),
)

_COMPASS = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
            "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW")


def _idx(lang: str) -> int:
    return 1 if lang == "fa" else 0


def describe_weather_code(code: Optional[int], lang: str = "en") -> Optional[str]:
    """Human-readable text for a WMO weather code, or None if unknown."""
    if code is None:
        return None
    entry = WMO_CODES.get(int(code))
    return entry[_idx(lang)] if entry else None


def aqi_category(aqi: Optional[float], lang: str = "en") -> Optional[str]:
    """Category name for a US AQI value, or None when the value is missing."""
    if aqi is None:
        return None
    for upper, en, fa in AQI_CATEGORIES:
        if aqi <= upper:
            return (en, fa)[_idx(lang)]
    return None


_COMPASS_FA = ("شمال", "شمال شرقی", "شرق", "جنوب شرقی", "جنوب", "جنوب غربی", "غرب", "شمال غربی")


def degrees_to_compass(degrees: Optional[float], lang: str = "en") -> Optional[str]:
    """Wind direction in degrees -> compass label (16 points in English, 8 points in Persian)."""
    if degrees is None:
        return None
    if lang == "fa":
        return _COMPASS_FA[int((degrees % 360) / 45 + 0.5) % 8]
    return _COMPASS[int((degrees % 360) / 22.5 + 0.5) % 16]
