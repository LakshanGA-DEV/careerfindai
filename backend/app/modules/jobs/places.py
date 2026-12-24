"""Normalises free-text job locations into (country, city) pairs without guessing."""

import re

from app.data.places import CITIES, COUNTRIES, REGIONS, REMOTE_REGIONS, US_STATES

_COUNTRY_LOOKUP = {n.lower(): code for code, names in COUNTRIES.items() for n in names}
_CITY_LOOKUP = {
    alias.lower(): (city, country) for city, (country, aliases) in CITIES.items() for alias in (city, *aliases)
}
_REGION_LOOKUP = {name: code for code, names in REMOTE_REGIONS.items() for name in names}
_CITY_ANYWHERE = re.compile(r"\b(" + "|".join(sorted(map(re.escape, _CITY_LOOKUP), key=len, reverse=True)) + r")\b")


def parse_places(text: str, country_hint: str = "") -> list[tuple[str, str]]:
    """Return unique (country code, city) pairs. Either part is "" when the text does not say."""
    found: list[tuple[str, str]] = []
    for chunk in re.split(r"[;|\n]|\s+or\s+|\s+/\s+", text):
        parts = [p.strip(" .()") for p in re.split(r",|\s[-–]\s|\(|\)", chunk) if p.strip(" .()")]
        country, city, pairs = "", "", []
        for part in parts:
            lowered = re.sub(r"^(remote|hybrid|onsite|on-site|office)\b[\s:-]*", "", part.lower()).strip()
            if lowered in _CITY_LOOKUP:
                name, home = _CITY_LOOKUP[lowered]
                if city and name != city:
                    pairs.append((country, city))
                city, country = name, home
            elif lowered in _COUNTRY_LOOKUP:
                code = _COUNTRY_LOOKUP[lowered]
                if country and code != country:
                    pairs.append((country, city))
                    city = ""
                country = code
            elif lowered in REGIONS:
                country = country or REGIONS[lowered]
            elif lowered in _REGION_LOOKUP:
                pairs.append((_REGION_LOOKUP[lowered], ""))
            elif part.isupper() and part in US_STATES and country in ("", "US") and len(parts) > 1:
                country = "US"
        pairs.append((country, city))
        if pairs == [("", "")] and (match := _CITY_ANYWHERE.search(chunk.lower())):
            name, home = _CITY_LOOKUP[match.group(1)]
            pairs = [(home, name)]
        found.extend(p for p in pairs if p != ("", ""))
    if not found and country_hint:
        found.append((country_hint.upper(), ""))
    return list(dict.fromkeys(found))
