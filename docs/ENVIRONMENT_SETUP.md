# Setup

## With Docker

```bash
cp .env.example .env      # set POSTGRES_PASSWORD
docker compose up --build --wait
```

Open <http://localhost:3000>. The first listings arrive within a minute or two.

## Without Docker

You need Python 3.11 or newer and Node.js 22 or newer.

```bash
# Terminal 1: API and worker
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.lock && pip install -e '.[dev]'
python -m app.cli migrate
uvicorn app.main:app --reload --port 8000

# Terminal 2: web app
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

```bash
python -m app.cli migrate            # create or upgrade the database
python -m app.cli sync               # read every due source now
python -m app.cli make-admin EMAIL   # give an account access to /admin
python -m app.cli check-links        # check learning resources and careers pages
python scripts/write_reference.py    # update the API and database pages
```

## Working offline

```bash
python scripts/replay_server.py tests/fixtures/providers 9100
PROVIDER_REPLAY_URL=http://127.0.0.1:9100 uvicorn app.main:app --port 8000
```

Everything loaded this way is marked as demo.
