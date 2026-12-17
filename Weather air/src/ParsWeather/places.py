"""Turn what a user typed into geocoding candidates.

Handles Persian and English names, well-known Persian spellings of Iranian and world
cities, and an optional country at the end ("پاریس فرانسه", "Paris FR", "شیراز، ایران").
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .countries import COUNTRY_FA, COUNTRY_LOOKUP, normalize, tidy

Candidate = Tuple[str, Optional[str]]  # (name to search, ISO country code or None)

_IRAN = {
    "تهران": "Tehran", "مشهد": "Mashhad", "اصفهان": "Isfahan", "کرج": "Karaj", "شیراز": "Shiraz",
    "تبریز": "Tabriz", "قم": "Qom", "اهواز": "Ahvaz", "کرمانشاه": "Kermanshah", "ارومیه": "Urmia",
    "رشت": "Rasht", "زاهدان": "Zahedan", "کرمان": "Kerman", "همدان": "Hamadan", "یزد": "Yazd",
    "اردبیل": "Ardabil", "بندرعباس": "Bandar Abbas", "اراک": "Arak", "زنجان": "Zanjan", "سنندج": "Sanandaj",
    "قزوین": "Qazvin", "خرم آباد": "Khorramabad", "گرگان": "Gorgan", "ساری": "Sari", "بوشهر": "Bushehr",
    "بجنورد": "Bojnord", "بیرجند": "Birjand", "ایلام": "Ilam", "شهرکرد": "Shahr-e Kord", "شهر کرد": "Shahr-e Kord",
    "یاسوج": "Yasuj", "سمنان": "Semnan", "کیش": "Kish", "قشم": "Qeshm", "چابهار": "Chabahar",
    "آبادان": "Abadan", "دزفول": "Dezful", "خرمشهر": "Khorramshahr", "ایرانشهر": "Iranshahr",
    "سبزوار": "Sabzevar", "نیشابور": "Neyshabur", "کاشان": "Kashan", "ساوه": "Saveh", "مریوان": "Marivan",
    "بابل": "Babol", "آمل": "Amol", "بروجرد": "Borujerd", "ملایر": "Malayer", "سیرجان": "Sirjan",
    "رفسنجان": "Rafsanjan", "جهرم": "Jahrom", "لار": "Lar", "کازرون": "Kazerun", "مرودشت": "Marvdasht",
    "خوی": "Khoy", "مهاباد": "Mahabad", "میاندوآب": "Miandoab", "بوکان": "Bukan", "سقز": "Saqqez",
    "بانه": "Baneh", "شاهرود": "Shahroud", "اسلامشهر": "Eslamshahr", "ورامین": "Varamin", "پاکدشت": "Pakdasht",
    "قائمشهر": "Qaem Shahr", "تربت حیدریه": "Torbat-e Heydariyeh", "گنبد کاووس": "Gonbad-e Kavus",
    "دماوند": "Damavand", "نوشهر": "Nowshahr", "چالوس": "Chalus", "رامسر": "Ramsar", "لاهیجان": "Lahijan",
    "انزلی": "Bandar-e Anzali", "بندر انزلی": "Bandar-e Anzali", "ماسال": "Masal", "ماسوله": "Masuleh",
    "اندیمشک": "Andimeshk", "بهبهان": "Behbahan", "ایذه": "Izeh", "مسجد سلیمان": "Masjed Soleyman",
    "فسا": "Fasa", "داراب": "Darab", "نجف آباد": "Najafabad", "خمینی شهر": "Khomeyni Shahr",
    "شهرضا": "Shahreza", "زابل": "Zabol", "سراوان": "Saravan", "جیرفت": "Jiroft", "بم": "Bam",
    "طبس": "Tabas", "اردکان": "Ardakan", "میبد": "Meybod", "ابرکوه": "Abarkuh", "پارس آباد": "Parsabad",
    "مرند": "Marand", "اهر": "Ahar", "میانه": "Mianeh", "سلماس": "Salmas", "ملکان": "Malekan",
}

_WORLD = {
    "استانبول": ("Istanbul", "TR"), "آنکارا": ("Ankara", "TR"), "ازمیر": ("Izmir", "TR"), "آنتالیا": ("Antalya", "TR"),
    "دبی": ("Dubai", "AE"), "ابوظبی": ("Abu Dhabi", "AE"), "ابو ظبی": ("Abu Dhabi", "AE"), "شارجه": ("Sharjah", "AE"),
    "دوحه": ("Doha", "QA"), "کویت": ("Kuwait City", "KW"), "مسقط": ("Muscat", "OM"), "منامه": ("Manama", "BH"),
    "ریاض": ("Riyadh", "SA"), "جده": ("Jeddah", "SA"), "مکه": ("Mecca", "SA"), "مدینه": ("Medina", "SA"),
    "بغداد": ("Baghdad", "IQ"), "کربلا": ("Karbala", "IQ"), "نجف": ("Najaf", "IQ"), "اربیل": ("Erbil", "IQ"),
    "بصره": ("Basra", "IQ"), "سلیمانیه": ("Sulaymaniyah", "IQ"), "کابل": ("Kabul", "AF"), "هرات": ("Herat", "AF"),
    "اسلام آباد": ("Islamabad", "PK"), "کراچی": ("Karachi", "PK"), "لاهور": ("Lahore", "PK"),
    "دهلی": ("Delhi", "IN"), "دهلی نو": ("New Delhi", "IN"), "نیو دهلی": ("New Delhi", "IN"),
    "بمبئی": ("Mumbai", "IN"), "مومبای": ("Mumbai", "IN"), "باکو": ("Baku", "AZ"), "ایروان": ("Yerevan", "AM"),
    "تفلیس": ("Tbilisi", "GE"), "تاشکند": ("Tashkent", "UZ"), "عشق آباد": ("Ashgabat", "TM"),
    "دوشنبه": ("Dushanbe", "TJ"), "بیشکک": ("Bishkek", "KG"), "آستانه": ("Astana", "KZ"), "الماتی": ("Almaty", "KZ"),
    "مسکو": ("Moscow", "RU"), "سن پترزبورگ": ("Saint Petersburg", "RU"), "کازان": ("Kazan", "RU"),
    "لندن": ("London", "GB"), "منچستر": ("Manchester", "GB"), "پاریس": ("Paris", "FR"), "مارسی": ("Marseille", "FR"),
    "برلین": ("Berlin", "DE"), "مونیخ": ("Munich", "DE"), "هامبورگ": ("Hamburg", "DE"), "فرانکفورت": ("Frankfurt", "DE"),
    "رم": ("Rome", "IT"), "میلان": ("Milan", "IT"), "ونیز": ("Venice", "IT"), "مادرید": ("Madrid", "ES"),
    "بارسلونا": ("Barcelona", "ES"), "لیسبون": ("Lisbon", "PT"), "آمستردام": ("Amsterdam", "NL"),
    "بروکسل": ("Brussels", "BE"), "وین": ("Vienna", "AT"), "زوریخ": ("Zurich", "CH"), "ژنو": ("Geneva", "CH"),
    "استکهلم": ("Stockholm", "SE"), "اسلو": ("Oslo", "NO"), "کپنهاگ": ("Copenhagen", "DK"), "هلسینکی": ("Helsinki", "FI"),
    "ورشو": ("Warsaw", "PL"), "پراگ": ("Prague", "CZ"), "بوداپست": ("Budapest", "HU"), "آتن": ("Athens", "GR"),
    "کی یف": ("Kyiv", "UA"), "کیف": ("Kyiv", "UA"), "نیویورک": ("New York City", "US"), "لس آنجلس": ("Los Angeles", "US"),
    "واشنگتن": ("Washington", "US"), "شیکاگو": ("Chicago", "US"), "سان فرانسیسکو": ("San Francisco", "US"),
    "میامی": ("Miami", "US"), "لاس وگاس": ("Las Vegas", "US"), "تورنتو": ("Toronto", "CA"), "ونکوور": ("Vancouver", "CA"),
    "مونترال": ("Montreal", "CA"), "اتاوا": ("Ottawa", "CA"), "مکزیکو سیتی": ("Mexico City", "MX"),
    "سائوپائولو": ("Sao Paulo", "BR"), "ریو دو ژانیرو": ("Rio de Janeiro", "BR"), "بوئنوس آیرس": ("Buenos Aires", "AR"),
    "توکیو": ("Tokyo", "JP"), "اوساکا": ("Osaka", "JP"), "پکن": ("Beijing", "CN"), "شانگهای": ("Shanghai", "CN"),
    "هنگ کنگ": ("Hong Kong", "HK"), "سئول": ("Seoul", "KR"), "بانکوک": ("Bangkok", "TH"), "سنگاپور": ("Singapore", "SG"),
    "کوالالامپور": ("Kuala Lumpur", "MY"), "جاکارتا": ("Jakarta", "ID"), "مانیل": ("Manila", "PH"),
    "سیدنی": ("Sydney", "AU"), "ملبورن": ("Melbourne", "AU"), "قاهره": ("Cairo", "EG"), "کیپ تاون": ("Cape Town", "ZA"),
    "ژوهانسبورگ": ("Johannesburg", "ZA"), "نایروبی": ("Nairobi", "KE"), "کازابلانکا": ("Casablanca", "MA"),
    "تونس": ("Tunis", "TN"), "بیروت": ("Beirut", "LB"), "دمشق": ("Damascus", "SY"), "عمان": ("Amman", "JO"),
}

#: normalised Persian name -> (English search name, ISO code)
CITY_ALIASES: Dict[str, Candidate] = {
    **{normalize(k): (v, "IR") for k, v in _IRAN.items()},
    **{normalize(k): (v[0], v[1]) for k, v in _WORLD.items()},
}


def split_country(query: str) -> Tuple[str, Optional[str]]:
    """Split a trailing country off a query: ``"پاریس فرانسه"`` -> ``("پاریس", "FR")`` (case is kept).

    A trailing two-letter *upper-case* token is treated as an ISO code ("Paris FR").
    The city part must be non-empty, so a lone country name stays a city query.
    """
    raw_tokens = query.replace("،", " ").replace(",", " ").split()
    if len(raw_tokens) >= 2:
        last = raw_tokens[-1]
        if len(last) == 2 and last.isalpha() and last.isascii() and last.isupper() and last in COUNTRY_FA:
            return tidy(" ".join(raw_tokens[:-1])), last
    tokens = tidy(query).split()
    for k in (3, 2, 1):
        if len(tokens) > k:
            code = COUNTRY_LOOKUP.get(normalize(" ".join(tokens[-k:])))
            if code:
                return " ".join(tokens[:-k]), code
    return " ".join(tokens), None


def candidates(query: str, default_country: Optional[str] = None) -> List[Candidate]:
    """Ordered geocoding attempts for a user query (most specific first, no duplicates)."""
    city, country = split_country(query)
    out: List[Candidate] = []

    def add(name: str, code: Optional[str]) -> None:
        item = (name, code)
        if name and item not in out:
            out.append(item)

    alias = CITY_ALIASES.get(normalize(city))
    if alias and (country is None or country == alias[1]):
        add(alias[0], alias[1])
    add(city, country or (alias[1] if alias else default_country))
    if country:                      # country guess may have been wrong: also try without it
        add(tidy(query), None)
    add(city, None)
    return out


def english_hint_split(query: str) -> List[Tuple[str, str]]:
    """Fallback splits ``"Paris Texas"`` -> ``[("Paris", "texas"), ...]`` (last 1 or 2 words as a hint)."""
    tokens = query.replace(",", " ").split()
    return [(" ".join(tokens[:-k]), " ".join(tokens[-k:]).lower()) for k in (1, 2) if len(tokens) > k]
