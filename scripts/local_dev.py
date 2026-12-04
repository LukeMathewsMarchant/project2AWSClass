#!/usr/bin/env python3
"""
Run the whole stack locally with NO AWS account: mocked DynamoDB (moto) + your real Lambda
code + the static site, all on http://localhost:8000.

  pip install boto3 moto
  python scripts/local_dev.py
"""
import json
import mimetypes
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "backend"))
PORT = int(os.environ.get("PORT", 8000))

os.environ.update(AWS_DEFAULT_REGION="us-east-1", AWS_ACCESS_KEY_ID="local", AWS_SECRET_ACCESS_KEY="local", TABLE_NAME="plants-local")

from moto import mock_aws  # noqa: E402
import boto3  # noqa: E402


def main():
    with mock_aws():
        ddb = boto3.resource("dynamodb")
        table = ddb.create_table(
            TableName="plants-local",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}, {"AttributeName": "sk", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        import seed
        data = json.loads((ROOT / "data" / "plants.json").read_text())
        with table.batch_writer() as b:
            for row in seed.build_rows(data, f"http://localhost:{PORT}"):
                b.put_item(Item=row)
        import app as lambda_app

        class H(BaseHTTPRequestHandler):
            def _send(self, code, body, ctype, extra=None):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                for k, v in (extra or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                u = urlparse(self.path)
                if u.path.startswith("/api/"):
                    q = {k: v[0] for k, v in parse_qs(u.query).items()}
                    ev = {"routeKey": f"GET {u.path[4:]}", "queryStringParameters": q or None}
                    r = lambda_app.handler(ev, None)
                    return self._send(r["statusCode"], r["body"].encode(), "application/json", r["headers"])
                if u.path == "/config.js":
                    return self._send(200, f'window.APP_CONFIG={{apiUrl:"http://localhost:{PORT}/api"}};'.encode(), "text/javascript")
                rel = "index.html" if u.path in ("/", "") else u.path.lstrip("/")
                f = (ROOT / "frontend" / rel).resolve()
                if not str(f).startswith(str(ROOT / "frontend")) or not f.is_file():
                    return self._send(404, b"not found", "text/plain")
                ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
                return self._send(200, f.read_bytes(), ctype)

            def log_message(self, *a):
                pass

        print(f"Local site: http://localhost:{PORT}/?store=provo   (Ctrl+C to stop)")
        ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()


if __name__ == "__main__":
    main()
