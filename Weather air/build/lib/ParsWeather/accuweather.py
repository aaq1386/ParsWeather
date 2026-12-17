"""AccuWeather enrichment layer (best-effort HTML scraping).

AccuWeather has no public free API, so this module reads the same pages a browser
sees. The parsers are pure functions over HTML, so when the site changes only the
selectors in this file need updating, and the rest of the library keeps working
because Open-Meteo does not depend on any of it.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from bs4 import BeautifulSoup
from bs4.element import Tag

from .exceptions import CityNotFoundError, ParseError, ParsWeatherError
from .models import AccuWeatherData

BASE_URL = "https://www.accuweather.com"
_REAL_FEEL_LABEL = re.compile(r"RealFeel\s*[®™]?", re.IGNORECASE)


# --------------------------------------------------------------------------- helpers
def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


def _text(node: Optional[Tag]) -> Optional[str]:
    if node is None:
        return None
    value = " ".join(node.get_text(" ").split())
    return value or None


def _select_text(root: Any, selector: str) -> Optional[str]:
    return _text(root.select_one(selector))


# --------------------------------------------------------------------------- parsers
def parse_forecast_page(html: str) -> Dict[str, Any]:
    """Main forecast page: temperature, RealFeel, radar, summary, sun times, dust & dander."""
    soup = _soup(html)

    real_feel = _select_text(soup, ".real-feel")
    if real_feel:
        real_feel = _REAL_FEEL_LABEL.sub("", real_feel).strip() or None

    radar = soup.select_one("a.static-radar-map-recommended img")
    radar_url = (radar.get("data-src") or radar.get("src")) if radar else None

    summary = soup.select_one("a.local-forecast-summary")

    sun_times: Dict[str, Dict[str, str]] = {}
    for item in soup.select(".sunrise-sunset__item"):
        phrase = _select_text(item, ".sunrise-sunset__phrase")
        if not phrase:
            continue
        entries = {}
        for row in item.select(".sunrise-sunset__times-item"):
            label = _select_text(row, ".sunrise-sunset__times-label")
            value = _select_text(row, ".sunrise-sunset__times-value")
            if label and value:
                entries[label] = value
        if entries:
            sun_times[phrase] = entries

    dust = None
    dust_node = soup.select_one('a[data-slug="dust-dander"]')
    if dust_node is not None:
        dust = {k: v for k, v in {
            "name": _select_text(dust_node, ".health-activities__item__name"),
            "category": _select_text(dust_node, ".health-activities__item__category"),
            "unsupported_category": _select_text(dust_node, ".health-activities__item__category__unsupported"),
        }.items() if v} or None

    return {
        "temperature": _select_text(soup, ".temp"),
        "real_feel": real_feel,
        "radar_image_url": radar_url,
        "local_forecast_title": _select_text(summary, "h2") if summary else None,
        "local_forecast_text": _select_text(summary, "p") if summary else None,
        "sun_times": sun_times,
        "dust_dander": dust,
    }


def parse_health_page(html: str) -> Dict[str, str]:
    """Health & activities page: {activity name: status text}."""
    result = {}
    for card in _soup(html).select("a.index-list-card"):
        name = _select_text(card, ".index-name")
        status = _select_text(card, ".index-status-text")
        if name and status:
            result[name] = status
    return result


def parse_air_quality_page(html: str) -> Tuple[Optional[Dict[str, Optional[str]]], Dict[str, Dict[str, str]]]:
    """Air-quality page: (overall AQI info, per-pollutant info)."""
    soup = _soup(html)

    value = _select_text(soup, ".aq-number-wrapper .aq-number")
    aqi = None
    if value:
        aqi = {
            "value": value,
            "unit": _select_text(soup, ".aq-number-wrapper .aq-unit"),
            "category": _select_text(soup, ".air-quality-data .category-text"),
            "statement": _select_text(soup, ".air-quality-data .statement"),
        }

    pollutants = {}
    for block in soup.select(".air-quality-pollutant"):
        name = _select_text(block, "h3")
        concentration = _select_text(block, ".pollutant-concentration")
        if name and concentration:
            pollutants[name] = {"concentration": concentration,
                                "statement": _select_text(block, ".statement") or ""}
    return aqi, pollutants


# --------------------------------------------------------------------------- provider
class AccuWeather:
    def __init__(self, http: Any) -> None:
        self._http = http

    def location_key(self, query: str, country_code: Optional[str] = None) -> str:
        data = self._http.get_json(f"{BASE_URL}/web-api/autocomplete",
                                   {"query": query, "language": "en-us"})
        if not isinstance(data, list) or not data:
            raise CityNotFoundError(f"AccuWeather has no location for {query!r}")
        chosen: Dict[str, Any] = data[0]
        if country_code:
            for entry in data:
                country = entry.get("country")
                cid = country.get("id") if isinstance(country, dict) else country
                if isinstance(cid, str) and cid.upper() == country_code.upper():
                    chosen = entry
                    break
        key = chosen.get("key")
        if not key:
            raise ParseError("AccuWeather autocomplete result has no 'key'")
        return str(key)

    def page_url(self, key: str, section: str = "weather-forecast") -> str:
        redirect = f"{BASE_URL}/web-api/three-day-redirect?key={key}&postalCode="
        final = self._http.resolve_redirect(redirect).replace("/en/", "/fa/", 1)
        return final if section == "weather-forecast" else final.replace("/weather-forecast/", f"/{section}/", 1)

    def fetch(self, query: str, country_code: Optional[str] = None) -> AccuWeatherData:
        """Fetch and parse the forecast, air-quality and health pages for a city.

        The main page must load (otherwise the error propagates). The two secondary
        pages are optional: if one fails, its fields are reported in ``missing``.
        """
        key = self.location_key(query, country_code)
        url = self.page_url(key)
        main = parse_forecast_page(self._http.get_text(url))

        missing: List[str] = [name for name, value in main.items() if not value]
        health: Dict[str, str] = {}
        aqi: Optional[Dict[str, Optional[str]]] = None
        pollutants: Dict[str, Dict[str, str]] = {}

        try:
            health = parse_health_page(self._http.get_text(self.page_url(key, "health-activities")))
        except ParsWeatherError:
            pass
        if not health:
            missing.append("health_activities")

        try:
            aqi, pollutants = parse_air_quality_page(self._http.get_text(self.page_url(key, "air-quality-index")))
        except ParsWeatherError:
            pass
        if aqi is None:
            missing.append("aqi")
        if not pollutants:
            missing.append("pollutants")

        return AccuWeatherData(url=url, health_activities=health, aqi=aqi, pollutants=pollutants,
                               missing=tuple(missing), **main)
