import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PRISMA = ROOT / "prisma"


def main() -> None:
    rows = list(csv.DictReader((PRISMA / "expanded_evidence_matrix_provisional.csv").open(encoding="utf-8")))
    fields = ["split_pit", "held_out", "costs", "execution", "universe", "architecture", "artifacts"]
    packet = []
    for row in rows:
        for field in fields:
            packet.append({
                "screen_id": row["screen_id"],
                "title": row["title"],
                "field": field,
                "evidence_excerpt": row[field + "_evidence"],
                "reviewer_code_Y_P_NR_NA": "",
                "page_or_section_anchor": "",
                "reviewer_note": "",
            })
    for reviewer in ("reviewer_1", "reviewer_2"):
        path = PRISMA / f"{reviewer}_blind_validation.csv"
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(packet[0]))
            writer.writeheader(); writer.writerows(packet)
    print(f"Created two blind packets with {len(packet)} field-level decisions each")


if __name__ == "__main__":
    main()
