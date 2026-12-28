"""Shape crawler records and save them into Qdrant collections."""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path
from typing import Any

SRC_DIR = Path(__file__).resolve().parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from qdrant_client.http import models
from sentence_transformers import SentenceTransformer

from qdrant.ensure_collections import (
    DOCUMENT_COLLECTION,
    EMBEDDING_MODEL,
    PRICE_COLLECTION,
    ensure_collections,
    get_client,
)

POINT_NAMESPACE = uuid.UUID("6ba7b811-9dad-11d1-80b4-00c04fd430c8")
_model: SentenceTransformer | None = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL)
    return _model


def point_id(collection: str, key: str) -> str:
    return str(uuid.uuid5(POINT_NAMESPACE, f"{collection}:{key}"))


def embed_texts(texts: list[str]) -> list[list[float]]:
    vectors = get_model().encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return [vector.tolist() for vector in vectors]


def price_text(record: dict[str, Any]) -> str:
    return (
        f"{record['website']} {record['market']} {record['item_name']} "
        f"{record['price_raw']} {record['retrieved_date']} {record['retrieved_time']}"
    )


def document_text(record: dict[str, Any]) -> str:
    return f"{record['title']}\n{record['text']}"


def shape_price_payload(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "run_id": record["run_id"],
        "website": record["website"],
        "source_id": record["source_id"],
        "source_uri": record["source_uri"],
        "page_title": record.get("page_title"),
        "market": record["market"],
        "item_name": record["item_name"],
        "price_raw": record["price_raw"],
        "price_value": record.get("price_value"),
        "change_raw": record.get("change_raw"),
        "low_raw": record.get("low_raw"),
        "high_raw": record.get("high_raw"),
        "source_time": record.get("source_time"),
        "unit": record.get("unit"),
        "retrieved_at": record["retrieved_at"],
        "retrieved_date": record["retrieved_date"],
        "retrieved_time": record["retrieved_time"],
        "content_hash": record["content_hash"],
        "parse_status": record["parse_status"],
        "embedding_model": EMBEDDING_MODEL,
    }


def shape_document_payload(record: dict[str, Any]) -> dict[str, Any]:
    payload = {
        "run_id": record["run_id"],
        "website": record["website"],
        "source_id": record["source_id"],
        "source_uri": record["source_uri"],
        "page_title": record.get("page_title"),
        "title": record["title"],
        "text": record["text"],
        "content_kind": record["content_kind"],
        "retrieved_at": record["retrieved_at"],
        "retrieved_date": record["retrieved_date"],
        "retrieved_time": record["retrieved_time"],
        "content_hash": record["content_hash"],
        "embedding_model": EMBEDDING_MODEL,
    }
    if record.get("item_url"):
        payload["item_url"] = record["item_url"]
    return payload


def upsert_records(
    collection: str,
    records: list[dict[str, Any]],
    *,
    text_fn,
    payload_fn,
    key_fn,
) -> int:
    if not records:
        return 0

    vectors = embed_texts([text_fn(record) for record in records])
    points = [
        models.PointStruct(
            id=point_id(collection, key_fn(record)),
            vector=vector,
            payload=payload_fn(record),
        )
        for record, vector in zip(records, vectors, strict=True)
    ]
    get_client().upsert(collection_name=collection, points=points)
    return len(points)


def store_crawl(price_quotes: list[dict[str, Any]], documents: list[dict[str, Any]]) -> dict[str, int]:
    ensure_collections()
    stored_prices = upsert_records(
        PRICE_COLLECTION,
        price_quotes,
        text_fn=price_text,
        payload_fn=shape_price_payload,
        key_fn=lambda record: (
            f"{record['run_id']}:{record['source_id']}:{record['market']}:{record['item_name']}"
        ),
    )
    stored_documents = upsert_records(
        DOCUMENT_COLLECTION,
        documents,
        text_fn=document_text,
        payload_fn=shape_document_payload,
        key_fn=lambda record: (
            record.get("item_url")
            or f"{record['source_id']}:{record['content_hash']}"
        ),
    )
    return {
        "price_quotes": stored_prices,
        "documents": stored_documents,
    }
