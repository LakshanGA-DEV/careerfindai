# Tests

| Suite | Command | What it covers |
| --- | --- | --- |
| Backend | `pytest` in `backend` | Engines, extraction, sources, API, permissions, uploads, migrations |
| Quality | `python -m evaluation.run` | Skill extraction and answer review against labelled examples |
| Live sources | `pytest -m live` | One real request to each kind of job board |
| Frontend | `npm test` | Requests, text, forms |
| Browser | `npm run e2e` | The whole path in Chrome, with accessibility and phone checks |

## Principles

- **Real migrations.** Tests build the database with Alembic, and one test checks that models and migrations agree.
- **Two databases.** The backend suite runs on SQLite and on PostgreSQL.
- **No network by default.** Provider tests use invented responses in each provider's format. Real requests are a separate suite.
- **Failures are tested on purpose:** timeouts, limits, unreadable answers, damaged files, a broken model, a stopped server, an endless loop in practice code.
- **Accessibility** is checked with axe (WCAG 2.2 A and AA) on every page, on desktop and on a phone, and no page may scroll sideways. Automatic checks find only part of the problems, so they do not replace a test with real users.

The browser tests start their own API with an empty temporary database. They need ports 3000, 8000 and 9101, and a production build: `npm run build && npm run e2e`.

## Continuous integration

`ci.yml` runs on every push: linting, types, all suites on both databases, and the Docker stack including a backup and a restore. `live-sources.yml` runs once a week against the real job boards and checks every learning link.

## Not covered

Load tests, browsers other than Chrome, and tests with screen reader users.
