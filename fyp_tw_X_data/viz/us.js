/* US election atlas. Same chart types as the Taiwan page. Definitions stay separate. */
(function () {
  const UI = {
    zh: {
      yearLabel: "選舉年", yearHint: "方向鍵可換年", langLabel: "語言",
      placeTw: "台灣", placeUs: "美國", placeBoth: "對照",
      kicker: "整理日 2026-12-03 · 公開官方資料 · 未寫入核心預測模型",
      pageTitle: "美國八屆總統選舉", docTitle: "美國八屆總統選舉 · {year}",
      brandSub: "八屆總統選舉",
      lede: "這一頁用和臺灣總覽同一類的資料：全國與各州總統得票、投票率、人口、年齡、教育、失業、家庭所得、薪資、職缺率和生產毛額。美國的定義和臺灣不同，頁面分開標明。空白維持空白。顏色只用來辨認政黨。",
      navOverview: "總覽", navParty: "政黨得票走勢", navVotes: "全國得票", navTurnout: "投票率",
      navHeat: "各州熱力圖", navBallots: "得票與 18 歲以上人口", navState: "各州得票",
      navPeople: "人口與教育", navAge: "年齡組", navEcon: "就業與所得", navMacro: "經濟概況",
      navGdp: "國內生產毛額", navSources: "來源",
      hOverview: "總覽", hParty: "全國各政黨得票率走勢",
      noteParty: "得票率是該黨在各州的候選人票加總，除以各州 totalvotes 的合計。totalvotes 每一州只算一次。不滿 1% 的候選人與未具名票留在「其他」。某年沒有該黨，線就斷開。",
      hVotes: "全國得票",
      noteVotes: "當選人是選舉人團的當選人，不是普選票最高的人。2000 與 2016 年兩者不同。圖上只畫全國得票率至少 1% 的候選人，其餘票合成一列，票數仍來自同一份表。",
      hTurnout: "投票率",
      noteTurnout: "這裡的投票率是總統 totalvotes 除以選舉年 7 月 1 日 18 歲以上常住人口。它不是臺灣的投票數除以選舉人數，也不是 McDonald 的投票合格人口比率。沒有 18 歲以上人口的年份留白。",
      hStateTurnout: "各州投票率", sortRate: "依投票率", sortName: "依州名",
      hHeat: "各州熱力圖", heatMetricLabel: "指標", heatTurnout: "投票率", heatVotes: "總統得票數",
      heatVap: "18 歲以上人口", heatLead: "領先得票率",
      heatNote: "顏色深淺是所選指標在當年 51 個單位裡的相對位置。點一格可選該州。",
      hBallots: "總統得票數與 18 歲以上人口",
      noteBallots: "深色是 18 歲以上常住人口，亮色是總統 totalvotes。兩者都不是臺灣的選舉人數或投票數。沒有人口的年份只留白，不拿總人口代替。",
      hBallotState: "所選年各州",
      hState: "各州得票",
      noteState: "顏色是該州普選票最高的政黨，只用來辨認。緬因與內布拉斯加有部分選舉人按國會選區分配，這張圖不拆選區。阿拉斯加、夏威夷是不同比例的附圖。點一州可看年齡、學士以上比率、家庭所得中位數、失業率和名目州生產毛額。",
      hPeople: "人口與教育",
      notePeople: "人口是 FRED 的常住人口，單位人。65 歲以上占比來自人口估計的年齡組。學士以上是 ACS 1-year 表 B15003，分母是 25 歲以上人口，不是臺灣 15 歲以上大專以上比率。沒有同一年的 ACS 就留白，不用鄰近年份填入。",
      hPop: "常住人口", hAge65: "65 歲以上占比", hEdu: "25 歲以上學士以上比率",
      hAgeBands: "年齡組：折線與熱力圖",
      noteAge: "八個年齡組是人口普查局 7 月 1 日常住人口估計，份額是該組除以八組合計。按下的年齡組才會畫進折線和兩張熱力圖。打開頁面時先只畫 0–14 歲。最後一組不能關掉。",
      hAgeHeatNat: "全國選舉年", hAgeHeatState: "所選年各州",
      hEcon: "就業、失業與家庭所得",
      noteEcon: "失業率是 BLS 月資料在該年 12 個月都齊時的平均。家庭所得是人口普查局的家庭所得中位數，現值美元，不是平均每戶可支配所得。勞動力參與率是全國 CIVPART，各州沒有另畫。",
      hUnemp: "全國失業率", hUnempState: "各州失業率", hPart: "勞動力參與率", hIncome: "家庭所得中位數",
      hMacro: "經濟概況",
      noteMacro: "五項都是全國官方數列：BEA 名目 GDP、BLS 失業率、常住人口、生產與非主管員工平均週薪、JOLTS 職缺開口率。週薪不是全體受僱員工，也不換算成月薪。職缺開口率不是臺灣的職缺率。1996 年 JOLTS 尚未開始。",
      hMacroGdp: "名目 GDP（十億美元）", hMacroUnemp: "失業率（%）", hMacroPop: "常住人口（百萬人）",
      hMacroWage: "生產與非主管員工平均週薪（美元）", hMacroOpen: "職缺開口率（%）",
      hGdp: "國內生產毛額",
      noteGdp: "全國是 BEA 名目 GDP，FRED 代號 GDPA，單位十億美元。實質成長率是 BEA 連鎖美元 GDP（FRED GDPCA）算出的年增率。各州是 BEA 名目州生產毛額，單位百萬美元。這不是臺灣普查的企業單位生產毛額，也不拿來填任何臺灣縣市。",
      hStateGdp: "所選年各州名目生產毛額", hSources: "涵蓋與來源",
      foot1: "總統得票：MIT Election Data and Science Lab，1976–2024，doi:10.7910/DVN/42MVDX，CC0。選舉人團當選人依歷史結果標示，不由普選票最大值推算。",
      foot2: "人口、失業、所得、週薪、職缺開口率、GDP：FRED 上的 Census、BLS、BEA 數列。年齡組和 18 歲以上人口是人口普查局 7 月 1 日常住人口，八個選舉年的全國和 51 個州與特區都有。投票率是總統總票數除以該 18 歲以上人口。1996 年各州用 2000 年 8 月的估計（ST-99-40），全國用較晚的跨普查修正，兩者沒有強迫加總一致。學士以上是 ACS 1-year B15003、25 歲以上，只填 2024 年；1996、2000、2004、2008、2012、2016、2020 沒有同年的 1-year 表，留白，沒有抄鄰近年。",
      foot3: "這是資料總覽，不是勝選預測，也不是政黨立場。情緒分析不在這一頁。",
      party_DEMOCRAT: "民主黨", party_REPUBLICAN: "共和黨", party_LIBERTARIAN: "自由黨",
      party_GREEN: "綠黨", party_OTHER: "其他", residual: "其餘",
      kpiWinner: "選舉人團當選人", kpiPopular: "普選票最高", kpiShare: "當選人普選票占比",
      kpiTurnout: "VAP 投票率", kpiUnemp: "失業率", kpiGdp: "名目 GDP",
      popularDiff: "這一年普選票最高的是 {name}",
      noNumbers: "這一年沒有這項數字", noMap: "州界檔還沒有放進頁面。請改用下方清單或熱力圖選州。",
      mapAria: "各州總統普選領先政黨", partyAria: "全國政黨得票率走勢",
      votesAria: "全國候選人得票率", turnoutAria: "全國 VAP 投票率",
      ageAria: "全國年齡組占比", eduAria: "25 歲以上學士以上比率",
      colCandidate: "候選人", colParty: "政黨", colVotes: "票數", colShare: "得票率", colOffice: "選舉人團",
      yes: "當選", no: "未當選",
      detailVotes: "總統得票數", detailVap: "18 歲以上人口", detailTurnout: "VAP 投票率",
      detailEdu: "25 歲以上學士以上", detailIncome: "家庭所得中位數", detailUnemp: "失業率",
      detailGdp: "名目州生產毛額", detailAge: "年齡組占比",
      million: "百萬美元", billion: "十億美元",
      checkOk: "這一頁的關鍵關係和來源表一致：{year} 年 {winner} {votes} 票（{share}），普選票高於 {runner}。2000 與 2016 年普選票最高的人不是選舉人團當選人。51 個州與特區都在表裡。",
      checkOkSplit: "這一頁的關鍵關係和來源表一致：{year} 年選舉人團當選人 {winner} {votes} 票（{share}），普選票最高的是 {leader}。2000 與 2016 年普選票最高的人不是選舉人團當選人。51 個州與特區都在表裡。",
      checkBad: "檢查沒有通過：",
      scriptError: "頁面腳本錯誤：",
      covHead: "選舉年是否有全國數字",
      covVotes: "總統得票", covTurnout: "VAP 投票率", covAge: "年齡組", covEdu: "學士以上",
      covUnemp: "失業率", covIncome: "所得中位數", covGdp: "名目 GDP", covReal: "實質成長率",
      covWage: "平均週薪", covOpen: "職缺開口率", covPop: "常住人口",
      blankList: "留白的項目寫在資料檔的備註裡。鄰近的 ACS 年份沒有填進缺少年。"
    },
    en: {
      yearLabel: "Election year", yearHint: "Arrow keys change the year", langLabel: "Language",
      placeTw: "Taiwan", placeUs: "United States", placeBoth: "Compare",
      kicker: "Compiled 2026-12-03 · Public official tables · Not fed into the core forecast",
      pageTitle: "Eight U.S. presidential elections", docTitle: "U.S. presidential elections · {year}",
      brandSub: "Eight elections",
      lede: "This page uses the same kinds of series as the Taiwan atlas: national and state presidential votes, a turnout ratio, population, age, education, unemployment, household income, earnings, a job-openings rate, and product. U.S. definitions differ from Taiwan’s and are labeled separately. Blank cells stay blank. Color only identifies a party.",
      navOverview: "Overview", navParty: "Party trend", navVotes: "National vote", navTurnout: "Turnout",
      navHeat: "State heat map", navBallots: "Votes and age 18+", navState: "State vote",
      navPeople: "Population", navAge: "Age bands", navEcon: "Jobs and income", navMacro: "Economy",
      navGdp: "Gross domestic product", navSources: "Sources",
      hOverview: "Overview", hParty: "National party vote share",
      noteParty: "A party’s share is the sum of its candidate votes divided by the sum of state totalvotes. Each state’s totalvotes is counted once. Candidates under 1 percent and unnamed ballots stay in Other. A missing party breaks the line.",
      hVotes: "National vote share",
      noteVotes: "The office winner is the electoral-college winner, not the popular-vote leader. Those two differ in 2000 and 2016. Bars show candidates with at least 1 percent. The residual row is everyone else in the same file.",
      hTurnout: "Turnout",
      noteTurnout: "Turnout here is presidential totalvotes divided by the July 1 resident population age 18 and over. It is not Taiwan’s ballots-over-eligible rate, and it is not the McDonald voting-eligible turnout rate. A year without an age-18 population is left blank.",
      hStateTurnout: "State turnout", sortRate: "By rate", sortName: "By name",
      hHeat: "State heat map", heatMetricLabel: "Measure", heatTurnout: "Turnout", heatVotes: "Presidential votes",
      heatVap: "Population 18+", heatLead: "Leading share",
      heatNote: "Shade is the selected measure’s rank among the 51 units that year. Choose a state from a cell.",
      hBallots: "Presidential votes and population age 18+",
      noteBallots: "The dark bar is the resident population age 18 and over. The bright bar is presidential totalvotes. Neither is Taiwan’s eligible-voter count. A missing population stays blank.",
      hBallotState: "States in the selected year",
      hState: "State results",
      noteState: "Color is the party with the most statewide popular votes, for identification only. Maine and Nebraska assign some electors by district; this map does not split districts. Alaska and Hawaii are insets at another scale. Choose a state for age, bachelor’s attainment, median income, unemployment, and nominal state product.",
      hPeople: "Population and education",
      notePeople: "Population is the FRED resident-population series, in persons. The age-65 share comes from the age estimates. Bachelor’s attainment is ACS 1-year table B15003 among people age 25 and over, not Taiwan’s tertiary rate for people age 15 and over. A missing election year stays blank.",
      hPop: "Resident population", hAge65: "Share age 65 and over", hEdu: "Bachelor’s degree or higher, age 25+",
      hAgeBands: "Age bands",
      noteAge: "Eight bands from the Census Bureau’s July 1 resident estimates. The share is the band divided by the sum of the eight bands. Only pressed bands are drawn. The page opens on ages 0–14. The last remaining band cannot be turned off.",
      hAgeHeatNat: "National election years", hAgeHeatState: "States in the selected year",
      hEcon: "Jobs, unemployment, and income",
      noteEcon: "Unemployment is the mean of the 12 monthly BLS observations. Household income is Census median money income in current dollars, not average disposable income. Labor-force participation is the national CIVPART series.",
      hUnemp: "National unemployment", hUnempState: "State unemployment", hPart: "Labor-force participation", hIncome: "Median household income",
      hMacro: "Economy",
      noteMacro: "Five national series: BEA nominal GDP, the BLS unemployment rate, resident population, average weekly earnings of production and nonsupervisory employees, and the JOLTS job-openings rate. The weekly figure is not all employees and is not converted to a monthly wage. The openings rate is not Taiwan’s vacancy rate. JOLTS does not cover 1996.",
      hMacroGdp: "Nominal GDP (billion USD)", hMacroUnemp: "Unemployment (%)", hMacroPop: "Resident population (millions)",
      hMacroWage: "Average weekly earnings, production and nonsupervisory (USD)", hMacroOpen: "Job openings rate (%)",
      hGdp: "Gross domestic product",
      noteGdp: "National GDP is BEA nominal GDP, FRED series GDPA, in billions of current dollars. Real growth is the percent change in BEA chained-dollar GDP, FRED series GDPCA. State GDP is BEA nominal state GDP in millions of dollars. It is not Taiwan census value added and it is not used for any Taiwan county.",
      hStateGdp: "Nominal state GDP in the selected year", hSources: "Coverage and sources",
      foot1: "Presidential votes: MIT Election Data and Science Lab, 1976–2024, doi:10.7910/DVN/42MVDX, CC0. Electoral-college winners are labeled from the historical result, not from the popular-vote maximum.",
      foot2: "Population, unemployment, income, weekly earnings, job openings, and GDP are Census, BLS, and BEA series via FRED. Age bands and the age-18 population are Census July 1 resident estimates for all eight election years, nationally and for all 51 states and DC. Turnout is presidential totalvotes divided by that age-18 population. State 1996 uses the August 2000 estimates release (ST-99-40); the national 1996 total uses the later intercensal series, and the two are not forced to match. Bachelor’s attainment is ACS 1-year B15003 for people age 25 and over, filled for 2024 only. 1996, 2000, 2004, 2008, 2012, 2016, and 2020 stay blank because this build has no same-year 1-year table, and nearby years were not copied in.",
      foot3: "This is a data atlas, not a forecast and not a party position. Sentiment is not on this page.",
      party_DEMOCRAT: "Democratic", party_REPUBLICAN: "Republican", party_LIBERTARIAN: "Libertarian",
      party_GREEN: "Green", party_OTHER: "Other", residual: "All others",
      kpiWinner: "Electoral winner", kpiPopular: "Popular-vote leader", kpiShare: "Winner’s popular share",
      kpiTurnout: "VAP turnout", kpiUnemp: "Unemployment", kpiGdp: "Nominal GDP",
      popularDiff: "The popular-vote leader this year is {name}",
      noNumbers: "No figure for this year", noMap: "The state outline file is not in the page yet. Use the list or the heat map.",
      mapAria: "Leading party by statewide popular vote", partyAria: "National party vote share",
      votesAria: "National candidate vote share", turnoutAria: "National VAP turnout",
      ageAria: "National age-band shares", eduAria: "Bachelor's degree or higher, age 25 and over",
      colCandidate: "Candidate", colParty: "Party", colVotes: "Votes", colShare: "Share", colOffice: "Electoral college",
      yes: "Won", no: "—",
      detailVotes: "Presidential votes", detailVap: "Population age 18+", detailTurnout: "VAP turnout",
      detailEdu: "Bachelor’s or higher, age 25+", detailIncome: "Median household income", detailUnemp: "Unemployment",
      detailGdp: "Nominal state GDP", detailAge: "Age-band shares",
      million: "million USD", billion: "billion USD",
      checkOk: "The key identities match the source tables: in {year} {winner} has {votes} votes ({share}), ahead of {runner}. In 2000 and 2016 the popular-vote leader is not the electoral winner. All 51 units are in the table.",
      checkOkSplit: "The key identities match the source tables: in {year} the electoral winner {winner} has {votes} votes ({share}), and the popular-vote leader is {leader}. In 2000 and 2016 the popular-vote leader is not the electoral winner. All 51 units are in the table.",
      checkBad: "Check failed: ",
      scriptError: "Page script error: ",
      covHead: "Whether a national figure exists",
      covVotes: "Presidential votes", covTurnout: "VAP turnout", covAge: "Age bands", covEdu: "Bachelor’s or higher",
      covUnemp: "Unemployment", covIncome: "Median income", covGdp: "Nominal GDP", covReal: "Real growth",
      covWage: "Average weekly earnings", covOpen: "Job openings rate", covPop: "Resident population",
      blankList: "Blank items are listed in the data-file notes. Nearby ACS years are not copied onto a missing election year."
    }
  };

  const PARTY_COLOR = {
    DEMOCRAT: "#2f6fdb",
    REPUBLICAN: "#c4473a",
    LIBERTARIAN: "#c9a227",
    GREEN: "#2f9e6b",
    OTHER: "#8d8680"
  };
  const AGE_COLORS = ["#7ee0ff", "#3ee0c5", "#6ee7a8", "#d6e35c", "#f0c14d", "#f0944a", "#ef6d8a", "#c084fc"];
  const NS = "http://www.w3.org/2000/svg";
  let lang = "zh";
  let year = 2024;
  let selected = "CA";
  let turnoutSort = "rate";
  let heatMetric = "turnout";
  const ageBandOn = new Set([0]);
  const tip = document.getElementById("tip");

  function t(key) {
    const pack = UI[lang] || UI.zh;
    if (pack[key] != null) return pack[key];
    if (UI.zh[key] != null) return UI.zh[key];
    return key;
  }
  function tf(key, map) {
    return t(key).replace(/\{(\w+)\}/g, function (_, k) {
      return map && map[k] != null ? String(map[k]) : "";
    });
  }
  function locale() { return lang === "en" ? "en-US" : "zh-Hant"; }
  function fmt(n) {
    if (n == null || Number.isNaN(Number(n))) return "—";
    return Number(n).toLocaleString(locale());
  }
  function pct(n) {
    if (n == null || Number.isNaN(Number(n))) return "—";
    return Number(n).toLocaleString(locale(), { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + "%";
  }
  function partyName(code) { return t("party_" + code); }
  function stateRow(po) { return US.states.find((s) => s.postal === po); }
  function stateLabel(po) {
    const row = stateRow(po);
    if (!row) return po;
    return lang === "en" ? row.en : row.zh;
  }
  function candidateLabel(row) {
    if (!row) return "";
    if (row.residual || row.name === "其餘") return t("residual");
    return row.name;
  }
  function applyStatic() {
    document.documentElement.lang = lang === "en" ? "en" : "zh-Hant";
    document.title = tf("docTitle", { year: year });
    document.querySelectorAll("[data-k]").forEach((node) => {
      if (node.id === "ageBandPick") return;
      node.textContent = t(node.getAttribute("data-k"));
    });
    const brand = document.getElementById("brandSub");
    if (brand) brand.textContent = t("brandSub");
    const langSel = document.getElementById("uiLang");
    if (langSel.value !== lang) langSel.value = lang;
    const yearSel = document.getElementById("electionYear");
    if (!yearSel.options.length) {
      US.electionYears.forEach((y) => {
        const opt = document.createElement("option");
        opt.value = String(y);
        opt.textContent = String(y);
        yearSel.append(opt);
      });
    }
    yearSel.value = String(year);
    document.querySelectorAll(".place-switch a").forEach((a) => {
      const params = new URLSearchParams();
      if (lang === "en") params.set("lang", "en");
      params.set("year", String(year));
      a.href = a.dataset.page + "?" + params.toString();
    });
    const heat = document.getElementById("heatMetric");
    ["turnout", "votes", "vap", "lead"].forEach((value, i) => {
      const key = ["heatTurnout", "heatVotes", "heatVap", "heatLead"][i];
      heat.options[i].textContent = t(key);
    });
    heat.value = heatMetric;
  }

  function svg(tag, attrs) {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) if (v != null) n.setAttribute(k, String(v));
    return n;
  }
  function mountSvg(host, w, h, label) {
    host.innerHTML = "";
    const s = svg("svg", { viewBox: "0 0 " + w + " " + h, width: "100%", role: "img", "aria-label": label || "" });
    host.append(s);
    return s;
  }
  function empty(host, text) {
    host.innerHTML = "";
    const p = document.createElement("p");
    p.className = "empty";
    p.textContent = text || t("noNumbers");
    host.append(p);
  }
  function bindTip(node, text) {
    node.addEventListener("mousemove", (ev) => {
      tip.hidden = false;
      tip.textContent = text;
      tip.style.left = Math.min(ev.clientX + 12, window.innerWidth - 300) + "px";
      tip.style.top = (ev.clientY + 14) + "px";
    });
    node.addEventListener("mouseleave", () => { tip.hidden = true; });
  }
  function textOn(hex) {
    const h = hex.replace("#", "");
    const r = parseInt(h.slice(0, 2), 16), g = parseInt(h.slice(2, 4), 16), b = parseInt(h.slice(4, 6), 16);
    return (r * 299 + g * 587 + b * 114) / 1000 > 150 ? "#102033" : "#f4f8fc";
  }

  function lineChart(host, years, series, opts) {
    opts = opts || {};
    const vals = [];
    series.forEach((s) => s.values.forEach((v) => { if (v != null) vals.push(v); }));
    if (!vals.length) { empty(host); return; }
    const W = opts.w || 860, H = opts.h || 240;
    const pad = { l: 48, r: 14, t: 16, b: 32 };
    const s = mountSvg(host, W, H, opts.aria || "");
    const min = opts.min != null ? opts.min : Math.min.apply(null, vals);
    const max = opts.max != null ? opts.max : Math.max.apply(null, vals);
    const span = max - min || 1;
    const innerW = W - pad.l - pad.r, innerH = H - pad.t - pad.b;
    const X = (i) => pad.l + innerW * (years.length === 1 ? 0.5 : i / (years.length - 1));
    const Y = (v) => pad.t + innerH * (1 - (v - min) / span);
    for (let g = 0; g <= 4; g++) {
      const v = min + span * g / 4;
      const y = Y(v);
      s.append(svg("line", { x1: pad.l, x2: W - pad.r, y1: y, y2: y, stroke: "#1c3348" }));
      const tx = svg("text", { x: pad.l - 6, y: y + 4, "text-anchor": "end", "font-size": 11, fill: "#8ea4bb" });
      tx.textContent = opts.tick ? opts.tick(v) : String(Math.round(v * 10) / 10);
      s.append(tx);
    }
    years.forEach((y, i) => {
      if (opts.labelEvery && i % opts.labelEvery) return;
      const tx = svg("text", { x: X(i), y: H - 8, "text-anchor": "middle", "font-size": 11, fill: y === year ? "#3ee0c5" : "#8ea4bb" });
      tx.textContent = String(y);
      tx.style.cursor = "pointer";
      tx.addEventListener("click", () => setYear(y));
      s.append(tx);
    });
    series.forEach((ser) => {
      let d = "";
      let pen = false;
      ser.values.forEach((v, i) => {
        if (v == null) { pen = false; return; }
        d += (pen ? "L" : "M") + X(i).toFixed(1) + "," + Y(v).toFixed(1);
        pen = true;
      });
      if (d) s.append(svg("path", { d: d, fill: "none", stroke: ser.color, "stroke-width": 2.2 }));
      ser.values.forEach((v, i) => {
        if (v == null) return;
        const c = svg("circle", { cx: X(i).toFixed(1), cy: Y(v).toFixed(1), r: years[i] === year ? 5 : 3.2, fill: ser.color });
        if (ser.tips) bindTip(c, ser.tips[i]);
        c.style.cursor = "pointer";
        c.addEventListener("click", () => setYear(years[i]));
        s.append(c);
      });
    });
  }

  function hBars(host, items, opts) {
    opts = opts || {};
    const drawn = items.filter((d) => d.value != null);
    if (!drawn.length) { empty(host); return; }
    const rowH = 15;
    const W = 860, H = drawn.length * rowH + 8;
    const padL = opts.padL || 132;
    const s = mountSvg(host, W, H, opts.aria || "");
    const max = opts.max != null ? opts.max : Math.max.apply(null, drawn.map((d) => d.value));
    drawn.forEach((d, i) => {
      const y = 4 + i * rowH;
      const w = Math.max(0, (W - padL - 70) * (d.value / (max || 1)));
      const label = svg("text", { x: padL - 8, y: y + 11, "text-anchor": "end", "font-size": 11, fill: "#d5e4f2" });
      label.textContent = d.label;
      s.append(label);
      const bar = svg("rect", { x: padL, y: y + 2, width: w.toFixed(1), height: 11, rx: 2, fill: d.color || "#3ee0c5" });
      s.append(bar);
      const val = svg("text", { x: padL + w + 6, y: y + 12, "font-size": 11, fill: "#8ea4bb" });
      val.textContent = d.text != null ? d.text : pct(d.value);
      s.append(val);
      if (d.tip) bindTip(bar, d.tip);
      if (d.postal) {
        [label, bar, val].forEach((node) => {
          node.style.cursor = "pointer";
          node.addEventListener("click", () => selectState(d.postal));
        });
      }
    });
  }

  function groupedBars(host, items, opts) {
    opts = opts || {};
    if (!items.length) { empty(host); return; }
    const W = 860, H = opts.h || 280;
    const pad = { l: 48, r: 12, t: 16, b: 64 };
    const s = mountSvg(host, W, H, opts.aria || "");
    const max = opts.max != null ? opts.max : Math.max.apply(null, items.map((d) => d.value));
    const innerW = W - pad.l - pad.r, innerH = H - pad.t - pad.b;
    const gap = innerW / items.length;
    for (let g = 0; g <= 4; g++) {
      const v = max * g / 4;
      const y = pad.t + innerH * (1 - (max ? v / max : 0));
      s.append(svg("line", { x1: pad.l, x2: W - pad.r, y1: y, y2: y, stroke: "#1c3348" }));
    }
    items.forEach((d, i) => {
      const h = innerH * (d.value / (max || 1));
      const x = pad.l + i * gap + gap * 0.18;
      const w = gap * 0.64;
      const r = svg("rect", { x: x.toFixed(1), y: (pad.t + innerH - h).toFixed(1), width: w.toFixed(1), height: h.toFixed(1), rx: 3, fill: d.color });
      s.append(r);
      if (d.tip) bindTip(r, d.tip);
      r.style.cursor = "pointer";
      r.addEventListener("click", () => { if (d.year) setYear(d.year); });
      const tx = svg("text", { x: (x + w / 2).toFixed(1), y: H - 36, "text-anchor": "end", "font-size": 11, fill: "#d5e4f2", transform: "rotate(-40 " + (x + w / 2).toFixed(1) + " " + (H - 36) + ")" });
      tx.textContent = d.label;
      if (d.year) {
        tx.style.cursor = "pointer";
        tx.addEventListener("click", () => setYear(d.year));
      }
      s.append(tx);
    });
  }

  function cellOf(y, po) { return US.stateResults[String(y)][po]; }
  function popularLeader(y) {
    return US.nationalCandidates[String(y)].filter((c) => !c.residual).slice().sort((a, b) => b.votes - a.votes)[0];
  }
  function officeWinner(y) {
    return US.nationalCandidates[String(y)].find((c) => c.elected);
  }
  function ageShares(counts) {
    if (!counts || !counts.length) return null;
    const total = counts.reduce((a, b) => a + b, 0);
    if (!total) return null;
    return counts.map((c) => 100 * c / total);
  }
  function selectedBands() {
    const list = Array.from(ageBandOn).sort((a, b) => a - b);
    return list.length ? list : [0];
  }

  function renderKpis() {
    const host = document.getElementById("kpis");
    host.innerHTML = "";
    const winner = officeWinner(year);
    const leader = popularLeader(year);
    const turn = US.turnout[String(year)];
    const unemp = US.unemployment.US[String(year)];
    const gdp = US.gdp[String(year)];
    const cards = [
      [t("kpiWinner"), winner.name, partyName(winner.party)],
      [t("kpiPopular"), leader.name, leader.name === winner.name ? pct(leader.share) : tf("popularDiff", { name: leader.name })],
      [t("kpiShare"), pct(winner.share), fmt(winner.votes)],
      [t("kpiTurnout"), turn && turn.turnout != null ? pct(turn.turnout) : "—", turn && turn.vap ? fmt(turn.votes) + " / " + fmt(turn.vap) : ""],
      [t("kpiUnemp"), unemp != null ? pct(unemp) : "—", ""],
      [t("kpiGdp"), gdp && gdp.current != null ? fmt(gdp.current) : "—", gdp && gdp.current != null ? t("billion") : ""]
    ];
    cards.forEach((card) => {
      const div = document.createElement("div");
      div.className = "card kpi";
      div.innerHTML = "<div class='label'></div><div class='value'></div><div class='sub'></div>";
      div.querySelector(".label").textContent = card[0];
      div.querySelector(".value").textContent = card[1];
      div.querySelector(".sub").textContent = card[2];
      host.append(div);
    });
  }

  function renderParty() {
    const years = US.electionYears;
    const order = ["DEMOCRAT", "REPUBLICAN", "LIBERTARIAN", "GREEN", "OTHER"];
    const legend = document.getElementById("partyLegend");
    legend.innerHTML = "";
    const series = order.filter((p) => years.some((y) => US.partyTrend[p][String(y)] != null)).map((p) => {
      const span = document.createElement("span");
      span.innerHTML = "<i></i>";
      span.querySelector("i").style.background = PARTY_COLOR[p];
      span.append(document.createTextNode(partyName(p)));
      legend.append(span);
      return {
        color: PARTY_COLOR[p],
        values: years.map((y) => US.partyTrend[p][String(y)] == null ? null : US.partyTrend[p][String(y)]),
        tips: years.map((y) => y + " " + partyName(p) + " " + pct(US.partyTrend[p][String(y)]))
      };
    });
    lineChart(document.getElementById("partyChart"), years, series, { min: 0, max: 60, tick: (v) => Math.round(v) + "%", aria: t("partyAria") });
  }

  function renderNational() {
    const rows = US.nationalCandidates[String(year)].slice().sort((a, b) => b.votes - a.votes);
    groupedBars(document.getElementById("nationalChart"), rows.map((r) => ({
      label: candidateLabel(r),
      value: r.share,
      color: PARTY_COLOR[r.party] || PARTY_COLOR.OTHER,
      tip: candidateLabel(r) + " " + pct(r.share) + " · " + fmt(r.votes),
      year: null
    })), { max: 60, aria: t("votesAria") });
    const table = document.createElement("table");
    const head = document.createElement("tr");
    [t("colCandidate"), t("colParty"), t("colVotes"), t("colShare"), t("colOffice")].forEach((label, i) => {
      const th = document.createElement("th");
      if (i >= 2 && i <= 3) th.className = "num";
      th.textContent = label;
      head.append(th);
    });
    const thead = document.createElement("thead");
    thead.append(head);
    const body = document.createElement("tbody");
    rows.forEach((r) => {
      const tr = document.createElement("tr");
      const cells = [candidateLabel(r), partyName(r.party), fmt(r.votes), pct(r.share), r.elected ? t("yes") : t("no")];
      cells.forEach((text, i) => {
        const td = document.createElement("td");
        if (i === 2 || i === 3) td.className = "num";
        td.textContent = text;
        tr.append(td);
      });
      body.append(tr);
    });
    table.append(thead, body);
    const host = document.getElementById("nationalTable");
    host.innerHTML = "";
    host.append(table);
  }

  function stateItems() {
    return US.states.map((s) => {
      const cell = cellOf(year, s.postal);
      return { postal: s.postal, label: stateLabel(s.postal) + " " + s.postal, cell: cell };
    });
  }

  function renderTurnout() {
    const years = US.electionYears;
    lineChart(document.getElementById("turnoutLine"), years, [{
      color: "#3ee0c5",
      values: years.map((y) => US.turnout[String(y)].turnout),
      tips: years.map((y) => {
        const row = US.turnout[String(y)];
        return row.turnout == null ? y + " —" : y + " " + pct(row.turnout);
      })
    }], { min: 0, max: 100, tick: (v) => Math.round(v) + "%", aria: t("turnoutAria") });
    let items = stateItems().map((d) => ({
      postal: d.postal,
      label: d.label,
      value: d.cell.turnout,
      color: "#3ee0c5",
      text: d.cell.turnout == null ? "—" : pct(d.cell.turnout),
      tip: d.label + " " + (d.cell.turnout == null ? "—" : pct(d.cell.turnout))
    }));
    if (turnoutSort === "name") items.sort((a, b) => a.label.localeCompare(b.label, locale()));
    else items.sort((a, b) => (b.value == null ? -1 : a.value == null ? 1 : b.value - a.value));
    document.querySelectorAll("#turnoutSort button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.sort === turnoutSort ? "true" : "false"));
    hBars(document.getElementById("turnoutBars"), items, { max: 100, aria: t("turnoutAria") });
  }

  function heatValue(cell) {
    if (heatMetric === "turnout") return cell.turnout;
    if (heatMetric === "votes") return cell.votes;
    if (heatMetric === "vap") return cell.vap;
    return cell.leadShare;
  }
  function renderHeat() {
    document.getElementById("heatNote").textContent = t("heatNote");
    const host = document.getElementById("heatMap");
    const cells = stateItems().map((d) => ({ postal: d.postal, label: d.postal, name: stateLabel(d.postal), value: heatValue(d.cell) }));
    const nums = cells.map((c) => c.value).filter((v) => v != null);
    host.innerHTML = "";
    if (!nums.length) { empty(host); return; }
    const min = Math.min.apply(null, nums), max = Math.max.apply(null, nums);
    const grid = document.createElement("div");
    grid.className = "heat";
    cells.sort((a, b) => (b.value == null ? -1 : a.value == null ? 1 : b.value - a.value));
    cells.forEach((c) => {
      const btn = document.createElement("button");
      btn.type = "button";
      const ratio = c.value == null || max === min ? 0.15 : (c.value - min) / (max - min);
      const tone = Math.round(18 + ratio * 90);
      btn.style.background = c.value == null ? "#122033" : "rgb(" + Math.round(14 + ratio * 40) + "," + tone + "," + Math.round(40 + ratio * 80) + ")";
      btn.style.borderColor = c.postal === selected ? "#3ee0c5" : "#1c3348";
      btn.style.color = "#f4f8fc";
      const b = document.createElement("b");
      b.textContent = c.label + " " + c.name;
      const span = document.createElement("span");
      span.textContent = c.value == null ? "—" : (heatMetric === "votes" || heatMetric === "vap" ? fmt(c.value) : pct(c.value));
      btn.append(b, span);
      btn.addEventListener("click", () => selectState(c.postal));
      grid.append(btn);
    });
    host.append(grid);
  }

  function renderBallots() {
    const years = US.electionYears;
    const host = document.getElementById("ballotNational");
    const hasVap = years.some((y) => US.turnout[String(y)].vap != null);
    if (!hasVap) {
      lineChart(host, years, [{
        color: "#2f9e8f",
        values: years.map((y) => US.turnout[String(y)].votes / 1e6),
        tips: years.map((y) => y + " " + fmt(US.turnout[String(y)].votes))
      }], { min: 0, tick: (v) => v.toFixed(0), aria: t("hBallots") });
    } else {
      lineChart(host, years, [
        { color: "#1f4e89", values: years.map((y) => US.turnout[String(y)].vap == null ? null : US.turnout[String(y)].vap / 1e6), tips: years.map((y) => "18+ " + fmt(US.turnout[String(y)].vap)) },
        { color: "#2f9e8f", values: years.map((y) => US.turnout[String(y)].votes / 1e6), tips: years.map((y) => fmt(US.turnout[String(y)].votes)) }
      ], { min: 0, tick: (v) => v.toFixed(0), aria: t("hBallots") });
    }
    const items = stateItems().map((d) => ({
      postal: d.postal,
      label: d.label,
      value: d.cell.votes,
      color: "#2f9e8f",
      text: fmt(d.cell.votes),
      tip: d.label + " " + fmt(d.cell.votes) + (d.cell.vap ? " / " + fmt(d.cell.vap) : "")
    })).sort((a, b) => b.value - a.value);
    hBars(document.getElementById("ballotState"), items, { tick: fmt, aria: t("hBallotState") });
  }

  function renderMapLegend() {
    const host = document.getElementById("mapLegend");
    host.innerHTML = "";
    ["DEMOCRAT", "REPUBLICAN", "LIBERTARIAN", "GREEN", "OTHER"].forEach((p) => {
      const span = document.createElement("span");
      const i = document.createElement("i");
      i.style.background = PARTY_COLOR[p];
      span.append(i, document.createTextNode(partyName(p)));
      host.append(span);
    });
  }

  function renderMap() {
    renderMapLegend();
    const host = document.getElementById("stateMap");
    const paths = (window.USMAP && USMAP.paths) || {};
    const labels = (window.USMAP && USMAP.labels) || {};
    if (!Object.keys(paths).length) {
      empty(host, t("noMap"));
      const sel = document.createElement("select");
      sel.id = "statePick";
      US.states.forEach((s) => {
        const opt = document.createElement("option");
        opt.value = s.postal;
        opt.textContent = stateLabel(s.postal) + " (" + s.postal + ")";
        sel.append(opt);
      });
      sel.value = selected;
      sel.addEventListener("change", () => selectState(sel.value));
      host.append(sel);
      return;
    }
    host.innerHTML = "";
    const s = svg("svg", { viewBox: USMAP.viewBox || "0 0 1000 640", width: "100%", role: "img", "aria-label": t("mapAria") });
    host.append(s);
    US.states.forEach((st) => {
      const d = paths[st.postal];
      if (!d) return;
      const cell = cellOf(year, st.postal);
      const path = svg("path", {
        d: d,
        fill: PARTY_COLOR[cell.winnerParty] || "#666",
        stroke: st.postal === selected ? "#3ee0c5" : "#071018",
        "stroke-width": st.postal === selected ? 2.6 : 0.8
      });
      path.style.cursor = "pointer";
      bindTip(path, stateLabel(st.postal) + " · " + cell.winnerName + " " + pct(cell.leadShare));
      path.addEventListener("click", () => selectState(st.postal));
      s.append(path);
    });
    ["AK", "HI", "DC"].forEach((po) => {
      const at = labels[po];
      if (!at) return;
      const tx = svg("text", { x: at[0], y: at[1], "text-anchor": "middle", "font-size": 11, fill: "#f4f8fc" });
      tx.textContent = po;
      tx.style.pointerEvents = "none";
      s.append(tx);
    });
    if (labels.DC) {
      const cell = cellOf(year, "DC");
      const mark = svg("circle", {
        cx: labels.DC[0], cy: labels.DC[1], r: 8,
        fill: PARTY_COLOR[cell.winnerParty] || "#666",
        stroke: selected === "DC" ? "#3ee0c5" : "#f4f8fc",
        "stroke-width": 1.6
      });
      mark.style.cursor = "pointer";
      bindTip(mark, stateLabel("DC") + " · " + cell.winnerName);
      mark.addEventListener("click", () => selectState("DC"));
      s.append(mark);
    }
  }

  function renderDetail() {
    const host = document.getElementById("stateDetail");
    host.innerHTML = "";
    const cell = cellOf(year, selected);
    const title = document.createElement("h3");
    title.textContent = stateLabel(selected) + " · " + selected;
    const line = document.createElement("div");
    line.className = "winner-line";
    const sw = document.createElement("i");
    sw.style.background = PARTY_COLOR[cell.winnerParty] || "#666";
    line.append(sw, document.createTextNode(cell.winnerName + " · " + partyName(cell.winnerParty) + " " + pct(cell.leadShare)));
    host.append(title, line);
    const facts = [
      [t("detailVotes"), fmt(cell.votes)],
      [t("detailVap"), cell.vap == null ? "—" : fmt(cell.vap)],
      [t("detailTurnout"), cell.turnout == null ? "—" : pct(cell.turnout)],
      [t("detailUnemp"), US.unemployment[selected] && US.unemployment[selected][String(year)] != null ? pct(US.unemployment[selected][String(year)]) : "—"],
      [t("detailIncome"), US.income[selected] && US.income[selected][String(year)] != null ? fmt(US.income[selected][String(year)]) : "—"],
      [t("detailGdp"), US.stateGdp[selected] && US.stateGdp[selected][String(year)] != null ? fmt(US.stateGdp[selected][String(year)]) + " " + t("million") : "—"],
      [t("detailEdu"), US.education[selected] && US.education[selected][String(year)] != null ? pct(US.education[selected][String(year)]) : "—"]
    ];
    const table = document.createElement("table");
    facts.forEach((pair) => {
      const tr = document.createElement("tr");
      const th = document.createElement("th");
      th.textContent = pair[0];
      const td = document.createElement("td");
      td.className = "num";
      td.textContent = pair[1];
      tr.append(th, td);
      table.append(tr);
    });
    host.append(table);
    const counts = US.age8State[selected] && US.age8State[selected][String(year)];
    const shares = ageShares(counts);
    if (shares) {
      const h = document.createElement("h3");
      h.textContent = t("detailAge");
      host.append(h);
      const mini = document.createElement("div");
      mini.className = "chart";
      host.append(mini);
      groupedBars(mini, shares.map((v, i) => ({
        label: US.ageLabels[i],
        value: v,
        color: AGE_COLORS[i],
        tip: US.ageLabels[i] + " " + pct(v)
      })), { max: 36, h: 180, aria: t("detailAge") });
    }
    const voteTable = document.createElement("table");
    cell.candidates.forEach((c) => {
      const tr = document.createElement("tr");
      [candidateLabel(c), partyName(c.party), pct(c.share)].forEach((text, i) => {
        const td = document.createElement("td");
        if (i === 2) td.className = "num";
        td.textContent = text;
        tr.append(td);
      });
      voteTable.append(tr);
    });
    host.append(voteTable);
  }

  function renderPeople() {
    const years = US.electionYears;
    const pop = years.map((y) => US.pop.US[String(y)] == null ? null : US.pop.US[String(y)] / 1e6);
    lineChart(document.getElementById("popLine"), years, [{
      color: "#4cc3ff",
      values: pop,
      tips: years.map((y) => y + " " + fmt(US.pop.US[String(y)]))
    }], { tick: (v) => v.toFixed(0), aria: t("hPop") });
    const age65 = years.map((y) => {
      const shares = ageShares(US.age8[String(y)]);
      if (!shares) return null;
      return shares[6] + shares[7];
    });
    lineChart(document.getElementById("age65"), years, [{ color: "#ef6d8a", values: age65, tips: years.map((y, i) => y + " " + pct(age65[i])) }], { min: 0, max: 36, tick: (v) => Math.round(v) + "%", aria: t("hAge65") });
    lineChart(document.getElementById("eduLine"), years, [{
      color: "#c9a227",
      values: years.map((y) => US.education.US[String(y)] == null ? null : US.education.US[String(y)]),
      tips: years.map((y) => y + " " + pct(US.education.US[String(y)]))
    }], { min: 0, max: 50, tick: (v) => Math.round(v) + "%", aria: t("eduAria") });
    const bars = stateItems().map((d) => ({
      postal: d.postal,
      label: d.label,
      value: US.education[d.postal] ? US.education[d.postal][String(year)] : null,
      color: "#c9a227",
      tip: d.label
    })).filter((d) => d.value != null).sort((a, b) => b.value - a.value);
    hBars(document.getElementById("eduBars"), bars, { max: 60, aria: t("eduAria") });
  }

  function renderAgeButtons() {
    const host = document.getElementById("ageBandPick");
    host.innerHTML = "";
    US.ageLabels.forEach((lab, i) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.dataset.band = String(i);
      btn.setAttribute("aria-pressed", ageBandOn.has(i) ? "true" : "false");
      if (ageBandOn.size === 1 && ageBandOn.has(i)) btn.title = "至少留一個年齡組";
      const sw = document.createElement("i");
      sw.style.background = AGE_COLORS[i];
      btn.append(sw, document.createTextNode(lab));
      btn.addEventListener("click", () => {
        if (ageBandOn.has(i)) {
          if (ageBandOn.size === 1) return;
          ageBandOn.delete(i);
        } else ageBandOn.add(i);
        renderAge();
      });
      host.append(btn);
    });
  }
  function renderAge() {
    renderAgeButtons();
    const bands = selectedBands();
    const years = US.electionYears.filter((y) => US.age8[String(y)]);
    const lineHost = document.getElementById("ageLines");
    if (!years.length) { empty(lineHost); }
    else {
      lineChart(lineHost, years, bands.map((i) => ({
        color: AGE_COLORS[i],
        values: years.map((y) => ageShares(US.age8[String(y)])[i]),
        tips: years.map((y) => y + " " + US.ageLabels[i] + " " + pct(ageShares(US.age8[String(y)])[i]))
      })), { min: 0, max: 36, tick: (v) => Math.round(v) + "%", aria: t("ageAria") });
    }
    const nat = document.getElementById("ageHeatNat");
    nat.innerHTML = "";
    if (!years.length) empty(nat);
    else {
      const table = document.createElement("table");
      const hr = document.createElement("tr");
      hr.append(document.createElement("th"));
      years.forEach((y) => {
        const th = document.createElement("th");
        th.className = "num";
        th.textContent = String(y);
        hr.append(th);
      });
      table.append(hr);
      bands.forEach((i) => {
        const tr = document.createElement("tr");
        const th = document.createElement("th");
        th.textContent = US.ageLabels[i];
        tr.append(th);
        years.forEach((y) => {
          const share = ageShares(US.age8[String(y)])[i];
          const td = document.createElement("td");
          td.className = "num";
          td.textContent = pct(share);
          td.style.background = "rgba(62,224,197," + (0.15 + share / 36 * 0.75).toFixed(2) + ")";
          tr.append(td);
        });
        table.append(tr);
      });
      nat.append(table);
    }
    const stateHost = document.getElementById("ageHeatState");
    const rows = US.states.filter((s) => US.age8State[s.postal] && US.age8State[s.postal][String(year)]);
    if (!rows.length) { empty(stateHost); return; }
    const table = document.createElement("table");
    const hr = document.createElement("tr");
    hr.append(document.createElement("th"));
    bands.forEach((i) => {
      const th = document.createElement("th");
      th.className = "num";
      th.textContent = US.ageLabels[i];
      hr.append(th);
    });
    table.append(hr);
    rows.forEach((s) => {
      const shares = ageShares(US.age8State[s.postal][String(year)]);
      const tr = document.createElement("tr");
      const th = document.createElement("th");
      th.textContent = stateLabel(s.postal);
      tr.append(th);
      bands.forEach((i) => {
        const td = document.createElement("td");
        td.className = "num";
        td.textContent = pct(shares[i]);
        td.style.background = "rgba(126,224,255," + (0.12 + shares[i] / 36 * 0.8).toFixed(2) + ")";
        tr.append(td);
      });
      table.append(tr);
    });
    stateHost.innerHTML = "";
    stateHost.append(table);
  }

  function renderEcon() {
    const years = US.electionYears;
    lineChart(document.getElementById("unempLine"), years, [{
      color: "#f0c14d",
      values: years.map((y) => US.unemployment.US[String(y)] == null ? null : US.unemployment.US[String(y)]),
      tips: years.map((y) => y + " " + pct(US.unemployment.US[String(y)]))
    }], { min: 0, max: 12, tick: (v) => v.toFixed(0) + "%", aria: t("hUnemp") });
    const uItems = stateItems().map((d) => ({
      postal: d.postal,
      label: d.label,
      value: US.unemployment[d.postal] ? US.unemployment[d.postal][String(year)] : null,
      color: "#f0c14d",
      tip: d.label
    })).filter((d) => d.value != null).sort((a, b) => b.value - a.value);
    hBars(document.getElementById("unempBars"), uItems, { max: 12, aria: t("hUnempState") });
    lineChart(document.getElementById("partLine"), years, [{
      color: "#6ee7a8",
      values: years.map((y) => US.participation[String(y)] == null ? null : US.participation[String(y)]),
      tips: years.map((y) => y + " " + pct(US.participation[String(y)]))
    }], { min: 50, max: 70, tick: (v) => v.toFixed(0) + "%", aria: t("hPart") });
    lineChart(document.getElementById("incomeLine"), years, [{
      color: "#4cc3ff",
      values: years.map((y) => US.income.US[String(y)] == null ? null : US.income.US[String(y)]),
      tips: years.map((y) => y + " " + fmt(US.income.US[String(y)]))
    }], { min: 0, tick: (v) => Math.round(v / 1000) + "k", aria: t("hIncome") });
    const inc = stateItems().map((d) => ({
      postal: d.postal,
      label: d.label,
      value: US.income[d.postal] ? US.income[d.postal][String(year)] : null,
      color: "#4cc3ff",
      text: US.income[d.postal] && US.income[d.postal][String(year)] != null ? fmt(US.income[d.postal][String(year)]) : "—",
      tip: d.label
    })).filter((d) => d.value != null).sort((a, b) => b.value - a.value);
    hBars(document.getElementById("incomeBars"), inc, { aria: t("hIncome") });
  }

  function renderMacro() {
    const years = US.electionYears;
    lineChart(document.getElementById("macroGdp"), years, [{
      color: "#3ee0c5",
      values: years.map((y) => US.gdp[String(y)] && US.gdp[String(y)].current != null ? US.gdp[String(y)].current : null),
      tips: years.map((y) => y + " " + fmt(US.gdp[String(y)] && US.gdp[String(y)].current))
    }], { min: 0, tick: (v) => Math.round(v / 1000) + "k", aria: t("hMacroGdp") });
    lineChart(document.getElementById("macroUnemp"), years, [{
      color: "#f0c14d",
      values: years.map((y) => US.unemployment.US[String(y)] == null ? null : US.unemployment.US[String(y)])
    }], { min: 0, max: 12, tick: (v) => v.toFixed(0) + "%", aria: t("hMacroUnemp") });
    lineChart(document.getElementById("macroPop"), years, [{
      color: "#4cc3ff",
      values: years.map((y) => US.pop.US[String(y)] == null ? null : US.pop.US[String(y)] / 1e6)
    }], { min: 0, tick: (v) => v.toFixed(0), aria: t("hMacroPop") });
    const wageYears = Object.keys(US.earningsWeekly).map(Number).filter((y) => y >= 1996 && y <= 2024).sort((a, b) => a - b);
    lineChart(document.getElementById("macroWage"), wageYears, [{
      color: "#c084fc",
      values: wageYears.map((y) => US.earningsWeekly[String(y)]),
      tips: wageYears.map((y) => y + " " + fmt(US.earningsWeekly[String(y)]))
    }], { min: 0, tick: (v) => Math.round(v), aria: t("hMacroWage"), labelEvery: 4 });
    const openYears = Object.keys(US.openings).map(Number).sort((a, b) => a - b);
    lineChart(document.getElementById("macroOpen"), openYears.length ? openYears : years, [{
      color: "#f0944a",
      values: (openYears.length ? openYears : years).map((y) => US.openings[String(y)] == null ? null : US.openings[String(y)])
    }], { min: 0, max: 8, tick: (v) => v.toFixed(0) + "%", aria: t("hMacroOpen") });
  }

  function renderGdp() {
    const years = US.electionYears;
    lineChart(document.getElementById("gdpChart"), years, [
      { color: "#3ee0c5", values: years.map((y) => US.gdp[String(y)] && US.gdp[String(y)].current != null ? US.gdp[String(y)].current : null), tips: years.map((y) => "GDP " + fmt(US.gdp[String(y)] && US.gdp[String(y)].current)) }
    ], { min: 0, tick: (v) => Math.round(v / 1000) + "k", aria: t("hGdp") });
    const table = document.createElement("table");
    const hr = document.createElement("tr");
    ["", "GDP", "YoY", "Real"].forEach((label, i) => {
      const th = document.createElement("th");
      if (i) th.className = "num";
      th.textContent = label;
      hr.append(th);
    });
    table.append(hr);
    years.forEach((y) => {
      const row = US.gdp[String(y)] || {};
      const tr = document.createElement("tr");
      [String(y), row.current != null ? fmt(row.current) : "—", row.yoy != null ? pct(row.yoy) : "—", row.real != null ? pct(row.real) : "—"].forEach((text, i) => {
        const td = document.createElement("td");
        if (i) td.className = "num";
        td.textContent = text;
        tr.append(td);
      });
      table.append(tr);
    });
    const host = document.getElementById("gdpTable");
    host.innerHTML = "";
    host.append(table);
    const items = stateItems().map((d) => ({
      postal: d.postal,
      label: d.label,
      value: US.stateGdp[d.postal] ? US.stateGdp[d.postal][String(year)] : null,
      color: "#3ee0c5",
      text: US.stateGdp[d.postal] && US.stateGdp[d.postal][String(year)] != null ? fmt(US.stateGdp[d.postal][String(year)]) : "—",
      tip: d.label
    })).filter((d) => d.value != null).sort((a, b) => b.value - a.value);
    hBars(document.getElementById("stateGdp"), items, { aria: t("hStateGdp") });
  }

  function covCell(ok) {
    return ok ? "●" : "—";
  }
  function renderCoverage() {
    const host = document.getElementById("coverage");
    const years = US.electionYears;
    const rows = [
      [t("covVotes"), years.map((y) => US.nationalVotes[String(y)] > 0)],
      [t("covTurnout"), years.map((y) => US.turnout[String(y)].turnout != null)],
      [t("covPop"), years.map((y) => US.pop.US[String(y)] != null)],
      [t("covAge"), years.map((y) => !!US.age8[String(y)])],
      [t("covEdu"), years.map((y) => US.education.US[String(y)] != null)],
      [t("covUnemp"), years.map((y) => US.unemployment.US[String(y)] != null)],
      [t("covIncome"), years.map((y) => US.income.US[String(y)] != null)],
      [t("covGdp"), years.map((y) => US.gdp[String(y)] && US.gdp[String(y)].current != null)],
      [t("covReal"), years.map((y) => US.gdp[String(y)] && US.gdp[String(y)].real != null)],
      [t("covWage"), years.map((y) => US.earningsWeekly[String(y)] != null)],
      [t("covOpen"), years.map((y) => US.openings[String(y)] != null)]
    ];
    const table = document.createElement("table");
    const hr = document.createElement("tr");
    const corner = document.createElement("th");
    corner.textContent = t("covHead");
    hr.append(corner);
    years.forEach((y) => {
      const th = document.createElement("th");
      th.className = "num";
      th.textContent = String(y);
      hr.append(th);
    });
    table.append(hr);
    rows.forEach((row) => {
      const tr = document.createElement("tr");
      const th = document.createElement("th");
      th.textContent = row[0];
      tr.append(th);
      row[1].forEach((ok) => {
        const td = document.createElement("td");
        td.className = "num";
        td.textContent = covCell(ok);
        tr.append(td);
      });
      table.append(tr);
    });
    host.innerHTML = "";
    host.append(table);
    const p = document.createElement("p");
    p.className = "muted";
    p.textContent = t("blankList");
    host.append(p);
  }

  function runCheck() {
    const host = document.getElementById("check");
    const problems = [];
    if (!US || US.states.length !== 51) problems.push("states");
    const gore = US.nationalCandidates["2000"].find((c) => c.key === "GORE, AL");
    const bush = US.nationalCandidates["2000"].find((c) => c.elected);
    if (!(gore && bush && gore.votes > bush.votes && bush.party === "REPUBLICAN")) problems.push("2000");
    const hill = US.nationalCandidates["2016"].find((c) => c.key === "CLINTON, HILLARY");
    const trump16 = US.nationalCandidates["2016"].find((c) => c.elected);
    if (!(hill && trump16 && hill.votes > trump16.votes && trump16.party === "REPUBLICAN")) problems.push("2016");
    const trump = officeWinner(2024);
    const harris = US.nationalCandidates["2024"].find((c) => c.key === "HARRIS, KAMALA D.");
    if (!(trump && harris && trump.votes > harris.votes && trump.party === "REPUBLICAN")) problems.push("2024");
    if (Object.keys(US.stateResults["2024"]).length !== 51) problems.push("units");
    US.electionYears.forEach((y) => {
      const row = US.turnout[String(y)];
      if (!row.vap && row.turnout != null) problems.push("vap " + y);
      const sum = US.nationalCandidates[String(y)].reduce((a, c) => a + c.votes, 0);
      // MIT state candidate rows and totalvotes differ by 1,661 votes in 2024 (about 0.001%).
      if (row.votes && Math.abs(sum - row.votes) / row.votes > 0.0002) problems.push("sum " + y);
    });
    if (problems.length) {
      host.className = "check bad";
      host.textContent = t("checkBad") + problems.join(", ");
      return;
    }
    host.className = "check ok";
    const winnerNow = officeWinner(year);
    const leader = popularLeader(year);
    const ranked = US.nationalCandidates[String(year)].filter((c) => !c.residual).slice().sort((a, b) => b.votes - a.votes);
    const runner = ranked.find((c) => winnerNow && c.key !== winnerNow.key) || null;
    const same = Boolean(winnerNow && leader && winnerNow.key === leader.key);
    host.textContent = tf(same ? "checkOk" : "checkOkSplit", {
      year: year,
      winner: candidateLabel(winnerNow),
      votes: winnerNow ? fmt(winnerNow.votes) : "—",
      share: winnerNow ? pct(winnerNow.share) : "—",
      runner: candidateLabel(same ? runner : leader),
      leader: candidateLabel(leader)
    });
  }

  function markSide() {
    const links = document.querySelectorAll(".side nav a");
    let current = null;
    document.querySelectorAll("main h2").forEach((node) => {
      if (node.getBoundingClientRect().top < 120) current = node;
    });
    links.forEach((a) => a.classList.toggle("on", current && a.getAttribute("href") === "#" + current.id));
  }

  function render() {
    applyStatic();
    renderKpis();
    renderParty();
    renderNational();
    renderTurnout();
    renderHeat();
    renderBallots();
    renderMap();
    renderDetail();
    renderPeople();
    renderAge();
    renderEcon();
    renderMacro();
    renderGdp();
    renderCoverage();
    runCheck();
    markSide();
  }
  function setYear(y) {
    year = Number(y);
    render();
  }
  function selectState(po) {
    selected = po;
    renderMap();
    renderDetail();
    renderHeat();
  }

  window.addEventListener("error", (ev) => {
    const host = document.getElementById("check");
    host.className = "check bad";
    host.textContent = t("scriptError") + ev.message;
  });
  document.getElementById("electionYear").addEventListener("change", (ev) => setYear(ev.target.value));
  document.getElementById("uiLang").addEventListener("change", (ev) => {
    lang = ev.target.value === "en" ? "en" : "zh";
    try { localStorage.setItem("fyp-lang", lang); } catch (e) { /* private mode */ }
    render();
  });
  document.getElementById("heatMetric").addEventListener("change", (ev) => {
    heatMetric = ev.target.value;
    renderHeat();
  });
  document.getElementById("turnoutSort").addEventListener("click", (ev) => {
    const b = ev.target.closest("button");
    if (!b) return;
    turnoutSort = b.dataset.sort;
    renderTurnout();
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.target.matches("input, textarea, select") || ev.target.closest(".yeardrop-menu")) return;
    const i = US.electionYears.indexOf(year);
    if (ev.key === "ArrowRight" && i < US.electionYears.length - 1) setYear(US.electionYears[i + 1]);
    if (ev.key === "ArrowLeft" && i > 0) setYear(US.electionYears[i - 1]);
  });
  window.addEventListener("scroll", markSide, { passive: true });

  const params = new URLSearchParams(location.search);
  let stored = "";
  try { stored = localStorage.getItem("fyp-lang") || ""; } catch (e) { /* ignore */ }
  const startLang = params.get("lang");
  lang = startLang === "en" || startLang === "zh" ? startLang : (stored === "en" ? "en" : "zh");
  const startYear = Number(params.get("year"));
  if (US.electionYears.includes(startYear)) year = startYear;
  render();
})();
