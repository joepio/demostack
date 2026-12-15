# MijnGesprekken-demo

Tijdelijke proof of concept naast de kern-stack: een inwoner voert in Open Inwoner een gesprek bij haar zaak, een medewerker antwoordt, en bij het afsluiten ontstaat een klantcontact in Open Klant. Alleen Caddy verbindt deze stack met de buitenwereld; zaken en de inwoner komen alleen-lezend uit de Open Zaak van de kern-stack.

Draait op de server in `/srv/demogemeente/mijngesprekken-demo` (deze map plus `.env`, de forks in `src/` en het filmpje). Klikpad en uitleg: [DRAAIBOEK.md](DRAAIBOEK.md).

| Adres | Wat | Bron |
|---|---|---|
| https://gesprekken.demostack.nl/regie/ | Regiepagina: inwoner links, medewerker rechts | `app/` (demo) |
| https://gesprekken-medewerker.demostack.nl/ | Medewerkerconsole: gesprekken, eventstroom, Open Klant | `app/` (demo) |
| https://gesprekken-inwoner.demostack.nl/ | Open Inwoner | fork joepio/open-inwoner, branch mijngesprekken-poc (PR maykinmedia/open-inwoner#3191) |
| https://gesprekken-api.demostack.nl/swagger/index.html | Gesprekken API, eventstroom op /api/v1/events | fork joepio/ZGW-APIs, branch gesprekken-poc (PR OneGround/ZGW-APIs#252) |
| https://gesprekken-klant.demostack.nl/admin/ | Open Klant 2.19.1, eigen instantie | Maykin |
| https://gesprekken.demostack.nl/video/mijngesprekken-demo.mp4 | Filmpje van het klikpad (openbaar, zonder inlog) | `video/film.py` |

Specificatie: VNG-Realisatie/VNG-API-Lab#47 (MijnGesprekken next).

## Opbouw

- `docker-compose.yml`: `mg-sso` (inloggen via Keycloak), Postgres, Redis, moto (S3), demo-app, Gesprekken API, Open Klant (met nginx ervoor, uWSGI leest geen chunked bodies), Open Inwoner en de eventvolger van Open Inwoner (`volg_gesprekken_events`).
- `app/`: token- en autorisatiestub voor de Gesprekken API (`/idp`, `/ac`, alleen intern), de medewerkerconsole en de regiepagina.
- `seed/`: inrichting. `openklant.py` (beheerder, token, actoren), `oip.yaml.example` (setup_configuration van Open Inwoner, vul de placeholders), `oip_inrichting.py`, `oip_menu.py` (Mijn profiel en Mijn aanvragen onder de homepage, anders niet in het menu), `oip_home.py` (welkomsttekst).
- `caddy/Caddyfile.example`: de Caddy-blokken, met een placeholder voor het Swagger-token. Inloggen gaat via `mg-sso` (oauth2-proxy tegen de Keycloak van de kern-stack, Caddy `forward_auth`).
- `reset.sh`: maakt gesprekken, events en klantcontacten leeg; inrichting en Suzanne blijven.
- `video/film.py`: neemt het klikpad op met Playwright.

## Opzetten

1. `cp .env.example .env` en vul alles in (wachtwoorden en sleutels zelf genereren; `ONTVANGER_ACTOR` en `AUTO_ACTOR` zijn de actor-URL's die `seed/openklant.py` print).
   `MG_DB_PASSWORD` wordt alleen bij een lege `db`-volume gezet. Bij een bestaande database zet je het zo gelijk:
   `for u in openinwoner openklant oneground_user oneground_admin; do docker compose exec -T mg-db psql -U postgres -qc "ALTER USER $u PASSWORD '$MG_DB_PASSWORD'"; done` (met `.env` geladen), daarna `docker compose up -d`.
2. Images bouwen uit de forks:
   `git clone -b gesprekken-poc https://github.com/joepio/ZGW-APIs src/zgw` en het Gesprekken-image bouwen als `mgdemo/grc:<commit>`;
   `git clone -b mijngesprekken-poc https://github.com/joepio/open-inwoner src/oip && docker build -t mgdemo/oip:<commit> src/oip`.
   Zet de tags in `docker-compose.yml`.
3. `docker compose up -d`, daarna de seeds:
   `docker compose exec -T mg-openklant python src/manage.py shell < seed/openklant.py`, Open Inwoner `setup_configuration` met de ingevulde `oip.yaml`, dan
   `docker compose exec -T mg-oip python src/manage.py shell < seed/oip_inrichting.py` (en zo ook `oip_menu.py` en `oip_home.py`).
4. Keycloak-client `gesprekken` aanmaken in de realm van de kern-stack: `seed/keycloak_gesprekken.py` (gebruik staat bovenin het script). Daarna `docker compose up -d mg-sso`.
5. Caddy-blokken uit `caddy/Caddyfile.example` toevoegen, `systemctl reload caddy`.

## Inloggen

- Regie, medewerker en API: via de Keycloak van DemoStack, dezelfde login als KISS en de andere apps (`demo`, `kcc` en de andere accounts, ook met klik-login). Wie al ingelogd is, komt er direct in. Het filmpje is openbaar.
- Gesprekken API vanuit een script: stuur een Keycloak-token van de client `gesprekken` mee als `Authorization: Bearer ...`.
- Inwoner: nep-DigiD van Open Inwoner, BSN 999993653 (Suzanne Moulin).
- Open Klant beheer: `admin` / `ADMIN_PASSWORD`. Open Inwoner beheer: `admin@demogemeente.local` / `ADMIN_PASSWORD`.

## Bekende beperkingen

- Autorisaties en tokens zijn een stub: elke client mag alles. De controle of een zaak bestaat staat uit (`Application__IgnoreZaakValidation`).
- Bestanden staan in moto, in het geheugen. Na een herstart van `mg-s3`: `./reset.sh` (maakt de bucket opnieuw).
- De Gesprekken API stuurt het automatische antwoord op elk bericht van de inwoner, niet alleen op het eerste.

## Weghalen

`docker compose down -v`, Caddy-blokken verwijderen, `systemctl reload caddy`.
