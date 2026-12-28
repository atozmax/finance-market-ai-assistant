# Phase 0 feasibility

Date: 2026-12-28  
Timezone: Asia/Tehran  
Project: finance-market-ai-assistant

This report records what already ran for Phase 0 and where the evidence is saved.

## Result

The local crawl, Qdrant store, Divar MCP check, and price extraction from stored crawl points all worked on 2026-12-28. Gmail MCP was not checked.

## MCP checks

Divar MCP was reachable at `http://127.0.0.1:3001/mcp` on 2026-12-28 19:25:32.

- Server: `divar-mcp` `0.11.0`
- Tools: `divar_suggest`, `search_ads`, `ad_details`, `get_ads_batch`, `compare_ads`, `find_best_value`, `market_price`
- Read-only calls: gold-bracelet suggest and search in Tehran
- Evidence: `reports/working_evidence.json`, `reports/working_evidence.csv`

Gmail MCP is not configured in this repository and was not checked. Draft creation remains outstanding.

## Sources and permissions

Approved homepage URLs, owners, access route, robots notes, and last crawl hashes are in:

- `docs/SOURCE_REGISTER.csv`
- `docs/ACCESS_AND_PERMISSIONS.md`

Live crawl succeeded. No snapshot substitution was used.

## Reproducible crawl

Command:

```bash
uv run python src/ingestion/crawler.py
```

Latest logged run:

- `run_id`: `2026-12-28T21-55-00+03-30`
- status: `ok`
- TGJU: HTTP 200, 224 prices, 15 documents, raw HTML hash `2b85fd91f71fc0ecf91afaaf3983e27953eac9aacae12a338bcdc57fd7e89358`
- Estjt: HTTP 200, 9 prices, 17 documents, raw HTML hash `035274b7958ef5f9f03f2d5de114ef0a2e9665bf495f15ce001e7b8130185481`
- stored: 233 price quotes, 32 documents
- log: `reports/crawl-runs.jsonl`

Earlier homepage parse evidence is also in `reports/tgju_advanced.md`, `reports/estjt_advanced.md`, and `reports/crawl_sections.jsonl`.

The Phase 0 spec names `src/ingestion/crawl_sources.py`. The working crawler is currently `src/ingestion/crawler.py`.

## Vector KB prototype

Qdrant collection `documents` stores embedded homepage text.

- model: `intfloat/multilingual-e5-small`
- vectors: 384-d cosine
- sample records: `data/processed/phase0-vector-kb.sample.jsonl`
- write-up: `docs/PHASE0_VECTOR_KB.md`
- Persian retrieval examples: `reports/phase-0-vector-retrieval.csv`

A sample documents point inspected on 2026-12-28 had a stored 384-d vector, not an empty placeholder.

## Price extraction

Latest stored quotes from run `2026-12-28T21-55-00+03-30` are in `reports/phase-0-rate-extraction.csv`.

Examples:

- TGJU طلای 18 عیار: `247,047,000` IRR, source time `۱۹:۵۹:۵۶`, parse `ok`
- TGJU دلار: `2,895,000` IRR, parse `ok`
- Estjt طلا ۱۸ عیار: `۲۴٫۸۵۸٫۱۰۰`, parse `ok`, unit still unconfirmed
- TGJU دلار نِت: `-`, parse `unparsed`, flagged `missing`

These are source-reported market values, not a personal quote or appraisal.

The spec names a separate tool at `src/tools/rate_extractor.py`. That file is not in the repo yet. The CSV above is extracted from the crawler output already stored in Qdrant.

## Reproduction

```bash
docker compose up -d
uv run python src/qdrant/ensure_collections.py
uv run python src/ingestion/crawler.py
```

Divar check:

```bash
cd divar-mcp && npm run serve
uv run python scripts/check_divar_mcp.py
```

Qdrant UI: http://localhost:6333/dashboard

## Still open after this evidence dump

- Gmail MCP draft-only check
- `src/ingestion/crawl_sources.py` using the spec filename
- `src/tools/rate_extractor.py`
- `reports/phase-0-mcp-checks.csv`
- project plan, architecture, benchmark, and model-selection files
