"""Populate only the isolated, loopback-bound Werkplek demo."""
from datetime import datetime, timedelta, timezone
import json
from urllib.request import Request, urlopen
from uuid import uuid4

now = datetime.now(timezone.utc)


def event(actor, subject, name, data):
    body = dict(specversion="1.0", id=str(uuid4()), source="urn:demo:briefproef",
                subject=subject, type="nl.vng."+name, data=data)
    request = Request("http://127.0.0.1:18151/events", json.dumps(body).encode(),
                      {"Content-Type": "application/json",
                       "Authorization": "Bearer dev:https://id.example.nl/"+actor})
    with urlopen(request, timeout=30) as resp:
        print(resp.status, name)


if __name__ == "__main__":
    case = "urn:demo:bezwaar:1"
    resident = "jan|rol=inwoner"
    event(resident, case, "bezwaar.bezwaar.ingediend",
          dict(besluit="VG-2026-1", datumBesluit=now.date().isoformat(),
               gronden="De dakkapel past bij de woningen aan het Demoplein."))
    event("bram|rol=medewerker|team=bezwaar", case, "bezwaar.bezwaar.hoorzitting-gepland",
          dict(datum=(now+timedelta(days=7)).strftime("%Y-%m-%dT09:00:00Z"),
               locatie="Raadzaal, Demoplein 1"))
    area = "urn:demo:gebied:noord"
    event("bea|rol=beheerder", area, "openbareruimte.gebied.vastgesteld",
          {"commits": [dict(resourceId=area, type="nl.vng.openbareruimte.gebied",
                            resourceData=dict(naam="Noord", team="buitenruimte-noord",
                                              minLon=5.1, maxLon=5.2, minLat=52.0, maxLat=52.2))]})
    event(resident, "urn:demo:mor:1", "openbareruimte.melding.gedaan",
          dict(categorie="losse-tegel", lon=5.15, lat=52.1, adres="Demoplein 1"))
