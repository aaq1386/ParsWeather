"""Country names (Persian) by ISO 3166-1 alpha-2 code, flag emoji and reverse lookup for city queries."""
from __future__ import annotations

from typing import Dict, Optional

COUNTRY_FA: Dict[str, str] = {
    "AF": "افغانستان", "AL": "آلبانی", "DZ": "الجزایر", "AD": "آندورا", "AO": "آنگولا", "AG": "آنتیگوا و باربودا",
    "AR": "آرژانتین", "AM": "ارمنستان", "AU": "استرالیا", "AT": "اتریش", "AZ": "جمهوری آذربایجان", "BS": "باهاما",
    "BH": "بحرین", "BD": "بنگلادش", "BB": "باربادوس", "BY": "بلاروس", "BE": "بلژیک", "BZ": "بلیز", "BJ": "بنین",
    "BT": "بوتان", "BO": "بولیوی", "BA": "بوسنی و هرزگوین", "BW": "بوتسوانا", "BR": "برزیل", "BN": "برونئی",
    "BG": "بلغارستان", "BF": "بورکینافاسو", "BI": "بوروندی", "KH": "کامبوج", "CM": "کامرون", "CA": "کانادا",
    "CV": "کیپ‌ورد", "CF": "جمهوری آفریقای مرکزی", "TD": "چاد", "CL": "شیلی", "CN": "چین", "CO": "کلمبیا",
    "KM": "کومور", "CG": "کنگو", "CD": "جمهوری دموکراتیک کنگو", "CR": "کاستاریکا", "CI": "ساحل عاج", "HR": "کرواسی",
    "CU": "کوبا", "CY": "قبرس", "CZ": "جمهوری چک", "DK": "دانمارک", "DJ": "جیبوتی", "DM": "دومینیکا",
    "DO": "جمهوری دومینیکن", "EC": "اکوادور", "EG": "مصر", "SV": "السالوادور", "GQ": "گینه استوایی", "ER": "اریتره",
    "EE": "استونی", "SZ": "اسواتینی", "ET": "اتیوپی", "FJ": "فیجی", "FI": "فنلاند", "FR": "فرانسه", "GA": "گابن",
    "GM": "گامبیا", "GE": "گرجستان", "DE": "آلمان", "GH": "غنا", "GR": "یونان", "GD": "گرانادا", "GT": "گواتمالا",
    "GN": "گینه", "GW": "گینه بیسائو", "GY": "گویان", "HT": "هائیتی", "HN": "هندوراس", "HU": "مجارستان",
    "IS": "ایسلند", "IN": "هند", "ID": "اندونزی", "IR": "ایران", "IQ": "عراق", "IE": "ایرلند", "IL": "اسرائیل",
    "IT": "ایتالیا", "JM": "جامائیکا", "JP": "ژاپن", "JO": "اردن", "KZ": "قزاقستان", "KE": "کنیا", "KI": "کیریباتی",
    "KP": "کره شمالی", "KR": "کره جنوبی", "XK": "کوزوو", "KW": "کویت", "KG": "قرقیزستان", "LA": "لائوس",
    "LV": "لتونی", "LB": "لبنان", "LS": "لسوتو", "LR": "لیبریا", "LY": "لیبی", "LI": "لیختن‌اشتاین", "LT": "لیتوانی",
    "LU": "لوکزامبورگ", "MG": "ماداگاسکار", "MW": "مالاوی", "MY": "مالزی", "MV": "مالدیو", "ML": "مالی", "MT": "مالت",
    "MH": "جزایر مارشال", "MR": "موریتانی", "MU": "موریس", "MX": "مکزیک", "FM": "میکرونزی", "MD": "مولداوی",
    "MC": "موناکو", "MN": "مغولستان", "ME": "مونته‌نگرو", "MA": "مراکش", "MZ": "موزامبیک", "MM": "میانمار",
    "NA": "نامیبیا", "NR": "نائورو", "NP": "نپال", "NL": "هلند", "NZ": "نیوزیلند", "NI": "نیکاراگوئه", "NE": "نیجر",
    "NG": "نیجریه", "MK": "مقدونیه شمالی", "NO": "نروژ", "OM": "عمان", "PK": "پاکستان", "PW": "پالائو",
    "PS": "فلسطین", "PA": "پاناما", "PG": "پاپوا گینه نو", "PY": "پاراگوئه", "PE": "پرو", "PH": "فیلیپین",
    "PL": "لهستان", "PT": "پرتغال", "QA": "قطر", "RO": "رومانی", "RU": "روسیه", "RW": "رواندا",
    "KN": "سنت کیتس و نویس", "LC": "سنت لوسیا", "VC": "سنت وینسنت و گرنادین‌ها", "WS": "ساموآ", "SM": "سن مارینو",
    "ST": "سائوتومه و پرینسیپ", "SA": "عربستان سعودی", "SN": "سنگال", "RS": "صربستان", "SC": "سیشل",
    "SL": "سیرالئون", "SG": "سنگاپور", "SK": "اسلواکی", "SI": "اسلوونی", "SB": "جزایر سلیمان", "SO": "سومالی",
    "ZA": "آفریقای جنوبی", "SS": "سودان جنوبی", "ES": "اسپانیا", "LK": "سریلانکا", "SD": "سودان", "SR": "سورینام",
    "SE": "سوئد", "CH": "سوئیس", "SY": "سوریه", "TW": "تایوان", "TJ": "تاجیکستان", "TZ": "تانزانیا", "TH": "تایلند",
    "TL": "تیمور شرقی", "TG": "توگو", "TO": "تونگا", "TT": "ترینیداد و توباگو", "TN": "تونس", "TR": "ترکیه",
    "TM": "ترکمنستان", "TV": "تووالو", "UG": "اوگاندا", "UA": "اوکراین", "AE": "امارات متحده عربی",
    "GB": "بریتانیا", "US": "ایالات متحده آمریکا", "UY": "اروگوئه", "UZ": "ازبکستان", "VU": "وانواتو",
    "VA": "واتیکان", "VE": "ونزوئلا", "VN": "ویتنام", "YE": "یمن", "ZM": "زامبیا", "ZW": "زیمبابوه",
    "HK": "هنگ‌کنگ", "MO": "ماکائو", "PR": "پورتوریکو", "GL": "گرینلند", "NC": "کالدونیای جدید",
    "PF": "پلی‌نزی فرانسه", "GU": "گوام", "RE": "رئونیون", "FO": "جزایر فارو", "GI": "جبل‌الطارق",
    "JE": "جرسی", "GG": "گرنزی", "IM": "جزیره من", "BM": "برمودا", "KY": "جزایر کیمن", "AW": "آروبا",
}

# Short or alternative spellings people actually type (already normalised: no ZWNJ, Persian ی/ک).
_EXTRA_ALIASES: Dict[str, str] = {
    "آمریکا": "US", "امریکا": "US", "ایالات متحده": "US", "یو اس ای": "US", "usa": "US",
    "انگلیس": "GB", "انگلستان": "GB", "بریتانیای کبیر": "GB", "uk": "GB",
    "امارات": "AE", "عربستان": "SA", "کره": "KR", "چک": "CZ", "ترکیه": "TR", "تركيه": "TR",
    "آذربایجان": "AZ", "جمهوری آذربایجان": "AZ", "هلند": "NL", "مقدونیه": "MK",
    "ساحل عاج": "CI", "برمه": "MM", "سوئیس": "CH", "سویس": "CH", "سوئد": "SE", "سوید": "SE",
    "روسیه فدراتیو": "RU", "چین خلق": "CN", "ایتالیا": "IT", "ایرلند": "IE", "ژاپن": "JP",
    "کنگو کینشاسا": "CD", "کنگو برازاویل": "CG", "هنگ کنگ": "HK", "فلسطین اشغالی": "PS",
}


def tidy(text: str) -> str:
    """Unify Arabic/Persian letters, drop ZWNJ, collapse whitespace and commas (case is kept)."""
    t = (text or "").replace("\u200c", " ").replace("ي", "ی").replace("ك", "ک").replace("،", " ").replace(",", " ")
    return " ".join(t.split())


def normalize(text: str) -> str:
    """:func:`tidy` + lower-case; the key used for lookups and caches."""
    return tidy(text).lower()


def _build_lookup() -> Dict[str, str]:
    table = {normalize(name): code for code, name in COUNTRY_FA.items()}
    table.update({normalize(k): v for k, v in _EXTRA_ALIASES.items()})
    return table


#: normalised country name or alias -> ISO code
COUNTRY_LOOKUP: Dict[str, str] = _build_lookup()


def country_name(code: Optional[str], lang: str = "fa", fallback: Optional[str] = None) -> Optional[str]:
    """Localised country name for an ISO code; ``fallback`` (e.g. the API's English name) otherwise."""
    if code and lang == "fa":
        name = COUNTRY_FA.get(code.upper())
        if name:
            return name
    return fallback


def flag_emoji(code: Optional[str]) -> str:
    """Flag emoji for an ISO alpha-2 code ('' when invalid)."""
    if not code or len(code) != 2 or not code.isalpha():
        return ""
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in code.upper())
