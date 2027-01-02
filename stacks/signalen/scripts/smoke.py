#!/usr/bin/env python3
"""Real HTTP round trip against an isolated, local DemoStack; creates ONE report."""
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import build_opener, HTTPCookieProcessor, ProxyHandler, Request
from uuid import UUID

BASE = "http://127.0.0.1:18780"
CATEGORY = "/signals/v1/public/terms/categories/overig/sub_categories/overig"
INTAKE = "/signals/v1/public/signals/"
STAFF = "/signals/admin/signals/signal/"
client = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))


def request(path, data=None, headers=None):
    if not path.startswith("/") or path.startswith("//"):
        raise ValueError("Alleen lokale DemoStack-paden zijn toegestaan")
    with client.open(Request(BASE + path, data=data, headers=headers or {}), timeout=30) as response:
        return response.status, response.read().decode(), response.geturl()


def post_json(path, data):
    status, body, _ = request(path, json.dumps(data).encode(), {"Content-Type": "application/json"})
    return status, json.loads(body)


class LoginPage(HTMLParser):
    token = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "input" and attrs.get("name") == "csrfmiddlewaretoken":
            self.token = attrs.get("value")


def main():
    assert "Signalen DemoStack" in request("/incident/beschrijf")[1], "Signalen-formulier ontbreekt"
    address = json.loads(request("/demo/address?q=Demoplein")[1])["response"]["docs"][0]
    assert address["straatnaam"] == "Demoplein"
    assert "<svg" in request("/demo/tile/10/1/1.svg")[1]
    result, prediction = post_json("/signals/category/prediction", {"text": "Fictieve losse tegel"})
    assert result == 200 and urlsplit(prediction["subrubriek"][0][0]).path.rstrip("/") == CATEGORY

    # No contact details or external address validation are needed for this case.
    status, report = post_json(INTAKE, {
        "text": "Fictieve losse tegel op het Demoplein (DemoStack-proef).",
        "location": {"geometrie": {"type": "Point", "coordinates": [4.89329, 52.37311]}},
        "category": {"sub_category": CATEGORY},
        "reporter": {"sharing_allowed": False},
        "incident_date_start": datetime.now(timezone.utc).isoformat(),
    })
    assert status == 201 and isinstance(report["id"], int), "Geen echte ontvangstbevestiging"
    report_id = report["id"]
    public = json.loads(request(INTAKE + str(UUID(report["signal_id"])))[1])
    assert public["id"] == report_id and public["status"]["state"] == "OPEN"
    assert "reporter" not in public
    try:
        request("/signals/v1/private/signals/")
    except HTTPError as exc:
        assert exc.code in (401, 403), exc.code
    else:
        raise AssertionError("Private werkvoorraad bereikbaar zonder inloggen")

    # Use the actual protected staff page and its login form, not a DB shortcut.
    path = STAFF + "?" + urlencode({"q": report_id})
    _, form, login_url = request(path)
    assert login_url.startswith(BASE + "/signals/admin/login/"), "Medewerkerpagina is niet afgeschermd"
    page = LoginPage()
    page.feed(form)
    assert page.token, "Geen lokaal aanmeldformulier"
    env = dict(s.split("=", 1) for s in (Path(__file__).resolve().parents[1] / ".env").read_text().splitlines() if "=" in s)
    fields = {"username": "demolezer", "password": env["READER_PASSWORD"],
              "csrfmiddlewaretoken": page.token, "next":path}
    _, listing, final = request("/signals/admin/login/", urlencode(fields).encode(),
                                {"Content-Type": "application/x-www-form-urlencoded", "Referer": login_url})
    assert final.startswith(BASE + STAFF) and 'id="result_list"' in listing
    assert re.search(r'class="field-id"[^>]*>\s*' + str(report_id) + r'\s*<', listing), "Melding ontbreekt in medewerkerlijst"
    print(f"Signalen #{report_id}: ontvangen (201), publiek OPEN, zichtbaar voor ingelogde demolezer.")


if __name__ == "__main__":
    main()
