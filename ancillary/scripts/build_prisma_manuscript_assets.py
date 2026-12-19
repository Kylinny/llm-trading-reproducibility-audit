from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PRISMA = ROOT / "prisma"
TABLES = ROOT.parent / "tables"
REFERENCES = ROOT.parent / "references.bib"


def norm_doi(value: str) -> str:
    return value.lower().replace("https://doi.org/", "").strip()


def existing_doi_keys(text: str) -> dict[str, str]:
    mapping = {}
    for match in re.finditer(r"@(\w+)\s*\{([^,]+),(.*?)(?=\n@|\Z)", text, flags=re.S):
        key, body = match.group(2).strip(), match.group(3)
        doi = re.search(r"\bdoi\s*=\s*[\{\"]([^\}\"]+)", body, flags=re.I)
        if doi:
            mapping[norm_doi(doi.group(1))] = key
    return mapping


def existing_title_keys(text: str) -> dict[str, str]:
    mapping = {}
    for match in re.finditer(r"@(\w+)\s*\{([^,]+),(.*?)(?=\n@|\Z)", text, flags=re.S):
        key, body = match.group(2).strip(), match.group(3)
        title = re.search(r"\btitle\s*=\s*\{(.*?)\},\s*\n", body, flags=re.I | re.S)
        if title:
            normalized = re.sub(r"[^a-z0-9]+", " ", title.group(1).lower()).strip()
            normalized = normalized.replace(" llm ", " llm ")
            mapping[" ".join(normalized.split())] = key
    return mapping


def tex_escape(value: str) -> str:
    return (value.replace("&", r"\&").replace("%", r"\%").replace("_", r"\_").replace("#", r"\#"))


def bib_escape(value: str) -> str:
    return value.replace("&", r"\&")


def subgroup(title: str) -> str:
    value = title.lower()
    if "benchmark" in value or "evaluating" in value:
        return "Benchmark/decision"
    if any(term in value for term in ("portfolio", "alpha", "factor")):
        return "Portfolio/alpha"
    return "Direct trading/simulation"


def display_code(value: str) -> str:
    return value.split("_", 1)[0]


def main() -> None:
    refs_text = REFERENCES.read_text(encoding="utf-8")
    doi_keys = existing_doi_keys(refs_text)
    title_keys = existing_title_keys(refs_text)
    candidates = {row["screen_id"]: row for row in csv.DictReader((PRISMA / "fulltext_screening_triage.csv").open(encoding="utf-8"))}
    matrix = list(csv.DictReader((PRISMA / "expanded_evidence_matrix_provisional.csv").open(encoding="utf-8")))
    additions = []
    table_rows = []
    for row in matrix:
        meta = candidates[row["screen_id"]]
        doi = norm_doi(meta["doi"])
        normalized_title = " ".join(re.sub(r"[^a-z0-9]+", " ", meta["title"].lower()).split())
        key = doi_keys.get(doi) if doi else None
        key = key or title_keys.get(normalized_title)
        if not key:
            key = "prisma" + row["screen_id"].lower()
            authors = " and ".join(part.strip() for part in meta["authors"].split(";") if part.strip()) or "Unknown"
            how = meta["source"] or "Online manuscript"
            additions.append(
                f"@misc{{{key},\n"
                f"  author = {{{bib_escape(authors)}}},\n"
                f"  title = {{{bib_escape(meta['title'])}}},\n"
                f"  year = {{{meta['year']}}},\n"
                f"  howpublished = {{{bib_escape(how)}}},\n"
                + (f"  doi = {{{doi}}},\n" if doi else "")
                + (f"  url = {{{meta['landing_page_url']}}},\n" if meta["landing_page_url"] else "")
                + "  note = {Provisionally eligible record; metadata verified through OpenAlex}\n}\n"
            )
            if doi:
                doi_keys[doi] = key
        table_rows.append((
            key, meta["title"], subgroup(meta["title"]),
            display_code(row["split_pit"]), display_code(row["held_out"]),
            display_code(row["costs"]), display_code(row["execution"]),
            display_code(row["universe"]), display_code(row["architecture"]),
            display_code(row["artifacts"]),
        ))

    (PRISMA / "prisma_provisional_additions.bib").write_text("\n".join(additions), encoding="utf-8")
    lines = []
    chunk_size = 18
    chunks = [table_rows[i:i + chunk_size] for i in range(0, len(table_rows), chunk_size)]
    roman = ("I", "II", "III", "IV")
    for index, chunk in enumerate(chunks):
        lines += [
            r"\begin{table*}[!t]",
            rf"\caption{{Expanded PRISMA-ScR Evidence Matrix, Part {roman[index]} of {roman[len(chunks) - 1]} (Provisional Pending Two-Author Validation)}}",
        ]
        if index == 0:
            lines.append(r"\label{tab:prisma_expanded_matrix}")
        lines += [
            r"\centering",
            r"\scriptsize",
            r"\begin{tabular}{p{0.30\textwidth}p{0.14\textwidth}ccccccc}",
            r"\toprule",
            "Study & Subgroup & Split/PiT & Held-out & Costs & Exec. & Univ. & Arch. & Art. \\\\",
            r"\midrule",
        ]
        for key, title, group, *codes in chunk:
            lines.append(f"{tex_escape(title)} \\cite{{{key}}} & {group} & " + " & ".join(codes) + " \\\\")
        lines += [
            r"\bottomrule",
            r"\end{tabular}",
            r"\par\vspace{2pt}",
            r"\begin{minipage}{0.94\textwidth}\footnotesize Y = explicit evidence recovered; P = partial evidence; NR = not recovered. Entries remain provisional until the two blind validation packets are reconciled.\end{minipage}",
            r"\end{table*}",
        ]
    (TABLES / "prisma_expanded_matrix_provisional.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    fields = ["split_pit", "held_out", "costs", "execution", "universe", "architecture", "artifacts"]
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in matrix:
        grouped[subgroup(row["title"])].append(row)
    grouped["All provisionally eligible"] = matrix
    summary_lines = [
        r"\begin{table*}[!t]",
        r"\caption{Provisional Recoverability by Study Subgroup (Y or P)}",
        r"\label{tab:prisma_subgroup_summary}",
        r"\centering",
        r"\scriptsize",
        r"\begin{tabular}{lrrrrrrrr}",
        r"\toprule",
        r"Subgroup & $n$ & Split/PiT & Held-out & Costs & Exec. & Univ. & Arch. & Art. \\",
        r"\midrule",
    ]
    order = ["Direct trading/simulation", "Portfolio/alpha", "Benchmark/decision", "All provisionally eligible"]
    for group in order:
        subset = grouped.get(group, [])
        values = []
        for field in fields:
            counts = Counter(display_code(row[field]) for row in subset)
            values.append(str(counts["Y"] + counts["P"]))
        summary_lines.append(f"{group} & {len(subset)} & " + " & ".join(values) + r" \\")
    summary_lines += [
        r"\bottomrule",
        r"\end{tabular}",
        r"\par\vspace{2pt}",
        r"\begin{minipage}{0.94\textwidth}\footnotesize Counts combine Y and P as recoverable evidence and retain subgroup-specific denominators. They are machine-assisted provisional diagnostics, not final author-validated results. Final tables will report Y, P, NR, and N/A separately after reconciliation.\end{minipage}",
        r"\end{table*}",
    ]
    (TABLES / "prisma_subgroup_summary_provisional.tex").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
    print(f"Prepared {len(table_rows)} table rows and {len(additions)} new BibTeX records")


if __name__ == "__main__":
    main()
