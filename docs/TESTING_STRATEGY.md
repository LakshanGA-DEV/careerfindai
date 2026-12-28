# Tests

| Suite | Command | What it covers |
| --- | --- | --- |
| Backend | `pytest` in `backend` | Engines, extraction, sources, API, permissions, uploads, migrations |
| Quality | `python -m evaluation.run` | Titles, places, pay, skills, years, resumes and answer review against labelled examples |
| Live sources | `pytest -m live` | One real request to each kind of job board |
| Frontend | `npm test` | Requests, text, forms, drafts |
| Browser | `npm run e2e` | The whole path in Chrome, with accessibility and phone checks |

## Principles

- **Real migrations.** Tests build the database with Alembic, and one test checks that models and migrations agree.
- **Two databases.** The backend suite runs on SQLite and on PostgreSQL.
- **No network by default.** Provider tests use invented responses in each provider's format. Real requests are a separate suite.
- **Failures are tested on purpose:** timeouts, limits, unreadable answers, damaged files, a broken model, a stopped server, an endless loop in practice code, a blocked microphone, text with characters that a database refuses.
- **Weak answers are part of the examples.** Lists of keywords, denials and talk beside the point must score below a fair answer.
- **Spoken answers** must score within five points of the same answer in writing, although speech has no punctuation.
- **Accessibility** is checked with axe (WCAG 2.2 A and AA) on every page, on desktop and on a phone, no page may scroll sideways, and nothing may stay hidden after scrolling through. Automatic checks find only part of the problems, so they do not replace a test with real users.

The browser tests start their own API with an empty temporary database. They need ports 3000, 8000 and 9101, and a production build: `npm run build && npm run e2e`.

## Continuous integration

`ci.yml` runs on every push: linting, types, all suites on both databases, and the Docker stack, started with `start.sh`, including a backup and a restore. `live-sources.yml` runs once a week against the real job boards and checks every learning link.

## Tried by hand

On 24 December 2026 the API got almost 20,000 generated requests from [Schemathesis](https://schemathesis.io), on SQLite and on PostgreSQL. This found two inputs that PostgreSQL refuses and SQLite accepts. Both are fixed and have a test. A date at the end of the calendar broke the planner, which is fixed as well.

## Not covered

Load tests, browsers other than Chrome, and tests with screen reader users.
