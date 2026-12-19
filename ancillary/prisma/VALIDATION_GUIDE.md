# Two-Author Validation Guide

## Purpose

The two CSV packets are independent validation forms for the 53 provisionally eligible reports. They contain 371 decisions each (53 studies x 7 fields). Complete them separately before comparing answers.

## Files

- `reviewer_1_blind_validation.csv`
- `reviewer_2_blind_validation.csv`
- `eligibility_codebook.csv`
- `expanded_evidence_matrix_provisional.csv` (machine-assisted draft; do not consult until blind coding is finished)

## Required Fields

For each row, enter:

- `reviewer_code`: `Y`, `P`, `NR`, or `N/A`
- `page_or_section`: page number, section name, appendix, repository path, or URL anchor
- `reviewer_note`: a short explanation, especially for `P`, `NR`, and `N/A`

## Coding Rules

- `Y`: the public record contains explicit, implementation-relevant evidence sufficient to reconstruct or stress-test the field.
- `P`: relevant information is present but incomplete, indirect, or not implementation-ready.
- `NR`: no supporting evidence was recovered after checking the manuscript and linked public artifacts.
- `N/A`: the field is genuinely outside the study's empirical scope. Do not use `N/A` merely because reporting is absent.

Retrieval failure is never an `NR` field code. It remains a separate review-flow outcome.

## Procedure

1. Confirm full-text eligibility before coding the five evidence fields.
2. Read the supplied candidate excerpt as a locator, not as sufficient evidence by itself.
3. Inspect the source around the excerpt and any linked public artifact.
4. Record one code and one source anchor per field.
5. Finish both packets independently.
6. Compare packets, calculate raw agreement and Cohen's kappa by field, and create an adjudication ledger for disagreements.
7. Replace the provisional matrix and manuscript counts only after consensus is documented.

After both packets are complete, run:

```bash
python3 ancillary/scripts/adjudicate_prisma_validation.py
```

The script refuses blank or invalid codes, calculates field-level and overall agreement in `validation_agreement_summary.json`, and writes disagreements to `validation_adjudication.csv` for consensus coding.

Before compiling the manuscript, verify that all flow counts and packet dimensions still agree:

```bash
python3 ancillary/scripts/validate_prisma_artifacts.py
```

## Integrity Rule

Do not describe the 53-study matrix as author-validated until both packets and the adjudication ledger are complete. The machine-assisted codes may guide navigation but cannot be copied into the blind packets as human decisions.
