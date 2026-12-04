#!/usr/bin/env python3
"""
Yearly cost model for running the plant catalog for 31,000 stores across 3 AWS Regions.
Prices are US list prices (checked Dec 2026); compute/database use us-east-1 rates in every Region
and a 10% contingency covers regional price differences. Free tiers are IGNORED (conservative).
Re-enter the same line items in https://calculator.aws to produce the official estimate.
"""

# ------------------------------------------------------------------ traffic assumptions
STORES                 = 31_000
ANNUAL_PURCHASES       = 500_000_000      # ~44 sales per store per day
APP_SHARE              = 0.10             # 10% of purchases involve the website/app catalog
PAGE_LOADS_PER_VISIT   = 4                # store pages viewed per visit
PAGE_LOADS             = ANNUAL_PURCHASES * APP_SHARE * PAGE_LOADS_PER_VISIT   # 200M / yr
REGIONS                = 3                # us-east-1, eu-west-1, ap-northeast-1 (traffic split equally)
CF_REQS_PER_PAGE       = 6                # HTML + config + ~4 images not already in browser cache
KB_PER_PAGE            = 160              # avg bytes from CloudFront per page load (WebP thumbnails, after browser cache)
API_CALLS_PER_PAGE     = 1                # /items?store=X (store picker replaced by store-locator/QR deep links)
API_KB_PER_CALL        = 3.5
LAMBDA_MS, LAMBDA_GB   = 30, 0.25         # 256 MB arm64, 30 ms billed
RRU_PER_QUERY          = 0.5              # eventually consistent Query, <=4 KB
WRITES_PER_STORE_DAY   = 20               # stock/price updates
ITEM_KB, ITEMS_PER_STORE = 0.5, 60
CF_CACHE_MISS          = 0.05             # share of CF requests that GET from S3

# ------------------------------------------------------------------ prices (USD)
CF_GB_NA_EU, CF_GB_APAC = 0.085, 0.120     # per GB data transfer out (first 10 TB tier)
CF_HTTPS_PER_10K        = 0.0100
WAF_ACL_MO, WAF_RULE_MO, WAF_PER_M = 5.00, 1.00, 0.60
APIGW_PER_M, APIGW_GB   = 1.00, 0.09
LAMBDA_PER_M, LAMBDA_GBS = 0.20, 0.0000133334
DDB_WRU_M, DDB_RRU_M, DDB_GB_MO, DDB_PITR_GB_MO = 0.625, 0.125, 0.25, 0.20
XREGION_GB = 0.02
S3_GB_MO, S3_GET_1K = 0.023, 0.0004
R53_ZONE_MO, R53_LATENCY_M, R53_HC_MO = 0.50, 0.60, 1.50
CW_LOG_GB, CW_ALARM_MO, CW_DASH_MO, CW_CANARY_RUN = 0.50, 0.10, 3.00, 0.0012


def model():
    L = []
    def add(service, item, qty, unit, cost): L.append((service, item, qty, unit, round(cost, 2)))

    gb_total = PAGE_LOADS * KB_PER_PAGE / 1_000_000
    gb_na_eu, gb_apac = gb_total * 2 / 3, gb_total / 3
    cf_reqs = PAGE_LOADS * CF_REQS_PER_PAGE
    api_calls = PAGE_LOADS * API_CALLS_PER_PAGE

    add("CloudFront", "Data transfer out, N. America + Europe (2 of 3 Regions)", gb_na_eu, "GB", gb_na_eu * CF_GB_NA_EU)
    add("CloudFront", "Data transfer out, Asia-Pacific (1 of 3 Regions, higher rate)", gb_apac, "GB", gb_apac * CF_GB_APAC)
    add("CloudFront", "HTTPS requests", cf_reqs, "requests", cf_reqs / 10_000 * CF_HTTPS_PER_10K)

    acl_mo = WAF_ACL_MO + 3 * WAF_RULE_MO         # 1 ACL + 3 rules (rate limit, Common rule set, IP reputation)
    add("WAF", "CloudFront web ACL (1 ACL + 3 rules), 12 months", 12, "months", 12 * acl_mo)
    add("WAF", "Regional web ACLs on API Gateway (3 ACLs + 3 rules each)", 36, "ACL-months", 36 * acl_mo)
    add("WAF", "Requests inspected (CloudFront + API Gateway)", cf_reqs + api_calls, "requests", (cf_reqs + api_calls) / 1e6 * WAF_PER_M)

    add("API Gateway (HTTP API)", "API calls", api_calls, "calls", api_calls / 1e6 * APIGW_PER_M)
    add("API Gateway (HTTP API)", "Data transfer out", api_calls * API_KB_PER_CALL / 1e6, "GB", api_calls * API_KB_PER_CALL / 1e6 * APIGW_GB)

    gbs = api_calls * LAMBDA_MS / 1000 * LAMBDA_GB
    add("Lambda (arm64, 256 MB)", "Invocations", api_calls, "invocations", api_calls / 1e6 * LAMBDA_PER_M)
    add("Lambda (arm64, 256 MB)", "Compute duration (30 ms avg)", gbs, "GB-seconds", gbs * LAMBDA_GBS)

    writes = STORES * WRITES_PER_STORE_DAY * 365
    add("DynamoDB (on-demand)", "Reads (Query, 0.5 RRU each)", api_calls * RRU_PER_QUERY, "RRU", api_calls * RRU_PER_QUERY / 1e6 * DDB_RRU_M)
    add("DynamoDB (on-demand)", "Writes + replicated writes (1 home + 2 replicas)", writes * REGIONS, "WRU/rWRU", writes * REGIONS / 1e6 * DDB_WRU_M)
    stored_gb = STORES * ITEMS_PER_STORE * ITEM_KB / 1_000_000 * REGIONS
    add("DynamoDB (on-demand)", "Storage + point-in-time recovery, 3 replicas", stored_gb * 12, "GB-months", stored_gb * 12 * (DDB_GB_MO + DDB_PITR_GB_MO))
    repl_gb = writes * ITEM_KB / 1_000_000 * (REGIONS - 1)
    add("DynamoDB (on-demand)", "Cross-Region replication data transfer", repl_gb, "GB", repl_gb * XREGION_GB)

    add("S3", "Storage, 1 GB per Region (images + site)", 3 * 12, "GB-months", 3 * 12 * S3_GB_MO)
    gets = cf_reqs * CF_CACHE_MISS
    add("S3", "GET requests from CloudFront cache misses", gets, "requests", gets / 1000 * S3_GET_1K)

    add("Route 53", "Hosted zone", 12, "months", 12 * R53_ZONE_MO)
    add("Route 53", "Latency-routing DNS queries (1 per page load)", PAGE_LOADS, "queries", PAGE_LOADS / 1e6 * R53_LATENCY_M)
    add("Route 53", "Health checks (1 per Region)", 36, "check-months", 36 * R53_HC_MO)

    log_gb = api_calls * (0.5 + 0.3) / 1_000_000
    add("CloudWatch", "Log ingestion (Lambda + API access logs)", log_gb, "GB", log_gb * CW_LOG_GB)
    add("CloudWatch", "Alarms (10 per Region)", 30 * 12, "alarm-months", 30 * 12 * CW_ALARM_MO)
    add("CloudWatch", "Dashboards (1 per Region)", 36, "dashboard-months", 36 * CW_DASH_MO)
    runs = 3 * 12 * 30 * 24 * 12
    add("CloudWatch Synthetics", "Canary every 5 min in each Region", runs, "runs", runs * CW_CANARY_RUN)
    return L


if __name__ == "__main__":
    rows = model()
    sub = sum(r[4] for r in rows)
    print(f"{'Service':26}{'Line item':62}{'Quantity':>18}  {'Unit':16}{'USD/yr':>11}")
    for s, i, q, u, c in rows:
        print(f"{s:26}{i:62}{q:>18,.0f}  {u:16}{c:>11,.2f}")
    print(f"\nSubtotal: ${sub:,.2f}")
    print(f"+10% contingency (regional price differences, misc.): ${sub*0.10:,.2f}")
    print(f"YEARLY TOTAL: ${sub*1.10:,.2f}   (= ${sub*1.10/STORES:,.2f} per store, ${sub*1.10/12:,.0f}/month)")
    print(f"\nPage loads/yr: {PAGE_LOADS:,.0f}  avg/sec: {PAGE_LOADS/31_536_000:.1f}  data out: {PAGE_LOADS*KB_PER_PAGE/1e9:,.1f} TB")
