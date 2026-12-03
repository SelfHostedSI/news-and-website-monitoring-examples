#!/usr/bin/env node
// Collect Google News articles with an Apify Actor and append only unseen ones to a CSV file
// (client example, official `apify-client` only).
//
//   export APIFY_TOKEN=...        # never put the token into this file
//   node news-monitor.mjs --query "Your Brand" --query "Competitor Name"
import { appendFileSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import { parseArgs } from 'node:util';
import { ApifyClient } from 'apify-client';

const ACTOR = 'stevenkramp/google-news-scraper';
const FIELDS = ['publishedAt', 'source', 'title', 'url', 'snippet', 'query', 'docId', 'scrapedAt'];
const REMEMBER = 5000;

const { values } = parseArgs({
  options: {
    query: { type: 'string', multiple: true, default: [] },
    'time-range': { type: 'string', default: 'day' },
    max: { type: 'string', default: '30' },
    country: { type: 'string', default: 'us' },
    language: { type: 'string', default: 'en' },
    'max-usd': { type: 'string', default: '0.20' },
    out: { type: 'string', default: 'news.csv' },
    seen: { type: 'string', default: 'seen-articles.json' },
  },
});

function fail(message) {
  console.error(message);
  process.exit(2);
}

// Headlines are untrusted: stop spreadsheet programs from reading them as formulas.
function cell(value) {
  if (value === null || value === undefined) return '';
  let text = String(value);
  if (typeof value === 'string' && /^[=+\-@\t\r]/.test(text)) text = `'${text}`;
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

if (!values.query.length) fail('Pass at least one --query.');
if (!process.env.APIFY_TOKEN) fail('Set the APIFY_TOKEN environment variable.');

const client = new ApifyClient({ token: process.env.APIFY_TOKEN });
const run = await client.actor(ACTOR).call(
  {
    queries: values.query,
    timeRange: values['time-range'],
    maxResultsPerQuery: Number(values.max),
    country: values.country,
    language: values.language,
  },
  { maxTotalChargeUsd: Number(values['max-usd']) },
);
if (run?.status !== 'SUCCEEDED') fail(`The run did not succeed (status: ${run?.status ?? 'none'}).`);
const { items } = await client.dataset(run.defaultDatasetId).listItems();

const seen = existsSync(values.seen) ? JSON.parse(readFileSync(values.seen, 'utf8')) : [];
const known = new Set(seen);
const rows = [];
for (const item of items) {
  if (item.docId && !known.has(item.docId)) {
    known.add(item.docId);
    seen.push(item.docId);
    rows.push(item);
  }
}

if (rows.length) {
  const header = existsSync(values.out) ? '' : `${FIELDS.join(',')}\n`;
  const lines = rows.map((row) => FIELDS.map((field) => cell(row[field])).join(','));
  appendFileSync(values.out, `${header}${lines.join('\n')}\n`, 'utf8');
  writeFileSync(values.seen, JSON.stringify(seen.slice(-REMEMBER)), 'utf8');
}
console.log(rows.length ? `${rows.length} new article(s) written to ${values.out}` : 'No new articles.');
