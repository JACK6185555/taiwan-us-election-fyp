# 公開替代可分析範圍（誠實能力 memo）

**日期：** 2026-10-30（Asia/Hong_Kong, UTC+8）  
**對應提問：**「可以做到分析嗎？」——用公開替代**實際做完**嘅分析範圍。  
**原則：** Extension／A+ 教育 PROXY 可寫報告敘事；**Core specification 主數字唔改**（Prev MAE **0.0793** 等）。

---

## 一句總答

**可以做一部分分析，而且本輪已做完。**  
做得到：美國全國民調準確度（含 2004）、臺灣縣市學歷率入 A+ Extension、既有 ESC／partisan climate 相關敘事。  
做唔到（無申請／無縣市民調面板）：TEDS／ANES 個體認同 MRP、縣級民調入 Core specification、由特徵權重推因果。

---

## 而家做得到（本輪已產出）

| 分析 | 結果摘要 | 路徑 |
|------|----------|------|
| **US 2004 全國民調空白 → 已填** | 538 `pres_pollaverages_1968-2016.csv` National 末日：Kerry **46.98**／Bush **48.60**（as_of **2004-11-02**）；`dem_two_party_share_poll`≈**0.4915** | `data/us_parity_extension/us_national_poll_election_year_proxy.csv` |
| **US 全國 poll-as-forecast 準確度** | 7 屆（2000–2024）Dem two-party：**MAE≈0.0142**；對照「上屆實際兩黨比」MAE≈**0.0221**；平均 signed error≈**+0.0017** | `results/extension_poll_platform/us_national_poll_vs_outcome.csv`、`us_national_poll_accuracy_summary.csv` |
| **TW 縣市大專以上率長面板** | MOI micst／data.gov.tw **14219**；1997–2024×22 縣市；`lag_education_rate`（ce_year＜選舉年） | `data/extension_education/tw_county_education_rate_moi.csv` |
| **A+ + 教育率 Extension OOT** | 同組 leave-one-election；**Prev 仍 0.0793**；A+ Ridge≈**0.1425** → +edu Ridge≈**0.1422**（微幅）；RF／HGB 未優於 Prev | `results/extension_education_a_plus/` |
| **教育 Ridge 係數（描述性）** | 各屆標準化係數接近 0 且為負（約 −0.0006～−0.0037）——**唔係因果** | `ridge_education_coef_by_year.csv` |
| **ESC PROXY／US partisan climate** | 既有全國／縣級 PROXY；可做相關敘事，唔好當同一變數跨國因果 | `data/esc_proxies/`、`data/us_parity_extension/us_*partisan_climate*` |

**覆蓋注記：** `lag_education_rate` 2000／2004／2008 缺 **桃園市**（MOI 匯出該市至 2010 先有非 `-` 值）；OOT 訓練折內中位數填補（同其他社經缺列做法）。

---

## 公開資料做不到，因此不進結果

**2026-12-18：** 下列項目改為範圍外，不再列入申請作業。見 `docs/public_data_only.md`。

| 分析 | 點解 |
|------|------|
| **縣／鄉鎮選前民調 → Core specification** | 兩邊都無機器可讀跨屆縣級民調面板 |
| **TEDS 個體統獨／認同 → MRP 到鄉鎮** | 要申請；CSES／ESC PROXY ≠ TEDS |
| **ANES 個體黨性 → 縣級生態特徵入模** | 官網可下載但本輪**未**拉微資料入 repo（ANES 頁面亦可能擋自動化）；條款／體積；**未入 Core specification** |
| **由 Ridge／置換權重講「勝選原因」** | 權重只係 OOT 依賴描述，唔係因果 |
| **教育長政治傾向面板** | 兩邊公開都冇；本輪只用**人口學歷率**對齊 US `education_rate` |

申請清單仍見：`docs/待申請資料清單.md`、`docs/TEDS_ACCESS.md`。

---

## Core specification 鎖定（本輪確認未改）

| 套件 | 模型 | 鎖定 mean OOT MAE |
|------|------|-------------------|
| Core specification | Previous-election baseline | **0.0793** |
| Core specification | Ridge | 0.1786 |
| Core+ (enriched) enriched（已發表） | Ridge | 0.1425 |

本輪 `extension_a_plus_education` 同 `*_rerun` 只係 Extension 對照，**唔覆蓋**上表。

---

## 腳本

`scripts/run_public_substitute_analyses.py`（可重跑；寫入 worktree + github 鏡像資料／結果）。

*服務老師報告限制段；數字以 `docs/SUBMISSION_AUDIT.md` 定稿為準。*
