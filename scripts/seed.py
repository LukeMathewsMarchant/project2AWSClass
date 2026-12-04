#!/usr/bin/env python3
"""
Load stores + inventory from data/plants.json into the DynamoDB table.

Usage:
  python scripts/seed.py --table <TableName> --base-url https://dxxxx.cloudfront.net [--region us-east-1]

--base-url is the public origin that serves /images/<plant>.svg. The full image URL is
stored in DynamoDB, as the assignment requires.
"""
import argparse
import json
from decimal import Decimal
from pathlib import Path

import boto3


def build_rows(data, base_url):
    base_url = base_url.rstrip("/")
    rows = []
    for s in data["stores"]:
        rows.append({
            "pk": "STORES", "sk": f"STORE#{s['id']}",
            "storeId": s["id"], "name": s["name"], "city": s["city"], "tagline": s["tagline"],
        })
    for store_id, stock in data["inventory"].items():
        for entry in stock:
            plant_id = entry["plant"]
            p = data["plants"][plant_id]
            rows.append({
                "pk": f"STORE#{store_id}", "sk": f"ITEM#{plant_id}",
                "storeId": store_id, "plantId": plant_id,
                "name": p["name"], "description": p["description"],
                "light": p["light"], "care": p["care"],
                "rating": Decimal(str(p["rating"])),
                "price": Decimal(str(entry["price"])),
                "imageUrl": f"{base_url}/images/{plant_id}.svg",
            })
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", required=True)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--region", default=None)
    ap.add_argument("--data", default=str(Path(__file__).parent.parent / "data" / "plants.json"))
    args = ap.parse_args()

    data = json.loads(Path(args.data).read_text())
    table = boto3.resource("dynamodb", region_name=args.region).Table(args.table)
    rows = build_rows(data, args.base_url)
    with table.batch_writer() as batch:
        for row in rows:
            batch.put_item(Item=row)
    print(f"Wrote {len(rows)} rows to {args.table}")


if __name__ == "__main__":
    main()
