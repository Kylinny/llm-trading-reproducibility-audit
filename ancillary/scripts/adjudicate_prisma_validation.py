from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PRISMA = ROOT / "prisma"
CODE_COLUMN = "reviewer_code_Y_P_NR_NA"
VALID_CODES = {"Y", "P", "NR", "N/A"}


def load_packet(path: Path) -> dict[tuple[str, str], dict[str, str]]:
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    indexed: dict[tuple[str, str], dict[str, str]] = {}
    for row_number, row in enumerate(rows, start=2):
        key = (row["screen_id"].strip(), row["field"].strip())
        code = row[CODE_COLUMN].strip().upper().replace("NA", "N/A")
        if not code:
            raise ValueError(f"{path.name}:{row_number} has a blank reviewer code")
        if code not in VALID_CODES:
            raise ValueError(f"{path.name}:{row_number} has invalid code {code!r}")
        if key in indexed:
            raise ValueError(f"{path.name}:{row_number} duplicates {key}")
        row[CODE_COLUMN] = code
        indexed[key] = row
    return indexed


def cohen_kappa(pairs: list[tuple[str, str]]) -> float | None:
    if not pairs:
        return None
    observed = sum(a == b for a, b in pairs) / len(pairs)
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    expected = sum((left[c] / len(pairs)) * (right[c] / len(pairs)) for c in VALID_CODES)
    if expected == 1:
        return 1.0
    return (observed - expected) / (1 - expected)


def main() -> None:
    first = load_packet(PRISMA / "reviewer_1_blind_validation.csv")
    second = load_packet(PRISMA / "reviewer_2_blind_validation.csv")
    if first.keys() != second.keys():
        only_first = sorted(first.keys() - second.keys())
        only_second = sorted(second.keys() - first.keys())
        raise ValueError(f"Packet keys differ: only reviewer 1={only_first}; only reviewer 2={only_second}")

    pairs_by_field: dict[str, list[tuple[str, str]]] = defaultdict(list)
    disagreements = []
    for key in sorted(first):
        row_1, row_2 = first[key], second[key]
        code_1, code_2 = row_1[CODE_COLUMN], row_2[CODE_COLUMN]
        pairs_by_field[key[1]].append((code_1, code_2))
        if code_1 != code_2:
            disagreements.append({
                "screen_id": key[0],
                "title": row_1["title"],
                "field": key[1],
                "reviewer_1_code": code_1,
                "reviewer_1_anchor": row_1["page_or_section_anchor"],
                "reviewer_1_note": row_1["reviewer_note"],
                "reviewer_2_code": code_2,
                "reviewer_2_anchor": row_2["page_or_section_anchor"],
                "reviewer_2_note": row_2["reviewer_note"],
                "consensus_code_Y_P_NR_NA": "",
                "adjudication_note": "",
            })

    summary = {}
    all_pairs = []
    for field, pairs in sorted(pairs_by_field.items()):
        all_pairs.extend(pairs)
        summary[field] = {
            "n": len(pairs),
            "raw_agreement": sum(a == b for a, b in pairs) / len(pairs),
            "cohen_kappa": cohen_kappa(pairs),
            "disagreements": sum(a != b for a, b in pairs),
        }
    summary["overall"] = {
        "n": len(all_pairs),
        "raw_agreement": sum(a == b for a, b in all_pairs) / len(all_pairs),
        "cohen_kappa": cohen_kappa(all_pairs),
        "disagreements": len(disagreements),
    }

    (PRISMA / "validation_agreement_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    fieldnames = [
        "screen_id", "title", "field", "reviewer_1_code", "reviewer_1_anchor",
        "reviewer_1_note", "reviewer_2_code", "reviewer_2_anchor", "reviewer_2_note",
        "consensus_code_Y_P_NR_NA", "adjudication_note",
    ]
    with (PRISMA / "validation_adjudication.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(disagreements)
    print(json.dumps(summary, indent=2))
    print(f"Wrote {len(disagreements)} disagreement rows for adjudication")


if __name__ == "__main__":
    main()

