from __future__ import annotations

import csv
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PRISMA = ROOT / "prisma"

LLM_TERMS = (
    "large language model",
    "llm",
    "gpt",
    "language agent",
    "agentic ai",
    "multi agent",
)
FINANCE_TERMS = (
    "trading",
    "trade",
    "stock",
    "equity",
    "portfolio",
    "investment",
    "financial",
    "finance",
    "alpha mining",
    "quantitative",
    "market simulation",
    "cryptocurrency",
)


def normalize(text: str) -> str:
    text = re.sub(r"[^a-z0-9]+", " ", (text or "").lower())
    return " ".join(text.split())


def abstract_text(inverted: dict | None) -> str:
    if not inverted:
        return ""
    positioned = []
    for token, positions in inverted.items():
        positioned.extend((position, token) for position in positions)
    return " ".join(token for _, token in sorted(positioned))


def main() -> None:
    pages = json.loads((PRISMA / "openalex_raw.json").read_text(encoding="utf-8"))
    records: dict[str, dict] = {}
    for page in pages:
        for item in page["results"]:
            title = item.get("title") or ""
            doi = (item.get("doi") or "").lower().replace("https://doi.org/", "")
            key = doi or normalize(title)
            abstract = abstract_text(item.get("abstract_inverted_index"))
            text = normalize(title + " " + abstract)
            llm_hit = any(term in text for term in LLM_TERMS)
            finance_hit = any(term in text for term in FINANCE_TERMS)
            if key not in records:
                source = ((item.get("primary_location") or {}).get("source") or {}).get("display_name") or "OpenAlex-indexed source"
                records[key] = {
                    "record_id": item.get("id", ""),
                    "doi": doi,
                    "title": title,
                    "year": item.get("publication_year", ""),
                    "source": source,
                    "llm_term_present": "yes" if llm_hit else "no",
                    "finance_term_present": "yes" if finance_hit else "no",
                    "title_abstract_decision": "retrieve" if llm_hit and finance_hit else "exclude",
                    "title_abstract_exclusion_reason": "" if llm_hit and finance_hit else (
                        "no LLM/agent concept" if not llm_hit else "no finance/trading concept"
                    ),
                }
            else:
                if llm_hit and finance_hit:
                    records[key]["llm_term_present"] = "yes"
                    records[key]["finance_term_present"] = "yes"
                    records[key]["title_abstract_decision"] = "retrieve"
                    records[key]["title_abstract_exclusion_reason"] = ""

    rows = sorted(records.values(), key=lambda row: normalize(row["title"]))
    with (PRISMA / "title_abstract_screening.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "deduplicated_records_screened": len(rows),
        "records_excluded_by_prespecified_title_abstract_rule": sum(r["title_abstract_decision"] == "exclude" for r in rows),
        "reports_sought_for_retrieval": sum(r["title_abstract_decision"] == "retrieve" for r in rows),
    }
    (PRISMA / "screening_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
