# Running it for other people

No public instance is operated. This page lists what is needed to run one.

## Before opening it

1. Put HTTPS in front of the web container, for example with Caddy: `careers.example.com { reverse_proxy localhost:3000 }`.
2. In `.env`, set `ENVIRONMENT=production` and `ALLOWED_ORIGINS=https://careers.example.com`.
3. Set a long random `POSTGRES_PASSWORD`, for example from `openssl rand -hex 24`.
4. Schedule `scripts/backup.sh`, copy the results to another machine, and try `scripts/restore.sh` once.
5. Add email verification and password reset by link. Today a lost password is reset on the server with `python -m app.cli reset-password EMAIL`.
6. Add your own privacy notice and contact address.

In production mode the application refuses to start with SQLite, with a wildcard origin or with recorded job data.

## Costs

The stack fits on one small server. Job boards cost nothing. A language model is off unless you configure it, and it then has a daily budget. No part starts paid services by itself.

## Watching it

- `/health` says that the process runs, and `/health/ready` that the database answers.
- `/admin` shows sources, runs, failures, the last sign of the worker, errors and model costs.
- Logs are JSON lines with a request id.

## Updating

```bash
scripts/backup.sh
git pull
docker compose up --build --detach --wait
```

Migrations run before the API starts.

## When something is wrong

| Sign | What to check |
| --- | --- |
| No jobs | `/admin`, then *Synchronisation runs*. The message names the reason |
| Jobs marked *Cached* | The worker: `docker compose logs worker` |
| "Unexpected site" when signing in | `ALLOWED_ORIGINS` must be the address in the browser |
| Signed out at once | Production mode needs HTTPS |

## Growing

Several API containers can run side by side, and the database lease allows several workers. Before that, move rate limits to a shared store and uploaded files to shared storage.
