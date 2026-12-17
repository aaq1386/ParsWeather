"""HTTP transport: one place for headers, timeouts, retries and caching."""
from __future__ import annotations

import time
from typing import Any, Dict, Optional, Tuple

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .exceptions import NetworkError, ParseError

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


class HttpClient:
    """Thin wrapper over ``requests.Session`` with retry, timeout and a small TTL cache.

    Any object with the same three methods (``get_json``, ``get_text``,
    ``resolve_redirect``) can be passed to :class:`ParsWeather` instead, which is
    how the test-suite runs without network access.
    """

    def __init__(self, timeout: float = 10.0, retries: int = 3, cache_ttl: float = 300.0,
                 session: Optional[requests.Session] = None, max_cache_entries: int = 500) -> None:
        self.timeout = timeout
        self.cache_ttl = cache_ttl
        self.max_cache_entries = max_cache_entries
        self._cache: Dict[Tuple[str, str], Tuple[float, Any]] = {}
        self._session = session or requests.Session()
        retry = Retry(total=retries, backoff_factor=0.5,
                      status_forcelist=(429, 500, 502, 503, 504),
                      allowed_methods=("GET",), respect_retry_after_header=True)
        adapter = HTTPAdapter(max_retries=retry)
        self._session.mount("https://", adapter)
        self._session.mount("http://", adapter)
        self._session.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "fa,en;q=0.8"})

    def _prune(self) -> None:
        now = time.monotonic()
        self._cache = {k: v for k, v in self._cache.items() if now - v[0] < self.cache_ttl}
        if len(self._cache) >= self.max_cache_entries:
            self._cache.clear()

    # -- internals ---------------------------------------------------------
    def _request(self, url: str, params: Optional[Dict[str, Any]], allow_redirects: bool) -> requests.Response:
        try:
            response = self._session.get(url, params=params, timeout=self.timeout,
                                         allow_redirects=allow_redirects)
            response.raise_for_status()
        except requests.RequestException as exc:
            body = getattr(getattr(exc, "response", None), "text", "") or ""
            detail = f" ({body[:200].strip()})" if body else ""
            raise NetworkError(f"Request to {url} failed: {exc}{detail}") from exc
        return response

    def _cached(self, kind: str, url: str, params: Optional[Dict[str, Any]], loader: Any) -> Any:
        key = (kind, requests.Request("GET", url, params=params).prepare().url or url)
        hit = self._cache.get(key)
        if hit and time.monotonic() - hit[0] < self.cache_ttl:
            return hit[1]
        value = loader()
        if self.cache_ttl > 0:
            if len(self._cache) >= self.max_cache_entries:
                self._prune()
            self._cache[key] = (time.monotonic(), value)
        return value

    # -- public API --------------------------------------------------------
    def get_json(self, url: str, params: Optional[Dict[str, Any]] = None) -> Any:
        def load() -> Any:
            try:
                return self._request(url, params, True).json()
            except ValueError as exc:
                raise ParseError(f"Invalid JSON from {url}") from exc
        return self._cached("json", url, params, load)

    def get_text(self, url: str, params: Optional[Dict[str, Any]] = None) -> str:
        return self._cached("text", url, params, lambda: self._request(url, params, True).text)

    def resolve_redirect(self, url: str) -> str:
        """Follow redirects and return the final URL."""
        return self._cached("redirect", url, None, lambda: self._request(url, None, True).url)

    def clear_cache(self) -> None:
        self._cache.clear()
