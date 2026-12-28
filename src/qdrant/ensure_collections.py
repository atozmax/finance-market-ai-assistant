"""Create Qdrant collections if they do not already exist.

Run:
    uv run python src/qdrant/ensure_collections.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from qdrant_client import QdrantClient
from qdrant_client.http import models

QDRANT_URL = os.environ.get("QDRANT_URL", "http://127.0.0.1:6333")
PRICE_COLLECTION = os.environ.get("QDRANT_PRICE_COLLECTION", "price_quotes")
DOCUMENT_COLLECTION = os.environ.get("QDRANT_DOCUMENT_COLLECTION", "documents")
EMBEDDING_MODEL = os.environ.get(
    "EMBEDDING_MODEL", "intfloat/multilingual-e5-small"
)
MODEL_DIMS = {
    "intfloat/multilingual-e5-small": 384,
    "intfloat/multilingual-e5-base": 768,
    "intfloat/multilingual-e5-large": 1024,
    "BAAI/bge-m3": 1024,
}

PRICE_INDEXES = {
    "retrieved_date": models.PayloadSchemaType.KEYWORD,
    "retrieved_time": models.PayloadSchemaType.KEYWORD,
    "retrieved_at": models.PayloadSchemaType.DATETIME,
    "website": models.PayloadSchemaType.KEYWORD,
    "source_id": models.PayloadSchemaType.KEYWORD,
    "item_name": models.PayloadSchemaType.KEYWORD,
    "run_id": models.PayloadSchemaType.KEYWORD,
}
DOCUMENT_INDEXES = {
    "retrieved_date": models.PayloadSchemaType.KEYWORD,
    "retrieved_time": models.PayloadSchemaType.KEYWORD,
    "retrieved_at": models.PayloadSchemaType.DATETIME,
    "website": models.PayloadSchemaType.KEYWORD,
    "source_id": models.PayloadSchemaType.KEYWORD,
    "content_kind": models.PayloadSchemaType.KEYWORD,
    "run_id": models.PayloadSchemaType.KEYWORD,
}


def get_client() -> QdrantClient:
    return QdrantClient(url=QDRANT_URL, timeout=30)


def vector_size() -> int:
    if EMBEDDING_MODEL in MODEL_DIMS:
        return MODEL_DIMS[EMBEDDING_MODEL]
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(EMBEDDING_MODEL)
    return int(model.get_sentence_embedding_dimension())


def collection_exists(client: QdrantClient, name: str) -> bool:
    return name in {collection.name for collection in client.get_collections().collections}


def ensure_collection(
    client: QdrantClient,
    name: str,
    indexes: dict[str, models.PayloadSchemaType],
    size: int,
) -> str:
    if collection_exists(client, name):
        status = "exists"
    else:
        client.create_collection(
            collection_name=name,
            vectors_config=models.VectorParams(
                size=size,
                distance=models.Distance.COSINE,
            ),
        )
        status = "created"

    for field_name, schema in indexes.items():
        client.create_payload_index(
            collection_name=name,
            field_name=field_name,
            field_schema=schema,
        )
    return status


def ensure_collections() -> dict[str, str]:
    client = get_client()
    size = vector_size()
    return {
        PRICE_COLLECTION: ensure_collection(
            client, PRICE_COLLECTION, PRICE_INDEXES, size
        ),
        DOCUMENT_COLLECTION: ensure_collection(
            client, DOCUMENT_COLLECTION, DOCUMENT_INDEXES, size
        ),
    }


def main() -> None:
    result = ensure_collections()
    for name, status in result.items():
        print(f"{name}: {status}")


if __name__ == "__main__":
    main()
