from __future__ import annotations

import csv
import json
import ssl
import time
import urllib.parse
import urllib.request
from pathlib import Path

import certifi


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "prisma"
OUT.mkdir(parents=True, exist_ok=True)

QUERIES = [
    '"large language model" trading',
    '"LLM" "trading agent"',
    '"multi-agent" trading LLM',
    '"agentic AI" trading',
    '"large language model" portfolio management',
    '"large language model" alpha mining',
    '"financial LLM" backtest',
    '"large language model" quantitative trading',
]


def get_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "prisma-review-audit/1.0 (mailto:baichuanl@smu.edu)"})
    context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(request, timeout=60, context=context) as response:
        return json.load(response)


def normalize(text: str) -> str:
    return " ".join((text or "").lower().replace("-", " ").split())


def main() -> None:
    records: dict[str, dict] = {}
    raw_pages = []
    for query in QUERIES:
        params = {
            "search": query,
            "filter": "from_publication_date:2023-01-01,to_publication_date:2026-10-04",
            "per-page": 100,
            "select": "id,doi,title,publication_year,publication_date,type,primary_location,best_oa_location,open_access,authorships,abstract_inverted_index",
        }
        url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
        payload = get_json(url)
        raw_pages.append({"query": query, "meta": payload.get("meta", {}), "results": payload.get("results", [])})
        for item in payload.get("results", []):
            title = item.get("title") or ""
            doi = (item.get("doi") or "").lower().replace("https://doi.org/", "")
            key = doi or normalize(title)
            source = ((item.get("primary_location") or {}).get("source") or {}).get("display_name") or "OpenAlex-indexed source"
            oa_location = item.get("best_oa_location") or {}
            authors = [a.get("author", {}).get("display_name", "") for a in item.get("authorships", [])]
            if key not in records:
                records[key] = {
                    "record_id": item.get("id", ""),
                    "doi": doi,
                    "title": title,
                    "authors": "; ".join(a for a in authors if a),
                    "year": item.get("publication_year", ""),
                    "publication_date": item.get("publication_date", ""),
                    "type": item.get("type", ""),
                    "source": source,
                    "is_oa": "yes" if (item.get("open_access") or {}).get("is_oa") else "no",
                    "landing_page_url": oa_location.get("landing_page_url") or "",
                    "pdf_url": oa_location.get("pdf_url") or "",
                    "queries": set(),
                }
            records[key]["queries"].add(query)
        time.sleep(0.15)

    rows = []
    for record in records.values():
        record["queries"] = " | ".join(sorted(record["queries"]))
        rows.append(record)
    rows.sort(key=lambda r: (str(r["publication_date"]), normalize(r["title"])))

    with (OUT / "openalex_raw.json").open("w", encoding="utf-8") as stream:
        json.dump(raw_pages, stream, ensure_ascii=False, indent=2)
    with (OUT / "openalex_deduplicated_records.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]) if rows else ["record_id"])
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "search_date": "2026-10-04",
        "database": "OpenAlex",
        "queries": QUERIES,
        "query_return_counts": {page["query"]: page["meta"].get("count", 0) for page in raw_pages},
        "records_retrieved_within_first_100_per_query": sum(len(page["results"]) for page in raw_pages),
        "unique_records_after_deduplication": len(rows),
    }
    with (OUT / "openalex_search_summary.json").open("w", encoding="utf-8") as stream:
        json.dump(summary, stream, ensure_ascii=False, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
