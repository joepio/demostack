"""Fictional byte storage and dispatch; no case register and no real delivery."""
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import re
from pathlib import Path
import sys

ROOT = os.environ.get("PROEF_ROOT", "http://127.0.0.1:8212")
STORE = Path(os.environ.get("PROEF_DIR", "."))
DRC = "/documenten/api/v1/enkelvoudiginformatieobjecten"
DOC = ROOT+DRC+"/00000000-0000-4000-8000-000000000002"


class Handler(BaseHTTPRequestHandler):
    def respond(self, obj, code=201):
        content = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        pdf = STORE/"brief.pdf"
        failed = STORE/"eenmalig-geweigerd"
        with (STORE/"requests.log").open("a") as audit:
            print(self.path, file=audit)
        size = int(self.headers.get("Content-Length", "0"))
        if not 0 < size < 2097152:
            return self.send_error(400)
        data = json.loads(self.rfile.read(size))
        if self.path == "/simuleer":
            no_copy = os.environ.get("PROEF_ZONDER_KOPIE") == "1"
            sha256 = data.get("sha256", "")
            if (not re.fullmatch(r"[a-f0-9]{64}", sha256)
                or (not no_copy and (not pdf.exists() or sha256 != hashlib.sha256(pdf.read_bytes()).hexdigest()))
                or data.get("zaak") != "urn:demo:bezwaar:1"
                or data.get("bestemming") != "urn:demo:postvak:jan"
                or not isinstance(data.get("versie"), int) or data["versie"] < 1):
                return self.send_error(409)
            if os.environ.get("PROEF_WEIGER_EERSTE") == "1" and not failed.exists():
                failed.touch()
                return self.send_error(503)
            return self.respond(dict(data, bewijs="SIM-"+data["sha256"][:12]), 200)
        if not self.headers.get("Authorization", "").startswith("Bearer "):
            return self.send_error(401)
        if self.path == DRC and not pdf.exists() and data.get("status") == "definitief":
            content = base64.b64decode(data["inhoud"], validate=True)
            if content.startswith(b"%PDF-") and data["formaat"] == "application/pdf":
                pdf.write_bytes(content)
                if os.environ.get("PROEF_WEIGER_OPSLAG") == "1":
                    return self.send_error(503)
                return self.respond({"url": DOC})
        self.send_error(409)


if __name__ == "__main__":
    HTTPServer((sys.argv[1] if len(sys.argv)>1 else "127.0.0.1", 8212), Handler).serve_forever()
