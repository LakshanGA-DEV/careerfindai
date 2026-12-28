"""Deterministic extraction of requirements from a job description."""

import re
from dataclasses import dataclass, field

from app.data.skills import LANGUAGE_KEYS
from app.modules.jobs.skill_text import find_skills

REQUIRED, PREFERRED, DUTIES, IGNORED = "required", "preferred", "duties", "ignored"

_SECTION_RULES: list[tuple[str, re.Pattern[str]]] = [
    (PREFERRED, re.compile(r"prefer|nice[- ]to[- ]have|bonus|good to have|plus(es)?\b|desir|additional qualif|extra credit|stand out|brownie", re.I)),
    (IGNORED, re.compile(r"about (?!you)(us|the company|our company|[A-Z]\w+$)|who we are|benefit|perk|what we offer|we offer|compensation|salary|pay range|equal|diversity|inclusion|privacy|accommodation|our (values|culture|mission)|why join|how to apply|interview process|hiring process|life at|in-office|note to|disclaimer|e-verify", re.I)),
    (REQUIRED, re.compile(r"require|qualif|must[- ]have|what (you|we).*(need|bring|look|expect|have)|you (have|bring|are|may be|might be)|who you are|looking for|skills|experience|ideal candidate|your (profile|background|expertise)|eligib|competenc|what will make you|basic|minimum|about you|fit for", re.I)),
    (DUTIES, re.compile(r"responsib|what you.*(do|work|own|build)|you will|you'll|role|duties|day[- ]to[- ]day|the job|the team|opportunity|impact|key result|tech stack|technologies", re.I)),
]
# "ideally Go" makes what follows optional. "Go is a plus" makes what comes before optional.
_OPTIONAL_AFTER = re.compile(r"\b(ideally|preferabl[ye]|bonus( points)?( for| if)?|nice to have|good to have|optional(ly)?|extra credit|desirable)\b(?!\s*[.)]?$)[^;]*?(?=\s[-–—]\s|;|$)", re.I)
_OPTIONAL_BEFORE = re.compile(r"\b((is|are|be|as|would be|considered)?\s*an? (added |big |strong |huge |major |real |definite )?(plus|advantage|bonus)|(is |are |strongly |highly )*preferred|(is |are )?(nice|good) to have|(is |are )?(highly )?desirable|(is |are )?not (strictly )?required|(is |are )?optional)\b", re.I)
_FIRM_CUE = re.compile(r"\b(required?|must|strong|proficien\w+|expert\w*|solid|fluent|deep|hands[- ]on|\d+\s?\+?\s?years?)\b", re.I)
_PARENTHESES = re.compile(r"\(([^()]*)\)")
_ALTERNATIVE_CUE = re.compile(r"\b(one or more|one of|any of|any one|either|at least one|such as|like|e\.g\.?|similar|equivalent|or other|or another|including but not limited|or related|or comparable)\b", re.I)
_OR_LIST = re.compile(r"\bor\b", re.I)

_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
_NUM = r"(\d{1,2}(?:\.\d)?|" + "|".join(_WORDS) + r")"
_YEARS = re.compile(rf"\b{_NUM}\s*(?:\+|plus)?\s*(?:(?:years?|yrs?)\s*(?=to\b|-|–))?(?:(?:-|–|—|to)\s*{_NUM}\s*\+?\s*)?(?:or more\s*)?(?:\+\s*)?(?:years?|yrs?)\b", re.I)
_YEARS_CONTEXT = re.compile(r"experien|years? in\b|working|professional|industry|building|develop|hands[- ]on|engineer|background|track record|expertise|(years?|yrs?) as an?\b", re.I)
_YEARS_NOISE = re.compile(
    r"founded|for (over|more than)|years? (in business|history)|history of (over|more than)|warrant|months? notice|years?[- ]old|vesting|graduat(ing|ion)|consecutive|year over year"
    r"|years? (fixed[- ]term |rolling )?contract|contract (length|duration|period)|years? of (university|college|undergraduate|formal|full[- ]time) (education|study)|backed by|conducted",
    re.I,
)

_AUTHORISATION = re.compile(r"[^.\n]*\b(work authori[sz]ation|authori[sz]ed to work|right to work|visas?|sponsorship|sponsor (?:work|employment|candidates|applicants)|security clearance|u\.?s\.? citizen|citizenship|green card)\b[^.\n]*", re.I)
_EQUAL_OPPORTUNITY = re.compile(r"regardless of|without regard to|discriminat|equal (employment )?opportunit|national origin|ancestry|race,", re.I)
_NOT_OFFERED = re.compile(r"(no|not|unable to|cannot|can't|won't|without)\b[^.\n]{0,60}\b(sponsor|visa)|\b(sponsor\w*|visa)[^.\n]{0,40}\b(not (available|offered|provided|possible|supported)|unavailable)", re.I)
_OFFERED = re.compile(r"(we|will|can|able to|happy to|do|offer|provide)\b[^.\n]{0,40}\bsponsor|visa (sponsorship|support)( is)? (available|offered|provided)|offer visa|provide visa", re.I)

_CITIZENS_ONLY = re.compile(r"(must|required?|only|be)\b[^.\n]{0,60}\b(u\.?s\.? )?citizen|citizenship (is )?required|security clearance (is )?required", re.I)


@dataclass
class Requirement:
    skill_key: str
    kind: str
    evidence: str
    any_of_group: int | None = None


@dataclass
class JobFacts:
    requirements: list[Requirement] = field(default_factory=list)
    min_years: float | None = None
    max_years: float | None = None
    sponsorship: str | None = None
    authorisation_note: str = ""


def split_sections(description: str) -> list[tuple[str, str]]:
    """Label each line with the kind of section it belongs to."""
    labelled: list[tuple[str, str]] = []
    section = DUTIES
    for line in description.split("\n"):
        if line.startswith("## "):
            heading = line[3:]
            section = next((name for name, rule in _SECTION_RULES if rule.search(heading)), DUTIES)
            continue
        labelled.append((section, line.removeprefix("- ").strip()))
    return labelled


def extract_requirements(description: str) -> list[Requirement]:
    lines = split_sections(description)
    has_required_section = any(section == REQUIRED for section, _ in lines)
    candidates = set(find_skills(description))
    collected: dict[str, Requirement] = {}
    group = 0
    for section, line in lines:
        if section == IGNORED or not line:
            continue
        for sentence in _sentences(line):
            found = find_skills(sentence, candidates)
            if not found:
                continue
            # Skills that are only mentioned in the duties are never listed as a requirement.
            firm = set(find_skills(firm_part(sentence), candidates)) if section == REQUIRED or (section != PREFERRED and not has_required_section) else set()
            alternatives = _alternatives(sentence, set(found))
            if alternatives:
                group += 1
            for key in found:
                item = Requirement(key, REQUIRED if key in firm else PREFERRED, sentence[:290], group if key in alternatives else None)
                kind = item.kind
                current = collected.get(key)
                if current is None or (current.kind == PREFERRED and kind == REQUIRED):
                    collected[key] = item
    _drop_singleton_groups(collected)
    return sorted(collected.values(), key=lambda r: (r.kind != REQUIRED, r.any_of_group or 0, r.skill_key))


def firm_part(sentence: str) -> str:
    """The part of a sentence that is really asked for, without what it calls optional."""

    def inside(match: re.Match[str]) -> str:
        text = match.group(1)
        return " " if _OPTIONAL_AFTER.search(text) or _OPTIONAL_BEFORE.search(text) else match.group(0)

    # "Go (preferred)" is about the word in front of the parentheses.
    sentence = re.sub(r"[\w.+#/-]+\s*\(\s*(strongly |highly )?(preferred|a plus|bonus|optional|nice to have)\s*\)", " ", sentence, flags=re.I)
    sentence = _PARENTHESES.sub(inside, sentence)
    if match := _OPTIONAL_BEFORE.search(sentence):
        before, after = sentence[: match.start()], sentence[match.end() :]
        if len(before.split()) <= 3 and after.strip(" .,:"):
            return before  # "Helpful but not required: Go and Rust"
        head, comma, tail = before.rpartition(", ")
        # "Strong Python, Kubernetes is a plus" still asks for Python.
        keep = head if comma and _FIRM_CUE.search(head) and len(tail.split()) <= 6 and not re.match(r"(or|and)\b", tail, re.I) else ""
        return f"{keep} {firm_part(after) if after.strip(' .,') else ''}".strip()
    return _OPTIONAL_AFTER.sub(" ", sentence)


# Some employers write everything in lower case, so a small letter can start a sentence too, but not after "e.g.".
_NOT_AN_END = "".join(rf"(?<!\b{word})" for word in ("e\\.g", "i\\.e", "etc", "vs", "inc", "incl", "approx", "min", "max", "sr", "jr", "no", "yrs"))
_SENTENCE_END = re.compile(rf"(?<=[a-z0-9)])\.\s+(?=[A-Z])|(?<=[a-z0-9)]){_NOT_AN_END}\.\s+(?=[a-z])|;\s+")


def _sentences(line: str) -> list[str]:
    return [s for s in _SENTENCE_END.split(line) if s.strip()]


def _alternatives(sentence: str, keys: set[str]) -> set[str]:
    """Skills offered as interchangeable options, such as "Java, Go or Python"."""
    if len(keys) < 2:
        return set()
    if _ALTERNATIVE_CUE.search(sentence):
        return keys
    languages = keys & LANGUAGE_KEYS
    if len(languages) >= 4:
        return languages  # a list of the team's languages, not a demand for all of them
    if _OR_LIST.search(sentence) or re.search(r"\w/\w", sentence):
        return languages if len(languages) > 1 else (keys if len(keys) <= 4 and _OR_LIST.search(sentence) else set())
    return set()


def _drop_singleton_groups(collected: dict[str, Requirement]) -> None:
    sizes: dict[tuple[int, str], int] = {}
    for item in collected.values():
        if item.any_of_group:
            sizes[(item.any_of_group, item.kind)] = sizes.get((item.any_of_group, item.kind), 0) + 1
    for item in collected.values():
        if item.any_of_group and sizes[(item.any_of_group, item.kind)] < 2:
            item.any_of_group = None


def _number(value: str | None) -> float | None:
    if value is None:
        return None
    return float(_WORDS.get(value.lower(), 0) or value) if value.lower() in _WORDS else float(value)


def extract_years(description: str) -> tuple[float | None, float | None]:
    """The most demanding stated minimum, with its upper bound when the text gives a range.

    A number that is only called ideal is used when the listing states no other.
    """
    firm: list[tuple[float, float | None]] = []
    ideal: list[tuple[float, float | None]] = []
    for section, line in split_sections(description):
        if section in (IGNORED, PREFERRED):
            continue
        for sentence in _sentences(line):
            asked = firm_part(sentence)
            if found := _years_in(asked, section):
                firm.append(found)
            elif section == REQUIRED and re.search(r"\b(ideally|preferabl[ye])\b", sentence, re.I) and (found := _years_in(sentence, section)):
                ideal.append(found)
    choices = firm or ideal
    return max(choices, key=lambda pair: pair[0]) if choices else (None, None)


def _years_in(sentence: str, section: str) -> tuple[float, float | None] | None:
    if _YEARS_NOISE.search(sentence) or not (section == REQUIRED or _YEARS_CONTEXT.search(sentence)):
        return None
    found = []
    for match in _YEARS.finditer(sentence):
        low, high = _number(match.group(1)), _number(match.group(2))
        if low is not None and low <= 20:
            found.append((low, high if high is not None and high >= low else None))
    if not found:
        return None
    # "A PhD and 3 years, or a bachelor's degree and 8 years": the usual way in is the longer one.
    return max(found, key=lambda pair: pair[0])


def extract_authorisation(description: str) -> tuple[str | None, str]:
    """Only report sponsorship when the listing states it."""
    matches = [m.group(0).strip(" -#") for m in _AUTHORISATION.finditer(description) if not _EQUAL_OPPORTUNITY.search(m.group(0))]
    if not matches:
        return None, ""
    joined = " ".join(matches)
    if _CITIZENS_ONLY.search(joined):
        status = "citizens_only"
    elif _NOT_OFFERED.search(joined):
        status = "not_offered"
    elif _OFFERED.search(joined):
        status = "offered"
    else:
        status = None
    return status, matches[0][:390]


_SENIORITY: list[tuple[str, re.Pattern[str]]] = [
    ("intern", re.compile(r"\bintern(ship)?s?\b|\bapprentice|co-?op\b|working student", re.I)),
    ("junior", re.compile(r"\btrainee\b", re.I)),  # in India a trainee engineer is a first full-time job
    ("senior", re.compile(r"\bsenior\s*(or|/|to|-)\s*(staff|principal)\b", re.I)),  # open to both, so the lower one decides
    ("principal", re.compile(r"\b(principal|distinguished|staff|architect|fellow|head|vp|director)\b", re.I)),
    ("senior", re.compile(r"\b(senior|sr\.?|lead|iii|iv)\b|\b(sde|sdet|swe|engineer|developer)[ -]?[34]\b", re.I)),
    ("junior", re.compile(r"\b(junior|jr\.?|graduate|entry[- ]level|associate|fresher|new grad|early career|campus)\b|\b(sde|swe|engineer|developer)[ -]?(1|i)\b", re.I)),
    ("mid", re.compile(r"\b(ii|intermediate|mid[- ]level)\b|\b(sde|sdet|swe|engineer|developer)[ -]?2\b", re.I)),
]


def extract_seniority(title: str, min_years: float | None) -> str:
    title = re.sub(r"\btechnical staff\b", "", title, flags=re.I)  # "Member of Technical Staff" is not a level
    # Numbered titles mean different things at different employers, so a stated minimum decides.
    if min_years is not None and re.search(r"\b(engineer|developer|sde|swe|sdet)[ -]?([2-4]|ii|iii)\b", title, re.I):
        return "junior" if min_years <= 1 else "mid" if min_years < 5 else "senior"
    for level, pattern in _SENIORITY:
        if pattern.search(title):
            return level
    if min_years is None:
        return "unstated"
    return "junior" if min_years <= 1 else "mid" if min_years < 5 else "senior"


def extract_facts(description: str, title: str = "") -> JobFacts:
    low, high = extract_years(description)
    if low is None and (match := _YEARS.search(title)):  # some employers put "Exp 4-6 years" in the title
        low, high = _number(match.group(1)), _number(match.group(2))
    sponsorship, note = extract_authorisation(description)
    return JobFacts(extract_requirements(description), low, high, sponsorship, note)


# --- Pay stated in the listing itself -------------------------------------------------------------------------

_SYMBOLS = {"$": "USD", "€": "EUR", "£": "GBP", "₹": "INR"}
_MONEY = r"(?:(USD|INR|EUR|GBP|CAD|AUD|SGD|US\$|CA\$|C\$|A\$|S\$|[$€£₹])\s?)?(\d[\d,]*(?:\.\d+)?)\s?(k|K|lakhs?|LPA|lpa|L)?"
_PAY_RANGE = re.compile(_MONEY + r"\s*(?:-|–|—|to)\s*" + _MONEY + r"\s*(USD|INR|EUR|GBP|CAD|AUD|SGD)?")
# One amount counts only with its period right behind it: "$60 per hour", "INR 25,000 per month", "12 LPA".
_PAY_SINGLE = re.compile(r"(?<![\d,.])" + _MONEY + r"(?:(?<=lpa)\b|\s*(?:USD|INR|EUR|GBP|CAD|AUD|SGD)?\s*(?:per |an |a |/ ?)(hour|hr|month|mo|year|annum)\b)", re.I)
_PAY_CONTEXT = re.compile(r"salary|compensation|base pay|pay range|\bpay\b|\bCTC\b|\bOTE\b|stipend|remuneration|hourly rate", re.I)
_PREFIXED = {"US$": "USD", "CA$": "CAD", "C$": "CAD", "A$": "AUD", "S$": "SGD"}


@dataclass
class Pay:
    low: float
    high: float
    currency: str
    period: str
    kind: str


def extract_pay(description: str) -> Pay | None:
    """Read a pay range only when the text gives a currency and calls it pay. Nothing is estimated."""
    lines = description.split("\n")
    for index, line in enumerate(lines):
        context = " ".join(lines[max(0, index - 1) : index + 1])
        if not _PAY_CONTEXT.search(context):
            continue
        for match in _PAY_RANGE.finditer(line):
            in_lakhs = any(unit and unit.lower() != "k" for unit in (match.group(3), match.group(6)))
            symbol = match.group(1) or match.group(4) or match.group(7) or ("INR" if in_lakhs else None)
            if not symbol:
                continue
            currency = _PREFIXED.get(symbol) or _SYMBOLS.get(symbol) or symbol
            low = _amount(match.group(2), match.group(3) or match.group(6))
            high = _amount(match.group(5), match.group(6))
            if not 0 < low <= high or high / low > 6:
                continue
            period = "year" if re.search(r"\bLPA\b", match.group(0), re.I) else _pay_period(context, high, currency)
            if period:
                kind = "total" if re.search(r"\bOTE\b|total (comp|cash|target)|\bCTC\b", context, re.I) else "base" if re.search(r"\bbase\b", context, re.I) else "stated"
                return Pay(low, high, currency, period, kind)
        if match := _PAY_SINGLE.search(line):
            symbol, unit = match.group(1), match.group(3)
            if symbol or (unit and unit.lower() != "k"):
                amount = _amount(match.group(2), unit)
                period = {"h": "hour", "m": "month"}.get((match.group(4) or "y")[0].lower(), "year")
                return Pay(amount, amount, _PREFIXED.get(symbol) or _SYMBOLS.get(symbol) or symbol or "INR", period, "stated")
    return None


def _amount(digits: str, unit: str | None) -> float:
    value = float(digits.replace(",", ""))
    if unit and unit.lower() == "k":
        return value * 1_000
    if unit:
        return value * 100_000
    return value


def _pay_period(context: str, high: float, currency: str) -> str:
    if re.search(r"hour|/ ?hr", context, re.I):
        return "hour"
    if re.search(r"month|/ ?mo\b", context, re.I):
        return "month"
    if re.search(r"annual|year|per annum|p\.a|\bLPA\b|\bCTC\b", context, re.I):
        return "year"
    return "year" if high >= (300_000 if currency == "INR" else 20_000) else ""
