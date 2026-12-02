# 縣／郡 × 選舉年年齡結構（Extension）

**建立／下載日期：** 2026-11-29 Asia/Hong_Kong（UTC+8）  
**唔入 Family A／Core specification。** 全國 PROXY（`data/extension_must_have/`）仍然分開保留。

詳盡方法、發現同生態謬誤說明見 `docs/人口結構延伸說明.md`。出處 JSON 見 `PROVENANCE.json`。

## 面板

- `tw_county_age_structure_election_years.csv`：台灣 22 縣市 × 2000／2004／2008／2012／2016／2020／2024。主要份額為 20 歲以上之 `share_va20_*`。
- `us_county_age_structure_election_years.csv`：美國郡 × 2008／2012／2016／2020／2024。`share_va20_*` 各年都有；`share_va18_*`（含 18_29）喺 2008 年為空值（五歲組 15–19 不能誠實拆開）。
- `*_with_votes.csv`：已併入投票面板，只供延伸分析。

## 來源檔

- `source/tw/`：內政部 STATIS `c0110203` 下載CSV（細檔，已入庫）。
- 美國 PEP 原檔較大（約 8–17 MB），放喺重建時下載嘅快取 `/tmp/age_raw/us/`；URL 寫喺 `PROVENANCE.json` 同 `scripts/build_extension_age_structure.py`。版面 PDF 在 `source/us/`。

## 已知缺口

- 台灣 2000 年：89 年 2 月單齡月檔全部為「-」；改用 88 年年底。
- 美國 2008 年：18_29 GAP。
- 美國 2024 年：康涅狄格州 8 個舊 county FIPS 對唔到 Vintage 2024 planning regions。

重建：`python3 scripts/build_extension_age_structure.py`
## 假想／演示（唔改本目錄面板）

組成效應假想演示見 `docs/人口結構組成效應演示.md` 同 `results/extension_age_structure/demo_*`。本目錄嘅真實年齡面板冇被改寫，亦冇用合成人口填缺口。
