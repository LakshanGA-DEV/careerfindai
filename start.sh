#!/usr/bin/env bash
# Starts CareerForge with Docker and opens it in the browser.
#   ./start.sh          start, or update after new code
#   ./start.sh stop     stop it, your data is kept
set -eu
cd "$(dirname "$0")"

say() { printf '\n%s\n' "$*"; }
fail() { say "$*"; exit 1; }

command -v docker >/dev/null 2>&1 || fail "Docker is not installed. Get Docker Desktop from https://www.docker.com/products/docker-desktop, open it once, then run this again."

if ! docker info >/dev/null 2>&1; then
  case "$(uname -s)" in
    Darwin) say "Docker is not running yet. Opening Docker Desktop, this can take a minute."; open -a Docker 2>/dev/null || true ;;
    *) say "Waiting for Docker. Please start Docker Desktop, or the Docker service." ;;
  esac
  tries=0
  until docker info >/dev/null 2>&1; do
    tries=$((tries + 1))
    [ "$tries" -lt "${DOCKER_WAIT:-60}" ] || fail "Docker did not start. Open Docker Desktop yourself, wait until it says that the engine is running, then run this again."
    printf '.'
    sleep 3
  done
fi

if [ "${1:-}" = "stop" ]; then
  [ -f .env ] || fail "Nothing to stop. CareerForge was not started from this folder."
  docker compose down
  say "Stopped. Your data is kept for the next start."
  exit 0
fi

# The settings file is made once. A password that is already there is never changed, because the database knows only that one.
[ -f .env ] || cp .env.example .env
chmod 600 .env
if ! grep -q '^POSTGRES_PASSWORD=..*' .env; then
  secret=$(LC_ALL=C od -An -N24 -tx1 /dev/urandom | tr -d ' \n')
  grep -v '^POSTGRES_PASSWORD=' .env > .env.new || true
  printf 'POSTGRES_PASSWORD=%s\n' "$secret" >> .env.new
  mv .env.new .env
  chmod 600 .env
  say "Created the settings file with a new random database password."
fi

setting() { sed -n "s/^$1=//p" .env | tail -n 1; }
in_use() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }

port=${WEB_PORT:-$(setting WEB_PORT)}
port=${port:-3000}
if [ -z "$(docker compose ps -q web 2>/dev/null)" ]; then
  first=$port
  while in_use "$port"; do
    port=$((port + 1))
    [ "$port" -lt $((first + 20)) ] || fail "Ports $first to $port are all taken. Close another local server, then run this again."
  done
  if [ "$port" != "$first" ]; then
    say "Port $first is used by another program, so this uses $port."
    export WEB_PORT=$port ALLOWED_ORIGINS="http://localhost:$port"
  fi
else
  port=$(docker compose port web 3000 | sed 's/.*://')
  export WEB_PORT=$port
  [ "$port" = "3000" ] || export ALLOWED_ORIGINS="http://localhost:$port"
fi

say "Building and starting. The first time takes several minutes."
if ! docker compose up --build --detach --wait && ! curl --fail --silent --output /dev/null "http://127.0.0.1:$port/api/v1/jobs/status"; then
  docker compose ps --all
  fail "Something did not start. The lines above show which part, and 'docker compose logs' has the details."
fi

address="http://localhost:$port"
say "CareerForge is ready: $address
Real job listings are being read now and appear within a few minutes."
if [ "${OPEN_BROWSER:-yes}" = "yes" ]; then
  if command -v open >/dev/null 2>&1; then open "$address"; elif command -v xdg-open >/dev/null 2>&1; then xdg-open "$address" >/dev/null 2>&1 || true; fi
fi
