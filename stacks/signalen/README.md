# Signalen · lokale DemoStack

Zelfstandige proef voor meldingen openbare ruimte. De inwoner doet een **fictieve melding** in het echte Signalen-formulier; een lokale medewerker ziet het meldingsnummer in de afgeschermde Django-beheerlijst. Er is **geen** koppeling met OpenEvents, Slimmelden, een gemeente, een extern postvak of de kernstack. Er wordt niets uitgerold naar demostack.nl.

## Starten

Linux x86-64 met Docker Engine (28+ aanbevolen voor loopback-portbinding), Docker Compose v2, Bash, OpenSSL, curl en Python 3. Houd poort 18780 vrij en geef Docker circa 4 GB geheugen voor deze proef. Start buiten een productieomgeving, op de computer waar je de browser opent.

```sh
cd stacks/signalen
./scripts/setup.sh
python3 scripts/smoke.py
```

Setup maakt alleen bij de eerste start een lokale `.env` (modus 600), wacht op PostGIS, RabbitMQ en Elasticsearch, voert migraties uit en controleert de frontend én de verbinding naar de database. Bij herhalen blijven wachtwoorden en meldingen behouden; **elke expliciete smoketest** maakt één nieuwe fictieve melding aan.

**Probeer het zelf**
1. Ga naar **http://127.0.0.1:18780/incident/beschrijf** (gebruik deze exacte host, niet localhost). Schrijf “Een losse tegel op het fictieve Demoplein”. Kies **Demoplein 1** als locatie, gebruik geen persoonsgegevens of foto's, rond het formulier af en noteer het meldingsnummer.
2. Open **http://127.0.0.1:18780/signals/admin/signals/signal/** en meld aan als **demolezer**. Lees het eenmalig lokaal gegenereerde wachtwoord met `sed -n 's/^READER_PASSWORD=//p' .env`. Zoek het nummer: de lijst toont nummer, status en categorie. De lezer heeft alleen **view_signal**, geen schrijfrechten. Dit is niet de volledige medewerkersapp met OIDC.
3. De smoketest controleert dezelfde webingang, de categorievoorspelling, een echte HTTP 201 van de publieke intake, publiek ophalen op UUID en het meldingsnummer in de daadwerkelijk ingelogde beheerlijst. CI controleert ook dat Chrome het interactieve beschrijvingsveld rendert. Het volledige formulier wordt niet automatisch doorgeklikt.

**Wat is echt?** Signalen frontend 2.27.21 en backend 2.51.1 (ongewijzigde officiële images), categorieën uit de datamigraties, meldingsregistratie, status, admin-login en database. **Wat is een fixture?** Adreszoeken retourneert uitsluitend Demoplein 1; de kaart is een lokaal raster. De classificatiedienst geeft altijd Overig/Overig, ongeacht de tekst. Dit demonstreert dus niet de kwaliteit van echte classificatie, geocodering, gemeentelijke routering of zaakafhandeling. Er gaat geen meldingstekst naar een extern model. Er is geen instellings-SSO, mailverkeer, openbare kaart of echte topografie.

**Beheer.** `docker compose ps -a` en `docker compose logs init api worker frontend gateway` voor diagnose. `docker compose down` stopt alleen deze stack. Alleen wanneer je alle lokale testmeldingen wilt wissen: `docker compose down -v`. Verwijder niet alleen de .env: deze hoort bij de persistente database. Alleen de gateway publiceert een poort op 127.0.0.1. Voeg geen Caddy-host, publiek IP, tunnel of echte gegevens toe aan dit demoprofiel.

**Herkomst.** Het versiepaar komt uit de officiële [backend](https://github.com/Signalen/helm-charts/blob/00d448b8fdfb0341f4f11ce2ca53f903ef4afff7/charts/backend/Chart.yaml) en [frontend](https://github.com/Signalen/helm-charts/blob/00d448b8fdfb0341f4f11ce2ca53f903ef4afff7/charts/frontend/Chart.yaml) charts. De image-digests zijn vastgelegd in Compose. Vergelijk bij upgrades de [backend-Compose](https://github.com/Amsterdam/signals/blob/edc422cce29fd2c458a5cd7a8ee863df03acd359/docker-compose.yml), het [frontend-configuratiecontract](https://github.com/Amsterdam/signals-frontend/blob/210f2247d72d28cdc31c5f93189931fd5892c827/internals/schemas/app.schema.json) en draai de intakeproef opnieuw.
