from __future__ import annotations

import csv
import hashlib
import re
import ssl
import time
import urllib.request
from pathlib import Path

import certifi


ROOT = Path(__file__).resolve().parents[1]
PRISMA = ROOT / "prisma"
PDF_DIR = PRISMA / "fulltexts"
PDF_DIR.mkdir(parents=True, exist_ok=True)


def safe_name(screen_id: str, title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:70]
    return f"{screen_id}_{slug}.pdf"


def main() -> None:
    rows = list(csv.DictReader((PRISMA / "fulltext_screening_triage.csv").open(encoding="utf-8")))
    context = ssl.create_default_context(cafile=certifi.where())
    log = []
    for row in rows:
        if row["preliminary_decision"] == "exclude_title_abstract" or not row["pdf_url"]:
            continue
        filename = safe_name(row["screen_id"], row["title"])
        path = PDF_DIR / filename
        status = "existing"
        error = ""
        try:
            if not path.exists():
                request = urllib.request.Request(row["pdf_url"], headers={"User-Agent": "prisma-review-audit/1.0"})
                with urllib.request.urlopen(request, timeout=90, context=context) as response:
                    data = response.read()
                if not data.startswith(b"%PDF"):
                    raise ValueError("downloaded response is not a PDF")
                path.write_bytes(data)
                status = "downloaded"
                time.sleep(0.1)
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
        except Exception as exc:
            status = "failed"
            error = str(exc)
            digest = ""
        log.append({
            "screen_id": row["screen_id"],
            "title": row["title"],
            "pdf_url": row["pdf_url"],
            "local_file": filename if status != "failed" else "",
            "status": status,
            "sha256": digest,
            "error": error,
        })
    with (PRISMA / "fulltext_retrieval_log.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(log[0]))
        writer.writeheader()
        writer.writerows(log)
    counts = {status: sum(row["status"] == status for row in log) for status in ("downloaded", "existing", "failed")}
    print(counts)


if __name__ == "__main__":
    main()
