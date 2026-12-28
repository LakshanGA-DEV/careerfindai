"""Target roles: title patterns, a starting skill foundation and neighbouring roles.

`core` lists skills commonly expected for the role. It is a curated starting point that is used only until
real job descriptions are selected, and the interface labels it that way.
"""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class RoleDef:
    key: str
    title: str
    pattern: str
    core: tuple[str, ...]
    related: tuple[str, ...]


ROLES: list[RoleDef] = [
    RoleDef("ml-engineer", "Machine Learning Engineer", r"machine learning|\bml\b|\bmle\b|deep learning|computer vision|\bnlp\b|inference", ("python", "machine-learning", "deep-learning", "pytorch", "sql", "docker", "mlops", "dsa"), ("ai-engineer", "data-scientist", "data-engineer", "software-engineer")),
    RoleDef("ai-engineer", "AI Engineer", r"\bai\b.*(engineer|developer|architect)|(engineer|developer|architect).*\b(ai|genai|llm|agentic|agents?)\b|\bllm\b|generative", ("python", "machine-learning", "llm", "rag", "rest-api", "sql", "docker", "git"), ("ml-engineer", "software-engineer", "backend", "data-scientist")),
    RoleDef("data-scientist", "Data Scientist", r"data scien|applied scien|research scien|decision scien", ("python", "sql", "statistics", "pandas", "machine-learning", "data-viz"), ("ml-engineer", "data-analyst", "ai-engineer")),
    RoleDef("data-engineer", "Data Engineer", r"data engineer|data platform|data infrastructure|data (orchestration|pipelines?|ingestion|warehouse)|analytics engineer|\betl\b|big data|data ?base (engineer|administrator)|\bdba\b|\bspark\b|engineer (i{1,3}|[1-4]),? data$", ("python", "sql", "etl", "spark", "data-warehouse", "db-optimisation", "cloud", "git"), ("backend", "data-analyst", "ml-engineer", "devops")),
    RoleDef("data-analyst", "Data Analyst", r"data analy|business analyst|product analyst|business intelligence|\bbi (analyst|developer|engineer)|analytics (lead|specialist|associate|consultant|intern)", ("sql", "excel", "statistics", "data-viz", "python", "pandas"), ("data-scientist", "data-engineer")),
    RoleDef("security", "Security Engineer", r"security (engineer|analyst|architect|researcher|developer)|security.*(engineer|analyst)|\bsecops\b|infosec|\bsoc analyst|\bsiem\b|(engineer|developer).*security|appsec|devsecops|penetration|threat", ("security", "networking", "linux", "python", "cloud", "auth"), ("devops", "backend", "software-engineer")),
    RoleDef("devops", "DevOps and Cloud Engineer", r"devops|dev ops|site reliability|\bsre\b|cloud (engineer|architect|operations|support)|infrastructure|platform engineer|network engineer|\b(cloud|it) operations engineer|systems? engineer|kubernetes|production engineer|reliability", ("linux", "networking", "docker", "kubernetes", "cloud", "cicd", "terraform", "observability"), ("backend", "security", "data-engineer", "software-engineer")),
    RoleDef("qa", "QA and Test Engineer", r"\bqa\b|quality (assurance|engineer|analyst)|\bsdet\b|test (engineer|automation|lead|analyst)|engineer in test|\btester\b", ("testing", "e2e-testing", "api-testing", "sql", "git", "java"), ("software-engineer", "devops", "backend")),
    RoleDef("mobile", "Mobile Developer", r"\bandroid\b|\bios\b|mobile (engineer|developer|application|app)|flutter|react native", ("kotlin", "android", "rest-api", "git", "oop", "testing"), ("frontend", "software-engineer")),
    RoleDef("fullstack", "Full Stack Developer", r"full[- ]?stack|\bmern\b|\bmean\b", ("javascript", "typescript", "react", "nodejs", "sql", "rest-api", "git", "docker"), ("frontend", "backend", "software-engineer")),
    RoleDef("frontend", "Frontend Developer", r"front[- ]?end|\bui (engineer|developer)|web developer|react(\.?js)? (engineer|developer)|javascript (engineer|developer)|design engineer", ("html-css", "javascript", "typescript", "react", "testing", "accessibility", "git", "web-performance"), ("fullstack", "mobile", "software-engineer")),
    RoleDef("backend", "Backend Developer", r"back[- ]?end|server[- ]side|\bapi (engineer|developer|platform)|(java|python|golang|node(\.?js)?|\.net|php|ruby|scala) (engineer|developer)", ("python", "sql", "rest-api", "db-optimisation", "docker", "testing", "caching", "system-design"), ("software-engineer", "fullstack", "data-engineer", "devops")),
    RoleDef("software-engineer", "Software Engineer", r"software|\bsde\b|\bswe\b|\bsdet?[- ]?\d|programmer|(member of technical staff|\bmts\b)|application (engineer|developer)|engineering intern|developer|product engineer|(staff|principal|senior|lead|forward deployed) engineer\b|engineer,? (i|ii|iii|[1-4])\b|full time engineer|graduate engineer|embedded|firmware|compiler|kernel|(performance|automation|productivity|salesforce) engineer", ("dsa", "oop", "python", "sql", "git", "rest-api", "testing", "system-design"), ("backend", "fullstack", "frontend", "devops", "mobile")),
]

ROLE_BY_KEY = {r.key: r for r in ROLES}
_COMPILED = [(r.key, re.compile(r.pattern, re.I)) for r in ROLES]

_EXPLICIT = [
    ("fullstack", re.compile(r"full[- ]?stack", re.I)),
    ("backend", re.compile(r"back[- ]?end", re.I)),
    ("frontend", re.compile(r"front[- ]?end|design engineer", re.I)),
    ("security", re.compile(r"security engineer|application security|appsec", re.I)),
    ("software-engineer", re.compile(r"business systems (engineer|developer)", re.I)),
    ("devops", re.compile(r"site reliability|\bdevops\b", re.I)),
]

# Titles that contain technical words but are different professions.
_NOT_ENGINEERING = re.compile(
    r"\b(sales|account (executive|manager|director)|recruit|talent|marketing|marketer|evangelist|partner(ship)?s?|"
    r"customer success|legal|counsel|attorney|finance|financial|accountant|payroll|hr\b|human resources|people (ops|partner|operations|transformation)|"
    r"product manager|product management|program manager|project manager|(technical|customer|product|database|it) support|product designer|graphic|motion designer|copywriter|"
    r"writer|content|social media|office|facilities|procurement|policy|compliance (officer|manager)|business development|"
    r"go[- ]to[- ]market|gtm|executive assistant|mechanical|electrical|civil|hardware|manufacturing|solutions? (consultant|architect)|"
    r"engineering manager|manager,? (of )?engineering|director|developer (relations|advocate|advocacy)|curriculum|pre[- ]?sales|support (specialist|representative|associate)|collections?|credit|underwrit|audit|strategist|deployment strategist|teacher|nurse|value engineer(ing)?)\b",
    re.I,
)
_ENGINEERING_WORD = re.compile(r"engineer|developer|scientist|programmer|\bsde\b|\bsdet\b|\bswe\b|architect|analy|technical staff|administrator|\bqa\b|tester|researcher", re.I)


_TEAM = re.compile(r"\s*[,|(]|\s[-–—:]|[-–—:]\s")
_MANAGER = re.compile(r"\bmanager\b|\bmanagement\b|\bam/m\b", re.I)


def classify_role(title: str) -> str | None:
    """Return the role a job title belongs to, or None when it is outside the supported roles."""
    title = title.strip()
    # The job comes first and the team after it: "Software Engineer, Financial Insights" is a software job.
    job = _TEAM.split(title, maxsplit=1)[0]
    named = job if _ENGINEERING_WORD.search(job) else title
    if not _ENGINEERING_WORD.search(title) or _NOT_ENGINEERING.search(named) or _MANAGER.search(job):
        return None
    # "Backend Engineer, AI Platform" is a backend job: a named discipline wins over the product area.
    for key, pattern in _EXPLICIT:
        if pattern.search(title):
            return key
    for key, pattern in _COMPILED:
        if pattern.search(title):
            return key
    return None
