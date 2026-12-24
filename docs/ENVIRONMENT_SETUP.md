# Setup

## With Docker

```bash
./start.sh
```

On a Mac you can also double-click `start.command` in Finder. The script

1. opens Docker Desktop if it is not running, and waits for it,
2. creates `.env` with a random database password, once,
3. uses the next free port if 3000 is taken,
4. builds and starts everything, then opens the browser.

`./start.sh stop` stops it and keeps your data. Run `./start.sh` again after new code.

On Windows, run it in Git Bash or WSL. To do the same by hand, copy `.env.example` to `.env`, write a password after `POSTGRES_PASSWORD=`, and run `docker compose up --build --wait`.

The first listings arrive within a minute or two, and the page shows them by itself.

### When it does not start

| Message | What to do |
| --- | --- |
| `Cannot connect to the Docker daemon` | Docker Desktop is closed. Open it and wait until it says that the engine is running |
| `required variable POSTGRES_PASSWORD is missing` | There is no password in `.env`. `./start.sh` adds one |
| `password authentication failed` | `.env` was replaced after the first start, and the database knows only the old password. Put the old one back |

## Without Docker

You need Python 3.11 or newer and Node.js 22 or newer.

The API and the worker:

```bash
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.lock && pip install -e '.[dev]'
python -m app.cli migrate
uvicorn app.main:app --reload --port 8000
```

The web app, in a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

On Windows, activate with `.venv\Scripts\activate`. The database is a file, `backend/careerforge.db`.

## Settings

All settings are in [.env.example](../.env.example), and none is required for local work. Without Docker, put them into `backend/.env`.

| Setting | Effect |
| --- | --- |
| `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | Adds Adzuna, with broad coverage in India |
| `DEMO_DATA=true` | Adds invented listings, labelled as demo |
| `GITHUB_TOKEN` | Raises the limit for repository imports |
| `LLM_*` | Connects an [optional language model](LANGUAGE_MODEL.md) |
| `API_URL` | Where the web app finds the API. It is read when the web app is built |

## Commands

Run these in `backend`:

| Command | What it does |
| --- | --- |
| `python -m app.cli migrate` | Creates or upgrades the database |
| `python -m app.cli sync` | Reads every due source now |
| `python -m app.cli make-admin EMAIL` | Gives an account access to `/admin` |
| `python -m app.cli reset-password EMAIL` | Sets a new random password for someone who lost theirs, and ends their sessions |
| `python -m app.cli check-links` | Checks learning resources and careers pages |
| `python scripts/write_reference.py` | Updates the API and database pages |

With Docker, put `docker compose exec api` in front of the first five.

## Working offline

```bash
python scripts/replay_server.py tests/fixtures/providers 9100
PROVIDER_REPLAY_URL=http://127.0.0.1:9100 uvicorn app.main:app --port 8000
```

Everything loaded this way is marked as demo.
