#!/usr/bin/env bash
# Rolt een versie van OpenEvents uit op deze server: uitrollen.sh <commit, zeven tekens>
# Haalt eerst de image van GitHub (workflow "image" in joepio/openevents), zodat de oude versie
# tot het laatst draait. Maakt daarna OpenEvents leeg (demodata mag altijd weg). Antwoordt de
# nieuwe versie niet, dan komt de vorige terug.
# Andere DSN: OE_SENTRY_DSN=<dsn> uitrollen.sh <commit> zet de DSN in .env en rolt uit.
set -euo pipefail
cd "$(dirname "$0")"
[ -f .env ] || { echo "Geen .env: zie README, Opzetten"; exit 1; }

zet() { # naam waarde: vervangt of voegt toe in .env, zonder de waarde te tonen
  local tmp; tmp=$(mktemp .env.XXXXXX); chmod 600 "$tmp"
  { grep -v "^$1=" .env || true; echo "$1=$2"; } > "$tmp"; mv "$tmp" .env
}
lees() { sed -n "s/^$1=//p" .env | tail -1; }

[[ ${1:-} =~ ^[0-9a-f]{7}$ ]] || { echo "Gebruik: uitrollen.sh <commit van OpenEvents, zeven tekens>"; exit 1; }

dsn=${OE_SENTRY_DSN-$(lees OE_SENTRY_DSN)}
if [ -z "${OE_SENTRY_DSN+x}" ] && ! grep -q '^OE_SENTRY_DSN=' .env && [ -t 0 ]; then
  read -rp "DSN van GlitchTip (leeg = geen foutmeldingen en geen feedbackknop): " dsn
fi
# Fouten en feedback van DemoStack gaan naar de GlitchTip van Ontola. Stopt voordat er iets verandert.
if [[ $dsn == *.sentry.io/* ]]; then
  echo "De DSN wijst nog naar Sentry. Neem die van project OpenEvents op https://monitor.ontola.io:"
  echo "  OE_SENTRY_DSN=<dsn> $0 $1"
  exit 1
fi
image=ghcr.io/joepio/openevents:$1
docker pull -q "$image"
unset OE_SENTRY_DSN   # anders wint de omgeving bij docker compose van .env
zet OE_SENTRY_DSN "$dsn"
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

for pad in ui mijnoverheid formulieren werkplek feedback.js; do
  curl -fsS -m 10 -o /dev/null "http://127.0.0.1:8150/$pad" && echo "ok  /$pad"
done
curl -fsS -H 'Accept: text/html' http://127.0.0.1:8150/ | grep -q 'href="/werkplek"' && echo "ok  startpagina, modules aan" || echo "--  startpagina zonder werkplek: modules uit"
if curl -fsS http://127.0.0.1:8150/ui/config | grep -q '"feedback":{'; then echo "ok  foutmeldingen en feedbackknop aan"; else echo "--  foutmeldingen en feedbackknop uit (OE_SENTRY_DSN is leeg)"; fi
echo "$image draait"
