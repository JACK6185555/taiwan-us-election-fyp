# Taiwan X (Twitter) public-search report

**Project:** Taiwan–US election-forecasting FYP, Extension only  
**Report date:** 2026-12-02  
**Pilot build date:** 2026-10-30 (Asia/Hong_Kong)  
**Status:** Extension pilot. These figures are not part of the Core specification, and they do not change county-year DPP MAE.  
**Saved at:** `fyp_tw_X_data/X_public_search_report.md`

This report describes the public X posts already scored in the repository, and a separate spot check run on 2026-12-02. The spot check was not merged into the 506-post pilot.

The election-period split is in `tw_two_stage_social_media.md`. The year 2000 is the first party turnover (Chen Shui-bian). It is not the start of social-media campaigning. Chen’s 2000 and 2004 races sit in the post-2000, pre-social-media stage. Ma Ying-jeou (2008, 2012) is the transition. Only Tsai Ing-wen in 2020 and Lai Ching-te in 2024 have X scores in this project.

## 1. What this dataset is

X text is used only as a **national** sentiment and volume feature for an election year and a named entity (person, party, or issue). The unit is one public post. Scores are then averaged by entity.

County and township ballots cannot use these features. Public search returns no stable county or township field, so the posts cannot be joined to `data/county_panel_features_2000_2024.csv`.

Canonical files (do not treat this folder as a second copy of the raw posts):

| Role | Path |
|------|------|
| Method note | `docs/x_sentiment_extension.md` |
| Provenance | `data/x_sentiment_extension/PROVENANCE.json` |
| Raw search pages | `data/x_sentiment_extension/raw/*_p*.json.txt` (27 files) |
| Scored posts | `data/x_sentiment_extension/x_posts_scored_long.csv` (506 posts) |
| Entity means | `data/x_sentiment_extension/x_entity_year_aggregates.csv` (18 rows) |
| Camp gap vs winner | `results/x_sentiment_extension/sentiment_differential_vs_winner.csv` |
| Machine summary | `results/x_sentiment_extension/pilot_summary.json` |
| Scoring script | `scripts/build_x_sentiment_extension.py` |

The data README points at `docs/X情緒特徵Extension說明.md`. That filename is not in the tree. The note that exists is `docs/x_sentiment_extension.md`.

## 2. How the posts were collected

| Item | Recorded choice |
|------|-----------------|
| Access | Public archive search (`search_posts_all`), read-only |
| HTML page crawler | Not used (`no_html_scrape: true`) |
| Browser login or user API key | Not used |
| Languages | `lang:zh` for Taiwan queries, `lang:en` for US queries |
| Noise filter | `-is:retweet -is:reply` |
| Page size | Up to 25 posts |
| Depth | 1–2 pages per entity (about 24 reads) |
| Daily cap cited in the note | About 30 reads per minute and 1,000 per day; this pilot stayed far below that |

Taiwan windows (UTC), as stored on each aggregate row:

| Election | Window | Entities |
|----------|--------|----------|
| 2020 presidential | 2019-12-01 .. 2020-01-10 | 蔡英文 (DPP), 民進黨 (DPP), 國民黨 (KMT) |
| 2024 presidential | 2023-12-01 .. 2024-01-12 | 賴清德 (DPP), 侯友宜 (KMT), 柯文哲 (TPP), 民進黨, 國民黨, 兩岸 (issue) |

US windows are listed only as a comparison: 2020-10-01 .. 2020-11-02 and 2024-10-01 .. 2024-11-04. They are not Taiwan features.

Chinese sentiment is SnowNLP (0–1, mapped to −1…+1) plus a small political-word nudge. English sentiment is VADER compound (−1…+1). A post is positive if the score is above 0.05, negative if below −0.05, otherwise neutral. Engagement is likes + reposts + replies + quotes.

Rebuild scores from the raw pages with:

```powershell
python scripts/build_x_sentiment_extension.py
```

The script reads `Path("/workspace/taiwan-election-data")`. On this machine the tree lives under `SourceCode\SourceCode`, so that root has to be pointed at the real folder before a rebuild. The script scores existing raw files. It does not download new posts.

## 3. Taiwan pilot results

Taiwan accounts for **256 of 506** scored posts (2020: 59; 2024: 197). The other 250 are US comparison posts. Positive and negative shares are the stored proportions (they need not sum to 1, because neutral posts are omitted).

### 2020 (n = 59)

| Entity | Side | Kind | n | Mean sentiment | Share positive | Share negative | Engagement sum | Mean engagement |
|--------|------|------|--:|---------------:|---------------:|---------------:|---------------:|----------------:|
| 蔡英文 | DPP | person | 15 | −0.4867 | 0.2000 | 0.8000 | 64 | 4.27 |
| 民進黨 | DPP | party | 21 | −0.4546 | 0.2381 | 0.7619 | 374 | 17.81 |
| 國民黨 | KMT | party | 23 | −0.4789 | 0.2174 | 0.7826 | 231 | 10.04 |

There is no 2020 person row for the KMT nominee. The 2020 DPP−KMT gap therefore mixes DPP person + party posts against KMT party posts only.

### 2024 (n = 197)

| Entity | Side | Kind | n | Mean sentiment | Share positive | Share negative | Engagement sum | Mean engagement |
|--------|------|------|--:|---------------:|---------------:|---------------:|---------------:|----------------:|
| 賴清德 | DPP | person | 40 | −0.4031 | 0.2750 | 0.7250 | 1,072 | 26.80 |
| 侯友宜 | KMT | person | 35 | −0.2712 | 0.3429 | 0.6286 | 1,394 | 39.83 |
| 柯文哲 | TPP | person | 16 | −0.1928 | 0.3750 | 0.6250 | 2,815 | 175.94 |
| 民進黨 | DPP | party | 44 | −0.6569 | 0.1591 | 0.8409 | 2,092 | 47.55 |
| 國民黨 | KMT | party | 41 | −0.7144 | 0.1220 | 0.8780 | 4,919 | 119.98 |
| 兩岸 | TOPIC | policy | 21 | −0.6138 | 0.1429 | 0.8571 | 822 | 39.14 |

Every Taiwan mean is negative. Party names are more negative than candidate names. 柯文哲 has the smallest sample and the highest mean engagement. That pattern is consistent with a polarized, non-random slice of X users. It is not an estimate of the Taiwan electorate.

## 4. Camp gap against the national winner

The gap is the volume-weighted mean: DPP minus KMT. A positive gap means DPP posts scored less negative than KMT posts. “Same direction as the winner” means a positive gap when the DPP won, or a negative gap when the KMT won. Both Taiwan winners were DPP, so only a positive gap counts as the same direction.

Checked against the aggregate file:

- 2020 DPP mean = (21 × −0.4546 + 15 × −0.4867) / 36 = **−0.4680** (n = 36).
- 2020 KMT mean = **−0.4789** (n = 23).
- 2020 gap = −0.4680 − (−0.4789) = **+0.0109**.
- 2024 DPP mean = (44 × −0.6569 + 40 × −0.4031) / 84 = **−0.5360** (n = 84).
- 2024 KMT mean = (35 × −0.2712 + 41 × −0.7144) / 76 = **−0.5103** (n = 76).
- 2024 gap = −0.5360 − (−0.5103) = **−0.0257**.

| Year | DPP mean (n) | KMT mean (n) | DPP − KMT | National winner | DPP share | KMT share | Same direction? |
|------|-------------:|-------------:|----------:|-----------------|----------:|----------:|-----------------|
| 2020 | −0.4680 (36) | −0.4789 (23) | +0.0109 | 蔡英文 (DPP) | 0.5713 | 0.3861 | Yes |
| 2024 | −0.5360 (84) | −0.5103 (76) | −0.0257 | 賴清德 (DPP) | 0.4005 | 0.3349 | No |

Person-only means in 2024: 賴清德 −0.4031, 侯友宜 −0.2712. The KMT candidate’s posts are less negative than the DPP candidate’s, which is the same reverse sign as the party-blended gap. 柯文哲 (n = 16, mean −0.1928) is outside this DPP−KMT difference. His national vote share in the scoring script is 0.2646 and is not part of the gap.

The 2020 “yes” is a gap of about 0.01 on 59 posts, with no KMT candidate series. The 2024 “no” is the larger and more balanced Taiwan sample. Three of four country-years in the full pilot point the same way as the winner (Taiwan 2020, US 2020, US 2024). Taiwan 2024 does not. That split is a sensitivity note. It is not evidence of predictive power.

US comparison, same file, volume-weighted DEM minus GOP:

| Year | DEM mean (n) | GOP mean (n) | DEM − GOP | Winner | Dem two-party share | Same direction? |
|------|-------------:|-------------:|----------:|--------|--------------------:|-----------------|
| 2020 | +0.0762 (38) | −0.0448 (43) | +0.1211 | Biden (DEM) | 0.5226 | Yes |
| 2024 | +0.0868 (71) | +0.1616 (73) | −0.0747 | Trump (GOP) | 0.4924 | Yes |

## 5. Spot check on 2026-12-02 (not in the 506)

A fresh public search was run to see whether the same keywords still return posts. Each query asked for the latest 10 posts, with `-is:retweet -is:reply`. These posts were **not** scored and were **not** written into `data/x_sentiment_extension/raw/`.

The requested end dates were 2024-01-13 (Taiwan) and 2024-11-05 (US). The returned posts are mostly **after** the pilot windows: Taiwan examples are timestamped 13–14 January 2024, and US examples are timestamped 6 November 2024. They are election-night and post-election talk. Mixing them with the pilot would move the sample past the close of the stored windows.

| Query | Requested window | Posts returned | What the page actually was |
|-------|------------------|----------------|----------------------------|
| 賴清德 + 總統/選舉/投票, `lang:zh` | 2023-12-01 .. 2024-01-13 | 10 | 14 Jan 2024 result and reaction posts, including 自由時報 `1746431890859684283` and 報導者 `1746405912955560376` |
| 侯友宜 + 總統/選舉/投票, `lang:zh` | same | 10 | Concession and result coverage, including 端傳媒 `1746434474177696118` and RFA 自由亞洲粵語 `1746230632378679638` |
| 柯文哲 + 總統/選舉/投票, `lang:zh` | same | 10 | Overlaps the 侯友宜 page (same lead post `1746440664773275898`) |
| 民進黨 + 總統/選舉, `lang:zh` | same | 10 | Result commentary; 國台辦 comment via 人民日報 `1746344177040773428` |
| 國民黨 + 總統/選舉, `lang:zh` | same | 10 | Heavy overlap with the 民進黨 page |
| Trump + election/vote/president, `lang:en` | 2024-10-01 .. 2024-11-05 | 10 | 6 Nov 2024, after the call |
| Harris + election/vote/president, `lang:en` | same | 10 | 6 Nov 2024 concession coverage, including Fox News `1854053479234289853` |

Keyword overlap is large: one post is counted under every name it mentions. The pilot’s entity files have the same issue if a post names more than one candidate. Dedup in the scoring script is only within country × year × entity × post id, not across entities.

## 6. What the report can and cannot support

Supported as an Extension narrative:

- A small public-search sample exists, with raw pages kept for replay.
- Taiwan discussion in that sample is negative on average for every stored entity.
- The DPP−KMT sign matches the winner in 2020 by a very small margin and does not match in 2024.
- Volume and engagement can be reported next to the means (柯文哲’s mean engagement is the Taiwan outlier).

Cannot be supported:

- A county or township feature, or any join to the Core specification panel.
- A claim that X sentiment caused, or would have forecast, the national result.
- A claim that the means represent voters, rather than people who post on X in the requested language.
- An HTML crawl of `x.com`. The pilot provenance sets `no_html_scrape` to true. Post pages sit behind login and bot checks. New posts, if added later, have to come in as public-search JSON pages shaped like the existing `raw/*.json.txt` files (`data[]` with `id`, `text`, `created_at`, `lang`, `public_metrics`, `url`), using a filename stem that `FILE_META` already knows, such as `tw2024_lai_p3.json.txt`.

Other limits recorded with the pilot: SnowNLP was trained on product reviews; VADER misses sarcasm and slogans; the lexicon nudge is small; rules and language mix change across elections; samples of a few dozen posts are not a daily census.

## 7. Figures used in this report

All pilot numbers are copied from `x_entity_year_aggregates.csv` and `sentiment_differential_vs_winner.csv`, then the two Taiwan gaps were recomputed from the entity means and counts. Both recomputations match the stored gaps (+0.0109 and −0.0257). The 2026-12-02 section is a search log, not a new scored table.
