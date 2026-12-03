#!/usr/bin/env python3
"""Collect Google News articles with an Apify Actor and append only unseen ones to a CSV file.

This is a client example: it only calls a hosted Actor through the official `apify-client` package.

    export APIFY_TOKEN=...            # never put the token into this file
    python news_monitor.py --query "Your Brand" --query "Competitor Name"

Articles are deduplicated across runs by their docId (remembered in seen-articles.json).
The CSV can be imported into Google Sheets or any spreadsheet.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from decimal import Decimal
from pathlib import Path

ACTOR = "stevenkramp/google-news-scraper"
FIELDS = ["publishedAt", "source", "title", "url", "snippet", "query", "docId", "scrapedAt"]
REMEMBER = 5000


def safe_cell(value):
    """Headlines are untrusted: stop spreadsheet programs from reading them as formulas."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--query", action="append", default=[], help="brand, competitor or topic (repeatable)")
    parser.add_argument("--time-range", default="day", choices=["any", "hour", "day", "week", "month", "year"])
    parser.add_argument("--max", type=int, default=30, help="maximum articles per query (default 30)")
    parser.add_argument("--country", default="us")
    parser.add_argument("--language", default="en")
    parser.add_argument("--max-usd", type=Decimal, default=Decimal("0.20"), help="cost cap per run (default 0.20)")
    parser.add_argument("--out", type=Path, default=Path("news.csv"))
    parser.add_argument("--seen", type=Path, default=Path("seen-articles.json"))
    args = parser.parse_args(argv)
    if not args.query:
        parser.error("pass at least one --query")
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        parser.error("set the APIFY_TOKEN environment variable")

    from apify_client import ApifyClient

    client = ApifyClient(token)
    run = client.actor(ACTOR).call(
        run_input={"queries": args.query, "timeRange": args.time_range, "maxResultsPerQuery": args.max,
                   "country": args.country, "language": args.language},
        max_total_charge_usd=args.max_usd,
    )
    if not run or run.get("status") != "SUCCEEDED":
        raise SystemExit(f"The run did not succeed (status: {run.get('status') if run else 'none'}).")

    seen = json.loads(args.seen.read_text(encoding="utf-8")) if args.seen.exists() else []
    known = set(seen)
    rows = []
    for item in client.dataset(run["defaultDatasetId"]).iterate_items():
        doc_id = item.get("docId")
        if doc_id and doc_id not in known:
            known.add(doc_id)
            seen.append(doc_id)
            rows.append(item)

    if rows:
        new_file = not args.out.exists()
        with args.out.open("a", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
            if new_file:
                writer.writeheader()
            writer.writerows({key: safe_cell(value) for key, value in row.items()} for row in rows)
        args.seen.write_text(json.dumps(seen[-REMEMBER:]), encoding="utf-8")
    print(f"{len(rows)} new article(s) written to {args.out}" if rows else "No new articles.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
