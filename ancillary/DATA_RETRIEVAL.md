# Data Retrieval Notes

The bounded robustness scaffold uses daily Yahoo-style OHLCV CSV files from the public GitHub repository `https://github.com/nktcodes/My-Datasets`, accessed on August 24, 2026. The repository is cited in the manuscript as `nktcodes2026datasets`.

The fixed universe is ABBV, ADBE, AMD, AVGO, BAC, BRK-B, COST, CVX, GE, HD, HPQ, JNJ, JPM, LLY, MA, MRK, NFLX, PEP, PG, UNH, and XOM, with SPY as the benchmark. The common analysis window is January 2, 2020 through July 28, 2023.

Place one CSV per ticker under `data/large_fixed_universe/` before running `scripts/run_broader_execution_stress_test.py`. Each file must contain a date column and either an adjusted-close or close column. The script intersects all ticker dates before analysis.

Raw third-party CSV files are not redistributed in the default journal supplement because the source repository does not clearly state a redistribution license. The supplement instead provides source identifiers, the full analysis script, derived tables, figure data, and result metadata. Authors should obtain permission or confirm the source license before uploading the locally retained raw CSV files to a public repository or journal data service.
