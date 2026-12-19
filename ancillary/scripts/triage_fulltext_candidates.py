from __future__ import annotations

import csv
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PRISMA = ROOT / "prisma"


def norm(value: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).split())


def abstract_text(inverted: dict | None) -> str:
    if not inverted:
        return ""
    positioned = []
    for token, positions in inverted.items():
        positioned.extend((position, token) for position in positions)
    return " ".join(token for _, token in sorted(positioned))


def preliminary_decision(title: str, abstract: str) -> tuple[str, str]:
    t = norm(title)
    text = norm(title + " " + abstract)
    if any(term in t for term in ("survey", "review", "research agenda", "recent history", "introduction to")):
        return "exclude_title_abstract", "secondary review or perspective; retained only for background searching"
    if any(term in text for term in (
        "energy trading", "electricity carbon", "smart grid", "network slice",
        "loan trading platform", "motion picture", "data marketplace",
    )):
        return "exclude_title_abstract", "non-security or non-investment trading context"
    if any(term in t for term in (
        "education", "accessibility in capital markets", "governing the black box",
        "architecture risk controls", "financial advisories",
    )):
        return "exclude_title_abstract", "conceptual, educational, or advisory study without a trade-evaluation claim"
    empirical = any(term in text for term in (
        "backtest", "backtesting", "simulation", "simulated", "benchmark",
        "portfolio return", "sharpe", "drawdown", "transaction cost",
        "trading performance", "stock return", "market data", "alpha factor",
        "profit", "cumulative return", "real time trading",
    ))
    if empirical:
        return "seek_full_text", "empirical trade-relevant claim indicated in title or abstract"
    return "manual_title_abstract_review", "trade relevance present but empirical evaluation is unclear from metadata"


def main() -> None:
    pages = json.loads((PRISMA / "openalex_raw.json").read_text(encoding="utf-8"))
    abstracts = {}
    for page in pages:
        for item in page["results"]:
            title = item.get("title") or ""
            abstracts[norm(title)] = abstract_text(item.get("abstract_inverted_index"))

    rows = list(csv.DictReader((PRISMA / "fulltext_screening_sheet.csv").open(encoding="utf-8")))
    out = []
    for row in rows:
        abstract = abstracts.get(norm(row["title"]), "")
        decision, reason = preliminary_decision(row["title"], abstract)
        out.append({
            **row,
            "abstract_available": "yes" if abstract else "no",
            "abstract_excerpt": abstract[:800],
            "preliminary_decision": decision,
            "preliminary_reason": reason,
        })
    with (PRISMA / "fulltext_screening_triage.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(out[0]))
        writer.writeheader()
        writer.writerows(out)
    counts = {}
    for row in out:
        counts[row["preliminary_decision"]] = counts.get(row["preliminary_decision"], 0) + 1
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
