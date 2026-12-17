# ParsWeather 2.1

کتابخانه‌ی پایتون برای آب‌وهوا و کیفیت هوای ایران (و تمام دنیا).

- **Open-Meteo** منبع اصلی است: داده‌ی ساختاریافته، پایدار، رایگان و بدون کلید (فعلی، ساعتی، روزانه، کیفیت هوا).
- **AccuWeather** لایه‌ی تکمیلی و **اختیاری** است (`ParsWeather(accuweather=True)`): RealFeel®، تصویر رادار، خلاصه‌ی محلی، فعالیت‌های سلامت.
  AccuWeather جلوی درخواست خودکار را در بسیاری از شبکه‌ها با 403 می‌گیرد؛ به همین دلیل پیش‌فرض خاموش است.
  اگر روشن باشد و در دسترس نباشد، گزارش بدون خطا برمی‌گردد و علت در `report.warnings` است.

### تازه در ۲٫۱

- شهرهای **تمام دنیا**؛ نام کشور فارسی (`location.country`) و پرچم (`flag_emoji`)
- نام فارسی شهر (ده‌ها شهر ایران و جهان) و کشور آخر عبارت: `pw.locate("پاریس فرانسه")`، `"Paris FR"`، `"Paris Texas"`
- داده‌های بیشتر: نقطه شبنم، دید، UV، طول روز، ساعات آفتابی، ساعات بارش، برف، جهت غالب باد

```bash
pip install .          # Python 3.9+
```

## استفاده

```python
from ParsWeather import ParsWeather

pw = ParsWeather(lang="fa", units="metric", country_code="IR")  # lang: fa|en

pw.current("Tehran")                 # CurrentWeather
pw.hourly("Tehran", hours=24)        # list[HourlyForecast]
pw.daily("Tehran", days=7)           # list[DailyForecast] (تا ۱۶ روز)
pw.air_quality("Tehran")             # AirQuality
pw.air_quality_forecast("Tehran", 5) # list[AirQualityDay]
pw.accuweather_data("Tehran")        # AccuWeatherData (خطا را raise می‌کند)

report = pw.report("Tehran")         # همه‌چیز در یک شیء: WeatherReport
report.to_dict()                     # تبدیل به dict/JSON
```

نام شهر می‌تواند انگلیسی یا فارسی باشد. برای انتخاب بین چند شهر هم‌نام از `pw.search("Isfahan", count=5)` استفاده کنید و `Location` انتخابی را به متدها بدهید.

### خطاها

همه‌ی خطاها از `ParsWeatherError` ارث می‌برند: `NetworkError`، `CityNotFoundError`، `ParseError`.
در `report()` فقط خطای پیش‌بینی Open-Meteo مهلک است؛ بقیه به `warnings` تبدیل می‌شوند.

## مهاجرت از نسخه‌ی ۱

کد قدیمی (`from ParsWeather import WeatherForecast as wf`) همچنان کار می‌کند، با یک `DeprecationWarning`:
اعداد از Open-Meteo می‌آیند، AccuWeather فقط جایی که تنها منبع است استفاده می‌شود، و خطاها مثل قبل به‌صورت متن فارسی برگردانده می‌شوند
(نه raise). فرمت چند خروجی کمی فرق دارد (مثلاً `get_weather_forecast` به‌جای آیکن، متن وضعیت می‌دهد).

## معماری

| ماژول | مسئولیت |
|---|---|
| `client.py` | رابط سطح‌بالا `ParsWeather` و ترکیب منابع |
| `openmeteo.py` | geocoding، پیش‌بینی، کیفیت هوا (parser‌ها توابع خالص‌اند) |
| `accuweather.py` | اسکرپ AccuWeather؛ فقط همین فایل به selector‌های سایت وابسته است |
| `http.py` | session، timeout، retry، کش ۵ دقیقه‌ای |
| `models.py` / `codes.py` | مدل‌های تایپ‌دار، کدهای WMO و دسته‌های AQI |
| `legacy.py` | API قدیمی |

## تست

```bash
PYTHONPATH=src python -m unittest discover -s tests -t .
```

تست‌ها کاملاً آفلاین هستند (transport جعلی تزریق می‌شود).

## یادداشت مهم

اسکرپ AccuWeather به ساختار HTML فعلی سایت وابسته است و ممکن است با تغییر سایت یا محافظ ربات از کار بیفتد؛ کتابخانه در این حالت به Open-Meteo برمی‌گردد.
مجوز: MIT.
