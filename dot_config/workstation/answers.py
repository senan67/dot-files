"""Offline launcher answers. Network requests contain no user queries."""

import json
import math
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from plugins import calculate

cache = Path.home() / ".cache/workstation/rates.json"
units = {
    "length": {
        "mm": 0.001,
        "cm": 0.01,
        "m": 1,
        "km": 1000,
        "in": 0.0254,
        "ft": 0.3048,
        "mi": 1609.344,
        "yd": 0.9144,
    },
    "weight": {"g": 1, "kg": 1000, "lb": 453.59237, "oz": 28.349523125},
    "duration": {"s": 1, "min": 60, "h": 3600, "day": 86400},
    "data": {
        "b": 1,
        "kb": 1000,
        "mb": 1e6,
        "gb": 1e9,
        "tb": 1e12,
        "kib": 1024,
        "mib": 1024**2,
        "gib": 1024**3,
    },
    "volume": {"ml": 1, "l": 1000, "gal": 3785.411784},
}
zones = {
    "nyc": "America/New_York",
    "new york": "America/New_York",
    "london": "Europe/London",
    "tokyo": "Asia/Tokyo",
    "colombo": "Asia/Colombo",
    "utc": "UTC",
    "paris": "Europe/Paris",
    "sydney": "Australia/Sydney",
    "dubai": "Asia/Dubai",
    "singapore": "Asia/Singapore",
    "india": "Asia/Kolkata",
}


def answer(query):
    q = query.strip()
    if q.lower().startswith("time "):
        city = q[5:].strip()
        name = zones.get(city.lower(), city)
        if not re.fullmatch("[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+){0,2}", name):
            return
        try:
            return datetime.now(ZoneInfo(name)).strftime("%a %d %b  %H:%M %Z")
        except (ZoneInfoNotFoundError, ValueError):
            return
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*([a-z]+)\s+(?:in|to)\s+([a-z]+)", q.lower())
    if not m:
        if (
            q.startswith("=")
            or re.fullmatch(r"[\d+*/%.() -]+", q)
            and re.search(r"\d\s*[+*/%-]", q)
        ):
            return calculate("=" + q.removeprefix("="))
        return
    num, a, b = m.groups()
    n = float(num)
    if not math.isfinite(n):
        return
    for group in units.values():
        if a in group and b in group:
            return f"{n * group[a] / group[b]:.10g} {b}"
    if a in ("c", "f", "k") and b in ("c", "f", "k"):
        c = {"c": n, "f": (n - 32) * 5 / 9, "k": n - 273.15}[a]
        return f"{ {'c': c, 'f': c * 9 / 5 + 32, 'k': c + 273.15}[b]:.8g} {b.upper()}"
    if len(a) == len(b) == 3 and cache.exists():
        rates = {"USD": (1, "")}
        for r in json.loads(cache.read_text()):
            rates[r["quote"]] = (r["rate"], r["date"])
        if a.upper() in rates and b.upper() in rates:
            x, d = rates[a.upper()]
            y, e = rates[b.upper()]
            date = min(filter(None, [d, e]), default="")
            return f"{n * y / x:,.2f} {b.upper()}  {date}"
