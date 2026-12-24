"""Company directory.

Facts are limited to stable, publicly checkable ones and point at the company's own site. Hiring stages are
short summaries of official pages read on the date given. Employers without an authorised public feed are
listed with a link to their careers page and are never shown as having live vacancies.
"""

from datetime import UTC, datetime

CATEGORIES = {
    "big-tech": "Big Tech",
    "large-mnc": "Large multinational",
    "product": "Product company",
    "service": "Service company",
    "ai-ml": "AI and ML focused",
    "cloud-infra": "Cloud and infrastructure",
    "startup": "Startup",
    "emerging": "Emerging technology",
    "other": "Other employer",
}

READ_ON = datetime(2026, 12, 24, tzinfo=UTC)

_SWE = ["software-engineer", "backend", "frontend"]
_DATA = ["data-engineer", "data-scientist", "ml-engineer"]

# slug, name, categories, industry, headquarters, website, careers page, description, technology areas, roles, feed
COMPANIES: list[dict] = [
    dict(slug=s, name=n, categories=c, industry=i, headquarters=h, website=w, careers_url=u, description=d, tech_areas=t, typical_roles=r, feed=f)
    for s, n, c, i, h, w, u, d, t, r, f in [
        # --- With a public job board that this project reads
        ("razorpay", "Razorpay", ["product", "startup"], "Financial technology", "Bengaluru, India", "https://razorpay.com", "https://razorpay.com/jobs/", "Payments and banking platform for businesses in India.", ["Payments", "Banking APIs", "Risk"], [*_SWE, "data-analyst"], ("greenhouse", "razorpaysoftwareprivatelimited")),
        ("groww", "Groww", ["product", "startup"], "Financial technology", "Bengaluru, India", "https://groww.in", "https://groww.in/careers", "Investment platform for stocks, mutual funds and other products in India.", ["Trading systems", "Mobile", "Data"], [*_SWE, "mobile"], ("greenhouse", "groww")),
        ("stripe", "Stripe", ["product", "large-mnc"], "Financial technology", "South San Francisco, USA", "https://stripe.com", "https://stripe.com/jobs", "Payments infrastructure and financial APIs for internet businesses.", ["Payments", "APIs", "Distributed systems"], [*_SWE, *_DATA], ("greenhouse", "stripe")),
        ("mongodb", "MongoDB", ["product", "cloud-infra", "large-mnc"], "Databases", "New York, USA", "https://www.mongodb.com", "https://www.mongodb.com/careers", "Document database and the Atlas managed cloud platform.", ["Databases", "Cloud", "Distributed systems"], [*_SWE, "devops"], ("greenhouse", "mongodb")),
        ("gitlab", "GitLab", ["product", "cloud-infra", "large-mnc"], "Developer tools", "Remote", "https://about.gitlab.com", "https://about.gitlab.com/jobs/", "DevSecOps platform covering source control, CI/CD and security.", ["Developer tools", "CI/CD", "Security"], [*_SWE, "devops", "security"], ("greenhouse", "gitlab")),
        ("cred", "CRED", ["product", "startup"], "Financial technology", "Bengaluru, India", "https://cred.club", "https://careers.cred.club", "Credit card payments and rewards app in India.", ["Mobile", "Payments", "Data"], [*_SWE, "mobile"], ("lever", "cred")),
        ("meesho", "Meesho", ["product", "startup"], "E-commerce", "Bengaluru, India", "https://www.meesho.com", "https://www.meesho.io/jobs", "E-commerce marketplace focused on small sellers and value shoppers in India.", ["E-commerce", "Machine learning", "Large-scale systems"], [*_SWE, *_DATA], ("lever", "meesho")),
        ("paytm", "Paytm", ["product", "large-mnc"], "Financial technology", "Noida, India", "https://paytm.com", "https://paytm.com/careers/", "Mobile payments and financial services distribution in India.", ["Payments", "Mobile", "Data"], [*_SWE, "mobile", "data-engineer"], ("lever", "paytm")),
        ("sarvam", "Sarvam AI", ["ai-ml", "startup"], "Artificial intelligence", "Bengaluru, India", "https://www.sarvam.ai", "https://www.sarvam.ai/careers", "Builds language and speech models for Indian languages.", ["Language models", "Speech", "Inference infrastructure"], ["ml-engineer", "ai-engineer", "software-engineer"], ("ashby", "sarvam")),
        ("supabase", "Supabase", ["product", "cloud-infra", "startup"], "Developer tools", "Remote", "https://supabase.com", "https://supabase.com/careers", "Open source Postgres development platform.", ["Databases", "Developer tools", "Cloud"], [*_SWE, "devops"], ("ashby", "supabase")),
        ("freshworks", "Freshworks", ["product", "large-mnc"], "Business software", "San Mateo, USA", "https://www.freshworks.com", "https://careers.smartrecruiters.com/Freshworks", "Customer service and IT service software, founded in Chennai.", ["SaaS", "Customer support", "Data"], [*_SWE, "qa", "data-engineer"], ("smartrecruiters", "Freshworks")),
        ("databricks", "Databricks", ["product", "ai-ml", "cloud-infra", "large-mnc"], "Data and AI platform", "San Francisco, USA", "https://www.databricks.com", "https://www.databricks.com/company/careers", "Data and AI platform created by the team behind Apache Spark.", ["Data engineering", "Machine learning", "Distributed systems"], [*_SWE, *_DATA], ("greenhouse", "databricks")),
        ("rubrik", "Rubrik", ["product", "cloud-infra", "large-mnc"], "Data security", "Palo Alto, USA", "https://www.rubrik.com", "https://www.rubrik.com/company/careers", "Data protection and cyber resilience software.", ["Security", "Distributed systems", "Cloud"], [*_SWE, "security", "devops"], ("greenhouse", "rubrik")),
        ("druva", "Druva", ["product", "cloud-infra"], "Data security", "Santa Clara, USA", "https://www.druva.com", "https://www.druva.com/why-druva/explore/careers", "Cloud-based data protection, with engineering teams in Pune.", ["Backup", "Cloud", "Security"], [*_SWE, "security"], ("greenhouse", "druva")),
        ("inmobi", "InMobi", ["product", "startup"], "Advertising technology", "Bengaluru, India", "https://www.inmobi.com", "https://www.inmobi.com/company/careers", "Mobile advertising and consumer technology company.", ["Advertising", "Machine learning", "Large-scale systems"], [*_SWE, *_DATA], ("greenhouse", "inmobi")),
        ("zeta", "Zeta", ["product", "startup"], "Financial technology", "Bengaluru, India", "https://www.zeta.tech", "https://www.zeta.tech/careers", "Card processing and core banking software for banks.", ["Banking", "Cloud", "Reliability"], [*_SWE, "devops", "security"], ("lever", "zeta")),
        ("mindtickle", "Mindtickle", ["product", "startup"], "Business software", "San Francisco, USA", "https://www.mindtickle.com", "https://www.mindtickle.com/careers/", "Sales enablement software, with engineering in Pune and Bengaluru.", ["SaaS", "Machine learning", "Frontend"], [*_SWE, "ai-engineer"], ("lever", "mindtickle")),
        ("atlan", "Atlan", ["product", "startup", "emerging"], "Data tools", "Remote", "https://atlan.com", "https://atlan.com/careers", "Data catalogue and governance platform for data teams.", ["Data governance", "Developer tools", "Cloud"], [*_SWE, "devops"], ("ashby", "atlan")),
        # --- Directory only: no authorised public feed is connected
        ("google", "Google", ["big-tech", "large-mnc", "product"], "Internet and software", "Mountain View, USA", "https://about.google", "https://www.google.com/about/careers/applications/", "Search, advertising, Android, cloud and AI products.", ["Search", "Cloud", "Machine learning"], [*_SWE, *_DATA, "devops"], None),
        ("amazon", "Amazon", ["big-tech", "large-mnc", "product"], "E-commerce and cloud", "Seattle, USA", "https://www.aboutamazon.com", "https://www.amazon.jobs", "E-commerce marketplace, logistics and Amazon Web Services.", ["E-commerce", "Cloud", "Distributed systems"], [*_SWE, *_DATA, "devops"], None),
        ("microsoft", "Microsoft", ["big-tech", "large-mnc", "product"], "Software and cloud", "Redmond, USA", "https://www.microsoft.com", "https://careers.microsoft.com", "Windows, Office, Azure, GitHub and developer tools.", ["Cloud", "Productivity software", "Developer tools"], [*_SWE, *_DATA, "devops"], None),
        ("meta", "Meta", ["big-tech", "large-mnc", "product"], "Social media", "Menlo Park, USA", "https://about.meta.com", "https://www.metacareers.com", "Facebook, Instagram, WhatsApp and virtual reality products.", ["Social platforms", "Machine learning", "Infrastructure"], [*_SWE, *_DATA], None),
        ("apple", "Apple", ["big-tech", "large-mnc", "product"], "Consumer electronics", "Cupertino, USA", "https://www.apple.com", "https://jobs.apple.com", "Consumer devices, operating systems and services.", ["Operating systems", "Mobile", "Hardware and software"], [*_SWE, "mobile", "ml-engineer"], None),
        ("adobe", "Adobe", ["product", "large-mnc"], "Creative software", "San Jose, USA", "https://www.adobe.com", "https://www.adobe.com/careers.html", "Creative, document and digital experience software.", ["Creative tools", "Cloud", "Machine learning"], [*_SWE, "ml-engineer"], None),
        ("atlassian", "Atlassian", ["product", "large-mnc"], "Collaboration software", "Sydney, Australia", "https://www.atlassian.com", "https://www.atlassian.com/company/careers", "Maker of Jira, Confluence and Trello.", ["Collaboration", "Cloud", "Distributed systems"], [*_SWE, "devops"], None),
        ("salesforce", "Salesforce", ["product", "large-mnc", "cloud-infra"], "Business software", "San Francisco, USA", "https://www.salesforce.com", "https://careers.salesforce.com", "Customer relationship management and business cloud software.", ["CRM", "Cloud", "Data"], [*_SWE, "data-engineer"], None),
        ("oracle", "Oracle", ["product", "large-mnc", "cloud-infra"], "Databases and cloud", "Austin, USA", "https://www.oracle.com", "https://careers.oracle.com", "Database, enterprise application and cloud infrastructure provider.", ["Databases", "Cloud", "Java"], [*_SWE, "devops", "data-engineer"], None),
        ("intuit", "Intuit", ["product", "large-mnc"], "Financial software", "Mountain View, USA", "https://www.intuit.com", "https://www.intuit.com/careers/", "Maker of TurboTax, QuickBooks and Credit Karma.", ["Finance", "Machine learning", "Cloud"], [*_SWE, "data-scientist"], None),
        ("nvidia", "NVIDIA", ["ai-ml", "large-mnc", "product"], "Semiconductors", "Santa Clara, USA", "https://www.nvidia.com", "https://www.nvidia.com/en-us/about-nvidia/careers/", "Graphics processors and accelerated computing software.", ["GPU computing", "Deep learning", "Systems software"], ["software-engineer", "ml-engineer", "devops"], None),
        ("flipkart", "Flipkart", ["product", "large-mnc"], "E-commerce", "Bengaluru, India", "https://www.flipkart.com", "https://www.flipkartcareers.com", "Indian e-commerce marketplace, majority owned by Walmart.", ["E-commerce", "Supply chain", "Machine learning"], [*_SWE, *_DATA], None),
        ("zoho", "Zoho", ["product", "large-mnc"], "Business software", "Chennai, India", "https://www.zoho.com", "https://www.zoho.com/careers/", "Suite of business and productivity applications.", ["SaaS", "Productivity", "Mobile"], [*_SWE, "mobile", "qa"], None),
        ("tcs", "Tata Consultancy Services", ["service", "large-mnc"], "IT services", "Mumbai, India", "https://www.tcs.com", "https://www.tcs.com/careers", "IT services, consulting and business solutions company.", ["Consulting", "Enterprise software", "Cloud"], [*_SWE, "qa", "data-analyst"], None),
        ("infosys", "Infosys", ["service", "large-mnc"], "IT services", "Bengaluru, India", "https://www.infosys.com", "https://www.infosys.com/careers/", "Digital services and consulting company.", ["Consulting", "Enterprise software", "Cloud"], [*_SWE, "qa", "data-analyst"], None),
        ("wipro", "Wipro", ["service", "large-mnc"], "IT services", "Bengaluru, India", "https://www.wipro.com", "https://careers.wipro.com", "IT, consulting and business process services company.", ["Consulting", "Cloud", "Engineering services"], [*_SWE, "qa", "devops"], None),
        ("cognizant", "Cognizant", ["service", "large-mnc"], "IT services", "Teaneck, USA", "https://www.cognizant.com", "https://careers.cognizant.com", "IT services and consulting company with large delivery centres in India.", ["Consulting", "Enterprise software", "Data"], [*_SWE, "qa", "data-engineer"], None),
        ("hcltech", "HCLTech", ["service", "large-mnc"], "IT services", "Noida, India", "https://www.hcltech.com", "https://www.hcltech.com/careers", "Technology services, engineering and software company.", ["Engineering services", "Cloud", "Enterprise software"], [*_SWE, "devops", "qa"], None),
        ("accenture", "Accenture", ["service", "large-mnc"], "Consulting", "Dublin, Ireland", "https://www.accenture.com", "https://www.accenture.com/in-en/careers", "Professional services company covering strategy, consulting and technology.", ["Consulting", "Cloud", "Data"], [*_SWE, "data-engineer", "qa"], None),
        ("capgemini", "Capgemini", ["service", "large-mnc"], "Consulting", "Paris, France", "https://www.capgemini.com", "https://www.capgemini.com/careers/", "Consulting, technology services and digital transformation company.", ["Consulting", "Engineering services", "Cloud"], [*_SWE, "devops", "qa"], None),
    ]
]

# slug -> ordered hiring stages summarised from the company's own page
HIRING_RESEARCH: dict[str, list[dict]] = {
    "amazon": [
        dict(stage=s, title=t, summary=b, applies_to="Software Development Engineer II", source_url="https://www.amazon.jobs/content/en/how-we-hire/sde-ii-interview-prep")
        for s, t, b in [
            ("application", "Application", "Candidates who meet the basic qualifications move on to an online assessment."),
            ("online-assessment", "Online assessment", "Two technical questions in 90 minutes, then system design scenarios and a short work-style survey."),
            ("technical", "Interview loop", "Four interviews of 55 minutes, covering technical skills and the Leadership Principles."),
            ("system-design", "System design", "At least one question on designing software systems is to be expected."),
            ("behavioural", "Behavioural questions", "Each interviewer usually asks two or three questions about past work. The page recommends STAR answers with data."),
        ]
    ],
    "google": [
        dict(stage=s, title=t, summary=b, applies_to="General process, varies by role", source_url="https://www.google.com/about/careers/applications/how-we-hire")
        for s, t, b in [
            ("application", "Resume and application", "Tailor the resume to the role and meet the minimum qualifications. Up to three applications are allowed every 30 days."),
            ("online-assessment", "Assessments", "Some roles include a work-style assessment or a role-related task such as a coding exercise."),
            ("recruiter", "Recruiter conversations", "One or two short calls about key skills, the team and location preferences."),
            ("technical", "Structured interviews", "A panel of interviews scored against shared rubrics, with open-ended role questions and no brain teasers."),
        ]
    ],
    "atlassian": [
        dict(stage=s, title=t, summary=b, applies_to="Engineering roles", source_url="https://www.atlassian.com/company/careers/resources/interviewing/engineering")
        for s, t, b in [
            ("coding", "Coding interviews", "Two parts: data structures, and code design. Reasoning matters alongside clean code."),
            ("system-design", "System design", "A practical problem with many workable answers, with follow-ups that adjust to the candidate."),
            ("managerial", "Manager interview", "Covers career goals and past projects, including who you worked with and what was hard."),
            ("behavioural", "Values interview", "Focuses on how you would add to the team over the long term."),
        ]
    ],
    "mongodb": [
        dict(stage=s, title=t, summary=b, applies_to="Engineering roles (article published in 2021)", source_url="https://www.mongodb.com/company/blog/culture/recruiting-tips/how-prepare-your-engineering-interview-mongodb")
        for s, t, b in [
            ("recruiter", "Initial interviews", "Usually one or two virtual interviews about background and interest in the team."),
            ("coding", "Technical interviews", "Look at working code, edge cases, data structures, trade-offs and how you respond to hints."),
            ("system-design", "Systems design", "Design for scale, then discuss bottlenecks, correctness and alternatives."),
            ("behavioural", "Behavioural interviews", "Cover successes, failures, mentoring, ownership and future goals."),
        ]
    ],
}

GENERIC_STAGES = [
    dict(stage="application", title="Resume screening", summary="Many employers first compare a resume with the role's requirements."),
    dict(stage="online-assessment", title="Online assessment", summary="Early-career roles often start with timed coding or aptitude questions."),
    dict(stage="technical", title="Technical fundamentals", summary="Expect questions on the technologies listed in the job description."),
    dict(stage="project", title="Project discussion", summary="Be ready to explain your own decisions, trade-offs and results."),
    dict(stage="behavioural", title="HR and behavioural", summary="Questions about teamwork, motivation and how you handled past situations."),
]

# Aggregator feeds that are not tied to a single company.
AGGREGATORS = [
    dict(provider="remotive", board="software-dev", interval_hours=24),
    dict(provider="adzuna", board="in:software engineer", interval_hours=24),
    dict(provider="adzuna", board="in:data scientist", interval_hours=24),
    dict(provider="adzuna", board="in:graduate engineer trainee", interval_hours=24),
]
