from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PRISMA = ROOT / "prisma"


def rows(name: str) -> list[dict[str, str]]:
    return list(csv.DictReader((PRISMA / name).open(encoding="utf-8")))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    search = json.loads((PRISMA / "openalex_search_summary.json").read_text(encoding="utf-8"))
    flow = json.loads((PRISMA / "prisma_flow_summary.json").read_text(encoding="utf-8"))
    screened = rows("title_abstract_screening.csv")
    triage = rows("fulltext_screening_triage.csv")
    retrieval = rows("fulltext_retrieval_log.csv")
    recovery = rows("fulltext_recovery_log.csv")
    scan = rows("fulltext_evidence_scan.csv")
    matrix = rows("expanded_evidence_matrix_provisional.csv")
    packet_1 = rows("reviewer_1_blind_validation.csv")
    packet_2 = rows("reviewer_2_blind_validation.csv")

    require(search["records_retrieved_within_first_100_per_query"] == 796, "Unexpected archived-query count")
    require(search["unique_records_after_deduplication"] == 687, "Unexpected deduplicated count")
    require(len(screened) == 687, "Screening ledger must contain 687 records")
    reasons = Counter(r["title_abstract_exclusion_reason"] for r in screened)
    require(reasons["no finance/trading concept"] == 280, "Finance/trading exclusion count changed")
    require(reasons["no LLM/agent concept"] == 28, "LLM/agent exclusion count changed")
    triage_decisions = Counter(r["preliminary_decision"] for r in triage)
    require(len(triage) == 119, "Strict title-level candidate count changed")
    require(triage_decisions["exclude_title_abstract"] == 18, "Metadata/abstract exclusion count changed")
    require(687 - 308 - 260 - 18 == 101, "Cascading screen arithmetic does not yield 101")

    direct_downloads = sum(r["status"] == "downloaded" for r in retrieval)
    recovered = sum(r["status"] == "recovered" for r in recovery)
    unretrieved = sum(r["status"] == "failed" for r in recovery)
    require(direct_downloads + recovered == 59, "Recovered full-text count changed")
    require(unretrieved == 42, "Unretrieved report count changed")
    priorities = Counter(r["machine_priority"] for r in scan)
    require(priorities["full_text_eligibility_review"] == 53, "Provisional inclusion count changed")
    require(priorities["manual_review_low_signal"] == 6, "Low-signal count changed")
    require(len(matrix) == 53, "Provisional matrix must contain 53 studies")
    require(len(packet_1) == len(packet_2) == 371, "Each validation packet must contain 371 field decisions")
    require(
        {(r["screen_id"], r["field"]) for r in packet_1}
        == {(r["screen_id"], r["field"]) for r in packet_2},
        "Validation packet keys differ",
    )

    require(flow["search"]["deduplicated_records_screened"] == len(screened), "Flow JSON screening count mismatch")
    require(flow["cascading_title_abstract_screening"]["reports_sought_for_retrieval"] == 101, "Flow JSON retrieval count mismatch")
    require(flow["retrieval_and_full_text"]["full_text_reports_assessed"] == len(scan), "Flow JSON full-text count mismatch")
    require(flow["retrieval_and_full_text"]["provisionally_eligible_for_evidence_charting"] == len(matrix), "Flow JSON matrix count mismatch")
    print("PRISMA artifact validation passed: 796 -> 687 -> 101 -> 59 -> 53; 371 decisions per reviewer.")


if __name__ == "__main__":
    main()
