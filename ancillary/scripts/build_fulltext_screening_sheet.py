from __future__ import annotations

import csv
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "prisma" / "openalex_deduplicated_records.csv"
OUTPUT = ROOT / "prisma" / "fulltext_screening_sheet.csv"
CUTOFF = "2026-05-30"

LLM = ("large language model", "llm", "gpt", "agentic", "agent")
TRADE = (
    "trading", "trader", "backtest", "portfolio", "alpha mining",
    "financial decision", "market simulation", "stock return",
    "stock price", "stock prediction",
)


def normalized_title(value: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", value.lower()).split())


def main() -> None:
    rows = list(csv.DictReader(SOURCE.open(encoding="utf-8")))
    selected = {}
    for row in rows:
        title = row["title"].lower()
        if row["publication_date"] > CUTOFF:
            continue
        if not any(term in title for term in LLM) or not any(term in title for term in TRADE):
            continue
        key = normalized_title(row["title"])
        existing = selected.get(key)
        if existing is None or (not existing["doi"] and row["doi"]):
            selected[key] = row

    output_rows = []
    for index, row in enumerate(sorted(selected.values(), key=lambda item: normalized_title(item["title"])), 1):
        output_rows.append({
            "screen_id": f"FT{index:03d}",
            "title": row["title"],
            "authors": row["authors"],
            "year": row["year"],
            "doi": row["doi"],
            "source": row["source"],
            "record_id": row["record_id"],
            "is_oa": row.get("is_oa", ""),
            "landing_page_url": row.get("landing_page_url", ""),
            "pdf_url": row.get("pdf_url", ""),
            "full_text_retrieved": "",
            "eligibility_decision": "",
            "exclusion_reason": "",
            "primary_audit_code": "",
            "reviewer_1": "",
            "reviewer_2": "",
            "consensus_note": "",
        })
    with OUTPUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(output_rows[0]))
        writer.writeheader()
        writer.writerows(output_rows)
    print(f"Wrote {len(output_rows)} deduplicated full-text candidates to {OUTPUT}")


if __name__ == "__main__":
    main()
