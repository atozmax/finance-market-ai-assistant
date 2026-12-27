"""Minimal read-only check against the local Divar MCP server.

Start the server first:
    cd divar-mcp && node dist/index.js --http

Then run:
    uv run python scripts/check_divar_mcp.py
"""

from __future__ import annotations

import asyncio
from datetime import datetime
import json
import csv
import os
import sys
from pathlib import Path
from typing import Any

from mcp import Client
from mcp.types import TextContent

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.utils.times import get_now_timestamp_string

MCP_URL = os.environ.get("DIVAR_MCP_URL", "http://127.0.0.1:3001/mcp")
EVIDENCE_FILE = ROOT / "reports" / "working_evidence.json"
CSV_FILE = ROOT / "reports" / "working_evidence.csv"
CSV_FIELDS = [
    "checked_at",
    "mcp_url",
    "server_name",
    "server_version",
    "reachable",
    "tool_names",
    "tool_name",
    "arguments",
    "is_error",
    "result_type",
]


def tool_text(result: Any) -> str:
    chunks: list[str] = []
    for block in result.content:
        if isinstance(block, TextContent):
            chunks.append(block.text)
    return "\n".join(chunks)


def preview(text: str, limit: int = 1200) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    return text[:limit] + "\n... [truncated]"


def to_jsonable(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    return value


def csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def write_evidence_csv(evidence: dict[str, Any]) -> None:
    server_info = evidence.get("server_info") or {}
    tool_names = evidence.get("tool_names") or []
    checked_at = evidence.get("latetst_called_timestamp", "")
    rows = evidence.get("tool_calls") or [{}]

    with CSV_FILE.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for call in rows:
            writer.writerow(
                {
                    "checked_at": checked_at,
                    "mcp_url": MCP_URL,
                    "server_name": csv_cell(server_info.get("name")),
                    "server_version": csv_cell(server_info.get("version")),
                    "reachable": "true" if server_info else "false",
                    "tool_names": csv_cell(tool_names),
                    "tool_name": csv_cell(call.get("tool_name")),
                    "arguments": csv_cell(call.get("arguments")),
                    "is_error": csv_cell(call.get("is_error")),
                    "result_type": csv_cell(call.get("result_type")),
                }
            )


def record_tool_call(tool_name: str, arguments: dict[str, Any], result: Any) -> dict[str, Any]:
    payload = tool_text(result)
    try:
        parsed = json.loads(payload)
    except json.JSONDecodeError:
        parsed = payload

    return {
        "tool_name": tool_name,
        "arguments": arguments,
        "is_error": result.is_error,
        "result_type": result.result_type,
        "structured_content": to_jsonable(result.structured_content),
        "tool_call_result": parsed,
    }


async def main() -> None:
    print(f"Connecting to {MCP_URL}")
    working_evidence: dict[str, Any] = {
        "server_info": None,
        "tool_names": None,
        "tool_calls": [],
    }

    async with Client(MCP_URL) as client:
        print("Connected.")
        print("Server:", client.server_info)
        working_evidence["server_info"] = to_jsonable(client.server_info)

        tools = await client.list_tools()
        tool_names = [tool.name for tool in tools.tools]
        print("Tools:", ", ".join(tool_names))
        working_evidence["tool_names"] = tool_names

        suggest_args = {"query": "دستبند طلا", "city": "tehran"}
        suggest = await client.call_tool("divar_suggest", suggest_args)
        working_evidence["tool_calls"].append(
            record_tool_call("divar_suggest", suggest_args, suggest)
        )

        print("\n=== divar_suggest ===")
        print("is_error:", suggest.is_error)
        print(preview(tool_text(suggest)))

        search_args = {
            "query": "دستبند طلا",
            "city": "tehran",
            "category": "jewelry",
            "max_price_toman": 50_000_000,
            "limit": 3,
        }
        search = await client.call_tool("search_ads", search_args)
        working_evidence["tool_calls"].append(
            record_tool_call("search_ads", search_args, search)
        )

        print("\n=== search_ads ===")
        print("is_error:", search.is_error)
        payload = tool_text(search)
        print(preview(payload, limit=2000))

        try:
            parsed = json.loads(payload)
        except json.JSONDecodeError:
            parsed = None

        if isinstance(parsed, dict):
            ads = parsed.get("ads") or parsed.get("results") or parsed.get("items") or []
            print(f"\nReturned cards: {len(ads) if isinstance(ads, list) else 'unknown'}")
            if isinstance(ads, list):
                for ad in ads[:3]:
                    if not isinstance(ad, dict):
                        continue
                    print(
                        "-",
                        ad.get("title"),
                        "| asking_price_toman=",
                        ad.get("price_toman"),
                        "|",
                        ad.get("url"),
                    )

    EVIDENCE_FILE.parent.mkdir(parents=True, exist_ok=True)
    working_evidence["latetst_called_timestamp"] = get_now_timestamp_string()

    with EVIDENCE_FILE.open("w", encoding="utf-8") as f:
        json.dump(working_evidence, f, ensure_ascii=False, indent=2)

    write_evidence_csv(working_evidence)

    print(f"\nWrote evidence to {EVIDENCE_FILE}")
    print(f"Wrote CSV evidence to {CSV_FILE}")

if __name__ == "__main__":
    asyncio.run(main())
