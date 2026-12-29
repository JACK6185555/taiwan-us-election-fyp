# 美台資料對等表（Data-layer parity）

**日期：** 2026-10-30（Asia/Hong_Kong, UTC+8）  
**目標：** 臺灣與美國 FYP **同一資料層級**（層有／無對齊），唔係行數或定義逐格相同。  
**規則：** 公開來源；唔捏造數字；**Extension 唔併入 Core specification MAE**；唔爬 TEDS／登入牆；Cook PVI 訂閱檔唔用。

交付：`data/us_parity_extension/`（github 同 worktree 已鏡像）；對照 TW：`data/extension_poll_platform/`、`data/esc_proxies/`、`data/county_panel_features_enriched_2000_2024.csv`、`data/us_county_panel_features_family_a.csv`。

---

## 總表

| 資料層 | 臺灣 (TW) | 美國 (US) | 對等狀態 | 路徑 | 缺口說明 |
|--------|-----------|-----------|----------|------|----------|
| **開票／歷史票 prev／prev2** | 縣市總統 DPP／KMT／Other；prev／prev2＋margin | 縣級 Dem／GOP **two-party**；prev／prev2＋margin | **對等** | TW `data/county_panel_features_*.csv`；US `data/us_county_panel_features_family_a.csv`／`fyp_us_core/` | 目標定義唔同（三黨 vs two-party）——方法對等、標籤唔混報 |
| **滯後社經：失業** | `lag_unemployment_pct`（主計總處縣市） | `unemployment`（ERS 逐年，已入 panel） | **大致對等** | TW enriched panel；US Core specification panel | 定義／來源機構唔同 |
| **滯後社經：所得** | `lag_log_mean_income`（稅務平均） | `median_income`／`log_median_income`（ERS／ACS 波次） | **大致對等（定義異）** | 同上 | TW＝mean tax；US＝median HH |
| **滯後社經：密度** | `lag_log_pop_density`（MOI） | `log_density`（ACS2020 **靜態**） | **大致對等（US 靜態）** | 同上 | US 未逐年 ACS（API key／bulk 限制已記 DATA_GAPS） |
| **教育** | Extension：MOI 縣市 15+ 大專以上率長面板（1997–2024）→ `lag_education_rate`（**未入 Core specification**） | `education_rate`（ERS） | **層級大致對等（Extension／A+ PROXY）** | US panel；TW `data/extension_education/` | 對齊人口學歷；教育長黨派兩邊都冇；桃園市至 2010 先有值 |
| **全國民調 PROXY** | Extension `taiwan_polls(_long).csv`（≈5165 national） | Extension：538 National **2000–2016 legacy**＋**2020／2024**；Wiki 年代理列；**2004 已填**（538 1968–2016） | **層級對等（全國）** | TW `data/extension_poll_platform/`；US `us_national_poll_election_year_proxy.csv`、`us_polls_national_daily_538*.csv` | 兩邊皆**全國**、無縣市民調面板；poll-as-forecast MAE≈0.0142（Extension）；2024 檔截至今 2024-09-12 |
| **政綱／黨綱** | Extension `taiwan_platforms_long.csv`（Wiki 摘錄＋編碼） | Extension `us_platforms_long.csv`（Presidency Project **metadata＋主題標籤**；`stance_text` 空＝避版權全文） | **層級對等（粒度異）** | TW platforms；US `data/us_parity_extension/us_platforms_long.csv` | US 唔貼黨綱全文；2020 GOP＝沿用 2016（官方） |
| **認同／黨性「氣候」PROXY** | ESC 全國 `lag_*` 認同／統獨／稀疏黨性 | 縣級 **homebrew lean**：Dem two-party − 全國同屆（MEDSL）；`lag_partisan_lean_dem` | **建構對等（概念異）** | TW `data/esc_proxies/`；US `us_partisan_climate_county_proxy.csv`、`us_national_partisan_climate_proxy.csv` | **唔係** Cook PVI（訂閱）；唔係 ANES 微資料；TW＝全國態度序列，US＝地理黨派偏離 |
| **縣／鄉鎮歷史民調面板** | **缺**（見 `縣市民調缺口說明.md`） | **缺** | **對等缺口** | docs | 兩邊都不虛構 `poll_index` |
| **個體調查微資料** | TEDS／完整 ESC Excel＝**申請** | ANES／CES＝**公開可下載、未入模**（見替代 memo） | **未入模對等**（取得難度異） | `待申請資料清單.md`；`剩餘缺口公開替代方案.md` | TW 仍申請；US 可下私有檔 |
| **X 情緒／聲量 PROXY（試點）** | Extension：選年×實體全國聚合（SnowNLP+詞表） | Extension：同視窗全國聚合（VADER） | **層級對等（試點）** | `data/x_sentiment_extension/`；`docs/X情緒特徵Extension說明.md` | **無縣 geo**；樣本偏；TW2024 差分反向；**唔入 Core specification** |
| **新聞／政策議題顯著度 PROXY** | Extension：選年×議題 X 聲量＋語氣；政綱 issue_category 佔比 | Extension：同上（英）；政綱主題標籤 | **層級對等（試點）** | `data/extension_issue_news/`；`docs/新聞政策議題特徵Extension說明.md` | GDELT 本輪 429；無縣 geo；**唔入 Core specification**；估唔到個人中間選民 |
| **基本面全國 PROXY（在任／投票率／通膨等）** | Extension：CEC 投票率＋incumbency；undecided 45 日；無 FRED CCI | Extension：VEP 投票率＋incumbency；FRED UMCSENT／UNRATE／CPI YoY | **層級大致對等（序列異）** | `data/extension_fundamentals_proxy/`；`docs/必備數據對照清單.md` | US approval 動態頁下載失敗；TW 無 UMCSENT 孿生；**唔入 Core specification** |
| **空間圖（RQ2）** | 縣市 Queen／SGC／GCN | 縣級 SGC＋全縣 Queen 一層 GCN（四屆已完成）＋NE pilot | **方法對等；全縣 GCN 不進核心** | `RQ2_美台空間.md`、`US_GCN_DEFERRED.md`、`rq2_us_gcn_queen_mean_mae.csv` | Pilot 唔混全縣 MAE；GCN 0.0563／0.0787 唔取代 0.0345 |
| **Core OOT 模型組** | Prev／Ridge／RF／HGB | 同組 | **對等** | `results/family_a_*` | Prev TW 0.0793；US 0.0345 |

---

## 本輪新填（US Extension）

| 產物 | 說明 |
|------|------|
| `us_polls_national_daily_538.csv` | 538 GitHub averages，National，Dem／GOP，cycle 2020＋2024（890 列） |
| `us_national_poll_election_year_proxy.csv` | 選年全國代理：2000／08／12／16 Wiki；**2004＝538 legacy（已填）**；2020／24 538 averages |
| `us_partisan_climate_county_proxy.csv` | MEDSL 縣級 lean＋lag（21787 列）；panel 合併 lag 覆蓋率 100% |
| `us_national_partisan_climate_proxy.csv` | 全國 Dem two-party by year（對 ESC 全國 PROXY） |
| `us_platforms_long.csv` | 2000–2024 D／R 黨綱 URL＋字數＋主題標籤（56 列） |
| `us_tw_socio_layer_snapshot.csv` | 社經層速查 |
| `PROVENANCE.json`／`README.md` | 出處同「唔用」清單 |

腳本：`taiwan-election-data/scripts_build_us_parity_extension.py`（可重跑）。

---

## 公開替代（本輪評估）

詳見 **`docs/剩餘缺口公開替代方案.md`**（2026-10-30）。摘要：

| 缺口 | 公開代替？ | 首選公開來源 |
|------|------------|--------------|
| 縣／鄉鎮歷史民調（兩邊） | **否** | 全國／州級僅 Extension；唔入 Core specification |
| TEDS | **部分** | CSES 公開模組；原民／客家生態；ESC PROXY 已用 |
| ANES | **可下載** | electionstudies.org Data Center（免費；未入模） |
| TW 教育長／學歷面板 | **學歷已下載並入 A+ Extension** | `data/extension_education/`（14219／MOI micst）；≠教育長黨派 |
| US 2004 民調空白 | **已填** | 538 GitHub `pres_pollaverages_1968-2016.csv` → proxy CSV |
| ESC vs lean | **已有 PROXY 對** | `esc_proxies/` ↔ `us_*partisan_climate*`；概念異 |

**未**改 Core specification 數字。本輪已用公開替代做 Extension 分析（見 `docs/公開替代可分析範圍.md`）；ANES／TEDS 微資料仍未入公開 repo。

---

## 仍不對稱（誠實）

1. **TW 學歷長面板已入 Extension／A+ 教育 PROXY**（`data/extension_education/`）；**仍未入 Core specification**；用語「教育長」易誤導——實質係人口學歷；**教育長黨派**兩邊都冇  
2. **US 2004 全國民調年代理已填**（538 `pres_pollaverages_1968-2016.csv` National 2004-11-02）  
3. **日均：** 2020／2024 主檔 + legacy National 摘錄 `us_polls_national_daily_538_legacy_1968_2016_national.csv`  
4. **認同建構唔同**：ESC 態度 ≠ MEDSL 地理 lean；唔好當同一變數做跨國因果  
5. **政綱文本**：TW Wiki 摘錄 vs US 僅 metadata（版權）  
6. **所得／密度定義**、**ACS 靜態** vs TW 滯後序列  
7. **香港因素**僅 TW；US N/A  
8. **TEDS 仍申請**；ANES 雖可公開下載但**未入模**（對稱：兩邊都未做個體解釋模型）  

---

## 使用界線

- 上表 Extension／PROXY **可寫進報告「資料層對等」**；**禁止**把 UniformPollSwing 或 platform ablation MAE 寫進核心設定 主表。  
- `lag_partisan_lean_dem` 若日後入 A+  enrichment，須另開實驗、標記 PROXY，且重跑前先更新 GUIDE——**本輪未改 Core specification 數字**。


## 必備清單對稱（本輪）

**日期：** 2026-10-30 16:27 Asia/Hong_Kong UTC+8 · 詳見 `美台必備數據對稱說明.md`、`必備數據對照清單.md`。

| 層 | TW | US | 對等 |
|----|----|----|------|
| 全國意向民調 | Extension | Extension | 對等 |
| 未表態 | 調查項 | residual PROXY | 層級對等（定義異） |
| 期望民調／正式 house effects | 缺 | 缺 | **兩邊皆缺** |
| CPI／失業 | 有 | 有 | 對等 |
| 消費者信心 | OECD-style CCI（部分年） | UMCSENT | 層級對等（尺度異） |
| 年齡全國 PROXY | MOI | World Bank | 層級對等 |
| 新選民 PROXY | electorate %Δ | VEP %Δ | 層級對等 |
| 滿意度選前 | Tsai 2020/24 | Trump 2020 | 部分對等 |
| 薪資 | 缺 | 缺 | **兩邊皆缺** |
| MC DEMO | 有 | 有 | 對等（示範） |

**未改 Core specification。**

