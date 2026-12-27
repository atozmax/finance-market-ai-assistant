# Divar MCP connectivity report

## Run metadata

| Field | Value |
|---|---|
| Check | Local Divar MCP read-only connectivity |
| Command | `uv run python scripts/check_divar_mcp.py` |
| Working directory | `/Users/amir/Documents/GitHub/finance-market-ai-assistant` |
| Python | 3.15.3 |
| MCP URL | `http://127.0.0.1:3001/mcp` |
| Health URL | `http://127.0.0.1:3001/health` |
| Server | `divar-mcp` `0.11.0` |
| Started (local) | `2026-12-27T23:29:33+0100` |
| Started (UTC) | `2026-12-27T22:29:33Z` |
| Evidence timestamp | `2026-12-27T23:29:35.476768` |
| Evidence file mtime | `2026-12-27T23:29:35+0100` |
| Duration | `1.94s` real, `0.53s` user, `0.09s` sys |
| Exit code | `0` |
| Result | Pass |

## Local MCP setup

Divar MCP was cloned and run locally so the assistant can keep using listings when the hosted endpoint is unavailable.

`npm` installs and runs the Node.js project. `npm run build` compiles the TypeScript server into `dist/`. `npm run serve` starts that built server over HTTP at `http://127.0.0.1:3001/mcp`.

The local MCP process was started by the user with:

```bash
cd divar-mcp
npm run serve
```

Server log:

```text
divar-mcp HTTP on http://127.0.0.1:3001/mcp
```

## Preconditions

Health check immediately before the Python run:

```json
{"ok":true,"service":"divar-mcp","version":"0.11.0"}
```

## Timeline

| Time (local, UTC+1) | Event |
|---|---|
| `2026-12-27T23:29:33+0100` | Health check succeeded; Python check started |
| `2026-12-27T23:29:35.476768` | Tool calls finished; `reports/working_evidence.json` written |
| `2026-12-27T23:29:35+0100` | Command completed with exit code 0 |

## Calls made

1. Connected to `http://127.0.0.1:3001/mcp`
2. Listed tools
3. Called `divar_suggest` with `{"query": "دستبند طلا", "city": "tehran"}`
4. Called `search_ads` with `{"query": "دستبند طلا", "city": "tehran", "category": "jewelry", "max_price_toman": 50000000, "limit": 3}`

## Outcome

- Connection succeeded.
- Server identity: `divar-mcp` `0.11.0`.
- Tools available: `divar_suggest`, `search_ads`, `ad_details`, `get_ads_batch`, `compare_ads`, `find_best_value`, `market_price`.
- `divar_suggest` returned `is_error: false` and resolved Tehran to city id `1`.
- `search_ads` returned `is_error: false` and 3 listing cards.
- Full structured evidence is in `reports/working_evidence.json`.

## Returned listings

Prices below are seller asking prices in Toman. They are not official gold rates or appraisals.

| Title | Asking price (Toman) | City | District | URL |
|---|---:|---|---|---|
| دستبند چرم و طلا شیک ، خاص و متفاوت | 24000000 | تهران | شهرک ولیعصر شمالی | https://divar.ir/v/waxEIW8K |
| دستبند طلا لاو کاتیر نو نو | 25000000 | تهران | حکیمیه | https://divar.ir/v/waxg19Y0 |
| دستبند طلای بند چرم مشکی مردانه | 4000000 | تهران | سلسبیل جنوبی | https://divar.ir/v/waxIFvxq |

Search metadata from the tool result:

- `returned`: 3
- `candidates`: 24
- `page`: 1
- `has_next_page`: true
- `placeholder_price_ads`: 1

## Command log

Captured stdout from 
```bash 
uv run python scripts/check_divar_mcp.py
```

```text
Connecting to http://127.0.0.1:3001/mcp
Connected.
Server: name='divar-mcp' title=None version='0.11.0' description=None website_url=None icons=None
Tools: divar_suggest, search_ads, ad_details, get_ads_batch, compare_ads, find_best_value, market_price

=== divar_suggest ===
is_error: False
{
  "query": "دستبند طلا",
  "city_id": "1",
  "city_resolved": true,
  "city_ids_used": [
    "1"
  ],
  "city_count": 1177,
  "city_matches": [],
  "cities": [
    {
      "name": "tehran",
      "id": "1"
    },
    {
      "name": "karaj",
      "id": "2"
    },
    {
      "name": "mashhad",
      "id": "3"
    },
    {
      "name": "isfahan",
      "id": "4"
    },
    {
      "name": "tabriz",
      "id": "5"
    },
    {
      "name": "shiraz",
      "id": "6"
    },
    {
      "name": "ahvaz",
      "id": "7"
    },
    {
      "name": "qom",
      "id": "8"
    },
    {
      "name": "kermanshah",
      "id": "9"
    },
    {
      "name": "urmia",
      "id": "10"
    },
    {
      "name": "zahedan",
      "id": "11"
    },
    {
      "name": "rasht",
      "id": "12"
    },
    {
      "name": "kerman",
      "id": "13"
    },
    {
      "name": "arak",
      "id": "15"
    },
    {
      "name": "yazd",
      "id": "16"
    },
    {
      "name": "ardabil",
      "id": "17"
    },
    {
      "name": "bandarabbas",
      "id": "18"
    },
    {
      "name": "qazvin",
      "id": "19"
    },
    {
      "name": "zanjan",
      "id": "20"
    },
    {
      "name":
... [truncated]

=== search_ads ===
is_error: False
{
  "city_ids_used": [
    "1"
  ],
  "items": [
    {
      "token": "waxEIW8K",
      "title": "دستبند چرم و طلا  شیک ، خاص و  متفاوت",
      "price_toman": 24000000,
      "negotiable": false,
      "price_is_placeholder": false,
      "price_placeholder_kind": null,
      "price_note": null,
      "district": "شهرک ولیعصر شمالی",
      "city": "تهران",
      "time_ago": "۱ ساعت پیش در شهرک ولیعصر شمالی",
      "image_count": 5,
      "has_chat": true,
      "badges": [],
      "has_video": false,
      "url": "https://divar.ir/v/waxEIW8K",
      "thumbnail": "https://s100.divarcdn.com/static/photo/neda/webp_thumbnail/-aqLmQeqxfhzFYpVNtZkZQ/ad40e1f0-2bfd-4f6c-9baf-b318d7771772.webp",
      "deposit_toman": null
    },
    {
      "token": "waxg19Y0",
      "title": "دستبند طلا  لاو کاتیر نو نو",
      "price_toman": 25000000,
      "negotiable": false,
      "price_is_placeholder": false,
      "price_placeholder_kind": null,
      "price_note": null,
      "district": "حکیمیه",
      "city": "تهران",
      "time_ago": "۴ ساعت پیش در حکیمیه",
      "image_count": 2,
      "has_chat": true,
      "badges": [],
      "has_video": false,
      "url": "https://divar.ir/v/waxg19Y0",
      "thumbnail": "https://s100.divarcdn.com/static/photo/neda/webp_thumbnail/RVDpfEkYvg14wJDmF2SEBg/3985ea9b-6432-4dc6-ba7e-fc7de47c2437.webp",
      "deposit_toman": null
    },
    {
      "token": "waxIFvxq",
      "title": "دستبند طلای بند چرم مشکی مردانه",
      "price_toman": 4000000,
      "negotiable": false,
      "price_is_placeholder": false,
      "price_placeholder_kind": null,
      "price_note": null,
      "district": "سلسبیل جنوبی",
      "city": "تهران",
      "time_ago": "۴ ساعت پیش در سلسبیل جنوبی",
      "image_count": 2,
      "has_chat": true,
      "badges": [],
      "has_video": false,
      "url": "https://divar.ir/v/waxIFvxq",
      "thumbnail": "https://s100.divarcdn.com/static/photo/neda/webp_thumbnail/p9RM0YavgPur950-rI6F-w/ca3492a9-2d64-42aa-b80e-efb11c541
... [truncated]

Returned cards: 3
- دستبند چرم و طلا  شیک ، خاص و  متفاوت | asking_price_toman= 24000000 | https://divar.ir/v/waxEIW8K
- دستبند طلا  لاو کاتیر نو نو | asking_price_toman= 25000000 | https://divar.ir/v/waxg19Y0
- دستبند طلای بند چرم مشکی مردانه | asking_price_toman= 4000000 | https://divar.ir/v/waxIFvxq

Wrote evidence to /Users/amir/Documents/GitHub/finance-market-ai-assistant/reports/working_evidence.json
```

The script truncates long tool JSON in the console. The complete parsed tool results are stored in `reports/working_evidence.json`.

## Notes

- This was a read-only check. No seller contact, phone lookup, or transaction was attempted.
- Live Divar ads change quickly. Re-running the command can return different listings, prices, and timestamps.
- `divar_suggest` resolved the city, but `guessed_category` was `null` for this query. The search still succeeded because `search_ads` was called with `category: "jewelry"`.
