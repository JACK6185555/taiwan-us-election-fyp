# 資料政策：只用公開資料

日期：2026-12-18。

本專案的模型、空間實驗、跨國實驗和附錄，只用已經在資料夾裡、無需登入、無需付費、無需申請的公開檔。TEDS、SRDA、ESC 官方 Excel、ANES、CES、Cook PVI、Catalist 和商業民調庫不進模型，也不再列為待辦。核心 MAE 維持臺灣上一屆 **0.0793**、美國上一屆 **0.0345**。

## 已經使用的公開來源

| 層 | 臺灣 | 美國 |
|----|------|------|
| 開票 | 中選會縣市總統有效票 | MIT Election Data and Science Lab 縣級總統開票，CC0，DOI [10.7910/DVN/VOQCHQ](https://doi.org/10.7910/DVN/VOQCHQ) |
| 失業 | 主計總處人力資源調查，data.gov.tw 資料集 6640，選舉年前一年 | USDA ERS 縣級年失業 |
| 所得、密度 | 財政部／內政部縣市彙總，取選舉年前最近一年 | ERS 家戶所得；已存的 ACS 2016–2020 五年縣級抽取檔作密度與所得備援。沒有用需要金鑰的 Census API 重抓 |
| 教育 | 內政部大專以上人口比例，data.gov.tw 14219，只在 A+ Extension | ERS 學士以上比例的公開波次，在縣級面板裡是波次靜態 |
| 全國態度 | ESC 公開趨勢的轉載 PROXY（`data/esc_proxies/`）。這是公開圖表的轉錄，標明不是官方 Excel | 由公開開票算出的縣級民主黨兩黨份額相對全國的偏離 |
| 全國民調 | 既有全國長表，Extension | FiveThirtyEight 公開 `pres_pollaverages_1968-2016.csv` 補 2004，加上後續全國年代理 |
| 空間邊 | 縣市共邊 | 公開縣界做出的 Queen 邊（9,072 對） |
| 平台文字 | PTT HatePolitics 公開頁、既有 Reddit 檢查點、既有 X 帖、Bluesky 與 Mastodon 公開 API。文字只評分 | 同上，依國家分開 |

訓練折裡的社經缺值用該折訓練集的中位數填，沒有用調查微資料填。

## 公開檔沒有、因此不寫進結果的東西

- 縣市或鄉鎮、跨 2012–2024 的選前民調面板。全國民調留在 Extension，UniformPollSwing 0.0266 與 History+Poll Ridge 0.0611 不和 0.0793、0.0345 放在同一張主表。
- 個人統獨、政黨認同、獨立選民係數，以及把全國調查下推到鄉鎮的 MRP。ESC 全國 PROXY 只描述全國氣候。
- 外省／本省籍貫的縣市長面板、Cook PVI、商業投票檔。
- ANES Time Series Cumulative 的說明頁對公眾開放。2026-12-18 用學術識別去讀 CSV 得到 HTTP 403，沒有改裝瀏覽器下載，檔案不在本專案裡。

解釋章可以並讀文獻裡的個人機制。那些係數屬於文獻，不是本專案估出來的數字。

## 相關舊頁

`docs/TEDS_ACCESS.md`、`docs/report_when_data_unavailable.md`、`docs/remaining_gaps_public_substitutes.md` 保留申請步驟，供日後若另行取得時對照。它們不是目前的作業清單。
