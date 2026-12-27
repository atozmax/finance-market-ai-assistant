# Crawl pipeline report

**Date:** `2026-12-28T00:06:35+0100`  
**UTC:** `2026-12-27T23:06:35Z`  
**Python:** 3.15.3  
**Sources:** `https://www.tgju.org/`, `https://www.estjt.ir/`

This report records the two crawl stages used for Phase 0 source collection.

## 1. Simple pipeline

The first crawler used a short `httpx` + BeautifulSoup + trafilatura pipeline.

- `httpx` downloaded each homepage.
- BeautifulSoup read the page title.
- trafilatura extracted the Persian page text and kept tables in Markdown.

The useful extraction power came from trafilatura. It turned the live homepages into readable Persian Markdown, including price tables.

Original simple run evidence from that first pass:

| Source | URL | First retrieval | Output then |
|---|---|---|---|
| TGJU | `https://www.tgju.org/` | `2026-12-27 23:44:40` | one Markdown dump of the whole homepage |
| Estjt | `https://www.estjt.ir/` | `2026-12-27 23:44:42` | one Markdown dump of the whole homepage |

That first simple pass produced concatenated tables. On TGJU, the coin block and the free-market dollar block landed in the same file, one after another. On Estjt, gold and coin tables were also kept in one page dump.

The files currently stored as the simple-stage snapshots are:

- `reports/tgju_simple.md`
- `reports/estjt_simple.md`

Those two files were saved at `2026-12-27 23:57:34`. They already contain section headings such as `## قیمت طلا`, `## قیمت سکه`, and `## ارز آزاد`, so they are later snapshots than the original whole-page trafilatura dump. The original whole-page dump files are no longer present as separate artifacts.

## 2. Advanced pipeline

The second crawler kept the same three libraries, then added HTML structure:

1. `httpx` fetches the page.
2. BeautifulSoup selects named HTML elements: tables, headings, news links, and article cards.
3. Tables are separated from articles.
4. Confusing widgets are ignored: calculators, converters, archive tools, and empty tables.
5. Each remaining fragment is cleaned with trafilatura.
6. Each piece is written as its own well-ordered section.

Script:

- `scripts/check_httpx_bs4.py`

Advanced well-ordered files:

- `reports/tgju_advanced.md`
- `reports/estjt_advanced.md`

Supporting RAG records:

- `reports/crawl_sections.jsonl`

Latest advanced run:

| Field | Value |
|---|---|
| Command | `uv run python scripts/check_httpx_bs4.py` |
| Retrieval time | `2026-12-28 00:03:07` |
| TGJU sections | 40 |
| Estjt sections | 20 |
| JSONL records | 61 |
| Record kinds | 27 tables, 15 articles, 17 news links, 1 timestamp |

## Advanced file evidence

`reports/estjt_advanced.md` keeps gold and coin as separate sections:

- `## قیمت طلا`
- `## قیمت سکه`
- `## آخرین بروزرسانی`
- news items as separate `news_link` sections

`reports/tgju_advanced.md` keeps market tables as separate sections:

- `## نرخ انس`
- `## قیمت طلا`
- `## قیمت سکه`
- `## حباب سکه`
- `## ارز آزاد`
- later article cards as separate article sections

Each advanced section records `kind`, cleaned Markdown text, and for tables the structured rows in `reports/crawl_sections.jsonl`.

## Why the advanced files are better for RAG

The simple pipeline proved that trafilatura can extract Persian text and Markdown tables from both sites. The advanced pipeline keeps that cleaning step, then stores gold, coin, currency, news, and articles as separate evidence units. Later chunking, citation, and retrieval can point to one named section instead of one whole homepage dump.
