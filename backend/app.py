"""
Paradise Plant Company - catalog API (AWS Lambda, Python 3.12)

Routes (API Gateway HTTP API, payload format 2.0):
  GET /stores            -> list of stores (Query on the STORES partition)
  GET /items?store=<id>  -> that store's plants (Query on the store's partition)

DynamoDB single-table design:
  Store metadata : pk = "STORES"          sk = "STORE#<storeId>"
  Store inventory: pk = "STORE#<storeId>" sk = "ITEM#<plantId>"

Every read is a Query on one partition key. There are no Scans.
"""
import json
import os
import re
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key

# Created once per execution environment and reused across warm invocations. test
TABLE = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])

# Store ids are lowercase letters, digits and dashes only (e.g. "provo", "store52").
STORE_ID = re.compile(r"^[a-z0-9-]{1,40}$")

# API Gateway CORS config handles browser preflight; we also return the headers
# from Lambda so errors/edge cases never hit a CORS wall in the browser.
HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET,OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
}


def _json_default(value):
    """boto3 returns DynamoDB numbers as Decimal, which json can't serialise."""
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    raise TypeError(f"Cannot serialise {type(value)}")


def _response(status, body, max_age=0):
    headers = dict(HEADERS)
    if max_age:
        headers["Cache-Control"] = f"public, max-age={max_age}"
    return {
        "statusCode": status,
        "headers": headers,
        "body": json.dumps(body, default=_json_default),
    }


def _query_all(**kwargs):
    """Run a Query and follow pagination until every matching item is returned."""
    items = []
    while True:
        page = TABLE.query(**kwargs)
        items.extend(page["Items"])
        last_key = page.get("LastEvaluatedKey")
        if not last_key:
            return items
        kwargs["ExclusiveStartKey"] = last_key


def list_stores():
    rows = _query_all(KeyConditionExpression=Key("pk").eq("STORES"))
    stores = [
        {
            "id": r["storeId"],
            "name": r["name"],
            "city": r.get("city", ""),
            "tagline": r.get("tagline", ""),
        }
        for r in rows
    ]
    stores.sort(key=lambda s: s["name"])
    return _response(200, {"stores": stores}, max_age=300)


def list_items(store_id):
    if not store_id or not STORE_ID.match(store_id):
        return _response(400, {"error": "Missing or invalid 'store' query parameter."})

    rows = _query_all(
        KeyConditionExpression=Key("pk").eq(f"STORE#{store_id}") & Key("sk").begins_with("ITEM#")
    )
    if not rows:
        return _response(404, {"error": f"No items found for store '{store_id}'."})

    items = [
        {
            "id": r["plantId"],
            "name": r["name"],
            "price": r["price"],
            "rating": r.get("rating"),
            "light": r.get("light", ""),
            "care": r.get("care", ""),
            "description": r.get("description", ""),
            "imageUrl": r["imageUrl"],
        }
        for r in rows
    ]
    return _response(200, {"store": store_id, "count": len(items), "items": items}, max_age=60)


def handler(event, context):
    route = event.get("routeKey", "")
    params = event.get("queryStringParameters") or {}
    try:
        if route == "GET /stores":
            return list_stores()
        if route == "GET /items":
            return list_items((params.get("store") or "").strip().lower())
        return _response(404, {"error": "Route not found."})
    except Exception as exc:  # noqa: BLE001 - log full detail, return a safe message
        print(f"ERROR handling {route}: {exc!r}")
        return _response(500, {"error": "Internal server error."})
