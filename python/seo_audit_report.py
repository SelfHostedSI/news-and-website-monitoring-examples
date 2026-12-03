#!/usr/bin/env python3
"""Audit a website with an Apify Actor and write a Markdown defect list, most important first.

This is a client example: it only calls a hosted Actor through the official `apify-client` package.

    export APIFY_TOKEN=...            # never put the token into this file
    python seo_audit_report.py --url https://www.example.com/ > report.md

Order: priority (high, medium, low), then number of affected pages.
"""
from __future__ import annotations

import argparse
import os
from decimal import Decimal

ACTOR = "stevenkramp/website-seo-audit"
WEIGHT = {"high": 0, "medium": 1, "low": 2}


def report(items: list[dict]) -> str:
    summaries = [i for i in items if i.get("type") == "site-summary"]
    issues: dict[str, dict] = {}
    for page in (i for i in items if i.get("type") == "page"):
        for issue in page.get("issues") or []:
            entry = issues.setdefault(issue["code"], {**issue, "urls": []})
            if page["url"] not in entry["urls"]:
                entry["urls"].append(page["url"])
    for summary in summaries:  # site-wide findings (sitemap, robots.txt) have no page row
        for issue in summary.get("siteIssues") or []:
            issues.setdefault(issue["code"], {**issue, "urls": issue.get("exampleUrls") or []})

    lines = ["# Website audit", ""]
    for s in summaries:
        score = s.get("averageScore")
        lines.append(f"- {s.get('website')}: average score {score if score is not None else 'n/a'}, "
                     f"{s.get('pagesAudited')} page(s) audited")
    lines += ["", "## Defects by weight", ""]
    if not issues:
        lines.append("No issues found.")
    ordered = sorted(issues.values(), key=lambda i: (WEIGHT.get(i.get("priority"), 3), -len(i["urls"]), i["code"]))
    for issue in ordered:
        lines.append(f"### [{issue.get('priority')}] {issue['code']} – {len(issue['urls'])} URL(s)")
        lines.append(issue.get("fixHint") or issue.get("message") or "")
        lines += [f"- {url}" for url in issue["urls"][:5]]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", action="append", default=[], help="start URL of your website (repeatable)")
    parser.add_argument("--max-pages", type=int, default=50)
    parser.add_argument("--max-usd", type=Decimal, default=Decimal("0.25"), help="cost cap per run (default 0.25)")
    args = parser.parse_args(argv)
    if not args.url:
        parser.error("pass at least one --url")
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        parser.error("set the APIFY_TOKEN environment variable")

    from apify_client import ApifyClient

    client = ApifyClient(token)
    run = client.actor(ACTOR).call(
        run_input={"startUrls": [{"url": u} for u in args.url], "maxPages": args.max_pages, "outputMode": "both"},
        max_total_charge_usd=args.max_usd,
    )
    if not run or run.get("status") != "SUCCEEDED":
        raise SystemExit(f"The run did not succeed (status: {run.get('status') if run else 'none'}).")
    print(report(list(client.dataset(run["defaultDatasetId"]).iterate_items())), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
