# Review Protocol Freeze

## Review type

Systematic scoping review with a nested execution-reproducibility evidence audit, reported using PRISMA-ScR and PRISMA-S principles. The review does not perform meta-analysis because outcomes, markets, horizons, agent roles, and evaluation protocols are too heterogeneous for a defensible pooled effect estimate.

## Review question

Among LLM-based or LLM-agent systems connected to trading, portfolio construction, alpha research, market simulation, or trade-relevant financial decisions, which execution and reproducibility assumptions are publicly recoverable, and where do reporting gaps prevent economic interpretation or independent reproduction?

## Coverage

- Publication window: January 1, 2023 through May 30, 2026.
- Language: English.
- Evidence types: accessible preprints, conference papers, journal articles, and technical reports.
- Primary evidence roles: direct trading/market simulation, portfolio/alpha construction, and benchmarks with an explicit path to trading or portfolio action.
- Secondary reviews are used for background and citation searching but are not coded as primary studies.

## Information source and search boundary

- Bibliographic source: OpenAlex.
- Search rerun: October 4, 2026, with the publication cutoff fixed at May 30, 2026.
- Query families: the eight exact strings recorded in `openalex_search_summary.json` and `run_prisma_search.py`.
- Retrieval boundary: the first 100 relevance-ranked OpenAlex records per query family. The cap is disclosed because it creates ranking-based selection risk; the review is systematic within this declared boundary and is not an exhaustive census.
- Citation searching from retained studies and prior reviews supplements the bounded database search.
- arXiv, DOI landing pages, SSRN delivery pages, and other open-access links are retrieval routes, not additional bibliographic databases in the formal search count.

## Screening

Records are deduplicated by DOI and normalized title. Title/abstract screening applies codes E1--E4. Full-text screening applies E5--E10 or inclusion codes I1--I3. Automated triage may prioritize records but cannot assign final full-text inclusion. Final decisions require human review, with disagreements resolved by consensus.

Two blind author packets must be completed independently. Final eligibility counts and field-level synthesis cannot replace the provisional outputs until disagreements are documented in an adjudication ledger.

## Data charting

Included primary studies are charted for study role, scope, temporal split or point-in-time controls, held-out evaluation, trading costs or turnover, execution semantics, universe construction, and artifact availability. `Y` means explicit and implementation-recoverable, `P` means partial or indirect, `NR` means not recovered, and `N/A` means genuinely outside the study's scope.

## Registration status

The review was not prospectively registered. This dated protocol was reconstructed and frozen during the post-rejection redesign. That fact must be disclosed as a limitation; the manuscript must not imply prospective registration.
