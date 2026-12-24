# CareerForge AI

**From your skills to your dream job.** CareerForge finds real openings, shows honestly how you compare, builds a learning plan from what is missing, and lets you practise the interview.

[![CI](https://github.com/LakshanGA-DEV/careerfindai/actions/workflows/ci.yml/badge.svg)](https://github.com/LakshanGA-DEV/careerfindai/actions/workflows/ci.yml)
[![Live sources](https://github.com/LakshanGA-DEV/careerfindai/actions/workflows/live-sources.yml/badge.svg)](https://github.com/LakshanGA-DEV/careerfindai/actions/workflows/live-sources.yml)
![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

![Home page with the three starting questions](docs/screenshots/home.jpg)

## Why I built it

Preparing for a first job means jumping between job boards, course lists and interview questions that know nothing about each other. Job sites say "95% match" without saying why. Roadmaps list fifty topics without saying which three matter for the job you want.

CareerForge keeps it connected. The jobs you save decide what you learn, what you learn changes your matches, and a weak interview answer moves that topic up in your plan.

## What it does

- **Reads real job boards.** Greenhouse, Lever, Ashby, SmartRecruiters and Remotive work without a key, and Adzuna with a free one. Every job shows its source, when it was last checked, and a link to the original.
- **Sorts jobs into Reach, Target and Accessible** for you personally. Whether a company is famous plays no part.
- **Explains every score:** the skills you have, the ones to learn, and the sentence in the listing that asks for them.
- **Builds a learning plan** from the jobs you saved, prerequisites first, with practice, a project and a short check for each topic.
- **Plans your week** around your study days, and replans when you miss some.
- **Runs practice interviews:** technical, coding, project and behavioural, with follow-up questions and a detailed report. Python code runs safely in your own browser.
- **Compares your resume** with a job and suggests what to make clearer. It never edits your file.
- **Shows companies** with their open jobs, the technologies they ask for, and their published hiring steps where they exist.
- **Tracks** saved jobs, applications, alerts and progress.

It does not promise a job. A score describes how well a profile fits a listing, not the chance of being hired.

## Screenshots

| | |
|---|---|
| ![Career Match](docs/screenshots/career-match.jpg) **Career Match** | ![Job details](docs/screenshots/job-detail.jpg) **Job details with source and check time** |
| ![Learning plan](docs/screenshots/learning-plan.jpg) **Learning plan** | ![Skill gaps](docs/screenshots/skill-gaps.jpg) **Skill gaps** |
| ![Mock interview](docs/screenshots/mock-interview.jpg) **Mock interview** | ![Interview report](docs/screenshots/interview-report.jpg) **Interview report** |
| ![Coding practice](docs/screenshots/coding-practice.jpg) **Coding practice** | ![Company Insights](docs/screenshots/companies.jpg) **Company Insights** |
| ![Weekly planner](docs/screenshots/weekly-planner.jpg) **Weekly planner** | ![Dashboard](docs/screenshots/dashboard.jpg) **Dashboard** |

<p align="center">
  <img src="docs/screenshots/phone-home.jpg" width="240" alt="Dashboard on a phone">
  <img src="docs/screenshots/phone-job.jpg" width="240" alt="A job on a phone">
  <img src="docs/screenshots/phone-plan.jpg" width="240" alt="Learning plan on a phone">
</p>

The jobs in the pictures are real listings, read on 24 December 2026. The account is a sample.

## Quick start

You need Docker with Compose.

```bash
git clone https://github.com/LakshanGA-DEV/careerfindai.git
cd careerfindai
cp .env.example .env
# put a password into .env, for example the output of: openssl rand -hex 24
docker compose up --build --wait
```

Open <http://localhost:3000>. The first listings arrive within a minute or two.

<details>
<summary>Without Docker</summary>

You need Python 3.11 or newer and Node.js 22 or newer.

```bash
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.lock && pip install -e '.[dev]'
python -m app.cli migrate
uvicorn app.main:app --port 8000
```

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

</details>

To open the administration area, create an account and run `python -m app.cli make-admin you@example.com` in `backend`. More in the [setup guide](docs/ENVIRONMENT_SETUP.md).

## How it works

```mermaid
flowchart LR
  J[Job boards] --> I[Read, clean, remove duplicates]
  I --> S[Find skills, years, pay, visa notes]
  S --> M[Matching]
  P[Your profile] --> M
  M --> G[Skill gaps]
  G --> C[Learning plan and week]
  C --> K[Checks and interviews]
  K --> P
```

| Part | Built with |
|---|---|
| Web app | Next.js, React, TypeScript, Tailwind CSS |
| API and worker | Python, FastAPI, SQLAlchemy |
| Database | PostgreSQL, or SQLite for local work |
| Code practice | Python in the browser with Pyodide |

Matching, plans and interview reviews use fixed rules, so the same input always gives the same result and every number can be explained. A language model can be [connected](docs/LANGUAGE_MODEL.md) for more detailed feedback, but nothing depends on it.

## Tests

```bash
cd backend && pytest                      # 260 tests, also run on PostgreSQL
cd frontend && npm test                   # 24 unit tests
npm run build && npm run e2e              # 21 browser tests with accessibility and phone checks
```

[Test strategy](docs/TESTING_STRATEGY.md)

## What is not finished

- Interviews are in text. There is no voice.
- No email yet, so there is no address verification, password reset or alert by mail.
- Only the job boards in the catalogue are read. LinkedIn, Indeed and Naukri offer no open API for this, and I do not scrape them.
- The interview review looks for ideas and structure. It can miss a wrong statement that sounds right.
- Study hours and score thresholds are reasoned assumptions and have not been compared with real outcomes.

The complete list is in the [implementation status](docs/IMPLEMENTATION_STATUS.md).

## Documentation

[Product](docs/PRODUCT_OVERVIEW.md) · [Architecture](docs/SYSTEM_ARCHITECTURE.md) · [Job data](docs/JOB_DATA_INTEGRATIONS.md) · [Matching](docs/MATCHING_ALGORITHM.md) · [Learning plan](docs/CURRICULUM_ENGINE.md) · [Interviews](docs/INTERVIEW_ENGINE.md) · [Security and privacy](docs/SECURITY_AND_PRIVACY.md) · [API](docs/API_DOCUMENTATION.md) · [Database](docs/DATABASE_SCHEMA.md) · [Setup](docs/ENVIRONMENT_SETUP.md) · [Deployment](docs/DEPLOYMENT.md)

## License

[MIT](LICENSE). Job listings belong to their employers and sources. Remote listings from [Remotive](https://remotive.com) are credited and linked on each job.
