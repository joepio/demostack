#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose version >/dev/null
if [[ ! -e .env ]]; then
    # Assemble the complete file before making it visible, including on concurrent starts.
    umask 077
    tmp=$(mktemp .env.XXXXXX)
    trap 'rm -f -- "$tmp"' EXIT
    for name in DB_PASSWORD QUEUE_PASSWORD DJANGO_SECRET READER_PASSWORD; do
        printf '%s=%s\n' "$name" "$(openssl rand -hex 32)" >> "$tmp"
    done
    ln "$tmp" .env || test -f .env
fi
docker compose config --quiet
docker compose up -d
for ((i=0; i<90; i++)); do
    if curl --noproxy '*' -fsS --max-time 3 http://127.0.0.1:18780/healthz 2>/dev/null | grep -q '"UP"' &&
       curl --noproxy '*' -fsS --max-time 3 http://127.0.0.1:18780/status/health 2>/dev/null | grep -q 'Connectivity OK'; then
        printf '%s\n' 'Open http://127.0.0.1:18780/ · gebruik alleen fictieve gegevens.'
        exit 0
    fi
    sleep 2
done
echo 'Niet gereed. Controleer docker compose ps -a en docker compose logs init api gateway frontend.' >&2
exit 1
