# News and website monitoring examples

Small, MIT-licensed scripts for media monitoring and website checks. They are **client examples**: they call hosted Actors on Apify through the official `apify-client` package and contain no scraper code.

- [Google News Scraper](https://apify.com/stevenkramp/google-news-scraper) – articles for any query with the real publisher URL and publish time.
- [Website SEO Audit](https://apify.com/stevenkramp/website-seo-audit) – score per page, issues with fix hints, broken links.

## 3-minute start

You need an Apify account and its API token (Apify Console → Settings → API & Integrations). Put it into the environment, never into a file you commit.

```bash
export APIFY_TOKEN=            # paste your token after the "="
```

**Python**

```bash
cd python
pip install -r requirements.txt
python news_monitor.py --query "Your Brand" --query "Competitor Name"
python seo_audit_report.py --url https://www.example.com/ > report.md
```

**Node.js (18.11 or newer)**

```bash
cd javascript
npm install
node news-monitor.mjs --query "Your Brand" --query "Competitor Name"
node seo-audit-report.mjs --url https://www.example.com/ > report.md
```

## What the scripts do

| Script | Result |
|---|---|
| `news_monitor.py` / `news-monitor.mjs` | Appends only articles not seen in earlier runs (by `docId`) to `news.csv`, ready to import into Google Sheets. |
| `seo_audit_report.py` / `seo-audit-report.mjs` | Markdown defect list ordered by priority, then number of affected pages. |

## Cost (Apify Free tier)

| | Rate | Example |
|---|---|---|
| News | $1.50 per 1,000 returned articles | 2 queries × 30 articles: at most about $0.09 per run |
| SEO audit | $4.00 per 1,000 audited pages; errors, redirects and blocked pages are free | 50 pages: at most about $0.20 per run |

Paid Apify plans are cheaper; the Pricing tab of each Actor shows the current rates. Every script sets a cost cap per run (`--max-usd`). Duplicate articles are filtered **after** the run, so an article returned twice by two runs is charged twice – keep the time range short for scheduled runs.

## Examples

The folder [`examples/`](examples/) holds input files and **invented** sample output. Headlines are untrusted input: CSV cells that start like a spreadsheet formula are prefixed with an apostrophe.

## Licence

[MIT](LICENSE).
