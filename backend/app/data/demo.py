"""Invented employers and vacancies, used only when DEMO_DATA=true. None of these companies exist."""

from datetime import UTC, datetime, timedelta

from app.integrations.job_sources.base import RawJob

_ROWS = [
    ("Example Harbor Labs", "Junior Backend Developer", "Bengaluru, India", "hybrid", "0-2 years of experience building software", ["Python and SQL", "REST APIs", "Git and automated testing"], ["Docker", "Redis"]),
    ("Example Harbor Labs", "Machine Learning Engineer", "Bengaluru, India", "onsite", "2+ years of industry experience", ["Python", "Machine learning with PyTorch or TensorFlow", "SQL", "Docker"], ["Kubernetes", "MLOps"]),
    ("Example Northwind Apps", "Frontend Developer Intern", "Chennai, India", "remote", "", ["JavaScript, HTML and CSS", "React"], ["TypeScript", "Accessibility"]),
    ("Example Northwind Apps", "Software Engineer", "Hyderabad, India", "hybrid", "3+ years of professional experience", ["Java or Go", "SQL", "Microservices", "AWS"], ["Kafka", "System design"]),
    ("Example Juniper Data", "Data Analyst", "Pune, India", "onsite", "1-3 years of working experience", ["SQL", "Excel", "Data visualisation with Tableau or Power BI"], ["Python"]),
    ("Example Juniper Data", "Senior Data Engineer", "Remote, India", "remote", "6+ years of experience in data engineering", ["Python", "Spark", "Airflow", "Snowflake", "SQL"], ["Kubernetes"]),
]


def demo_jobs() -> list[RawJob]:
    now = datetime.now(UTC)
    jobs = []
    for index, (company, title, location, arrangement, years, required, preferred) in enumerate(_ROWS):
        required_lines = "\n".join(f"- {r}" for r in ([years] if years else []) + required)
        preferred_lines = "\n".join(f"- {p}" for p in preferred)
        jobs.append(
            RawJob(
                external_id=f"demo-{index}",
                title=title,
                company_name=company,
                description=(
                    "This is an invented listing for trying the product.\n"
                    f"## Requirements\n{required_lines}\n## Nice to have\n{preferred_lines}"
                ),
                location_text=location,
                arrangement=arrangement,
                employment_type="Full time",
                source_url="https://example.com/demo-listing",
                apply_url="https://example.com/demo-listing",
                published_at=now - timedelta(days=index + 1),
            )
        )
    return jobs
