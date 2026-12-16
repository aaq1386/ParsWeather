from ParsWeather import ParsWeather, ParsWeatherError

pw = ParsWeather(lang="fa", country_code="IR")

try:
    report = pw.report("Tehran", days=3)
except ParsWeatherError as exc:
    raise SystemExit(f"خطا: {exc}")

c = report.current
print(f"{report.location.display_name}: {c.temperature}{report.units['temperature']} "
      f"(حس واقعی {c.feels_like}) - {c.condition}")
if report.air_quality:
    print(f"AQI: {report.air_quality.us_aqi} ({report.air_quality.category})")
if report.accuweather:
    print("RealFeel (AccuWeather):", report.accuweather.real_feel)
for day in report.daily:
    print(day.date, day.temp_min, "→", day.temp_max, day.condition)
for warning in report.warnings:
    print("⚠", warning)
