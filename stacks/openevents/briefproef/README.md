# Lokale briefproef met OpenEvents

Een apart Compose-project, niet de gedeelde DemoStack. Alleen fictieve gegevens. Een
eigen proefdienst bootst een Documenten API en een verzendbevestiging na. Hij bewaart
een kopie van de definitieve PDF, niet de relatie. **De zaak en de relatie met de
goedgekeurde PDF-versie staan in OpenEvents.** Er draait geen Zaken API of Open Zaak.
De proef verstuurt niets. De renderer draait alleen op het interne netwerk.

## Uitvoeren vanaf deze map

Zet `OE_SRC` op de absolute map van de bijbehorende OpenEvents-wijziging.
Standaard is dit `../src/openevents`. Gebruik geen bestaande dossiergegevens.
Gebruik deze proef alleen op uw eigen computer, nooit achter de publieke proxy.

```sh
export OE_SRC=/absoluut/pad/naar/openevents
docker compose up -d --build
# Wacht tot de server antwoordt, daarna één keer de fictieve data aanmaken:
until curl -fsS http://127.0.0.1:18151/ui/config >/dev/null; do sleep 2; done
python3 seed.py
```

Open [Werkplek](http://127.0.0.1:18151/werkplek). Kies Bram → Bezwaar behandelen en
beslissen → Concept maken. Download de DOCX, pas één zin aan in een tekstverwerker
en upload het bestand. Controleer de PDF, geef akkoord en koppel aan de zaak. De eerste
verzending mislukt expres. Controleer dat de status nog niet verzonden is. Probeer opnieuw
en open de tijdlijn. Maak daarna een nieuw concept: de verzonden brief moet nog steeds
naar de eerdere versie verwijzen. Kies Kim voor de statusweergave. Kies Ahmed en ga terug
naar de werkvoorraad voor de losse tegel op het Demoplein.

## Geautomatiseerde proef

Gebruik een **verse** proef, dus na de seed en vóór handmatige bewerking. Vereist Node
24, Python 3 met python-docx, pdftotext (Poppler) en een Chromium-installatie.

```sh
(cd "$OE_SRC/werkplek" && npm ci && npx playwright install chromium && npm test)
```

Voor een verloren opslagantwoord: start onder een andere projectnaam met dezelfde
poort nadat de gewone proef is gestopt. De opslag schrijft de PDF maar retourneert een
fout. De Werkplek mag de PDF dan niet aan de zaak koppelen, opnieuw indienen of
verzenden, ook niet na herladen.

```sh
docker compose stop
PROEF_WEIGER_OPSLAG=1 docker compose -p briefproef-onderbroken up -d --build
until curl -fsS http://127.0.0.1:18151/ui/config >/dev/null; do sleep 2; done
python3 seed.py
(cd "$OE_SRC/werkplek" && PROEF_WEIGER_OPSLAG=1 npm test)
docker compose -p briefproef-onderbroken stop
```

`docker compose stop` bewaart de proefgegevens. Een unieke projectnaam geeft een lege
proef zonder bestaande volumes te verwijderen. De browser leest de koppeling opnieuw
uit OpenEvents en verifieert de bytes van de gekoppelde versie, ook na een latere
bewerking. De optionele Documenten API-simulator krijgt nooit zaakgegevens; de aparte
verzendsimulator bevestigt alleen de vaste fictieve zaak en versie. De volledige
Documenten API-conformiteit en echte verzending vallen buiten deze proef.
Zie de grenzen in OpenEvents `docs/werkplek-brieven.md`.
