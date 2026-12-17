import unittest

from ParsWeather import accuweather as acc
from ParsWeather.codes import aqi_category, degrees_to_compass, describe_weather_code
from ParsWeather.countries import country_name, flag_emoji, normalize
from ParsWeather.places import candidates, split_country
from ParsWeather.exceptions import ParseError
from ParsWeather.openmeteo import parse_air_quality, parse_forecast

from . import fixtures as fx


class CodesTest(unittest.TestCase):
    def test_weather_codes(self):
        self.assertEqual(describe_weather_code(0, "en"), "Clear sky")
        self.assertEqual(describe_weather_code(61, "fa"), "باران ضعیف")
        self.assertIsNone(describe_weather_code(1234))
        self.assertIsNone(describe_weather_code(None))

    def test_aqi_categories(self):
        self.assertEqual(aqi_category(50, "en"), "Good")
        self.assertEqual(aqi_category(51, "en"), "Moderate")
        self.assertEqual(aqi_category(999, "en"), "Hazardous")
        self.assertEqual(aqi_category(160, "fa"), "ناسالم")
        self.assertIsNone(aqi_category(None))

    def test_compass(self):
        self.assertEqual(degrees_to_compass(0), "N")
        self.assertEqual(degrees_to_compass(359), "N")
        self.assertEqual(degrees_to_compass(280), "W")
        self.assertIsNone(degrees_to_compass(None))


class PlacesTest(unittest.TestCase):
    def test_country_names_and_flags(self):
        self.assertEqual(country_name("ir", "fa"), "ایران")
        self.assertEqual(country_name("IR", "en", "Iran"), "Iran")
        self.assertEqual(country_name("ZZ", "fa", "Zedland"), "Zedland")
        self.assertEqual(flag_emoji("ir"), "\U0001F1EE\U0001F1F7")
        self.assertEqual(flag_emoji("IRN"), "")
        self.assertEqual(normalize("آب‌وهوا، ي"), "آب وهوا ی")

    def test_split_country(self):
        self.assertEqual(split_country("پاریس فرانسه"), ("پاریس", "FR"))
        self.assertEqual(split_country("نیویورک ایالات متحده آمریکا"), ("نیویورک", "US"))
        self.assertEqual(split_country("شیراز، ایران"), ("شیراز", "IR"))
        self.assertEqual(split_country("Paris FR"), ("Paris", "FR"))
        self.assertEqual(split_country("Paris fr"), ("Paris fr", None))
        self.assertEqual(split_country("قطر"), ("قطر", None))        # a lone country name stays a city query

    def test_candidates(self):
        self.assertEqual(candidates("تهران")[0], ("Tehran", "IR"))
        self.assertEqual(candidates("لندن")[0], ("London", "GB"))
        self.assertEqual(candidates("Tabriz"), [("Tabriz", None)])
        self.assertEqual(candidates("Tabriz", "IR"), [("Tabriz", "IR"), ("Tabriz", None)])
        self.assertEqual(candidates("بوداپست مجارستان")[0], ("Budapest", "HU"))
        self.assertNotIn(("Budapest", "HU"), candidates("بوداپست آلمان"))   # conflicting country: alias ignored


class OpenMeteoParsingTest(unittest.TestCase):
    def setUp(self):
        self.current, self.hourly, self.daily, self.units = parse_forecast(fx.forecast_payload(), "en")

    def test_current(self):
        self.assertEqual(self.current.temperature, 9.4)
        self.assertEqual(self.current.feels_like, 7.1)
        self.assertEqual(self.current.condition, "Partly cloudy")
        self.assertEqual(self.current.wind_compass, "W")
        self.assertIs(self.current.is_day, True)

    def test_hourly_starts_at_current_hour(self):
        self.assertEqual(self.hourly[0].time, "2026-12-16T14:00")
        self.assertEqual(len(self.hourly), 48 - 14)

    def test_daily(self):
        self.assertEqual(len(self.daily), 3)
        self.assertEqual(self.daily[1].condition, "Slight rain")
        self.assertEqual(self.daily[2].temp_min, -3.0)
        self.assertEqual(self.daily[0].sunrise, "2026-12-16T07:02")

    def test_extra_current_fields(self):
        self.assertEqual((self.current.dew_point, self.current.visibility, self.current.uv_index), (-3.2, 24140.0, 2.5))

    def test_extra_daily_fields(self):
        d0, _, d2 = self.daily
        self.assertEqual(d0.daylight_hours, 9.93)
        self.assertEqual(d0.sunshine_hours, 7.78)
        self.assertEqual((d0.precipitation_hours, d2.snowfall_sum), (0.0, 4.5))
        self.assertEqual((d0.wind_compass_dominant, self.daily[1].wind_compass_dominant), ("W", "E"))

    def test_persian_compass_and_units(self):
        current, _, daily, units = parse_forecast(fx.forecast_payload(), "fa")
        self.assertEqual(current.wind_compass, "غرب")
        self.assertEqual(daily[2].wind_compass_dominant, "شمال")
        self.assertEqual(units["visibility"], "m")

    def test_units(self):
        self.assertEqual(self.units["temperature"], "°C")
        self.assertEqual(self.units["wind_speed"], "km/h")

    def test_missing_current_is_parse_error(self):
        with self.assertRaises(ParseError):
            parse_forecast({"daily": {}})

    def test_air_quality_daily_maxima(self):
        current, days = parse_air_quality(fx.air_quality_payload(), "en")
        self.assertEqual(current.us_aqi, 87)
        self.assertEqual(current.category, "Moderate")
        self.assertEqual([d.date for d in days], ["2026-12-16", "2026-12-17"])
        self.assertEqual(days[0].us_aqi_max, 130)
        self.assertEqual(days[1].category, "Unhealthy")
        self.assertIsNone(days[0].dust_max)
        self.assertEqual(days[1].dust_max, 5.0)


class AccuWeatherParsingTest(unittest.TestCase):
    def test_forecast_page(self):
        data = acc.parse_forecast_page(fx.FORECAST_HTML)
        self.assertEqual(data["temperature"], "12°")
        self.assertEqual(data["real_feel"], "9°")
        self.assertEqual(data["radar_image_url"], "https://img.example/radar.png")
        self.assertEqual(data["local_forecast_title"], "Cloudy and cold")
        self.assertEqual(data["sun_times"], {"9 ساعت": {"طلوع": "7:02", "غروب": "16:58"}})
        self.assertEqual(data["dust_dander"], {"name": "Dust & Dander", "category": "High"})

    def test_forecast_page_with_nothing_found(self):
        data = acc.parse_forecast_page("<html></html>")
        self.assertIsNone(data["temperature"])
        self.assertIsNone(data["real_feel"])
        self.assertEqual(data["sun_times"], {})
        self.assertIsNone(data["dust_dander"])

    def test_health_page(self):
        self.assertEqual(acc.parse_health_page(fx.HEALTH_HTML), {"Running": "Good", "Hiking": "Fair"})

    def test_air_quality_page(self):
        aqi, pollutants = acc.parse_air_quality_page(fx.AIR_HTML)
        self.assertEqual(aqi, {"value": "87", "unit": "AQI", "category": "Moderate",
                               "statement": "Sensitive people limit exertion."})
        self.assertEqual(pollutants["PM2.5"]["concentration"], "28 μg/m³")

    def test_air_quality_page_empty(self):
        self.assertEqual(acc.parse_air_quality_page("<p></p>"), (None, {}))


if __name__ == "__main__":
    unittest.main()
