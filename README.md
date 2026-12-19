# Execution Realism and Reproducibility in LLM-Based Trading Systems

Open research materials for **"Execution Realism and Reproducibility in
LLM-Based Trading Systems: A Systematic Scoping Review and Evidence Audit."**

The repository contains the manuscript source, archived OpenAlex search
responses, screening and retrieval ledgers, provisional evidence-charting
materials, analysis scripts, and derived outputs. The associated preprint is
[arXiv:2606.08285](https://arxiv.org/abs/2606.08285).

## Important status

This is a **provisional research snapshot**. The two blind author-validation
packets are included, but final consensus coding was not complete when this
snapshot was prepared. Machine-generated eligibility and evidence codes must
not be interpreted as final human judgments.

The archived OpenAlex request used an API retrieval ceiling of 2026-10-04.
The review's declared eligibility cutoff is 2026-05-30, and the downstream
full-text screening builder applies that cutoff. The raw archive is retained
unchanged for provenance; users reproducing the review should distinguish the
retrieval ceiling from the eligibility cutoff.

## Repository layout

- `main.tex`, `sections/`, `tables/`, `figures/`: manuscript source.
- `paper.pdf`: locally compiled manuscript preview.
- `ancillary/scripts/`: search, screening, retrieval, charting, validation,
  and stress-test scripts.
- `ancillary/prisma/`: archived query responses, screening ledgers, retrieval
  logs, provisional evidence matrix, and validation packets.
- `ancillary/audit_records/`: earlier audit ledgers retained for traceability.
- `ancillary/figure_data/` and `ancillary/results/`: derived numerical outputs.
- `ancillary/DATA_RETRIEVAL.md`: market-data provenance and input schema.

## What is intentionally excluded

Downloaded third-party papers and extracted full text are not redistributed.
The repository retains source URLs, retrieval status, and file hashes where
available. Raw market-price CSV files are also excluded because the upstream
mirror did not state a clear redistribution license. See
`ancillary/DATA_RETRIEVAL.md` for retrieval details.

## Environment

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The metadata-only stages can be run without downloaded papers:

```bash
python ancillary/scripts/validate_prisma_artifacts.py
python ancillary/scripts/draw_prisma_flow.py
```

Scripts that retrieve or scan full text create local files under
`ancillary/prisma/fulltexts/` and `ancillary/prisma/fulltext_text/`. These
directories are ignored by Git.

To run the bounded execution stress test, first provide the ticker CSV files
described in `ancillary/DATA_RETRIEVAL.md`, then run:

```bash
python ancillary/scripts/run_broader_execution_stress_test.py
```

## Build the manuscript

With a standard TeX Live installation:

```bash
latexmk -pdf -interaction=nonstopmode main.tex
```

The checked-in `main.bbl` lets arXiv and minimal LaTeX environments build the
paper without rerunning BibTeX.

## Licensing

The Python source code is released under the MIT License in `LICENSE`.
The manuscript, bibliographic records, third-party metadata, and derived data
are not covered by that software license; their reuse remains subject to the
authors' rights and the applicable upstream terms.

## Citation

Please cite the paper using `CITATION.cff` or the BibTeX entry below:

```bibtex
@misc{yao2026executionrealism,
  title        = {Execution Realism and Reproducibility in LLM-Based Trading Systems: A Systematic Scoping Review and Evidence Audit},
  author       = {Junyi Yao and Zihao Zheng and Baichuan Li},
  year         = {2026},
  eprint       = {2606.08285},
  archivePrefix= {arXiv},
  primaryClass = {cs.AI},
  url          = {https://arxiv.org/abs/2606.08285}
}
```

