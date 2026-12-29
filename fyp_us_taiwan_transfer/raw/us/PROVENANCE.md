# US raw data provenance

## county-president.csv

- **Source name:** MIT Election Data and Science Lab (MEDSL), *County Presidential Election Returns 2000–2024*
- **Canonical DOI:** https://doi.org/10.7910/DVN/VOQCHQ (Harvard Dataverse)
- **Download used (2026-10-29 UTC+8):** CC0 mirror  
  `https://api.electiondata.dev/v1/county-president/download/county-president.csv`
- **License:** CC0 1.0
- **Credit (required by mirror):**  
  MIT Election Data and Science Lab, 2018, "County Presidential Election Returns 2000–2024",
  https://doi.org/10.7910/DVN/VOQCHQ, Harvard Dataverse.
- **Coverage in file:** years 2000, 2004, 2008, 2012, 2016, 2020, 2024; candidate×county long format.
- **Notes:** Some Alaska units lack `county_fips` (district reporting). Those rows are dropped in cleaning when FIPS is required.

## Socio / ACS gap

- Attempted: Census ACS 5-year profile API (`api.census.gov`) — requires API key (`missing_key`).
- Attempted: Census www2 population estimates CSVs — HTTP 403 from this environment.
- **Status:** No county median income / education / unemployment panel landed in this run.
- **Implication for RQ3 real experiments:** shared feature subset is **election-history only** (`prev_share_A`, optional `log_total_votes` as weak size proxy). Country-specific socio features remain TW-only / US-blocked and are **not** forced into joint models.

## ERS County-Level Data Sets (socio)

- **Source:** USDA Economic Research Service, County-Level Data Sets download page
  https://www.ers.usda.gov/data-products/county-level-data-sets/download-data/
- **Files (re-downloaded 2026-10-30 UTC+8 after truncated curls):**
  - `ers/unemployment_median_income_2000_23.csv` — media/5497 (~18.4 MB); yearly Unemployment_rate_YYYY + Median_Household_Income_2022
  - `ers/education_1970_2023.csv` — media/5495 (~13.9 MB, latin1); bachelor's % waves 2000 / 2008-12 / 2019-23
  - `ers/population_2020_23.csv` — media/5499 (optional; joint uses ACS2020 density)
- **ACS2020_5year_county.csv:** offline ACS 2016–2020 5-year county extract (median HH income, education counts, density) used as density + income fallback.

## Shared feature construction

See `cleaned/joint_shared_feature_list.csv`. Joint socio uses within-country z-scores of log income and log density so TW tax mean_income is not treated as identical to US median HH income.
