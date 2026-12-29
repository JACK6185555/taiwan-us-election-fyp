# 美國選舉與全國統計

`1976-2024-president.csv` 是 MIT Election Data and Science Lab 的總統得票，doi:10.7910/DVN/42MVDX。`build_us_data.py` 會讀這份表，並從 FRED 下載失業、人口、家庭所得中位數、州名目 GDP、全國名目 GDP、實質 GDP、平均週薪、職缺開口率與勞動力參與率，寫到 `../viz/us_data.js`。州界寫到 `../viz/us_map.js`。

選舉人團當選人是寫死的歷史結果。2000 與 2016 年不依普選票最大值。

年齡組和 18 歲以上人口已由 `merge_census_age.py` 寫進 `../viz/us_data.js`：八個選舉年的全國和 51 個州與特區都是人口普查局 7 月 1 日常住人口。投票率是總統總票數除以該 18 歲以上人口。1996 年各州是 ST-99-40（2000 年 8 月估計），全國 1996 是 1990–2000 跨普查修正，沒有強迫加總一致。學士以上只填 2024 年 ACS 1-year B15003；1996、2000、2004、2008、2012、2016、2020 沒有同年 1-year 表，留白。州名目 GDP 是 BEA 的 NGSP，不是臺灣的普查生產毛額。這部電腦下載不了人口普查局檔案，不要重跑 `build_us_data.py` 覆蓋這份 `us_data.js`。

執行：

```
python build_us_data.py
```
