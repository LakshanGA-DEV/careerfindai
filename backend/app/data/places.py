"""Place names used to normalise job locations. Extend these tables to support another market."""

COUNTRIES: dict[str, tuple[str, ...]] = {
    "IN": ("India", "bharat"),
    "US": ("United States", "usa", "u.s.", "u.s.a.", "us", "united states of america"),
    "GB": ("United Kingdom", "uk", "u.k.", "england", "scotland", "wales", "great britain"),
    "CA": ("Canada",),
    "DE": ("Germany", "deutschland"),
    "IE": ("Ireland",),
    "NL": ("Netherlands", "the netherlands"),
    "FR": ("France",),
    "ES": ("Spain",),
    "PT": ("Portugal",),
    "IT": ("Italy",),
    "PL": ("Poland",),
    "SE": ("Sweden",),
    "CH": ("Switzerland",),
    "AT": ("Austria",),
    "BE": ("Belgium",),
    "DK": ("Denmark",),
    "NO": ("Norway",),
    "FI": ("Finland",),
    "RO": ("Romania",),
    "CZ": ("Czechia", "czech republic"),
    "IL": ("Israel",),
    "AE": ("United Arab Emirates", "uae"),
    "SA": ("Saudi Arabia",),
    "SG": ("Singapore",),
    "MY": ("Malaysia",),
    "ID": ("Indonesia",),
    "TH": ("Thailand",),
    "VN": ("Vietnam",),
    "PH": ("Philippines",),
    "JP": ("Japan",),
    "KR": ("South Korea", "korea"),
    "CN": ("China",),
    "HK": ("Hong Kong",),
    "TW": ("Taiwan",),
    "AU": ("Australia",),
    "NZ": ("New Zealand",),
    "BR": ("Brazil",),
    "MX": ("Mexico",),
    "AR": ("Argentina",),
    "CO": ("Colombia",),
    "CL": ("Chile",),
    "CR": ("Costa Rica",),
    "ZA": ("South Africa",),
    "NG": ("Nigeria",),
    "KE": ("Kenya",),
    "EG": ("Egypt",),
    "LK": ("Sri Lanka",),
    "BD": ("Bangladesh",),
    "PK": ("Pakistan",),
    "NP": ("Nepal",),
    # Georgia is left out on purpose, because listings use the same word for the US state.
    "TR": ("Turkey", "türkiye", "turkiye"),
    "RS": ("Serbia",),
    "HR": ("Croatia",),
    "HU": ("Hungary",),
    "BG": ("Bulgaria",),
    "GR": ("Greece",),
    "UA": ("Ukraine",),
    "EE": ("Estonia",),
    "LV": ("Latvia",),
    "LT": ("Lithuania",),
    "SK": ("Slovakia",),
    "SI": ("Slovenia",),
    "LU": ("Luxembourg",),
    "IS": ("Iceland",),
    "MT": ("Malta",),
    "CY": ("Cyprus",),
    "AM": ("Armenia",),
    "MD": ("Moldova",),
    "AL": ("Albania",),
    "BA": ("Bosnia and Herzegovina",),
    "MK": ("North Macedonia",),
    "KZ": ("Kazakhstan",),
    "UZ": ("Uzbekistan",),
    "QA": ("Qatar",),
    "KW": ("Kuwait",),
    "BH": ("Bahrain",),
    "OM": ("Oman",),
    "JO": ("Jordan",),
    "LB": ("Lebanon",),
    "MA": ("Morocco",),
    "TN": ("Tunisia",),
    "GH": ("Ghana",),
    "UG": ("Uganda",),
    "TZ": ("Tanzania",),
    "ET": ("Ethiopia",),
    "RW": ("Rwanda",),
    "SN": ("Senegal",),
    "MU": ("Mauritius",),
    "PE": ("Peru",),
    "UY": ("Uruguay",),
    "EC": ("Ecuador",),
    "BO": ("Bolivia",),
    "PY": ("Paraguay",),
    "GT": ("Guatemala",),
    "PA": ("Panama",),
    "DO": ("Dominican Republic",),
    "PR": ("Puerto Rico",),
    "KH": ("Cambodia",),
    "MM": ("Myanmar",),
    "MN": ("Mongolia",),
    "BT": ("Bhutan",),
    "MV": ("Maldives",),
}

# City -> (country, alternative spellings)
CITIES: dict[str, tuple[str, tuple[str, ...]]] = {
    "Bengaluru": ("IN", ("bangalore", "bengaluru-vtp", "bengalaru")),
    "Hyderabad": ("IN", ()),
    "Chennai": ("IN", ("madras",)),
    "Mumbai": ("IN", ("navi mumbai", "bombay")),
    "Pune": ("IN", ()),
    "Delhi": ("IN", ("new delhi", "delhi ncr", "ncr")),
    "Gurugram": ("IN", ("gurgaon",)),
    "Noida": ("IN", ("greater noida",)),
    "Kolkata": ("IN", ("calcutta",)),
    "Ahmedabad": ("IN", ()),
    "Coimbatore": ("IN", ()),
    "Madurai": ("IN", ()),
    "Kochi": ("IN", ("cochin",)),
    "Thiruvananthapuram": ("IN", ("trivandrum",)),
    "Jaipur": ("IN", ()),
    "Indore": ("IN", ()),
    "Lucknow": ("IN", ()),
    "Chandigarh": ("IN", ("mohali",)),
    "Surat": ("IN", ()),
    "Vijayawada": ("IN", ("vijaywada",)),
    "San Francisco": ("US", ("san francisco bay area", "bay area", "south san francisco", "sf", "ssf")),
    "New York": ("US", ("new york city", "nyc", "brooklyn")),
    "Seattle": ("US", ()),
    "Austin": ("US", ()),
    "Boston": ("US", ()),
    "Chicago": ("US", ()),
    "San Mateo": ("US", ()),
    "Palo Alto": ("US", ()),
    "Mountain View": ("US", ()),
    "Los Angeles": ("US", ()),
    "Denver": ("US", ()),
    "Atlanta": ("US", ()),
    "Washington": ("US", ("washington dc", "washington, d.c.")),
    "Toronto": ("CA", ()),
    "Vancouver": ("CA", ()),
    "Montreal": ("CA", ()),
    "London": ("GB", ()),
    "Manchester": ("GB", ()),
    "Edinburgh": ("GB", ()),
    "Dublin": ("IE", ()),
    "Berlin": ("DE", ()),
    "Munich": ("DE", ()),
    "Hamburg": ("DE", ()),
    "Paris": ("FR", ()),
    "Amsterdam": ("NL", ()),
    "Utrecht": ("NL", ()),
    "Madrid": ("ES", ()),
    "Barcelona": ("ES", ()),
    "Lisbon": ("PT", ()),
    "Milan": ("IT", ()),
    "Warsaw": ("PL", ()),
    "Stockholm": ("SE", ()),
    "Zurich": ("CH", ()),
    "Bucharest": ("RO", ()),
    "Tel Aviv": ("IL", ()),
    "Dubai": ("AE", ()),
    "Riyadh": ("SA", ()),
    "Kuala Lumpur": ("MY", ()),
    "Jakarta": ("ID", ()),
    "Bangkok": ("TH", ()),
    "Manila": ("PH", ()),
    "Tokyo": ("JP", ()),
    "Seoul": ("KR", ()),
    "Shanghai": ("CN", ()),
    "Taipei": ("TW", ()),
    "Sydney": ("AU", ()),
    "Melbourne": ("AU", ()),
    "Auckland": ("NZ", ()),
    "Sao Paulo": ("BR", ("são paulo",)),
    "Mexico City": ("MX", ("ciudad de mexico", "ciudad de méxico")),
    "Buenos Aires": ("AR", ()),
    "Bogota": ("CO", ("bogotá",)),
}

# Regions that identify a country on their own.
REGIONS: dict[str, str] = {
    "karnataka": "IN", "tamil nadu": "IN", "maharashtra": "IN", "telangana": "IN", "uttar pradesh": "IN",
    "haryana": "IN", "gujarat": "IN", "kerala": "IN", "west bengal": "IN", "andhra pradesh": "IN", "rajasthan": "IN",
    "california": "US", "texas": "US", "massachusetts": "US", "illinois": "US", "colorado": "US", "virginia": "US",
    "ontario": "CA", "british columbia": "CA", "quebec": "CA",
}
US_STATES = set(
    "AL AK AZ AR CA CO CT FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT NC ND NE NH NJ NM NV NY OH OK OR PA RI SC SD TN TX UT VA VT WA WI WV WY DC".split()
)
COUNTRY_NAMES = {code: names[0] for code, names in COUNTRIES.items()}
CURRENCY_BY_COUNTRY = {"IN": "INR", "US": "USD", "GB": "GBP", "CA": "CAD", "SG": "SGD", "AU": "AUD", "DE": "EUR", "FR": "EUR", "NL": "EUR", "IE": "EUR", "ES": "EUR", "IT": "EUR"}

# Remote regions are stored as pseudo country codes.
GLOBAL, APAC, EMEA, AMERICAS = "*G", "*A", "*E", "*M"
REMOTE_REGIONS: dict[str, tuple[str, ...]] = {
    GLOBAL: ("global", "worldwide", "anywhere", "anywhere in the world"),
    APAC: ("apac", "asia", "asia pacific", "asia-pacific"),
    EMEA: ("emea", "europe", "eu"),
    AMERICAS: ("amer", "americas", "north america", "latin america", "latam"),
}
REGION_NAMES = {GLOBAL: "Worldwide", APAC: "Asia-Pacific", EMEA: "Europe, Middle East and Africa", AMERICAS: "Americas"}
_APAC = {"IN", "SG", "MY", "ID", "TH", "VN", "PH", "JP", "KR", "CN", "HK", "TW", "AU", "NZ", "LK", "BD", "PK", "NP", "KH", "MM", "MN", "BT", "MV"}
_AMERICAS = {"US", "CA", "BR", "MX", "AR", "CO", "CL", "CR", "PE", "UY", "EC", "BO", "PY", "GT", "PA", "DO", "PR"}


def covers(place_code: str, country: str) -> bool:
    """Whether a listing location (country or remote region) includes the given country."""
    if place_code == country or place_code == GLOBAL:
        return True
    if place_code == APAC:
        return country in _APAC
    if place_code == AMERICAS:
        return country in _AMERICAS
    if place_code == EMEA:
        return country not in _APAC and country not in _AMERICAS
    return False


def codes_covering(country: str) -> list[str]:
    return [country, *(code for code in REMOTE_REGIONS if covers(code, country))]


def place_label(code: str, city: str = "") -> str:
    name = COUNTRY_NAMES.get(code) or REGION_NAMES.get(code, "")
    return ", ".join(p for p in (city, name) if p)
