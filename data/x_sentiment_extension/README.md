# X sentiment Extension（全國試點＋2016 擴充）

- **Not Core specification.** National election-year × entity aggregates only. No county join.
- 主試點：2020／2024，506 篇（2026-10-30）。歸檔：`archive_pilot_2026-10-30/`。
- 2016 擴充：168 篇（2026-11-29）。Query：`queries_2016_expansion.json`（類比重建，不是 2020／2024 精確字串複本）。
- Rebuild scores: `python scripts/build_x_sentiment_extension.py`
- 匯報用說明：`docs/情緒分析延伸說明.md`；技術說明：`docs/X情緒特徵Extension說明.md`
- Raw pages from Grok Bot X MCP `search_posts_all`（no HTML scrape, no user API keys）.

- 更多頁 2020／2024：1,027 則新帖（`queries_more_pages_2020_2024.json`）。中段補頁：232 則（`queries_30d_fill.json`，11 次官方搜尋）。長表合計 1,933 列。
- 選前 30 日六場興情（當地日、不含投票日）：`docs/選前30日X興情_2016_2020_2024.md`。3／4 主結論仍只以 506 帖定義；分樣本差見 `results/x_sentiment_extension/sentiment_differential_by_sample_set.csv`。
- Official public search only; not a web crawler.

- 2026-11-30 每週分箱：`expansion_weekly_bins`（1,687 則實體列）。說明：`docs/情緒分析改善說明.md`。3／4 仍只以 506 帖定義。
