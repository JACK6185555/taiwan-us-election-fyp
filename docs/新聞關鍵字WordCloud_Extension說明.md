# 新聞媒體關鍵字 Word Cloud — Extension 說明

**日期：** 2026-12-01T20:52:34+08:00（Asia/Hong_Kong, UTC+8）  
**狀態：** **Extension 試點完成**；**唔改 Core specification、鎖定 MAE、v3 正式報告、儀表板 HTML、亦未 git push**  
**問題來源：** 用戶想「拍一啲新聞媒體」做選舉評價，抽取關鍵字，再按各政黨、各候選人做 Word Cloud。

---

## 一句結論

已用 **公開新聞 RSS**（經 Internet Archive 歷史快照）收集選前視窗嘅**標題＋截斷摘要**，按**政黨**同**總統候選人兩個獨立軸**分桶，再用 jieba／英文 token 抽出關鍵字同詞雲。

**呢啲係新聞標題詞頻，唔係選民意見、唔係因果、唔係點樣拉中間選民、亦唔係 Core 特徵權重。**

對照：`data/extension_issue_news/` 裏面係 **X 公開搜尋帖文**，唔係新聞文章（該批 PROVENANCE 已記錄 GDELT 於 2026-10-30 回 429）。`results/x_sentiment_extension/newswire_flags.csv` 只係標咗部分 X 帖可能來自通訊社帳號，**仍然係 X 語料**，今次無當新聞媒體語料用。

---

## 實際用到、有結果嘅來源

**主來源：Internet Archive Wayback Machine** 對公開／官方 RSS 嘅歷史快照。

- CDX API：`https://web.archive.org/cdx/search/cdx`
- 原始 XML：`https://web.archive.org/web/{timestamp}id_/{original}`
- 只收標題、連結、日期、最多 400 字嘅摘要；**無轉載全文、無爬付費牆正文**。

### 視窗（當地曆日，含首尾）

| 國／年 | 當地時區 | 視窗 | 選舉日 |
|--------|----------|------|--------|
| TW 2024 | Asia/Taipei | 2023-12-01～2024-01-12 | 2024-01-13（唔計入選前日窗） |
| US 2024 | America/New_York | 2024-10-01～2024-11-05 | 2024-11-05 |

**未做** TW 2020／US 2020：同一方法原則上可用，今次優先完成 2024 試點。

### 標題則數

- **合計：7955** 則去重後標題
- **TW 2024：5537** 則（2023-12-01～2024-01-12，台灣日期）
- **US 2024：2418** 則（2024-10-01～2024-11-05，美東日期）

#### TW 2024 按媒體

- 自由時報：3464 則
- ETtoday：1592 則
- Taipei Times：294 則
- 中央社 Focus Taiwan（英文）：82 則
- 公視新聞：75 則
- Yahoo奇摩新聞：30 則

#### US 2024 按媒體

- CBS News：628 則
- The Hill：365 則
- NPR Politics：320 則
- Fox News：284 則
- New York Times：247 則
- Washington Post：206 則
- ABC News：192 則
- BBC News (US & Canada)：162 則
- Politico：14 則

#### 各實體（單實體桶；共同提及另計）

**台灣 2024 候選人：** 賴清德 548 則；侯友宜 407 則；柯文哲 338 則；共同提及 408 則。

**台灣 2024 政黨：** 民進黨 775 則；國民黨 540 則；民眾黨 257 則；共同提及 1138 則。

**美國 2024 候選人：** Kamala Harris 242 則；Donald Trump 487 則；共同提及 369 則。

**美國 2024 政黨：** Democratic Party 99 則；Republican Party 265 則；共同提及 48 則。

CDX 快照數（收集用）：

- TW2024 自由時報 `https://news.ltn.com.tw/rss/politics.xml`：48 個不同內容快照
- TW2024 自由時報 `https://news.ltn.com.tw/rss/all.xml`：53 個不同內容快照
- TW2024 ETtoday `https://feeds.feedburner.com/ettoday/news`：32 個不同內容快照
- TW2024 公視新聞 `https://news.pts.org.tw/xml/newsfeed.xml`：3 個不同內容快照
- TW2024 Taipei Times `https://www.taipeitimes.com/xml/index.rss`：6 個不同內容快照
- TW2024 中央社 Focus Taiwan（英文） `https://feeds.feedburner.com/rsscna/engnews`：2 個不同內容快照
- TW2024 風傳媒 `https://www.storm.mg/feeds`：1 個不同內容快照
- TW2024 新頭殼 `https://www.newtalk.tw/rss`：1 個不同內容快照
- TW2024 Yahoo奇摩新聞 `https://tw.news.yahoo.com/rss/politics`：1 個不同內容快照
- US2024 CBS News `https://www.cbsnews.com/latest/rss/politics`：185 個不同內容快照
- US2024 NPR Politics `https://feeds.npr.org/1014/rss.xml`：132 個不同內容快照
- US2024 The Hill `https://thehill.com/news/feed/`：78 個不同內容快照
- US2024 Washington Post `http://feeds.washingtonpost.com/rss/politics`：73 個不同內容快照
- US2024 New York Times `https://rss.nytimes.com/services/xml/rss/nyt/Politics.xml`：26 個不同內容快照
- US2024 BBC News (US & Canada) `https://feeds.bbci.co.uk/news/world/us_and_canada/rss.xml`：21 個不同內容快照
- US2024 ABC News `https://abcnews.go.com/abcnews/politicsheadlines`：8 個不同內容快照
- US2024 Fox News `https://moxie.foxnews.com/google-publisher/politics.xml`：24 個不同內容快照
- US2024 Politico `https://rss.politico.com/politics-news.xml`：1 個不同內容快照

---

## 方法規則

### 政黨同候選分軸，唔自動繼承

提到「賴清德」**唔等於**呢則係民進黨新聞，除非標題／摘要亦出現民進黨／民主進步黨／DPP／Democratic Progressive Party 等字典入面嘅政黨寫法。美國同樣：提到 Harris **唔自動**算 Democratic Party。

### 共同提及（co-mention）

同一軸上：

- 只提到 **一個** 實體 → 入該實體嘅單實體詞雲；
- 提到 **兩個或以上** 實體 → **唔入** 單實體詞雲，改入該軸嘅 **CO_MENTION** 桶（另有表同圖）；
- 兩軸互相獨立（一則可以同時入「賴清德」候選人雲，又入「民進黨」政黨雲，只要兩邊都係單實體命中）。

### 姓名／黨名變體（完整正則見 `data/extension_news_wordcloud/name_dictionary.json`）

- 賴清德：賴清德、賴副總統、副總統賴、William Lai、Lai Ching-te
- 侯友宜：侯友宜、Hou Yu-ih、Hou You-yi
- 柯文哲：柯文哲、柯P／柯Ｐ、Ko Wen-je、Mayor Ko
- 民進黨：民進黨、民主進步黨、DPP、Democratic Progressive Party
- 國民黨：國民黨、中國國民黨、KMT、Kuomintang
- 民眾黨：民眾黨、台灣／臺灣民眾黨、Taiwan People's Party（**唔用**單獨 TPP，以免同 Trans-Pacific Partnership 混淆）
- Kamala Harris：Kamala Harris、Vice President／VP Harris、Harris-Walz、單獨 Harris（但排除 Harris County／Harris Co.／Harris Township）
- Donald Trump：Donald Trump、President Trump、Trump、Trump-Vance
- Democratic Party：Democratic Party、Democrats／Democrat／Dems／DNC，以及 Democratic nominee／candidate 等；**唔用**單獨「democratic」（避免 democratic institutions）
- Republican Party：Republican Party、Republicans／Republican、GOP、RNC

### 關鍵字

- 中文：jieba（`dict.txt.big`＋自訂人名／黨名，避免名被切碎）＋停用詞；單字通常剔除。
- 英文：字母 token、長度至少 3、停用詞＋泛用選舉程序字（election、president、candidate、vote、campaign 等）剔除。
- 預設詞雲 **唔顯示該實體自己嘅名**，等議題詞浮出嚟。
- 輸出表欄位：`term, count, n_docs`（次數同出現則數）。

語氣分數**今次無做**（避免生造「憤怒／希望 %」）。

---

## 各主要實體前約 8 個關鍵字（單實體雲）

次數＝語料內出現次數；n_docs＝至少出現一次嘅標題則數。全部由上述標題／摘要實數統計，**無編造**。

### TW 2024 賴清德（n=548）

- 民進黨（次數 670，出現於 497 則）
- 立委（次數 309，出現於 220 則）
- 國民黨（次數 230，出現於 164 則）
- 蕭美琴（次數 193，出現於 128 則）
- 蔡英文（次數 139，出現於 73 則）
- 造勢（次數 120，出現於 95 則）
- 總部（次數 99，出現於 91 則）
- 萬里老家（次數 94，出現於 78 則）

### TW 2024 侯友宜（n=407）

- 國民黨（次數 526，出現於 373 則）
- 民進黨（次數 218，出現於 146 則）
- 趙少康（次數 193，出現於 114 則）
- 立委（次數 150，出現於 112 則）
- 造勢（次數 107，出現於 76 則）
- 市長（次數 79，出現於 60 則）
- 高雄（次數 68，出現於 37 則）
- 凱旋（次數 64，出現於 31 則）

### TW 2024 柯文哲（n=338）

- 民眾黨（次數 429，出現於 307 則）
- 民進黨（次數 144，出現於 89 則）
- 國民黨（次數 138，出現於 89 則）
- 立委（次數 119，出現於 87 則）
- 造勢（次數 114，出現於 74 則）
- 吳欣盈（次數 63，出現於 32 則）
- 支持者（次數 59，出現於 45 則）
- 現場（次數 56，出現於 42 則）

### TW 2024 民進黨（n=775）

- 賴清德（次數 761，出現於 365 則）
- 立委（次數 617，出現於 403 則）
- 蕭美琴（次數 389，出現於 201 則）
- 選區（次數 231，出現於 176 則）
- 蔡英文（次數 190，出現於 99 則）
- 造勢（次數 147，出現於 116 則）
- 支持（次數 134，出現於 101 則）
- 新北（次數 104，出現於 67 則）

### TW 2024 國民黨（n=540）

- 侯友宜（次數 588，出現於 266 則）
- 立委（次數 316，出現於 219 則）
- 趙少康（次數 283，出現於 140 則）
- 選區（次數 111，出現於 90 則）
- 市長（次數 101，出現於 73 則）
- 造勢（次數 97，出現於 70 則）
- 高雄（次數 89，出現於 52 則）
- 韓國瑜（次數 88，出現於 42 則）

### TW 2024 民眾黨（n=257）

- 柯文哲（次數 429，出現於 184 則）
- 吳欣盈（次數 130，出現於 58 則）
- 立委（次數 101，出現於 70 則）
- 造勢（次數 73，出現於 47 則）
- 支持者（次數 47，出現於 36 則）
- 分區（次數 45，出現於 34 則）
- 現場（次數 44，出現於 32 則）
- 黃國昌（次數 40，出現於 18 則）

### US 2024 Kamala Harris（n=242）

- biden（次數 55，出現於 33 則）
- michigan（次數 40，出現於 25 則）
- state（次數 29，出現於 21 則）
- rally（次數 27，出現於 20 則）
- support（次數 24，出現於 21 則）
- battleground（次數 24，出現於 22 則）
- pennsylvania（次數 24，出現於 16 則）
- obama（次數 23，出現於 14 則）

### US 2024 Donald Trump（n=487）

- rally（次數 107，出現於 73 則）
- pennsylvania（次數 66，出現於 46 則）
- biden（次數 60，出現於 41 則）
- state（次數 59，出現於 44 則）
- musk（次數 55，出現於 30 則）
- house（次數 50，出現於 41 則）
- case（次數 49，出現於 29 則）
- republican（次數 44，出現於 39 則）

### US 2024 Democratic Party（n=99）

- harris（次數 65，出現於 37 則）
- trump（次數 48，出現於 29 則）
- house（次數 28，出現於 23 則）
- kamala（次數 25，出現於 22 則）
- state（次數 23，出現於 16 則）
- sen（次數 14，出現於 8 則）
- race（次數 14，出現於 11 則）
- white（次數 13，出現於 10 則）

### US 2024 Republican Party（n=265）

- trump（次數 160，出現於 102 則）
- harris（次數 96，出現於 56 則）
- vance（次數 62，出現於 36 則）
- sen（次數 60，出現於 47 則）
- senate（次數 60，出現於 34 則）
- house（次數 48，出現於 31 則）
- state（次數 45，出現於 37 則）
- donald（次數 43，出現於 41 則）

---

## 輸出檔（絕對路徑）

- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/TW2024_candidate_賴清德.png` （TW2024 / candidate / 賴清德，n=548）
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/TW2024_candidate_侯友宜.png` （TW2024 / candidate / 侯友宜，n=407）
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/TW2024_candidate_柯文哲.png` （TW2024 / candidate / 柯文哲，n=338）
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/TW2024_candidate_CO_MENTION.png` （TW2024 / candidate / CO_MENTION，n=408）
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/TW2024_party_民進黨.png` （TW2024 / party / 民進黨，n=775）
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/TW2024_party_國民黨.png` （TW2024 / party / 國民黨，n=540）
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/TW2024_party_民眾黨.png` （TW2024 / party / 民眾黨，n=257）
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/TW2024_party_CO_MENTION.png` （TW2024 / party / CO_MENTION，n=1138）
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/US2024_candidate_Kamala_Harris.png` （US2024 / candidate / Kamala Harris，n=242）
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/US2024_candidate_Donald_Trump.png` （US2024 / candidate / Donald Trump，n=487）
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/US2024_candidate_CO_MENTION.png` （US2024 / candidate / CO_MENTION，n=369）
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/US2024_party_Democratic_Party.png` （US2024 / party / Democratic Party，n=99）
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/US2024_party_Republican_Party.png` （US2024 / party / Republican Party，n=265）
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/US2024_party_CO_MENTION.png` （US2024 / party / CO_MENTION，n=48）
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/tw2024_comparison_grid.png`
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/us2024_comparison_grid.png`
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/keywords_by_entity.csv`
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/entity_headline_counts.csv`
- `/workspace/taiwan-us-election-fyp-push/data/extension_news_wordcloud/headlines.csv`
- `/workspace/taiwan-us-election-fyp-push/data/extension_news_wordcloud/PROVENANCE.json`
- `/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/PROVENANCE.json`

獨立預覽頁（**唔取代** `美台選舉預測_儀表板_zh.html`）：`/workspace/taiwan-us-election-fyp-push/results/extension_news_wordcloud/preview.html`

可重現：

```bash
.venv-news-wc/bin/python scripts/build_news_wordcloud_extension.py --analyze
# 若要重新向 Internet Archive 取快照：
.venv-news-wc/bin/python scripts/build_news_wordcloud_extension.py --collect
```

---

## 誠實限制

1. **標題＋短摘要 ≠ 全文**，議題用字可能只喺正文。
2. **媒體組合唔均衡**：只包括視窗內「有被 Internet Archive 收錄」嘅公開 RSS。台灣側偏重自由時報、ETtoday；中央社中文、聯合報、中國時報嘅 RSS 快照喺視窗內**找不到**（見探測）。美國側主體係 CBS、NPR、The Hill、Washington Post、NYT、BBC、ABC；主收集結束後嘅探測發現 Fox News moxie 政治 RSS 有 24 個快照、Politico 有 1 個，已用同一方法補收（唔係第二次全量 collect）。AP 官方 index RSS 同 Fox 舊 politics feed 仍然係 0 個快照。呢個係檔案庫偏誤，唔係「全國媒體平均」。
3. 樣本係「一啲」新聞嘅試點，RSS 快照之間會漏走已滾出 feed 嘅稿。
4. **詞頻 ≠ 因果**，亦唔等於點樣吸引中間選民，更唔係 Core 模型特徵權重。
5. **新聞用字 ≠ 選民情緒／民意**。
6. 唔好把 Core 兩黨得票率當成新聞指標。
7. Harris 單獨出現時已排除 Harris County 等地理用法，但仍可能有極少量同名誤傷；民眾黨英語唔用單獨 TPP。

---

## 失敗同探測紀錄

### GDELT DOC 2.0

今次再試 GDELT，結果如下（**無編造文章數**）：

```
{
  "api": "https://api.gdeltproject.org/api/v2/doc/doc",
  "note": "A recent-window ArtList (timespan=7d) returned HTTP 200 on 2026-12-01, confirming the API is up. Official docs: ArtList is limited to roughly the last 3 months, which excludes the 2024 election windows. A single historical ArtList call for 2023-12-01..2024-01-12 returned HTTP 429; no further GDELT requests were issued in this script (no hammering). Timeline modes can go back to 2017 but do not provide headlines for word clouds. ngrams were not used (not document-level, cannot split cleanly by candidate vs party).",
  "historical_artlist_status": "HTTP 429 on 2026-12-01 (Asia/Hong_Kong); not retried",
  "recent_artlist_status": "HTTP 200 on 2026-12-01 for timespan=7d (outside the FYP windows; not used as the corpus)",
  "used_in_corpus": false
}
```

補充：GDELT 官方說明 ArtList 預設／實際只覆蓋約**最近 3 個月**標題列表，2024 選前視窗已超出呢個範圍；時間線模式雖然可回溯到 2017，但**無文章標題**，唔適合做本 Extension 嘅詞雲。2026-10-30 舊嘗試亦係 HTTP 429。今次對歷史視窗嘅 ArtList 再探如果係 429，已立即停手，無連續重打。

### 其他失敗／缺口

- Focus Taiwan 網站 `https://focustaiwan.tw/rss` 現況 **HTTP 404**（改用 Feedburner `rsscna/engnews` 嘅 Archive 快照，數量少）。
- Taipei Times 現況 RSS 有 **HTTP 403**；**無繞過**。改用 Wayback 已存嘅 `https://www.taipeitimes.com/xml/index.rss`。
- Taiwan News 現況 RSS **HTTP 403**；**無繞過、亦無找到視窗內可用快照**。
- 中央社中文官方 Feedburner（政治／兩岸）喺 TW 2024 視窗幾乎無 Archive 快照。
- 下列探測快照數：

- TW2024 中央社政治 RSS `https://feeds.feedburner.com/rsscna/politics`：0 個快照
- TW2024 中央社兩岸 RSS `https://feeds.feedburner.com/rsscna/mainland`：0 個快照
- TW2024 中央社舊 aipl.xml `https://www.cna.com.tw/rss/aipl.xml`：0 個快照
- TW2024 聯合新聞網政治 RSS `https://udn.com/rssfeed/news/2/6638`：0 個快照
- TW2024 中國時報政治 RSS `https://www.chinatimes.com/rss/politic.xml`：0 個快照
- TW2024 Focus Taiwan /rss `https://focustaiwan.tw/rss`：0 個快照
- US2024 Fox News politics RSS `http://feeds.foxnews.com/foxnews/politics`：0 個快照
- US2024 Fox News moxie politics `https://moxie.foxnews.com/google-publisher/politics.xml`：24 個快照
- US2024 AP News index RSS `https://apnews.com/index.rss`：0 個快照
- US2024 Politico politics RSS `https://rss.politico.com/politics-news.xml`：1 個快照

- 收集過程其他失敗：

- not_rss: HTTP - https://web.archive.org/web/20231220202912id_/https://www.storm.mg/feeds response did not look like RSS/Atom
- not_rss: HTTP - https://web.archive.org/web/20231220202908id_/https://newtalk.tw/rss response did not look like RSS/Atom

---

## 同 Core／舊 Extension 嘅界線

- **唔改** Core specification 同鎖定 MAE（TW Prev 0.0793／RF 0.1041／HGB 0.1189／Ridge 0.1786；US Prev 0.0345／RF 0.0529／Ridge 0.0539／HGB 0.0554）。
- **唔改** v3 正式報告、主儀表板、亦無 git push。
- 本資料夾只係新聞標題詞雲 Extension。
