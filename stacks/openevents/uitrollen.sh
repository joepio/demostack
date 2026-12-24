#!/usr/bin/env bash
# Rolt een versie van OpenEvents uit op deze server: uitrollen.sh <commit, zeven tekens>
# Haalt eerst de image van GitHub (workflow "image" in joepio/openevents), zodat de oude versie
# tot het laatst draait. Maakt daarna OpenEvents leeg (demodata mag altijd weg). Antwoordt de
# nieuwe versie niet, dan komt de vorige terug.
set -euo pipefail
cd "$(dirname "$0")"
[ -f .env ] || { echo "Geen .env: zie README, Opzetten"; exit 1; }

zet() { # naam waarde: vervangt of voegt toe in .env, zonder de waarde te tonen
  local tmp; tmp=$(mktemp .env.XXXXXX); chmod 600 "$tmp"
  { grep -v "^$1=" .env || true; echo "$1=$2"; } > "$tmp"; mv "$tmp" .env
}
lees() { sed -n "s/^$1=//p" .env | tail -1; }

if ! grep -q '^OE_SENTRY_DSN=' .env && [ -t 0 ]; then
  read -rp "DSN van Sentry (leeg = geen Sentry en geen feedbackknop): " dsn
  zet OE_SENTRY_DSN "$dsn"
fi

[[ ${1:-} =~ ^[0-9a-f]{7}$ ]] || { echo "Gebruik: uitrollen.sh <commit van OpenEvents, zeven tekens>"; exit 1; }
image=ghcr.io/joepio/openevents:$1
docker pull -q "$image"
vorige=$(lees OE_IMAGE)

gezond() { for _ in $(seq 60); do curl -fsS -m 3 http://127.0.0.1:8150/health >/dev/null 2>&1 && return 0; sleep 1; done; return 1; }
zet OE_IMAGE "$image"
./reset.sh
if ! gezond; then
  docker compose logs --tail 40 oe-server
  echo "$image antwoordt niet; terug naar ${vorige:-oedemo/openevents:main}"
  zet OE_IMAGE "$vorige"
  ./reset.sh
  exit 1
fi

for pad in ui mijnoverheid werkplek feedback.js; do
  curl -fsS -m 10 -o /dev/null "http://127.0.0.1:8150/$pad" && echo "ok  /$pad"
done
if curl -fsS http://127.0.0.1:8150/ui/config | grep -q '"feedback":{'; then echo "ok  feedbackknop en Sentry aan"; else echo "--  feedbackknop en Sentry uit (OE_SENTRY_DSN is leeg)"; fi
echo "$image draait"
