"""Local test of the Lambda against a mocked DynamoDB (pip install boto3 moto pytest)."""
import json
import os
import sys
from pathlib import Path

import boto3
import pytest
from moto import mock_aws

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "backend"))


@pytest.fixture()
def app():
    os.environ.update(AWS_DEFAULT_REGION="us-east-1", AWS_ACCESS_KEY_ID="x", AWS_SECRET_ACCESS_KEY="x", TABLE_NAME="t")
    with mock_aws():
        ddb = boto3.resource("dynamodb")
        ddb.create_table(
            TableName="t",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}, {"AttributeName": "sk", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        import seed
        data = json.loads((ROOT / "data" / "plants.json").read_text())
        with ddb.Table("t").batch_writer() as b:
            for r in seed.build_rows(data, "https://example.cloudfront.net"):
                b.put_item(Item=r)
        import importlib
        import app as lambda_app
        importlib.reload(lambda_app)
        yield lambda_app


def call(app, route, store=None):
    ev = {"routeKey": route, "queryStringParameters": {"store": store} if store else None}
    r = app.handler(ev, None)
    return r["statusCode"], json.loads(r["body"]), r["headers"]


def test_stores(app):
    code, body, h = call(app, "GET /stores")
    assert code == 200 and len(body["stores"]) == 3
    assert h["Access-Control-Allow-Origin"] == "*"


def test_items_plain_values_not_dynamodb_format(app):
    code, body, _ = call(app, "GET /items", "provo")
    assert code == 200 and body["count"] == 7
    first = body["items"][0]
    assert isinstance(first["name"], str) and isinstance(first["price"], float)
    assert first["imageUrl"].startswith("https://example.cloudfront.net/images/")


def test_each_store_only_returns_its_own_items(app):
    _, provo, _ = call(app, "GET /items", "provo")
    _, kyoto, _ = call(app, "GET /items", "kyoto")
    assert {i["id"] for i in provo["items"]} != {i["id"] for i in kyoto["items"]}
    # An item sold at two stores is stored once per store, with a per-store price
    p = {i["id"]: i["price"] for i in provo["items"]}
    k = {i["id"]: i["price"] for i in kyoto["items"]}
    assert p["snake-plant"] != k["snake-plant"]


def test_validation_and_errors(app):
    assert call(app, "GET /items")[0] == 400
    assert call(app, "GET /items", "BAD STORE!")[0] == 400
    assert call(app, "GET /items", "nowhere")[0] == 404
    assert call(app, "GET /nope")[0] == 404
