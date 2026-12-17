import unittest
from unittest import mock

import ParsWeather.legacy as legacy
from ParsWeather import (CityNotFoundError, Location, NetworkError, ParsWeather, ParsWeatherError,
                         WeatherForecast)
from ParsWeather.http import HttpClient

from . import fixtures as fx


def make(**kwargs):
    http = fx.FakeHttp(kwargs.pop("routes", None), kwargs.pop("fail", None))
    kwargs.setdefault("accuweather", True)
    lang = kwargs.pop("lang", "en")
    return ParsWeather(lang=lang, http=http, **kwargs), http


class ClientTest(unittest.TestCase):
    def test_locate_caches_and_returns_location(self):
        pw, http = make()
        loc = pw.locate("Tehran")
        self.assertEqual((loc.name, loc.country_code, loc.timezone), ("Tehran", "IR", "Asia/Tehran"))
        self.assertEqual(loc.display_name, "Tehran, Iran")
        pw.locate(" tehran ")
        self.assertEqual(sum("geocoding" in c for c in http.calls), 1)

    def test_locate_accepts_location_without_request(self):
        pw, http = make()
        pw.current(Location("X", 1.0, 2.0))
        self.assertFalse(any("geocoding" in c for c in http.calls))

    def test_city_not_found(self):
        pw, _ = make(routes={"geocoding-api": {}})
        with self.assertRaises(CityNotFoundError):
            pw.locate("Nowhereville")

    def test_simple_accessors(self):
        pw, _ = make()
        self.assertEqual(pw.current("Tehran").temperature, 9.4)
        self.assertEqual(len(pw.hourly("Tehran", 6)), 6)
        self.assertEqual(len(pw.daily("Tehran", 2)), 2)
        self.assertEqual(pw.air_quality("Tehran").us_aqi, 87)
        self.assertEqual(len(pw.air_quality_forecast("Tehran", 1)), 1)

    def test_argument_validation(self):
        pw, _ = make()
        for call in (lambda: pw.daily("Tehran", 0), lambda: pw.daily("Tehran", 17),
                     lambda: pw.air_quality_forecast("Tehran", 8), lambda: pw.hourly("Tehran", 0)):
            with self.assertRaises(ValueError):
                call()
        with self.assertRaises(ValueError):
            ParsWeather(lang="de")
        with self.assertRaises(ValueError):
            ParsWeather(units="kelvin")

    def test_full_report(self):
        pw, _ = make()
        r = pw.report("Tehran", days=2, hours=5, air_quality_days=1)
        self.assertEqual(r.location.name, "Tehran")
        self.assertEqual((len(r.daily), len(r.hourly), len(r.air_quality_daily)), (2, 5, 1))
        self.assertEqual(r.air_quality.category, "Moderate")
        self.assertEqual(r.accuweather.real_feel, "9°")
        self.assertEqual(r.accuweather.health_activities["Running"], "Good")
        self.assertEqual(r.accuweather.aqi["value"], "87")
        self.assertEqual(r.warnings, [])
        self.assertEqual(r.to_dict()["current"]["temperature"], 9.4)

    def test_accuweather_failure_degrades_to_warning(self):
        pw, _ = make(fail=["accuweather.com"])
        r = pw.report("Tehran")
        self.assertIsNone(r.accuweather)
        self.assertEqual(r.current.temperature, 9.4)
        self.assertTrue(any("AccuWeather unavailable" in w for w in r.warnings))

    def test_partial_accuweather_reports_missing_fields(self):
        pw, _ = make(fail=["/health-activities/", "/air-quality-index/"])
        r = pw.report("Tehran")
        self.assertEqual(r.accuweather.real_feel, "9°")
        self.assertIn("health_activities", r.accuweather.missing)
        self.assertIn("aqi", r.accuweather.missing)
        self.assertTrue(any("fields not found" in w for w in r.warnings))

    def test_air_quality_failure_degrades_to_warning(self):
        pw, _ = make(fail=["air-quality-api"])
        r = pw.report("Tehran")
        self.assertIsNone(r.air_quality)
        self.assertTrue(any("Air quality unavailable" in w for w in r.warnings))

    def test_forecast_failure_is_fatal(self):
        pw, _ = make(fail=["api.open-meteo.com/v1/forecast"])
        with self.assertRaises(NetworkError):
            pw.report("Tehran")

    def test_accuweather_disabled(self):
        pw, http = make(accuweather=False)
        r = pw.report("Tehran")
        self.assertIsNone(r.accuweather)
        self.assertFalse(any("accuweather.com" in c for c in http.calls))
        with self.assertRaises(ParsWeatherError):
            pw.accuweather_data("Tehran")

    def test_country_code_prefers_matching_autocomplete_entry(self):
        routes = {"web-api/autocomplete": [{"key": "1", "country": {"id": "US"}},
                                            {"key": "210841", "country": {"id": "IR"}}]}
        pw, http = make(routes=routes)
        pw.accuweather_data("Tehran")
        self.assertTrue(any("key=210841" in c for c in http.calls))


class GlobalCitiesTest(unittest.TestCase):
    @staticmethod
    def geocoder(calls, table):
        def respond(params):
            calls.append(dict(params))
            key = (params["name"], params.get("countryCode"), params["language"])
            return {"results": table[key]} if key in table else {}
        return respond

    def test_persian_city_uses_alias_and_country_filter(self):
        calls = []
        row = dict(fx.GEOCODING["results"][0])
        pw, _ = make(lang="fa", routes={"geocoding-api": self.geocoder(calls, {("Tehran", "IR", "fa"): [row]})})
        loc = pw.locate("تهران")
        self.assertEqual(calls[0]["name"], "Tehran")
        self.assertEqual(calls[0]["countryCode"], "IR")
        self.assertEqual(loc.country, "ایران")
        self.assertEqual(loc.country_code, "IR")

    def test_world_city_with_persian_country(self):
        calls = []
        paris = {"name": "Paris", "latitude": 48.85, "longitude": 2.35, "country_code": "FR",
                 "country": "France", "admin1": "Île-de-France", "timezone": "Europe/Paris"}
        pw, _ = make(lang="fa", routes={"geocoding-api": self.geocoder(calls, {("Paris", "FR", "fa"): [paris]})})
        loc = pw.locate("هوای پاریس فرانسه".replace("هوای ", ""))
        self.assertEqual((loc.name, loc.country), ("Paris", "فرانسه"))

    def test_unknown_country_code_keeps_api_name(self):
        row = {"name": "X", "latitude": 1, "longitude": 2, "country_code": "ZZ", "country": "Zedland"}
        pw, _ = make(lang="fa", routes={"geocoding-api": {"results": [row]}})
        self.assertEqual(pw.locate("X").country, "Zedland")

    def test_english_region_hint_fallback(self):
        calls = []
        fr = {"name": "Paris", "latitude": 48.8, "longitude": 2.3, "country_code": "FR", "country": "France", "admin1": "Île-de-France"}
        tx = {"name": "Paris", "latitude": 33.6, "longitude": -95.5, "country_code": "US", "country": "United States", "admin1": "Texas"}
        table = {("Paris", None, "en"): [fr, tx]}
        pw, _ = make(lang="en", routes={"geocoding-api": self.geocoder(calls, table)})
        loc = pw.locate("Paris Texas")
        self.assertEqual((loc.region, loc.country_code), ("Texas", "US"))

    def test_search_returns_several_results(self):
        rows = [dict(fx.GEOCODING["results"][0], name=f"Tehran{i}") for i in range(3)]
        pw, _ = make(routes={"geocoding-api": {"results": rows}})
        self.assertEqual(len(pw.search("Tehran", 3)), 3)

    def test_unknown_and_empty_queries(self):
        pw, _ = make(routes={"geocoding-api": {}})
        for bad in ("Nowhereville", "   "):
            with self.assertRaises(CityNotFoundError):
                pw.locate(bad)


class StubResponse:
    url = "https://example.com/final"
    text = "hello"

    def raise_for_status(self):
        pass

    def json(self):
        return {"ok": True}


class StubSession:
    def __init__(self):
        self.headers = {}
        self.count = 0

    def mount(self, *_):
        pass

    def get(self, *_, **__):
        self.count += 1
        return StubResponse()


class HttpClientTest(unittest.TestCase):
    def test_cache_hits_and_expiry(self):
        session = StubSession()
        http = HttpClient(session=session, cache_ttl=300)
        self.assertEqual(http.get_json("https://x/api", {"a": 1}), {"ok": True})
        http.get_json("https://x/api", {"a": 1})
        self.assertEqual(session.count, 1)
        http.get_json("https://x/api", {"a": 2})
        self.assertEqual(session.count, 2)
        http.clear_cache()
        http.get_json("https://x/api", {"a": 1})
        self.assertEqual(session.count, 3)

    def test_cache_disabled(self):
        session = StubSession()
        http = HttpClient(session=session, cache_ttl=0)
        http.get_text("https://x/")
        http.get_text("https://x/")
        self.assertEqual(session.count, 2)

    def test_redirect_resolution(self):
        self.assertEqual(HttpClient(session=StubSession()).resolve_redirect("https://x/"),
                         "https://example.com/final")


class LegacyApiTest(unittest.TestCase):
    def setUp(self):
        self.http = fx.FakeHttp()
        patcher = mock.patch.object(legacy, "_client", ParsWeather(lang="fa", http=self.http, accuweather=True))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_values(self):
        self.assertEqual(WeatherForecast.get_temperature("Tehran"), "9.4°")
        self.assertEqual(WeatherForecast.get_realfeel("Tehran"), "9°")
        self.assertEqual(WeatherForecast.get_GEO("Tehran"), "210841")
        self.assertEqual(WeatherForecast.get_air_quality_aqi("Tehran")[0], "87")
        self.assertEqual(WeatherForecast.get_forecast_details("Tehran"),
                         ("Cloudy and cold", "Rain arrives tomorrow."))
        self.assertEqual(WeatherForecast.get_health_activities("Tehran"), ["Running: Good", "Hiking: Fair"])

    def test_realfeel_falls_back_to_open_meteo(self):
        self.http.fail = ["accuweather.com"]
        self.assertEqual(WeatherForecast.get_realfeel("Tehran"), "7.1°")

    def test_daily_info_by_date(self):
        info = WeatherForecast.get_daily_weather_info("Tehran", "12/17")
        self.assertEqual(info["دمای بالا"], "8°")
        self.assertEqual(info["احتمال بارش"], "80%")
        self.assertEqual(WeatherForecast.get_daily_weather_info("Tehran", "01/01"), "تاریخ موردنظر یافت نشد.")

    def test_errors_are_returned_not_raised(self):
        self.http.routes["geocoding-api"] = {}
        self.assertTrue(WeatherForecast.get_temperature("Nowhere").startswith("خطا:"))


if __name__ == "__main__":
    unittest.main()
