"""Fetch approved pages, split HTML sections, then clean each piece with trafilatura.

Run:
    uv run python scripts/check_httpx_bs4.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import httpx
import trafilatura
from bs4 import BeautifulSoup, Tag

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.utils.times import get_now_timestamp_string
JSONL_PATH = ROOT / "reports" / "crawl_sections.jsonl"
HEADERS = {
    "User-Agent": "finance-market-ai-assistant/0.1 (+phase0-crawl)",
    "Accept-Language": "fa,en;q=0.8",
}
SKIP_TABLE_IDS = {
    "gold-calculator",
    "blob-calculator",
    "convert-chart",
}
SKIP_TABLE_CLASSES = {
    "convert-mobile-acc",
    "convert-box",
    "invest-table",
    "archive-tool",
}

websites_to_crawl = [
    {
        "source_id": "tgju",
        "url": "https://www.tgju.org/",
        "filename": "reports/tgju_advanced.md",
    },
    {
        "source_id": "estjt",
        "url": "https://www.estjt.ir/",
        "filename": "reports/estjt_advanced.md",
    },
]


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def fetch_html(url: str) -> str:
    response = httpx.get(url, timeout=20, headers=HEADERS, follow_redirects=True)
    response.raise_for_status()
    return response.text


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
    soup = BeautifulSoup(fragment, "lxml")
    return soup.get_text("\n", strip=True)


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
    # The heading belongs to this table only when it sits between the two tables.
    return previous_table in heading.find_all_previous("table")


def has_header_row(table: Tag) -> bool:
    tags, texts = first_row_cells(table)
    return bool(tags) and all(tag == "th" for tag in tags) and any(texts)


def section_title(table: Tag) -> str:
    tags, texts = first_row_cells(table)
    header_title = next((text for text in texts if text), None)
    heading = previous_heading(table)
    heading_tag = table.find_previous(["h1", "h2", "h3"])

    # Header row: TGJU-style tables already name the section.
    if has_header_row(table) and header_title:
        return header_title

    # Data-only tables: Estjt-style h2 headings name the section.
    if (
        heading
        and heading_tag is not None
        and heading_tag.name == "h2"
        and heading_owns_table(table)
    ):
        return heading
    if tags and tags[0] == "th":
        return 'ignore'
    return header_title or table.get("id") or heading or "untitled"


def should_skip_table(table: Tag) -> bool:
    table_id = table.get("id") or ""
    classes = set(table.get("class") or [])
    rows = table_rows(table)
    if table_id in SKIP_TABLE_IDS:
        return True
    if classes & SKIP_TABLE_CLASSES:
        return True
    return len(rows) < 2


def row_labels(rows: list[list[str]]) -> set[str]:
    labels = set()
    for row in rows[1:] if rows and rows[0] else rows:
        if row and row[0]:
            labels.add(row[0])
    return labels


def is_duplicate_table(title: str, rows: list[list[str]], seen_tables: list[tuple[str, set[str]]]) -> bool:
    labels = row_labels(rows)
    if not labels:
        return False
    for seen_title, seen_labels in seen_tables:
        if seen_title != title or not seen_labels:
            continue
        overlap = len(labels & seen_labels) / max(len(labels), 1)
        if overlap >= 0.5:
            return True
    return False


def make_record(
    *,
    source_id: str,
    source_uri: str,
    page_title: str | None,
    section_index: int,
    section_title: str,
    content_kind: str,
    text: str,
    retrieved_at: str,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    record = {
        "source_id": source_id,
        "source_uri": source_uri,
        "page_title": page_title,
        "section_index": section_index,
        "section_title": section_title,
        "content_kind": content_kind,
        "text": text,
        "retrieved_at": retrieved_at,
        "content_hash": content_hash(text),
    }
    if extra:
        record.update(extra)
    return record


def split_tables(
    soup: BeautifulSoup,
    *,
    source_id: str,
    source_uri: str,
    page_title: str | None,
    retrieved_at: str,
    start_index: int,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    seen_tables: list[tuple[str, set[str]]] = []

    for table in soup.find_all("table"):
        if should_skip_table(table):
            continue

        title = section_title(table)
        if title == 'ignore':
            continue
        rows = table_rows(table)
        text = clean_html(str(table))
        if not text:
            continue

        key = (title, text)
        if key in seen or is_duplicate_table(title, rows, seen_tables):
            continue
        seen.add(key)
        seen_tables.append((title, row_labels(rows)))

        records.append(
            make_record(
                source_id=source_id,
                source_uri=source_uri,
                page_title=page_title,
                section_index=start_index + len(records),
                section_title=title,
                content_kind="table",
                text=text,
                retrieved_at=retrieved_at,
                extra={
                    "table_id": table.get("id"),
                    "rows": rows,
                },
            )
        )
    return records


def split_estjt_news(
    soup: BeautifulSoup,
    *,
    source_id: str,
    source_uri: str,
    page_title: str | None,
    retrieved_at: str,
    start_index: int,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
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
        records.append(
            make_record(
                source_id=source_id,
                source_uri=source_uri,
                page_title=page_title,
                section_index=start_index + len(records),
                section_title=title,
                content_kind="news_link",
                text=title,
                retrieved_at=retrieved_at,
                extra={"item_url": url},
            )
        )
    return records


def split_tgju_articles(
    soup: BeautifulSoup,
    *,
    source_id: str,
    source_uri: str,
    page_title: str | None,
    retrieved_at: str,
    start_index: int,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    seen: set[str] = set()

    for card in soup.select(".card-technical"):
        text = clean_html(str(card))
        if not text or text in seen:
            continue
        seen.add(text)
        title = text.split("\n", 1)[0][:80]
        records.append(
            make_record(
                source_id=source_id,
                source_uri=source_uri,
                page_title=page_title,
                section_index=start_index + len(records),
                section_title=title,
                content_kind="article",
                text=text,
                retrieved_at=retrieved_at,
            )
        )
    return records


def split_page(source_id: str, url: str, html: str, retrieved_at: str) -> tuple[str | None, list[dict[str, Any]]]:
    soup = BeautifulSoup(html, "lxml")
    page_title = soup.title.get_text(strip=True) if soup.title else None
    records: list[dict[str, Any]] = []

    records.extend(
        split_tables(
            soup,
            source_id=source_id,
            source_uri=url,
            page_title=page_title,
            retrieved_at=retrieved_at,
            start_index=0,
        )
    )

    for stamp in soup.find_all(string=lambda value: value and "آخرین بروزرسانی" in value):
        text = stamp.strip()
        records.append(
            make_record(
                source_id=source_id,
                source_uri=url,
                page_title=page_title,
                section_index=len(records),
                section_title="آخرین بروزرسانی",
                content_kind="timestamp",
                text=text,
                retrieved_at=retrieved_at,
            )
        )
        break

    if source_id == "estjt":
        records.extend(
            split_estjt_news(
                soup,
                source_id=source_id,
                source_uri=url,
                page_title=page_title,
                retrieved_at=retrieved_at,
                start_index=len(records),
            )
        )
    if source_id == "tgju":
        records.extend(
            split_tgju_articles(
                soup,
                source_id=source_id,
                source_uri=url,
                page_title=page_title,
                retrieved_at=retrieved_at,
                start_index=len(records),
            )
        )
    return page_title, records


def write_markdown(path: Path, page_title: str | None, retrieved_at: str, records: list[dict[str, Any]]) -> None:
    lines = [f"# {page_title or path.stem}", "", f"retrieved_at: {retrieved_at}", ""]
    for record in records:
        lines.append(f"## {record['section_title']}")
        lines.append("")
        lines.append(f"kind: {record['content_kind']}")
        if record.get("item_url"):
            lines.append(f"url: {record['item_url']}")
        lines.append("")
        lines.append(record["text"])
        lines.append("")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    retrieved_at = get_now_timestamp_string()
    all_records: list[dict[str, Any]] = []

    for website in websites_to_crawl:
        html = fetch_html(website["url"])
        page_title, records = split_page(
            website["source_id"],
            website["url"],
            html,
            retrieved_at,
        )
        output_path = ROOT / website["filename"]
        write_markdown(output_path, page_title, retrieved_at, records)
        all_records.extend(records)
        print(f"{website['source_id']}: {len(records)} sections -> {output_path}")

    write_jsonl(JSONL_PATH, all_records)
    print(f"Wrote {len(all_records)} records to {JSONL_PATH}")


if __name__ == "__main__":
    main()
