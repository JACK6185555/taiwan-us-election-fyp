# 剩餘缺口：公開替代方案（誠實評估）

**2026-12-18：** 專案已鎖定只用公開資料。本頁 2026-10-30 的「可下載 ANES」沒有執行：學術識別讀 CSV 得到 HTTP 403，檔案不在專案裡。見 `docs/public_data_only.md`。

**日期：** 2026-10-30（Asia/Hong_Kong, UTC+8）  
**問題：** 對等表寫咗仲缺嘅層，有冇其他**公開**資料可以代替？  
**原則：** 唔爬登入牆／付費庫；唔捏造數字；**Core specification 主表唔改**；Extension／PROXY 可寫報告敘事。  
**對照：** `docs/美台資料對等表.md`、`docs/待申請資料清單.md`、`docs/縣市民調缺口說明.md`、`docs/申請資料未取得時之報告說明.md`。

---

## 一句總答

| 缺口 | 可否公開代替？ |
|------|----------------|
| A. 縣／鄉鎮歷史民調面板（TW＋US） | **否**（真替代冇）；全國／州級可作 Extension 敘事 |
| B. TEDS 個體微資料 | **部分**（CSES／原民·客家生態 PROXY；唔等於 TEDS） |
| C. ANES 個體微資料 | **可直接公開下載**（ANES 本體已免費公開；CES／GSS 作備援） |
| D. TW「教育」長面板 vs US `education_rate` | **已組入 A+ Extension**（MOI 14219／micst → `lag_education_rate`）；**唔係**教育長政治傾向；**未入 Core specification** |
| E. US 2004 全國民調年代理空白 | **已填**（538 GitHub 1968–2016 → proxy；見 Extension 準確度表） |
| F. 認同：ESC PROXY vs partisan lean | **已有對稱 PROXY 對**；概念唔同，唔好當同一變數 |

**必須繼續標「申請／缺」：** TEDS、ESC 官方 Excel、縣市／鄉鎮選前民調歷史面板、外省／本省縣市長面板、Cook PVI 訂閱檔、Catalist 等商業檔。

---

## 總表

| 缺口 | 可否公開代替 | 建議替代（路徑／URL） | 能做到／做唔到 | 對 Core specification／報告影響 |
|------|--------------|------------------------|----------------|----------------------|
| **A1 TW 縣／鄉鎮歷史民調** | **否**（真面板） | 已有全國：`data/extension_poll_platform/taiwan_polls*.csv`；gohomi API 僅近況地方選（https://news.gohomi.win/api/daily/polls）；大學／媒體縣市數字多係新聞稿／PDF，唔係機器可讀跨屆面板 | 做到：全國 UniformPollSwing Extension。做唔到：縣市標籤準確度、Linzer 式民調動態更新 | Core specification **唔入** poll；報告繼續用 `縣市民調缺口說明.md` |
| **A2 US 縣級歷史民調** | **否**（真縣級） | 州級弱 PROXY：Wiki *Statewide opinion polling for the 2004…* 等；538 州／全國 averages（見 E）；RCP 歷史頁多需瀏覽、唔保證 bulk CSV；無穩定公開「全縣×屆」民調面板 | 做到：州級／全國氣候敘事。做唔到：縣級 poll_index | 同 A1；州數字**唔好**當縣特徵入 A |
| **B TEDS** | **部分** | ① 已用 ESC 公開 PROXY：`data/esc_proxies/`（https://esc.nccu.edu.tw/）；② **CSES** 含臺灣模組、公開下載（https://cses.org/data-download/）—個體但題幹／樣本≠完整 TEDS 系列；③ 原住民縣市／鄉鎮：data.gov.tw [176081](https://data.gov.tw/dataset/176081)、[18650](https://data.gov.tw/dataset/18650)、SE GIS；④ 客家：data.gov.tw [73163](https://data.gov.tw/dataset/73163)（多為全國／推估；重點發展區 [162466](https://data.gov.tw/dataset/162466)）；⑤ 開票啟發式（藍綠結構）= 結果唔係態度 | 做到：全國態度氣候＋生態族群結構 PROXY＋可選 CSES 個體對照。做唔到：TEDS 全系列黨性／統獨／候選人評價、可靠 MRP 到鄉鎮 | 解釋線仍限文獻＋PROXY；**唔**估計「統獨升一級→勝算」類個人效應；CSES 若用須另 provenance、**勿**覆蓋 Core specification |
| **C ANES** | **是（本體公開）** | ① **ANES Time Series／Cumulative（1948–2024）** 官網免費下載、2023-06 起唔使登入：https://electionstudies.org/data-center/ ；② **CES／CCES** Harvard Dataverse 公開（累積 Common Content DOI [10.7910/DVN/II2DB6](https://doi.org/10.7910/dvn/ii2db6)；入口 https://tischcollege.tufts.edu/research-faculty/research-centers/cooperative-election-study/data-downloads ）；③ **GSS** NORC 免費：https://gss.norc.org/get-the-data.html ；④ Pew ATP：要免費帳＋條款（https://www.pewresearch.org/datasets/）；⑤ Catalist／商業投票檔＝**唔可用** | 做到：美方個體黨性／感覺溫度計／投票回憶（解釋線對稱 TEDS 角色）。做唔到：自動變成縣級生態特徵；條款禁止再分發時唔好推公開 GitHub | 對等表可改寫「ANES＝公開可下載、未入模」；仍**未入 Core specification**；下載後私有路徑＋provenance |
| **D TW 教育長／教育面板** | **學歷：已入 A+ Extension；教育長傾向：否** | 對齊 US `education_rate`（ERS 學歷）應用：**人口教育程度**，唔係教育局長黨派。① data.gov.tw [14219](https://data.gov.tw/dataset/14219) 15歲以上高等教育程度按區域；② SE GIS「行政區15歲以上人口教育程度統計_縣市」CSV（segis.moi.gov.tw）；③ 內政部人口統計年刊教育程度表；④ 教育部縣市統計指標（學校／教師數＝**弱 PROXY**，https://depart.moe.edu.tw/ED4500/ ） | 做到：縣市大專以上比例長序列，與 US bachelor／education_rate **層級對等**。做唔到：教育長／教育局「政治傾向」面板（兩邊公開都冇） | 若日後建 `lag_education_rate` 只作文獻／A+ 實驗、標 PROXY；**本輪唔重跑 MAE**。報告應澄清：對等表「教育長」用語易誤導，實質缺口係 **TW 學歷長面板** |
| **E US 2004 全國民調空白** | **已填** | **首選：** 538 GitHub `pres_pollaverages_1968-2016.csv`（含 **2004,National** 日均）https://github.com/fivethirtyeight/data/blob/master/polls/pres_pollaverages_1968-2016.csv ；raw：https://raw.githubusercontent.com/fivethirtyeight/data/master/polls/pres_pollaverages_1968-2016.csv 。次選：PollingReport 2004 彙整頁（人工摘最終列）https://www.pollingreport.com/2004.htm ；州級 Wiki；Roper iPoll **微資料要會員**（只適引用公開摘要，唔當 bulk 下載）。ANES 2004 feeling thermometers＝態度 PROXY，**唔係** horse-race 民調日均 | 做到：補 `us_national_poll_election_year_proxy.csv` 2004 列＋可選擴日均檔。做唔到：用 Roper 微資料當「免費全國日均」 | Extension only；補完後對等表可去掉「2004 NaN」；**唔改** Core specification |
| **F 認同氣候建構異** | **概念對等已有；無「同一變數」替代** | **建議報告用 PROXY 對：** TW `data/esc_proxies/esc_national_election_year_proxy.csv`（認同／統獨／稀疏黨性）↔ US `data/us_parity_extension/us_national_partisan_climate_proxy.csv`（全國 Dem two-party）＋縣級 `us_partisan_climate_county_proxy.csv`（`lag_partisan_lean_dem`）。進階（可選、未入模）：TW CSES／ESC Excel；US ANES party ID／thermometers 全國加總 | 做到：兩邊都有「全國氣候刻度」＋US 另有縣級地理 lean。做唔到：把 ESC 態度當成 Cook PVI 或 ANES 個人認同嘅跨國因果等同 | 報告寫「建構對等、概念異」；禁止跨國當同一係數；Core specification 本輪**未**併 lean |

---

## 按優先：若只補公開層，建議次序

1. **E（已完成）**：538 填 2004 → `us_national_poll_election_year_proxy.csv`；準確度見 `results/extension_poll_platform/`。  
2. **D（已完成 Extension）**：MOI 大專以上率 → `data/extension_education/` + `results/extension_education_a_plus/`（**唔改 Core specification**）。  
3. **C（解釋線）**：下載 ANES CDF／CES cumulative 到**私有**路徑，寫解釋章；唔入 Core specification。  
4. **B（解釋線）**：可選 CSES Taiwan 模組；族群生態僅結構 PROXY。  
5. **A**：維持缺口；唔虛構縣市民調。

---

## 仍必須「申請／缺」清單（唔好話已經代替到）

| 項目 | 點解公開代替唔夠 |
|------|------------------|
| **TEDS** 全系列微資料 | CSES／ESC PROXY 題幹、波次、樣本設計唔等同；MRP／個人統獨係數仍缺 |
| **ESC 官方趨勢 Excel** | 公開圖／Wiki 轉載 ≠ 官方完整政黨偏好數列 |
| **縣市／鄉鎮選前民調歷史面板** | 兩邊都無機器可讀跨屆公開檔 |
| **外省／本省籍貫縣市長面板** | 客家公開檔偏全國；籍貫結構仍缺 |
| **Cook PVI、Catalist 等** | 訂閱／商業；專案規則唔用 |

申請步驟仍見：`docs/待申請資料清單.md`、`docs/TEDS_ACCESS.md`、`docs/ESC_SOURCES_AND_ACCESS.md`。

---

## 使用界線（重申）

- 本頁列公開替代極限；**未**改 Core specification MAE。  
- **已做：** 538 填 2004＋poll 準確度；MOI 教育率 A+ Extension（`scripts/run_public_substitute_analyses.py`）。  
- Extension／PROXY 可寫「資料層對等／限制」；禁止把 poll／教育 Extension MAE 併入核心設定 主表。  
- 能力範圍見 `docs/公開替代可分析範圍.md`。

*本 memo 服務老師報告／論文限制段；數字以 `docs/SUBMISSION_AUDIT.md` 定稿為準。*


---

## G. X（Twitter）情緒／聲量（本輪試點）

| 缺口／想法 | 可否公開代替 | 建議替代 | 能做到／做唔到 | 對 Core specification／報告影響 |
|------------|--------------|----------|----------------|----------------------|
| **G X 情緒／政綱評論 feature** | **部分（全國 Extension）** | Grok Bot 內建 X MCP `search_posts_all`（**唔** HTML 爬蟲）；見 `docs/X情緒特徵Extension說明.md`；產物 `data/x_sentiment_extension/`、`results/x_sentiment_extension/` | 做到：選年×實體全國 mean／正負比／聲量／陣營差（試點 4 屆 3 同向）。做唔到：縣市 join、全民代表、因果、穩定跨屆全量 | **Extension only**；**唔入** Core specification；TW2024 差分已反向——報告必須誠實寫限制 |

