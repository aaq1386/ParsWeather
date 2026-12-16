"""Optional satellite imagery from havajanah.ir (Iranian meteorological images)."""
from __future__ import annotations

from typing import Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .exceptions import ParseError

HOME_URL = "https://www.havajanah.ir/"
EARTH_URL = ("https://www.havajanah.ir/sat-pic/%d8%aa%d8%b5%d9%88%db%8c%d8%b1-%d8%a8%d8%a7%da%a9"
             "%db%8c%d9%81%db%8c%d8%aa-%d9%88-%d9%88%d8%a7%d9%82%d8%b9%db%8c-%da%a9%d8%b1%d9%87-"
             "%d8%b2%d9%85%db%8c%d9%86/")


def animated_satellite_url(http: Any, url: str = HOME_URL) -> str:
    """URL of the animated satellite GIF on the havajanah.ir home page."""
    img = BeautifulSoup(http.get_text(url), "html.parser").find("img", alt="تصویر ماهواره ای متحرک")
    if img is None or not img.get("src"):
        raise ParseError("Animated satellite image not found on havajanah.ir")
    return urljoin(url, img["src"])


def earth_satellite_image_url(http: Any, url: str = EARTH_URL) -> str:
    """URL of the true-colour Earth satellite image."""
    wrapper = BeautifulSoup(http.get_text(url), "html.parser").select_one("div.wp-caption.aligncenter")
    img = wrapper.find("img") if wrapper else None
    if img is None or not img.get("src"):
        raise ParseError("Earth satellite image not found on havajanah.ir")
    return urljoin(url, img["src"])
