# System architecture

```mermaid
flowchart LR
  B[Browser] --> W[Next.js web app]
  B -. runs practice code .-> P[Python worker in the browser]
  W -->|/api/v1| A[FastAPI]
  A --> D[(PostgreSQL)]
  A --> F[(Private files)]
  K[Worker] --> D
  K --> J[Job boards]
  A -. optional .-> L[Language model]
  A -. optional .-> G[GitHub public API]
```

| Part | Technology | Job |
| --- | --- | --- |
| Web app | Next.js, React, TypeScript, Tailwind CSS | Pages. Passes `/api/v1` on to the API, so the browser sees one site and cookies stay first-party |
| API | FastAPI, SQLAlchemy, Pydantic | Rules, data and security |
| Worker | The same code, started with `python -m app.worker` | Reads job sources, closes missing listings, checks alerts, removes old sessions |
| Database | PostgreSQL, or SQLite for local work | Everything except uploaded files |

## One application, clear modules

The backend is a modular monolith. `app/api` handles requests, `app/modules` holds the rules, `app/integrations` talks to other services, and `app/data` holds the catalogue. The matching engine, the plan designer, the schedule and the evaluators are pure functions: no database and no network, so they are easy to test and give the same answer every time.

## Decisions

| Decision | Why | When to change it |
| --- | --- | --- |
| One backend, not microservices | One person can run and understand it. The modules already have clear borders | A part needs its own scaling or its own team |
| No Redis or Celery | The work is a few feeds per hour. A database lease stops two workers from reading the same source | Many hundreds of sources, or jobs that must start within seconds |
| No vector database | Retrieval is by skill, and every document has a skill key. An exact lookup is more precise than a similarity search here | Free-text search over large material |
| Rules first, language model optional | Results are explainable, testable, free and always available | See [LANGUAGE_MODEL.md](LANGUAGE_MODEL.md) |
| Practice code runs in the browser | Untrusted code never reaches the server | Other programming languages are needed |
| Server sessions, not JWT | Signing out really ends the session, and there is no token for scripts to steal | Separate mobile clients |

## What happens when you open Career Match

1. The web app asks for `/matches`.
2. The API compares your profile revision with the revision that was last matched. If only new jobs arrived, only those are scored.
3. Jobs of your roles and region are scored by the matching engine, and the explanation is stored with the score.
4. The page shows five jobs per group. The full explanation is loaded when you open a job.

With about 320 stored jobs on the development machine, stored matches answered in 20 to 45 ms.

## Failure behaviour

| Problem | What people see |
| --- | --- |
| A job source is down | Earlier listings stay, marked *Cached* once their last check is older than 48 hours. The source is tried again with growing pauses |
| The language model is down or over budget | Built-in rules answer instead |
| The API is down | An explanation and a *Try again* button. Data already on screen stays |
| The database is down | Status 503 with a clear message. `/health/ready` reports it |
