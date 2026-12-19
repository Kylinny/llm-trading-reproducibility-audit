from __future__ import annotations

import csv
import re
from pathlib import Path

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
PRISMA = ROOT / "prisma"
PDF_DIR = PRISMA / "fulltexts"
TEXT_DIR = PRISMA / "fulltext_text"
TEXT_DIR.mkdir(parents=True, exist_ok=True)

PATTERNS = {
    "empirical_evaluation": r"backtest|back-test|simulation|experiment|empirical|benchmark",
    "trading_outcome": r"sharpe|sortino|drawdown|cumulative return|annualized return|profit|portfolio value",
    "execution_semantics": r"next[- ]day|next[- ]open|next[- ]close|same[- ]day|same[- ]close|execution time|order execution|fill price",
    "cost_or_turnover": r"transaction cost|trading cost|commission|slippage|bid[- ]ask|turnover",
    "temporal_split": r"train(?:ing)? (?:period|set|window)|test(?:ing)? (?:period|set|window)|validation (?:period|set|window)|out[- ]of[- ]sample|walk[- ]forward",
    "artifact_release": r"github|source code|code is available|dataset is available|data availability",
}


def main() -> None:
    retrieval = list(csv.DictReader((PRISMA / "fulltext_retrieval_log.csv").open(encoding="utf-8")))
    recovery_path = PRISMA / "fulltext_recovery_log.csv"
    if recovery_path.exists():
        retrieval.extend(
            row for row in csv.DictReader(recovery_path.open(encoding="utf-8"))
            if row["status"] == "recovered"
        )
    rows = []
    for item in retrieval:
        if item["status"] == "failed":
            continue
        pdf_path = PDF_DIR / item["local_file"]
        text_path = TEXT_DIR / (pdf_path.stem + ".txt")
        try:
            reader = PdfReader(str(pdf_path))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
            text_path.write_text(text, encoding="utf-8")
            extraction_ok = bool(text)
        except Exception:
            text = ""
            extraction_ok = False
        normalized = re.sub(r"\s+", " ", text.lower())
        flags = {name: "yes" if re.search(pattern, normalized) else "no" for name, pattern in PATTERNS.items()}
        likely_primary = (
            flags["empirical_evaluation"] == "yes"
            and flags["trading_outcome"] == "yes"
            and len(text) >= 5000
        )
        rows.append({
            "screen_id": item["screen_id"],
            "title": item["title"],
            "pages_text_chars": len(text),
            "text_extraction_status": "ok" if extraction_ok else "failed",
            **flags,
            "machine_priority": "full_text_eligibility_review" if likely_primary else "manual_review_low_signal",
        })
    with (PRISMA / "fulltext_evidence_scan.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Scanned {len(rows)} full texts; {sum(r['machine_priority'] == 'full_text_eligibility_review' for r in rows)} prioritized for eligibility review")


if __name__ == "__main__":
    main()
