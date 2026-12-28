"""Normalises free-text job locations into (country, city) pairs without guessing."""

import re

from app.data.places import CITIES, COUNTRIES, REGIONS, REMOTE_REGIONS, US_STATES

_COUNTRY_LOOKUP = {n.lower(): code for code, names in COUNTRIES.items() for n in names}
_CITY_LOOKUP = {
    alias.lower(): (city, country) for city, (country, aliases) in CITIES.items() for alias in (city, *aliases)
}
_REGION_LOOKUP = {name: code for code, names in REMOTE_REGIONS.items() for name in names}
_CITY_ANYWHERE = re.compile(r"\b(" + "|".join(sorted(map(re.escape, _CITY_LOOKUP), key=len, reverse=True)) + r")\b")


_WORK_STYLE = re.compile(r"^(remote|hybrid|onsite|on-site|office)\b[\s:-]*(in |within )?(the (?=u))?|[\s-]+(remote|hybrid|onsite|on-site|only|based)$")


_CITY_STATES = {"SG", "HK", "LU"}  # "Sydney, Singapore" is a list of two places


def _same_name_elsewhere(parts: list[str], country: str) -> str:
    """"London, Ontario" is not the London we know. Returns the country that the second part names, when it is another one."""
    home = _CITY_LOOKUP.get(parts[0].lower(), ("", ""))[1]
    named = parts[1].lower()
    if not home or named in _CITY_LOOKUP:
        return ""
    code = _COUNTRY_LOOKUP.get(named) or REGIONS.get(named) or ("US" if parts[1] in US_STATES and parts[1] != home else "")
    return code if code and code != home and code not in _CITY_STATES else ""


def parse_places(text: str, country_hint: str = "") -> list[tuple[str, str]]:
    """Return unique (country code, city) pairs. Either part is "" when the text does not say."""
    found: list[tuple[str, str]] = []
    for chunk in re.split(r"[;|\n]|\s+or\s+|(?<!,)\s+OR\s+|\s+/\s+", text):
        parts = [p.strip(" .()") for p in re.split(r",|\s[-–]\s|\(|\)", chunk) if p.strip(" .()")]
        country, city, pairs = "", "", []
        assumed = False  # a state was named, and a country behind it may still correct that
        for part in parts:
            lowered = _WORK_STYLE.sub("", part.lower()).strip()
            if lowered in _CITY_LOOKUP:
                name, home = _CITY_LOOKUP[lowered]
                if city and name != city:
                    pairs.append((country, city))
                city, country = name, home
            elif lowered in _COUNTRY_LOOKUP:
                code = _COUNTRY_LOOKUP[lowered]
                if country and code != country and not assumed:
                    pairs.append((country, city))
                    city = ""
                country, assumed = code, False
            elif lowered in REGIONS:
                if not country:
                    country, assumed = REGIONS[lowered], True
            elif lowered in _REGION_LOOKUP:
                pairs.append((_REGION_LOOKUP[lowered], ""))
            elif part.isupper() and part in US_STATES and country in ("", "US") and len(parts) > 1:
                country = "US"
        if len(parts) == 2 and city and (elsewhere := _same_name_elsewhere(parts, country)):
            country, city, pairs = elsewhere, "", []
        pairs.append((country, city))
        if pairs == [("", "")] and (match := _CITY_ANYWHERE.search(chunk.lower())):
            name, home = _CITY_LOOKUP[match.group(1)]
            pairs = [(home, name)]
        found.extend(p for p in pairs if p != ("", ""))
    if not found and country_hint:
        found.append((country_hint.upper(), ""))
    return list(dict.fromkeys(found))
