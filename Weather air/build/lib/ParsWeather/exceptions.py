"""Exception hierarchy. Every error raised by the library derives from ParsWeatherError."""


class ParsWeatherError(Exception):
    """Base class for all ParsWeather errors."""


class NetworkError(ParsWeatherError):
    """The request failed (timeout, DNS, connection, bad HTTP status)."""


class CityNotFoundError(ParsWeatherError):
    """No location matched the given name."""


class ParseError(ParsWeatherError):
    """A response arrived but did not have the expected structure."""
