# 資料總覽網頁

整理日：2026-12-02

`index.html`、`data.js`、`extra.js`、`charts_extra.js`、`maps.js` 與 `i18n.js` 放在一起。直接打開 `index.html` 即可，不需要網路。左側是章節導覽，頁面上方可切換中文與 English，選舉年是下拉選單。各縣市得票地圖的顏色是該縣市得票最高的政黨。另外有政黨得票率走勢、連續色階的各區熱力圖、投票數對選舉人，以及八個年齡組的折線和熱力圖。經濟概況用全國名目 GDP、失業率、戶籍人口、每人每月薪資與職缺率。主計總處沒有平均週薪，頁面沒有把月薪換算成週薪。薪資與職缺率在 `extra.js`，原始表在 `socio/earnings_monthly_annual.csv` 與 `socio/vacancy_rate_national.csv`。

內容來自上一層的 `cec`、`socio`、`gdp`。沒有寫進核心預測模型。縣市國內生產毛額維持未編製；普查圖是企業單位生產毛額。

重新產生 `data.js` 時，用整理這些 CSV 的程式讀表，不要手改頁內數字。

美國頁是 `us.html`，對照頁是 `compare.html`，2026-12-18 的縣級預測結果是 `results.html`。頁面上方可在台灣、美國、對照、研究結果之間切換。美國總統得票來自 MIT 1976–2024 表，經濟數列來自 FRED 上的 BEA、BLS 與 Census。八個選舉年的全國與各州都有 7 月 1 日常住 18 歲以上人口，投票率是總統總票數除以該人口。學士以上只填 2024 年 ACS 1-year，其餘選舉年留白。名目 GDP 與家庭所得不把新臺幣和美元畫在同一條軸。年齡與學歷由上一層 `us/merge_census_age.py` 寫入；不要用 `us/build_us_data.py` 覆蓋這份 `us_data.js`。
