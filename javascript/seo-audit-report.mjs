#!/usr/bin/env node
// Audit a website with an Apify Actor and print a Markdown defect list, most important first
// (client example, official `apify-client` only).
//
//   export APIFY_TOKEN=...        # never put the token into this file
//   node seo-audit-report.mjs --url https://www.example.com/ > report.md
import { parseArgs } from 'node:util';
import { ApifyClient } from 'apify-client';

const ACTOR = 'stevenkramp/website-seo-audit';
const WEIGHT = { high: 0, medium: 1, low: 2 };

const { values } = parseArgs({
  options: {
    url: { type: 'string', multiple: true, default: [] },
    'max-pages': { type: 'string', default: '50' },
    'max-usd': { type: 'string', default: '0.25' },
  },
});

function fail(message) {
  console.error(message);
  process.exit(2);
}

// Order: priority (high, medium, low), then number of affected pages.
function report(items) {
  const summaries = items.filter((i) => i.type === 'site-summary');
  const issues = new Map();
  for (const page of items.filter((i) => i.type === 'page')) {
    for (const issue of page.issues ?? []) {
      if (!issues.has(issue.code)) issues.set(issue.code, { ...issue, urls: [] });
      const { urls } = issues.get(issue.code);
      if (!urls.includes(page.url)) urls.push(page.url);
    }
  }
  for (const summary of summaries) { // site-wide findings (sitemap, robots.txt) have no page row
    for (const issue of summary.siteIssues ?? []) {
      if (!issues.has(issue.code)) issues.set(issue.code, { ...issue, urls: issue.exampleUrls ?? [] });
    }
  }
  const lines = ['# Website audit', ''];
  for (const s of summaries) {
    lines.push(`- ${s.website}: average score ${s.averageScore ?? 'n/a'}, ${s.pagesAudited} page(s) audited`);
  }
  lines.push('', '## Defects by weight', '');
  if (!issues.size) lines.push('No issues found.');
  const ordered = [...issues.values()].sort((a, b) => (WEIGHT[a.priority] ?? 3) - (WEIGHT[b.priority] ?? 3)
    || b.urls.length - a.urls.length || a.code.localeCompare(b.code));
  for (const issue of ordered) {
    lines.push(`### [${issue.priority}] ${issue.code} – ${issue.urls.length} URL(s)`);
    lines.push(issue.fixHint || issue.message || '');
    lines.push(...issue.urls.slice(0, 5).map((u) => `- ${u}`), '');
  }
  return `${lines.join('\n').trimEnd()}\n`;
}

if (!values.url.length) fail('Pass at least one --url.');
if (!process.env.APIFY_TOKEN) fail('Set the APIFY_TOKEN environment variable.');

const client = new ApifyClient({ token: process.env.APIFY_TOKEN });
const run = await client.actor(ACTOR).call(
  { startUrls: values.url.map((url) => ({ url })), maxPages: Number(values['max-pages']), outputMode: 'both' },
  { maxTotalChargeUsd: Number(values['max-usd']) },
);
if (run?.status !== 'SUCCEEDED') fail(`The run did not succeed (status: ${run?.status ?? 'none'}).`);
const { items } = await client.dataset(run.defaultDatasetId).listItems();
process.stdout.write(report(items));
