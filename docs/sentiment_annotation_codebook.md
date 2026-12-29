# 近兩屆情緒標註說明

檔案：`data/sentiment_integrated/annotation_sample_2020_2024.csv`  
只填 `human_tone` 和 `human_note`。不要打開 `results/sentiment_recent_two_robustness/annotation_sample_key.csv`。

每一列是一篇已經分到某個陣營的帖。`side` 是 DPP、KMT、DEM 或 GOP。標的是這篇文字對 **該陣營** 的語氣，不是誰當選。

| human_tone | 什麼時候用 |
|------------|------------|
| pos | 稱讚該陣營、看好它、或主要在攻擊對手 |
| neg | 批評、嘲諷、看壞該陣營 |
| neu | 新聞標題、時程、轉述，看不出評價 |

同一篇若同時攻擊兩邊，標 neu，並在 `human_note` 寫「兩邊」。只看 `text` 欄。PTT 和 Reddit 只有標題。
