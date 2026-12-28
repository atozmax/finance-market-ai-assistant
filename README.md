# finance-market-ai-assistant

Persian gold and currency assistant. This README lists the commands for the current Phase 0 check scripts and the in-process Python cron register.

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

Prints the current local timestamp in `YYYY-MM-DD HH:MM:SS` form. The crawler, Divar check, and cron placeholder all use this helper.

### TGJU / Estjt crawl check

```bash
uv run python scripts/check_httpx_bs4.py
```

Fetches the approved homepages, splits tables/news/articles into sections, and writes:

- `reports/tgju_advanced.md`
- `reports/estjt_advanced.md`
- `reports/crawl_sections.jsonl`

This is a manual crawl. It is not the scheduled job yet.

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

The current job body is still a placeholder. Each tick prints a timestamp and a message that the real crawl body is not implemented yet. Later, that placeholder can be replaced with the actual crawler.

Leave this process running if you want the schedule to keep firing. Closing the terminal stops the jobs.
