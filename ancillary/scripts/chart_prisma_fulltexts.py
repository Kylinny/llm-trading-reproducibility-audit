from __future__ import annotations

import csv
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PRISMA = ROOT / "prisma"
TEXT_DIR = PRISMA / "fulltext_text"

RULES = {
    "split_pit": {
        "Y": r"point[- ]in[- ]time|walk[- ]forward|rolling[- ]window|out[- ]of[- ]sample|training period.{0,120}test(?:ing)? period",
        "P": r"train(?:ing)? (?:set|data|window|period)|validation (?:set|window|period)|test(?:ing)? (?:set|data|window|period)|data split",
    },
    "held_out": {
        "Y": r"held[- ]out|out[- ]of[- ]sample|unseen test|test set|testing period",
        "P": r"evaluation period|validation set|train.{0,80}test",
    },
    "costs": {
        "Y": r"(?:transaction|trading) cost.{0,80}(?:bps|basis point|%|percent)|(?:commission|slippage|bid[- ]ask spread).{0,80}(?:bps|basis point|%|percent)",
        "P": r"transaction cost|trading cost|commission|slippage|bid[- ]ask|turnover",
    },
    "execution": {
        "Y": r"next[- ]day|next[- ]open|next[- ]close|same[- ]close|market open|order fill|fill price|execution price|limit order|market order",
        "P": r"execute(?:d|s|ing)? trade|order execution|execution timing|trading day|rebalance",
    },
    "universe": {
        "Y": r"(?:asset|stock|equity|cryptocurrency|portfolio) universe.{0,140}(?:consist|include|select|compris|constituent)|(?:s&p 500|nasdaq 100|dow jones|djia).{0,100}(?:constituent|universe|stock)|(?:we select|we include|we use).{0,100}(?:stocks|equities|assets|cryptocurrencies)",
        "P": r"asset universe|stock universe|equity universe|investment universe|portfolio consist|selected stocks|selected assets|constituents",
    },
    "architecture": {
        "Y": r"(?:system|agent|framework|architecture) (?:consists|comprises|contains|includes|is composed)|multi[- ]agent architecture|workflow.{0,120}(?:agent|module|component)|(?:agent|module|component).{0,120}(?:agent|module|component)",
        "P": r"architecture|framework|workflow|multi[- ]agent|single[- ]agent|agent role|system design",
    },
    "artifacts": {
        "Y": r"github\.com|source code (?:is )?available|code (?:is )?available at|data and code (?:are )?available",
        "P": r"data (?:is )?available|dataset (?:is )?available|supplementary material|appendix",
    },
}


def snippet(text: str, pattern: str, radius: int = 180) -> str:
    match = re.search(pattern, text, flags=re.I | re.S)
    if not match:
        return ""
    start = max(0, match.start() - radius)
    end = min(len(text), match.end() + radius)
    value = re.sub(r"\s+", " ", text[start:end]).strip()
    return "".join(char for char in value if char == "\t" or ord(char) >= 32)


def code_field(text: str, rules: dict[str, str]) -> tuple[str, str]:
    strong = snippet(text, rules["Y"])
    if strong:
        return "Y_provisional", strong
    partial = snippet(text, rules["P"])
    if partial:
        return "P_provisional", partial
    return "NR_provisional", "No matching passage recovered by the machine-assisted charting rule."


def main() -> None:
    scan = list(csv.DictReader((PRISMA / "fulltext_evidence_scan.csv").open(encoding="utf-8")))
    retrieval = {row["screen_id"]: row for row in csv.DictReader((PRISMA / "fulltext_retrieval_log.csv").open(encoding="utf-8")) if row["status"] != "failed"}
    recovery_path = PRISMA / "fulltext_recovery_log.csv"
    if recovery_path.exists():
        retrieval.update({row["screen_id"]: row for row in csv.DictReader(recovery_path.open(encoding="utf-8")) if row["status"] == "recovered"})
    rows = []
    for item in scan:
        if item["machine_priority"] != "full_text_eligibility_review":
            continue
        pdf_file = retrieval[item["screen_id"]]["local_file"]
        text = (TEXT_DIR / (Path(pdf_file).stem + ".txt")).read_text(encoding="utf-8", errors="ignore")
        row = {"screen_id": item["screen_id"], "title": item["title"], "eligibility": "include_provisional"}
        for field, rules in RULES.items():
            code, evidence = code_field(text, rules)
            row[field] = code
            row[field + "_evidence"] = evidence
        row.update({"reviewer_1": "", "reviewer_2": "", "consensus_complete": "no", "consensus_notes": ""})
        rows.append(row)
    with (PRISMA / "expanded_evidence_matrix_provisional.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} provisional study-level rows with evidence snippets")


if __name__ == "__main__":
    main()
