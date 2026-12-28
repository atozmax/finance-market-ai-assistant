"""Reproducible TGJU/Estjt crawler that stores prices and news in Qdrant.

Run:
    uv run python src/ingestion/crawler.py
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import httpx
import trafilatura
from bs4 import BeautifulSoup, Tag

SRC_DIR = Path(__file__).resolve().parents[1]
ROOT = SRC_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from qdrant.store import store_crawl

TEHRAN = ZoneInfo("Asia/Tehran")
HEADERS = {
    "User-Agent": "finance-market-ai-assistant/0.1 (+reproducible-crawl)",
    "Accept-Language": "fa,en;q=0.8",
}
REQUEST_GAP_SECONDS = 3
SKIP_TABLE_IDS = {"gold-calculator", "blob-calculator", "convert-chart"}
SKIP_TABLE_CLASSES = {
    "convert-mobile-acc",
    "convert-box",
    "invest-table",
    "archive-tool",
}
WEBSITES = [
    {"source_id": "tgju", "website": "tgju.org", "url": "https://www.tgju.org/"},
    {"source_id": "estjt", "website": "estjt.ir", "url": "https://www.estjt.ir/"},
]
PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
RUN_LOG = ROOT / "reports" / "crawl-runs.jsonl"


def now_tehran() -> datetime:
    return datetime.now(TEHRAN)


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parse_price_value(raw: str) -> float | None:
    text = raw.translate(PERSIAN_DIGITS)
    text = text.replace("$", "").replace(",", "").replace("٫", "").replace(" ", "")
    if not text or text in {"-", "—"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def fetch_html(url: str) -> dict[str, Any]:
    response = httpx.get(url, timeout=20, headers=HEADERS, follow_redirects=True)
    response.raise_for_status()
    html = response.text
    return {
        "html": html,
        "http_status": response.status_code,
        "final_url": str(response.url),
        "raw_html_hash": content_hash(html),
    }


def clean_html(fragment: str) -> str:
    cleaned = trafilatura.extract(
        fragment,
        include_tables=True,
        include_comments=False,
        output_format="markdown",
        favor_recall=True,
    )
    if cleaned:
        return cleaned.strip()
    return BeautifulSoup(fragment, "lxml").get_text("\n", strip=True)


def cell_text(cell: Tag) -> str:
    return cell.get_text(" ", strip=True)


def table_rows(table: Tag) -> list[list[str]]:
    rows: list[list[str]] = []
    for tr in table.find_all("tr"):
        cells = [cell_text(cell) for cell in tr.find_all(["th", "td"])]
        if any(cells):
            rows.append(cells)
    return rows


def first_row_cells(table: Tag) -> tuple[list[str], list[str]]:
    first = table.find("tr")
    if first is None:
        return [], []
    cells = first.find_all(["th", "td"])
    return [cell.name for cell in cells], [cell_text(cell) for cell in cells]


def previous_heading(table: Tag) -> str | None:
    heading = table.find_previous(["h1", "h2", "h3"])
    if heading is None:
        return None
    text = heading.get_text(" ", strip=True)
    return text or None


def heading_owns_table(table: Tag) -> bool:
    heading = table.find_previous(["h1", "h2", "h3"])
    previous_table = table.find_previous("table")
    if heading is None:
        return False
    if previous_table is None:
        return True
    return previous_table in heading.find_all_previous("table")


def has_header_row(table: Tag) -> bool:
    tags, texts = first_row_cells(table)
    return bool(tags) and all(tag == "th" for tag in tags) and any(texts)


def section_title(table: Tag) -> str:
    tags, texts = first_row_cells(table)
    header_title = next((text for text in texts if text), None)
    heading = previous_heading(table)
    heading_tag = table.find_previous(["h1", "h2", "h3"])
    if has_header_row(table) and header_title:
        return header_title
    if (
        heading
        and heading_tag is not None
        and heading_tag.name == "h2"
        and heading_owns_table(table)
    ):
        return heading
    if tags and tags[0] == "th":
        return "ignore"
    return header_title or table.get("id") or heading or "untitled"


def should_skip_table(table: Tag) -> bool:
    table_id = table.get("id") or ""
    classes = set(table.get("class") or [])
    if table_id in SKIP_TABLE_IDS or classes & SKIP_TABLE_CLASSES:
        return True
    return len(table_rows(table)) < 2


def row_labels(rows: list[list[str]]) -> set[str]:
    labels = set()
    data_rows = rows[1:] if rows and has_header_like(rows[0]) else rows
    for row in data_rows:
        if row and row[0]:
            labels.add(row[0])
    return labels


def has_header_like(row: list[str]) -> bool:
    joined = " ".join(row)
    return any(token in joined for token in ("قیمت", "تغییر", "کمترین", "بیشترین", "زمان"))


def is_duplicate_table(
    title: str, rows: list[list[str]], seen_tables: list[tuple[str, set[str]]]
) -> bool:
    labels = row_labels(rows)
    if not labels:
        return False
    for seen_title, seen_labels in seen_tables:
        if seen_title != title or not seen_labels:
            continue
        if len(labels & seen_labels) / max(len(labels), 1) >= 0.5:
            return True
    return False


def quote_from_row(
    row: list[str],
    *,
    run_id: str,
    source_id: str,
    website: str,
    source_uri: str,
    page_title: str | None,
    market: str,
    retrieved_at: str,
    retrieved_date: str,
    retrieved_time: str,
) -> dict[str, Any] | None:
    cells = [cell for cell in row if cell]
    if len(cells) < 2 or has_header_like(row):
        return None

    item_name = cells[0]
    price_raw = cells[1]
    change_raw = cells[2] if len(cells) > 2 else None
    low_raw = cells[3] if len(cells) > 3 else None
    high_raw = cells[4] if len(cells) > 4 else None
    source_time = cells[5] if len(cells) > 5 else None
    price_value = parse_price_value(price_raw)
    payload_text = "|".join(
        [source_id, market, item_name, price_raw, retrieved_at]
    )
    return {
        "run_id": run_id,
        "source_id": source_id,
        "website": website,
        "source_uri": source_uri,
        "page_title": page_title,
        "market": market,
        "item_name": item_name,
        "price_raw": price_raw,
        "price_value": price_value,
        "change_raw": change_raw,
        "low_raw": low_raw,
        "high_raw": high_raw,
        "source_time": source_time,
        "unit": "IRR" if source_id == "tgju" else "toman_or_source_unit",
        "retrieved_at": retrieved_at,
        "retrieved_date": retrieved_date,
        "retrieved_time": retrieved_time,
        "content_hash": content_hash(payload_text),
        "parse_status": "ok" if price_value is not None else "unparsed",
    }


def extract_price_quotes(
    soup: BeautifulSoup,
    *,
    run_id: str,
    source_id: str,
    website: str,
    source_uri: str,
    page_title: str | None,
    retrieved_at: str,
    retrieved_date: str,
    retrieved_time: str,
) -> list[dict[str, Any]]:
    quotes: list[dict[str, Any]] = []
    seen_tables: list[tuple[str, set[str]]] = []
    seen_keys: set[tuple[str, str]] = set()

    for table in soup.find_all("table"):
        if should_skip_table(table):
            continue
        market = section_title(table)
        if market == "ignore":
            continue
        rows = table_rows(table)
        if is_duplicate_table(market, rows, seen_tables):
            continue
        seen_tables.append((market, row_labels(rows)))

        data_rows = rows[1:] if rows and (has_header_like(rows[0]) or has_header_row(table)) else rows
        for row in data_rows:
            quote = quote_from_row(
                row,
                run_id=run_id,
                source_id=source_id,
                website=website,
                source_uri=source_uri,
                page_title=page_title,
                market=market,
                retrieved_at=retrieved_at,
                retrieved_date=retrieved_date,
                retrieved_time=retrieved_time,
            )
            if quote is None:
                continue
            key = (market, quote["item_name"])
            if key in seen_keys:
                continue
            seen_keys.add(key)
            quotes.append(quote)
    return quotes


def extract_documents(
    soup: BeautifulSoup,
    *,
    run_id: str,
    source_id: str,
    website: str,
    source_uri: str,
    page_title: str | None,
    retrieved_at: str,
    retrieved_date: str,
    retrieved_time: str,
) -> list[dict[str, Any]]:
    documents: list[dict[str, Any]] = []
    common = {
        "run_id": run_id,
        "source_id": source_id,
        "website": website,
        "source_uri": source_uri,
        "page_title": page_title,
        "retrieved_at": retrieved_at,
        "retrieved_date": retrieved_date,
        "retrieved_time": retrieved_time,
    }

    if source_id == "estjt":
        seen_urls: set[str] = set()
        for link in soup.select("a.post"):
            title = link.get_text(" ", strip=True)
            href = link.get("href")
            if not title or not href:
                continue
            url = urljoin(source_uri, href)
            if url in seen_urls:
                continue
            seen_urls.add(url)
            documents.append(
                {
                    **common,
                    "title": title,
                    "text": title,
                    "content_kind": "news_link",
                    "item_url": url,
                    "content_hash": content_hash(f"{url}|{title}"),
                }
            )

    if source_id == "tgju":
        seen_text: set[str] = set()
        for card in soup.select(".card-technical"):
            text = clean_html(str(card))
            if not text or text in seen_text:
                continue
            seen_text.add(text)
            title = text.split("\n", 1)[0][:80]
            documents.append(
                {
                    **common,
                    "title": title,
                    "text": text,
                    "content_kind": "article",
                    "content_hash": content_hash(text),
                }
            )
    return documents


def append_run_log(entry: dict[str, Any]) -> None:
    RUN_LOG.parent.mkdir(parents=True, exist_ok=True)
    with RUN_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def crawl_and_store() -> dict[str, Any]:
    started = now_tehran()
    retrieved_at = started.isoformat(timespec="seconds")
    retrieved_date = started.date().isoformat()
    retrieved_time = started.strftime("%H:%M:%S")
    run_id = retrieved_at.replace(":", "-")

    price_quotes: list[dict[str, Any]] = []
    documents: list[dict[str, Any]] = []
    sources: list[dict[str, Any]] = []
    errors: list[str] = []

    for index, website in enumerate(WEBSITES):
        try:
            fetched = fetch_html(website["url"])
            soup = BeautifulSoup(fetched["html"], "lxml")
            page_title = soup.title.get_text(strip=True) if soup.title else None
            quotes = extract_price_quotes(
                soup,
                run_id=run_id,
                source_id=website["source_id"],
                website=website["website"],
                source_uri=website["url"],
                page_title=page_title,
                retrieved_at=retrieved_at,
                retrieved_date=retrieved_date,
                retrieved_time=retrieved_time,
            )
            docs = extract_documents(
                soup,
                run_id=run_id,
                source_id=website["source_id"],
                website=website["website"],
                source_uri=website["url"],
                page_title=page_title,
                retrieved_at=retrieved_at,
                retrieved_date=retrieved_date,
                retrieved_time=retrieved_time,
            )
            price_quotes.extend(quotes)
            documents.extend(docs)
            sources.append(
                {
                    "source_id": website["source_id"],
                    "website": website["website"],
                    "source_uri": website["url"],
                    "final_url": fetched["final_url"],
                    "http_status": fetched["http_status"],
                    "raw_html_hash": fetched["raw_html_hash"],
                    "page_title": page_title,
                    "price_count": len(quotes),
                    "document_count": len(docs),
                    "status": "ok",
                }
            )
            print(
                f"{website['source_id']}: {len(quotes)} prices, {len(docs)} documents"
            )
        except Exception as exc:  # noqa: BLE001 - scheduled jobs must record source failures
            errors.append(f"{website['source_id']}: {exc}")
            sources.append(
                {
                    "source_id": website["source_id"],
                    "website": website["website"],
                    "source_uri": website["url"],
                    "status": "failed",
                    "error": str(exc),
                }
            )
            print(errors[-1])

        if index < len(WEBSITES) - 1:
            time.sleep(REQUEST_GAP_SECONDS)

    stored = {"price_quotes": 0, "documents": 0}
    if price_quotes or documents:
        stored = store_crawl(price_quotes, documents)

    finished = now_tehran()
    if errors and (price_quotes or documents):
        status = "partial"
    elif errors:
        status = "failed"
    else:
        status = "ok"

    run_record = {
        "run_id": run_id,
        "started_at": retrieved_at,
        "finished_at": finished.isoformat(timespec="seconds"),
        "retrieved_date": retrieved_date,
        "retrieved_time": retrieved_time,
        "status": status,
        "price_count": len(price_quotes),
        "document_count": len(documents),
        "stored": stored,
        "sources": sources,
        "errors": errors,
    }
    append_run_log(run_record)
    print(json.dumps(run_record, ensure_ascii=False))
    if status == "failed":
        raise RuntimeError("Crawl failed for every source")
    return run_record


def main() -> None:
    crawl_and_store()


if __name__ == "__main__":
    main()
