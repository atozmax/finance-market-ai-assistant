# Access and permissions

Check date: 2026-12-28  
Timezone: Asia/Tehran

This note records how Phase 0 accessed sources, what was allowed, and what was not collected.

## Approved crawl sources

Project Definition v8 names these public sources:

| Source | URL | Role |
|---|---|---|
| TGJU | https://www.tgju.org/ | Current gold/currency rates and homepage market articles |
| Estjt | https://www.estjt.ir/ | Gold/jewelry notices, homepage rates, and news links |

The crawler fetches only those two homepage URLs. It does not follow every internal page. Details are in `docs/SOURCE_REGISTER.csv`.

## Access route

- Method: HTTPS GET with `httpx`
- User-Agent: `finance-market-ai-assistant/0.1 (+reproducible-crawl)`
- Timeout: 20 seconds
- Gap between the two homepages: 3 seconds
- Scheduled crawl, when enabled: every minute, timezone `Asia/Tehran`
- Evidence: `reports/crawl-runs.jsonl`

Live access succeeded on 2026-12-28. Both homepages returned HTTP 200. No approved snapshot substitution was needed.

## robots.txt

- TGJU `https://www.tgju.org/robots.txt` allows general crawl except `/cgi-bin/` and `/cdn-cgi/`. The homepage is not disallowed.
- Estjt `https://www.estjt.ir/robots.txt` returned HTTP 200 with an empty body on 2026-12-28.

## What is collected

For each crawl the pipeline keeps:

- page title
- canonical/source URL
- retrieval time in Asia/Tehran
- content type (`price` tables, `article`, `news_link`)
- content hash
- raw HTML hash

Prices go to Qdrant collection `price_quotes`. News and article text go to `documents`.

## What is not collected

- Personal data
- Seller phone numbers
- Login-only pages
- Gmail contents
- Divar seller contact actions

Divar is used only through the local read-only MCP check in `scripts/check_divar_mcp.py`. Asking prices are treated as listing prices, not official rates.

## Rate limits and reuse

The crawler waits 3 seconds between the two homepages. A one-minute schedule is for local Phase 0 testing and should be slowed if the sites throttle requests.

Estjt homepage news items currently store the headline and URL. Full syndicated article text is not copied in this Phase 0 crawl. Reuse rights for syndicated material still need a later check before full-text ingestion.

## MCP access

| Service | Endpoint | Check date | Result |
|---|---|---|---|
| Divar MCP | `http://127.0.0.1:3001/mcp` | 2026-12-28 19:25:32 | Reachable. Tools listed. Read-only `divar_suggest` and `search_ads` succeeded. Evidence: `reports/working_evidence.json`, `reports/working_evidence.csv` |
| Gmail MCP | not configured in this repo | 2026-12-28 | Not checked yet. Draft-only Gmail access is still outstanding. |

## Outage / fixture path

If TGJU or Estjt cannot be reached, Phase 0 should stop and record the failure in `reports/crawl-runs.jsonl`. No instructor fixture was substituted on 2026-12-28 because live crawl succeeded.

## Permission evidence available in this repo

The permission basis currently recorded here is Project Definition v8, which names TGJU and Estjt as approved sources and limits crawling to coordinated URLs and methods. A separate instructor permission letter is not stored in this repository.
