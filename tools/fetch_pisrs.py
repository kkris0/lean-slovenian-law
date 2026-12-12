#!/usr/bin/env python3
"""Client for the official PISRS API (https://pisrs.si/extapi).

Once Služba Vlade RS za zakonodajo (SVZ) approves your `/api-access/request-access`
request and emails your token, export it and run:

    export PISRS_API_TOKEN="your-token-here"
    python3 tools/fetch_pisrs.py --limit 25

Flags:
    --inspect-spec   Print available paths from PISRS OpenAPI spec and exit.
    --limit N        Fetch at most N consolidated acts (NPB) for quick pilots.
    --delay SEC      Polite pause between requests (default: 0.25s).
    --out PATH       Output corpus JSON path (default: data/raw/corpus.json).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional


ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://pisrs.si/extapi"


def api_get(path: str, token: str, params: Optional[Dict[str, Any]] = None) -> Any:
    url = f"{BASE_URL}{path}"
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "X-API-Key": token,
            "Authorization": f"Bearer {token}",
            "User-Agent": "lean-slovenian-law/0.1 (+https://github.com/lean-slovenian-law)",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            ctype = resp.headers.get("Content-Type", "")
            if "json" in ctype or raw.lstrip().startswith(("{", "[")):
                return json.loads(raw)
            return raw
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"HTTP {e.code} on {url}: {body}") from e


def fetch_npb_list(token: str, limit: Optional[int], delay: float) -> List[Dict[str, Any]]:
    """Fetch paginated list of consolidated acts (NPB) from PISRS."""
    items: List[Dict[str, Any]] = []
    page = 1
    page_size = 100
    while True:
        payload = api_get("/npb", token, {"page": page, "pageSize": page_size})
        batch = payload.get("data") if isinstance(payload, dict) else payload
        if not batch:
            break
        items.extend(batch)
        if limit is not None and len(items) >= limit:
            return items[:limit]
        if len(batch) < page_size:
            break
        page += 1
        time.sleep(delay)
    return items


def fetch_text(token: str, element_id: str, cache_dir: Path, delay: float) -> str:
    cache_file = cache_dir / f"{element_id}.txt"
    if cache_file.exists():
        return cache_file.read_text(encoding="utf-8")
    payload = api_get(f"/besedilo/{urllib.parse.quote(str(element_id))}", token)
    if isinstance(payload, dict):
        content = (
            payload.get("besedilo")
            or payload.get("content")
            or payload.get("html")
            or json.dumps(payload, ensure_ascii=False)
        )
    else:
        content = str(payload)
    cache_file.write_text(content, encoding="utf-8")
    time.sleep(delay)
    return content


def main() -> None:
    parser = argparse.ArgumentParser(description="Download Slovenian consolidated acts (NPB) from PISRS API.")
    parser.add_argument("--token", default=os.environ.get("PISRS_API_TOKEN", ""), help="PISRS API token.")
    parser.add_argument("--inspect-spec", action="store_true", help="Fetch and list OpenAPI paths.")
    parser.add_argument("--limit", type=int, default=None, help="Max number of NPBs to download.")
    parser.add_argument("--delay", type=float, default=0.25, help="Seconds to wait between API calls.")
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "raw" / "corpus.json")
    args = parser.parse_args()

    if args.inspect_spec:
        spec = api_get("/v3/api-docs", args.token)
        paths = sorted(spec.get("paths", {}).keys()) if isinstance(spec, dict) else []
        for p in paths:
            print(p)
        return

    if not args.token:
        sys.exit("Error: set PISRS_API_TOKEN environment variable or pass --token.")

    raw_dir = ROOT / "data" / "raw"
    cache_dir = raw_dir / "besedila"
    cache_dir.mkdir(parents=True, exist_ok=True)

    print("Fetching NPB catalog from PISRS...")
    catalog = fetch_npb_list(args.token, args.limit, args.delay)
    print(f"Found {len(catalog)} NPB records.")

    corpus: List[Dict[str, Any]] = []
    for i, rec in enumerate(catalog, start=1):
        elem_id = str(rec.get("idZbirkaElement") or rec.get("id") or "")
        if not elem_id:
            continue
        sop = str(rec.get("sop") or elem_id)
        acronym = str(rec.get("kratica") or rec.get("acronym") or "")
        title = str(rec.get("naslov") or rec.get("title") or sop)
        try:
            content = fetch_text(args.token, elem_id, cache_dir, args.delay)
        except Exception as exc:
            print(f"[{i}/{len(catalog)}] WARN skipping {sop}: {exc}", file=sys.stderr)
            continue
        corpus.append({"sop": sop, "acronym": acronym, "title": title, "content": content})
        if i % 25 == 0 or i == len(catalog):
            print(f"[{i}/{len(catalog)}] cached {sop} ({acronym or title[:40]})")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(corpus, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(corpus)} acts to {args.out}")


if __name__ == "__main__":
    main()
