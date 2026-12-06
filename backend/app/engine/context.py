from dataclasses import dataclass

import httpx


@dataclass
class Weather:
    is_raining: bool = False
    temp_c: float | None = None


def fetch_weather(lat: float, lon: float, timeout: float = 3.0) -> Weather:
    """Live weather from Open-Meteo. Fails open (no rain) if the call fails."""
    try:
        r = httpx.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,precipitation",
            },
            timeout=timeout,
        )
        r.raise_for_status()
        cur = r.json()["current"]
        return Weather(
            is_raining=cur.get("precipitation", 0) > 0.1,
            temp_c=cur.get("temperature_2m"),
        )
    except Exception:
        return Weather()