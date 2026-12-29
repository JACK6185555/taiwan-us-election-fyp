# 交件入口

日期：2026-12-18。評閱只看下面這條線。

1. 主文：`docs/fyp_report/指南對齊_完成稿.md`
2. 投票預測與情緒分開：`docs/vote_forecast_and_sentiment.md`
3. 公開資料清單：`docs/public_data_only.md`
4. 核心數字：
   - 臺灣 `results/family_a_county_presidential/family_a_mean_metrics.csv`：上一屆 **0.0793**，Random Forest **0.1033**，HistGradientBoosting 0.1189，Ridge 0.1786
   - 美國 `fyp_us_core/results/family_a_us_mean_metrics.csv`：上一屆 **0.0345**
5. `analysis/taiwan_core/` 裡的 Random Forest 0.1041 是另一次重跑。排序相同，不進主表。
6. `docs/fyp_report/TW_Election_Forecast_FYP_Report_v2.docx` 用了另一套研究問題，而且把 UniformPollSwing 0.0266 寫進主線。這一份不交。

核心 MAE 沒有因為共享編碼器、k-NN 圖或區間實驗改寫。那些結果都在各自的 CSV，並在主文第 6、7 節說明。
