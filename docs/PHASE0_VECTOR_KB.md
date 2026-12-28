# Phase 0 vector KB prototype

Date: 2026-12-28  
Timezone: Asia/Tehran

This is the Phase 0 RAG proof of concept. It uses a small set of cleaned TGJU/Estjt homepage text, stores source-traceable records in Qdrant, and tests a few Persian queries.

Live rates are stored separately in `price_quotes`. The retrieval test below queries `documents` only.

## Embedding and collection

| Item | Value |
|---|---|
| Embedding model | `intfloat/multilingual-e5-small` |
| Vector size | 384 |
| Distance | Cosine |
| Qdrant URL | `http://127.0.0.1:6333` |
| Qdrant image | `qdrant/qdrant:v1.21.0` |
| RAG collection | `documents` |
| Payload indexes | `retrieved_date`, `retrieved_time`, `retrieved_at`, `website`, `source_id`, `content_kind`, `run_id` |

Setup commands:

```bash
docker compose up -d
uv run python src/qdrant/ensure_collections.py
uv run python src/ingestion/crawler.py
```

## Source records

Latest successful crawl used for this write-up:

- `run_id`: `2026-12-28T21-55-00+03-30`
- retrieved_at: `2026-12-28T21:55:00+03:30`
- TGJU documents: 15 homepage article cards
- Estjt documents: 17 homepage news links
- Sample file: `data/processed/phase0-vector-kb.sample.jsonl` (32 records)

Each sample record keeps:

- Qdrant point ID
- `source_id`, publisher, source URL, item URL when present
- title and text
- content kind
- retrieval time
- content hash
- embedding model

Estjt Phase 0 records currently store the news headline as text, plus the article URL. TGJU records store the homepage article card text.

## Retrieval examples

Queries were embedded with the same model and searched in `documents` with cosine similarity, top 3. Full rows are in `reports/phase-0-vector-retrieval.csv`. Check time: 2026-12-28 22:00 Asia/Tehran.

| Query | Top hit | Score | Source |
|---|---|---|---|
| بازار طلا و سکه امروز | بازار طلا و سکه امروز، ۶ دی‌ماه، در شرایطی فعالیت خود را آغاز کرد که فضای نوسانی | 0.900296 | tgju |
| قیمت دلار در بازار ارز | بازار ارز امروز، ۶ دی‌ماه، در شرایطی فعالیت خود را آغاز می‌کند که قیمت دلار در م | 0.899212 | tgju |
| اتحادیه طلا و جواهر تهران | بهمن 28, 1398 بازدید هیات مدیره اتحادیه طلا و جواهر تهران از دوازهمین نمایشگاه طلا و جواهر تهران | 0.906905 | estjt |
| سرمایه گذاری در طلا در ایران | ایران در جمع ۱۰ بازار برتر جهان از نظر سرانه سرمایه‌گذاری در طلا | 0.921444 | estjt |
| معاملات طلا در فضای مجازی | دی 27, 1403 ساماندهی معاملات طلا در فضای مجازی در برنامه تهران 20 با حضور رئیس اتحادیه طلا و جواهر تهران | 0.913521 | estjt |

The Persian queries returned source-matching documents. This is a Phase 0 smoke test, not the Phase 2 chunking comparison.

## Current limits

- The KB is homepage text only.
- Estjt items are news links/headlines, not full article bodies.
- Repeated crawls can leave more than one copy of a TGJU article when the card text changes.
- HNSW indexing is still off because the collection is below Qdrant's 10,000-point indexing threshold. Vectors are stored on the points and search still works.
