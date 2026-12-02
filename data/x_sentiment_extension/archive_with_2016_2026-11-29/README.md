# X sentiment Extension（全國試點＋2016 擴充）

- **Not Core specification.** National election-year × entity aggregates only. No county join.
- 主試點：2020／2024，506 篇（2026-10-30）。歸檔：`archive_pilot_2026-10-30/`。
- 2016 擴充：168 篇（2026-11-29）。Query：`queries_2016_expansion.json`（類比重建，不是 2020／2024 精確字串複本）。
- Rebuild scores: `python scripts/build_x_sentiment_extension.py`
- 匯報用說明：`docs/情緒分析延伸說明.md`；技術說明：`docs/X情緒特徵Extension說明.md`
- Raw pages from Grok Bot X MCP `search_posts_all`（no HTML scrape, no user API keys）.
