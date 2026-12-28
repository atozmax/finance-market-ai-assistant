# finance-market-ai-assistant

Persian gold and currency assistant. This README lists the commands for the Phase 0 check scripts, local Qdrant, collection setup, the crawler, and the in-process Python cron register.

Run every command from the repository root:

```bash
cd /Users/amir/Documents/GitHub/finance-market-ai-assistant
```

Install dependencies once:

```bash
uv sync
```

## Check scripts

These scripts are one-shot checks. They run, write evidence, and exit.

### Timestamp helper

```bash
uv run python src/utils/times.py
```

Prints the current local timestamp in `YYYY-MM-DD HH:MM:SS` form. The check scripts and cron job use this helper.

### TGJU / Estjt crawl check

```bash
uv run python scripts/check_httpx_bs4.py
```

Fetches the approved homepages, splits tables/news/articles into sections, and writes:

- `reports/tgju_advanced.md`
- `reports/estjt_advanced.md`
- `reports/crawl_sections.jsonl`

This is a manual crawl check. It writes report files and does not store points in Qdrant.

### Divar MCP check

Start the local Divar MCP server first, in a separate terminal:

```bash
cd divar-mcp
npm run serve
```

That serves MCP at `http://127.0.0.1:3001/mcp`. Then, from the repository root:

```bash
uv run python scripts/check_divar_mcp.py
```

The script connects to the local MCP server, lists tools, runs a read-only gold-bracelet search, and writes:

- `reports/working_evidence.json`
- `reports/working_evidence.csv`

## Register the Python cron job

The scheduler lives in Python, similar to `node-cron`. It does not use bash or the system `crontab`.

```bash
uv run python src/cronjobs/register.py
```

What this command does:

1. Creates a blocking APScheduler process.
2. Registers the `crawl_sources` job from `src/cronjobs/register.py`.
3. Uses timezone `Asia/Tehran`.
4. Uses cron expression `*/1 * * * *`, so the job runs every minute.
5. Keeps running until you stop it with `Ctrl+C`.

Each tick runs `crawl_and_store()` from `src/ingestion/crawler.py`. That crawl stores price rows in `price_quotes` and news/articles in `documents`.

Leave this process running if you want the schedule to keep firing. Closing the terminal stops the jobs. Start Qdrant and create the collections before you start the scheduler.


## Ensure Collections are registered

Start local Qdrant first:

```bash
docker compose up -d
```

That runs `qdrant/qdrant:v1.21.0` as `finance-market-qdrant` on ports `6333` and `6334`. Then create the collections:

```bash
uv run python src/qdrant/ensure_collections.py
```

What this command does:

1. Connects to Qdrant at `http://127.0.0.1:6333`.
2. Creates the `price_quotes` collection if it does not already exist.
3. Creates the `documents` collection if it does not already exist.
4. Uses cosine vectors sized for `intfloat/multilingual-e5-small` (`384` dimensions).
5. Creates payload indexes for fields such as `retrieved_date`, `retrieved_time`, `website`, `source_id`, and `run_id`.
6. Prints `created` or `exists` for each collection.

This command is safe to re-run. Existing collections stay in place. The crawler also calls the same setup before it stores points.

You can inspect the collections in the Qdrant Web UI at [http://localhost:6333/dashboard](http://localhost:6333/dashboard).

To run one crawl by hand, after Qdrant is up:

```bash
uv run python src/ingestion/crawler.py
```

That fetch stores prices in `price_quotes`, stores news and articles in `documents`, and appends a run record to `reports/crawl-runs.jsonl`.



