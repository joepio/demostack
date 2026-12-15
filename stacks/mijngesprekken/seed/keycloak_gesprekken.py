"""Keycloak-client 'gesprekken' in de realm 'demogemeente' van de kern-stack (idempotent).

Regie, medewerkerconsole en Gesprekken API loggen hiermee in via mg-sso (oauth2-proxy), dus met dezelfde
Keycloak-sessie als KISS en de andere apps. Ieder account in de realm mag erin (demo, kcc, behandelaar, ...).

Gebruik op de server, met de kern-.env voor het Keycloak-wachtwoord en deze .env voor het client-secret:
  KC_ADMIN_PASSWORD=$(grep ^ADMIN_PASSWORD= <kern>/.env | cut -d= -f2-) \
  GESPREKKEN_OIDC_SECRET=$(grep ^GESPREKKEN_OIDC_SECRET= .env | cut -d= -f2-) D=demostack.nl \
  python3 seed/keycloak_gesprekken.py
"""
import os, sys, requests

D = os.environ.get("D", "demostack.nl")
K = f"https://keycloak.{D}"; R = f"{K}/admin/realms/demogemeente"
tok = requests.post(f"{K}/realms/master/protocol/openid-connect/token", data={
    "client_id": "admin-cli", "username": "admin", "password": os.environ["KC_ADMIN_PASSWORD"],
    "grant_type": "password"}).json()["access_token"]
H = {"Authorization": f"Bearer {tok}"}


def call(m, url, ok=(200, 201, 204, 409), **kw):
    r = requests.request(m, url, headers=H, **kw)
    if r.status_code not in ok:
        print(m, url, r.status_code, r.text[:400]); sys.exit(1)
    return r.json() if r.content and r.headers.get("content-type", "").startswith("application/json") else None


HOSTS = ["gesprekken", "gesprekken-medewerker", "gesprekken-api"]
client = {
    "clientId": "gesprekken", "name": "MijnGesprekken-demo", "enabled": True, "protocol": "openid-connect",
    "publicClient": False, "secret": os.environ["GESPREKKEN_OIDC_SECRET"],
    "standardFlowEnabled": True, "directAccessGrantsEnabled": False,
    "rootUrl": f"https://gesprekken.{D}", "baseUrl": "/regie/",
    "redirectUris": [f"https://{h}.{D}/oauth2/callback" for h in HOSTS],
    "webOrigins": [f"https://{h}.{D}" for h in HOSTS],
    "attributes": {"post.logout.redirect.uris": "+", "pkce.code.challenge.method": "S256"},
    # oauth2-proxy (keycloak-oidc) verwacht de eigen client-id in 'aud'
    "protocolMappers": [{
        "name": "audience", "protocol": "openid-connect", "protocolMapper": "oidc-audience-mapper",
        "config": {"included.client.audience": "gesprekken", "id.token.claim": "false", "access.token.claim": "true"}}],
}
bestaand = call("GET", f"{R}/clients", params={"clientId": "gesprekken"})
if not bestaand:
    call("POST", f"{R}/clients", json=client)
else:
    c = bestaand[0]
    upd = {k: v for k, v in client.items() if k != "protocolMappers"}
    call("PUT", f"{R}/clients/{c['id']}", json={**c, **upd, "attributes": {**c.get("attributes", {}), **client["attributes"]}})
    if not any(m["name"] == "audience" for m in c.get("protocolMappers", [])):
        call("POST", f"{R}/clients/{c['id']}/protocol-mappers/models", json=client["protocolMappers"][0])
print("keycloak gesprekken ok")
