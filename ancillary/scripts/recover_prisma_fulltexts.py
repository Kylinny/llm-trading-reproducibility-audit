from __future__ import annotations

import csv
import hashlib
import re
import ssl
import urllib.parse
import urllib.request
from pathlib import Path

import certifi


ROOT = Path(__file__).resolve().parents[1]
PRISMA = ROOT / "prisma"
PDF_DIR = PRISMA / "fulltexts"


def safe_name(screen_id: str, title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:70]
    return f"{screen_id}_{slug}.pdf"


def fetch(url: str, context: ssl.SSLContext) -> tuple[bytes, str, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 prisma-review-audit/1.0"})
    with urllib.request.urlopen(request, timeout=60, context=context) as response:
        return response.read(), response.headers.get("Content-Type", ""), response.geturl()


def candidates(row: dict) -> list[str]:
    doi = row["doi"].lower()
    urls = []
    if "10.48550/arxiv." in doi:
        urls.append("https://arxiv.org/pdf/" + doi.split("arxiv.", 1)[1])
    if doi.startswith("10.2139/ssrn."):
        urls.append("https://papers.ssrn.com/sol3/Delivery.cfm?abstractid=" + doi.rsplit(".", 1)[1])
    if row["landing_page_url"]:
        urls.append(row["landing_page_url"])
    if doi:
        urls.append("https://doi.org/" + doi)
    return list(dict.fromkeys(urls))


def main() -> None:
    triage = list(csv.DictReader((PRISMA / "fulltext_screening_triage.csv").open(encoding="utf-8")))
    prior = list(csv.DictReader((PRISMA / "fulltext_retrieval_log.csv").open(encoding="utf-8")))
    retrieved = {row["screen_id"] for row in prior if row["status"] != "failed"}
    context = ssl.create_default_context(cafile=certifi.where())
    log = []
    for row in triage:
        if row["preliminary_decision"] == "exclude_title_abstract" or row["screen_id"] in retrieved:
            continue
        filename = safe_name(row["screen_id"], row["title"])
        path = PDF_DIR / filename
        status, used_url, error = "failed", "", ""
        attempted = []
        for url in candidates(row):
            attempted.append(url)
            try:
                data, content_type, final_url = fetch(url, context)
                if data.startswith(b"%PDF"):
                    path.write_bytes(data)
                    status, used_url = "recovered", final_url
                    break
                html = data.decode("utf-8", errors="ignore")
                links = re.findall(r'href=["\']([^"\']+(?:\.pdf|/pdf)[^"\']*)', html, flags=re.I)
                for link in links[:8]:
                    pdf_url = urllib.parse.urljoin(final_url, link.replace("&amp;", "&"))
                    attempted.append(pdf_url)
                    pdf_data, _, pdf_final = fetch(pdf_url, context)
                    if pdf_data.startswith(b"%PDF"):
                        path.write_bytes(pdf_data)
                        status, used_url = "recovered", pdf_final
                        break
                if status == "recovered":
                    break
            except Exception as exc:
                error = str(exc)
        digest = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else ""
        log.append({
            "screen_id": row["screen_id"], "title": row["title"], "status": status,
            "used_url": used_url, "local_file": filename if path.exists() else "",
            "sha256": digest, "attempted_urls": " | ".join(attempted), "error": error,
        })
    with (PRISMA / "fulltext_recovery_log.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(log[0]))
        writer.writeheader(); writer.writerows(log)
    print({key: sum(row["status"] == key for row in log) for key in ("recovered", "failed")})


if __name__ == "__main__":
    main()
