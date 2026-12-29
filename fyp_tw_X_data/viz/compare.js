/* Taiwan–US comparison. Levels in different currencies are never drawn on one axis. */
(function () {
  const YEARS = [1996, 2000, 2004, 2008, 2012, 2016, 2020, 2024];
  const TW = "#3ee0c5";
  const US_COLOR = "#4cc3ff";
  const NS = "http://www.w3.org/2000/svg";
  const UI = {
    zh: {
      yearLabel: "選舉年", yearHint: "方向鍵可換年", langLabel: "語言",
      placeTw: "台灣", placeUs: "美國", placeBoth: "對照",
      kicker: "整理日 2026-12-03 · 兩邊各自的官方數字 · 不混成一個模型",
      pageTitle: "臺灣與美國對照", docTitle: "臺灣與美國對照 · {year}", brandSub: "對照",
      lede: "這一頁把兩國同一類的全國數字放在一起。單位不同的數列只畫成各自的指數，或分成兩張圖。縣市和州不加總，也不平均。顏色只用來分辨臺灣與美國。",
      navOverview: "總覽", navWinner: "當選人得票率", navTurnout: "投票率", navUnemp: "失業率",
      navGdp: "GDP 指數", navPop: "人口指數", navAge: "年齡組", navEdu: "教育",
      navIncome: "家庭所得", navPay: "薪資與職缺", navSources: "來源",
      hOverview: "所選年", hWinner: "當選人的得票率",
      noteWinner: "臺灣是中選會印出的得票率，分母是有效票。美國是選舉人團當選人的普選票除以各州 totalvotes 合計。2000 與 2016 年美國當選人不是普選票最高的人。兩條線都是百分比，定義仍不相同。",
      hTurnout: "兩種投票率",
      noteTurnout: "臺灣是投票數除以選舉人數。美國若有數字，是總統 totalvotes 除以 18 歲以上常住人口，不是同一個分母。美國這一格若留白，圖上就沒有美國的點。",
      hUnemp: "失業率",
      noteUnemp: "兩邊都是百分比。臺灣是主計總處的臺灣地區失業率。美國是 BLS 失業率 12 個月平均。調查定義不完全相同，所以這張圖只並排，不把差額解讀成同一套調查的差距。",
      hGdp: "名目 GDP 指數",
      noteGdp: "1996 年各自等於 100。臺灣是新臺幣名目 GDP，美國是美元名目 GDP。圖上沒有金額，因為不能畫在同一條軸。",
      hPop: "人口指數",
      notePop: "1996 年各自等於 100。臺灣是年底戶籍人口。美國是 7 月常住人口。不是同一天的同一種人口，只比較各自的變化。",
      hAge: "年齡組",
      noteAge: "八個組別的切法相同。臺灣是年底戶籍，美國是 7 月 1 日常住人口。份額是該組除以八組合計。美國年齡檔若沒有下載到，這一節只留臺灣，不拿別的年齡分類代替。",
      hEdu: "教育",
      noteEdu: "這兩張圖不能合成一條軸。臺灣是 15 歲以上大專以上比率。美國是 25 歲以上學士以上，而且只在同一選舉年有 ACS 時才畫。沒有就留白。",
      hEduTw: "臺灣 · 15 歲以上大專以上", hEduUs: "美國 · 25 歲以上學士以上",
      hIncome: "家庭所得指數",
      incomeNote: "指數以 {base} 年為 100。臺灣是平均每戶可支配所得，單位新臺幣。美國是家庭所得中位數，單位美元。沒有把金額畫在一起。",
      incomeMissing: "兩國沒有共同的基年，所得指數留白。",
      hPay: "薪資與職缺",
      notePay: "薪資不換算，也不畫成指數。左圖是臺灣每人每月總薪資，單位新臺幣。右圖是美國生產與非主管員工平均週薪，單位美元。職缺同樣分成兩張：臺灣是選舉年 8 月的職缺率，美國是 JOLTS 職缺開口率的年平均。",
      hPayTw: "臺灣每月總薪資（元）", hPayUs: "美國平均週薪（美元）",
      hVacTw: "臺灣 8 月職缺率（%）", hVacUs: "美國職缺開口率（%）",
      hSources: "來源",
      foot1: "臺灣數字來自這個網站的臺灣頁。美國數字來自美國頁。對照頁不重新計算得票率，也不把兩邊的 GDP 或所得換匯。",
      foot2: "這是資料對照，不是勝選預測，也不是政黨立場。情緒分析不在這一頁。",
      nameTw: "臺灣", nameUs: "美國",
      colItem: "項目", colTw: "臺灣", colUs: "美國",
      rowWinner: "當選人得票率", rowTurnout: "投票率", rowUnemp: "失業率",
      rowGdp: "名目 GDP 指數", rowPop: "人口指數",
      noNumbers: "沒有數字",
      checkOk: "對照頁讀到兩邊的表：{year} 年臺灣當選人得票率 {tw}，美國當選人得票率 {us}。名目 GDP 以指數畫出，沒有把新臺幣和美元放在同一條軸。",
      checkBad: "檢查沒有通過：",
      scriptError: "頁面腳本錯誤："
    },
    en: {
      yearLabel: "Election year", yearHint: "Arrow keys change the year", langLabel: "Language",
      placeTw: "Taiwan", placeUs: "United States", placeBoth: "Compare",
      kicker: "Compiled 2026-12-03 · Each country’s own official figures · Not one model",
      pageTitle: "Taiwan and the United States", docTitle: "Taiwan and the United States · {year}", brandSub: "Compare",
      lede: "This page places the same kinds of national figures side by side. Series in different units are indexes, or two separate charts. Counties are not averaged with states. Color only distinguishes Taiwan from the United States.",
      navOverview: "Overview", navWinner: "Winner’s share", navTurnout: "Turnout", navUnemp: "Unemployment",
      navGdp: "GDP index", navPop: "Population index", navAge: "Age bands", navEdu: "Education",
      navIncome: "Household income", navPay: "Earnings and openings", navSources: "Sources",
      hOverview: "Selected year", hWinner: "Office winner’s vote share",
      noteWinner: "Taiwan uses the Commission’s printed share of valid votes. The United States uses the electoral winner’s popular votes divided by the sum of state totalvotes. In 2000 and 2016 that winner was not the popular-vote leader. Both lines are percents, and the definitions still differ.",
      hTurnout: "Two turnout ratios",
      noteTurnout: "Taiwan is ballots divided by eligible voters. A U.S. point, when present, is presidential totalvotes divided by the resident population age 18 and over. The denominators are not the same. A blank U.S. year has no point.",
      hUnemp: "Unemployment",
      noteUnemp: "Both are percents. Taiwan is the DGBAS Taiwan-area rate. The United States is the 12-month mean of the BLS rate. The surveys are not identical, so the gap is not a gap inside one survey.",
      hGdp: "Nominal GDP index",
      noteGdp: "Each country is 100 in 1996. Taiwan is nominal GDP in New Taiwan dollars. The United States is nominal GDP in U.S. dollars. Amounts are not on this chart.",
      hPop: "Population index",
      notePop: "Each country is 100 in 1996. Taiwan is year-end registered population. The United States is the July resident population. The chart compares each series with itself.",
      hAge: "Age bands",
      noteAge: "The eight bands use the same cuts. Taiwan is year-end household registration. The United States is the July 1 resident estimate. The share is the band over the sum of the eight bands. If the U.S. age file is missing, only Taiwan is drawn.",
      hEdu: "Education",
      noteEdu: "These two charts do not share an axis. Taiwan is the tertiary rate among people age 15 and over. The United States is bachelor’s degree or higher among people age 25 and over, and only in an election year that has ACS. Otherwise it stays blank.",
      hEduTw: "Taiwan · tertiary, age 15+", hEduUs: "United States · bachelor’s or higher, age 25+",
      hIncome: "Household-income index",
      incomeNote: "The index is 100 in {base}. Taiwan is average disposable income per household, in New Taiwan dollars. The United States is median household money income, in U.S. dollars. The amounts are not drawn together.",
      incomeMissing: "The two countries have no common base year, so the income index stays blank.",
      hPay: "Earnings and job openings",
      notePay: "Earnings are not converted and are not indexed. The left chart is Taiwan’s average monthly total earnings, in New Taiwan dollars. The right chart is U.S. average weekly earnings of production and nonsupervisory employees, in U.S. dollars. Openings are also split: Taiwan’s August vacancy rate, and the annual mean of the U.S. JOLTS openings rate.",
      hPayTw: "Taiwan monthly earnings (NT$)", hPayUs: "U.S. average weekly earnings (USD)",
      hVacTw: "Taiwan August vacancy rate (%)", hVacUs: "U.S. job openings rate (%)",
      hSources: "Sources",
      foot1: "Taiwan figures come from the Taiwan page. U.S. figures come from the U.S. page. This page does not recompute vote shares or convert GDP or income.",
      foot2: "This is a comparison of tables, not a forecast and not a party position. Sentiment is not on this page.",
      nameTw: "Taiwan", nameUs: "United States",
      colItem: "Item", colTw: "Taiwan", colUs: "United States",
      rowWinner: "Winner’s share", rowTurnout: "Turnout", rowUnemp: "Unemployment",
      rowGdp: "Nominal GDP index", rowPop: "Population index",
      noNumbers: "No figure",
      checkOk: "This page is reading both tables: in {year} the Taiwan winner’s share is {tw} and the U.S. winner’s share is {us}. Nominal GDP is an index, so New Taiwan dollars and U.S. dollars are not on one axis.",
      checkBad: "Check failed: ",
      scriptError: "Page script error: "
    }
  };
  let lang = "zh";
  let year = 2024;

  function t(key) {
    const pack = UI[lang] || UI.zh;
    return pack[key] != null ? pack[key] : (UI.zh[key] != null ? UI.zh[key] : key);
  }
  function tf(key, map) {
    return t(key).replace(/\{(\w+)\}/g, function (_, k) { return map && map[k] != null ? String(map[k]) : ""; });
  }
  function locale() { return lang === "en" ? "en-US" : "zh-Hant"; }
  function pct(n) {
    if (n == null || Number.isNaN(Number(n))) return "—";
    return Number(n).toLocaleString(locale(), { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + "%";
  }
  function num(n) {
    if (n == null || Number.isNaN(Number(n))) return "—";
    return Number(n).toLocaleString(locale(), { maximumFractionDigits: 1 });
  }
  function svg(tag, attrs) {
    const node = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) if (v != null) node.setAttribute(k, String(v));
    return node;
  }
  function empty(host) {
    host.innerHTML = "";
    const p = document.createElement("p");
    p.className = "empty";
    p.textContent = t("noNumbers");
    host.append(p);
  }
  function lineChart(host, years, series, opts) {
    opts = opts || {};
    const vals = [];
    series.forEach((s) => s.values.forEach((v) => { if (v != null) vals.push(v); }));
    if (!vals.length) { empty(host); return; }
    const W = 860, H = opts.h || 240, pad = { l: 48, r: 14, t: 16, b: 32 };
    host.innerHTML = "";
    const s = svg("svg", { viewBox: "0 0 " + W + " " + H, width: "100%", role: "img" });
    host.append(s);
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
      tx.textContent = opts.tick ? opts.tick(v) : String(Math.round(v));
      s.append(tx);
    }
    years.forEach((y, i) => {
      const tx = svg("text", { x: X(i), y: H - 8, "text-anchor": "middle", "font-size": 11, fill: y === year ? "#3ee0c5" : "#8ea4bb" });
      tx.textContent = String(y);
      tx.style.cursor = "pointer";
      tx.addEventListener("click", () => setYear(y));
      s.append(tx);
    });
    series.forEach((ser) => {
      let d = "", pen = false;
      ser.values.forEach((v, i) => {
        if (v == null) { pen = false; return; }
        d += (pen ? "L" : "M") + X(i).toFixed(1) + "," + Y(v).toFixed(1);
        pen = true;
      });
      if (d) s.append(svg("path", { d: d, fill: "none", stroke: ser.color, "stroke-width": 2.2 }));
      ser.values.forEach((v, i) => {
        if (v == null) return;
        const c = svg("circle", { cx: X(i).toFixed(1), cy: Y(v).toFixed(1), r: years[i] === year ? 5 : 3.2, fill: ser.color });
        c.style.cursor = "pointer";
        c.addEventListener("click", () => setYear(years[i]));
        s.append(c);
      });
    });
  }
  function legend(id) {
    const host = document.getElementById(id);
    if (!host) return;
    host.innerHTML = "";
    [[t("nameTw"), TW], [t("nameUs"), US_COLOR]].forEach((pair) => {
      const span = document.createElement("span");
      const i = document.createElement("i");
      i.style.background = pair[1];
      span.append(i, document.createTextNode(pair[0]));
      host.append(span);
    });
  }
  function twWinner(y) { return FYP.nationalCandidates.find((d) => d.year === y && d.elected); }
  function usWinner(y) { return US.nationalCandidates[String(y)].find((d) => d.elected); }
  function twTurnout(y) {
    const row = FYP.nationalTurnout.find((d) => d.year === y);
    return row ? row.turnout : null;
  }
  function usTurnout(y) { return US.turnout[String(y)] ? US.turnout[String(y)].turnout : null; }
  function twUnemp(y) {
    const row = FYP.unemployment["臺灣地區"];
    return row && row[String(y)] != null ? Number(row[String(y)]) : null;
  }
  function usUnemp(y) {
    return US.unemployment.US && US.unemployment.US[String(y)] != null ? Number(US.unemployment.US[String(y)]) : null;
  }
  function twGdp(y) {
    const row = FYP.gdp.find((d) => d.year === y);
    return row ? row.current : null;
  }
  function usGdp(y) {
    return US.gdp[String(y)] && US.gdp[String(y)].current != null ? US.gdp[String(y)].current : null;
  }
  function twPop(y) {
    const row = FYP.pop["區域別總計"] && FYP.pop["區域別總計"][String(y)];
    return row && row.pop != null ? row.pop : null;
  }
  function usPop(y) {
    return US.pop.US && US.pop.US[String(y)] != null ? US.pop.US[String(y)] : null;
  }
  function indexSeries(read) {
    const base = read(1996);
    return YEARS.map((y) => {
      const v = read(y);
      if (base == null || v == null || !base) return null;
      return 100 * v / base;
    });
  }
  function shares(counts) {
    if (!counts || !counts.length) return null;
    const total = counts.reduce((a, b) => a + b, 0);
    if (!total) return null;
    return counts.map((c) => 100 * c / total);
  }
  function twTertiary(y) {
    const row = FYP.tertiary && FYP.tertiary["區域別總計"];
    const v = row ? row[String(y)] : null;
    return typeof v === "number" ? v : null;
  }
  function usEdu(y) {
    return US.education && US.education.US && US.education.US[String(y)] != null ? US.education.US[String(y)] : null;
  }
  function twIncome(y) {
    const row = FYP.income["臺灣地區"] && FYP.income["臺灣地區"][String(y)];
    if (!row) return null;
    return typeof row === "number" ? row : row.disposable;
  }
  function usIncome(y) {
    return US.income.US && US.income.US[String(y)] != null ? US.income.US[String(y)] : null;
  }
  function incomeIndex() {
    const base = YEARS.find((y) => twIncome(y) != null && usIncome(y) != null);
    if (!base) return { base: null, tw: [], us: [] };
    return {
      base: base,
      tw: YEARS.map((y) => twIncome(y) == null ? null : 100 * twIncome(y) / twIncome(base)),
      us: YEARS.map((y) => usIncome(y) == null ? null : 100 * usIncome(y) / usIncome(base))
    };
  }
  function twPay(y) {
    const row = (FYPEX.earningsAnnual || []).find((d) => d.year === y && d.totalFlag !== "preliminary");
    return row ? row.total : null;
  }
  function usPay(y) { return US.earningsWeekly[String(y)] == null ? null : US.earningsWeekly[String(y)]; }
  function twVac(y) {
    const row = (FYPEX.vacancy || []).find((d) => d.year === y && d.month === 8 && d.rate != null);
    return row ? row.rate : null;
  }
  function usVac(y) { return US.openings[String(y)] == null ? null : US.openings[String(y)]; }

  function renderTable() {
    const inc = incomeIndex();
    const gdpTw = indexSeries(twGdp)[YEARS.indexOf(year)];
    const gdpUs = indexSeries(usGdp)[YEARS.indexOf(year)];
    const popTw = indexSeries(twPop)[YEARS.indexOf(year)];
    const popUs = indexSeries(usPop)[YEARS.indexOf(year)];
    const rows = [
      [t("rowWinner"), pct(twWinner(year) && twWinner(year).share), pct(usWinner(year) && usWinner(year).share)],
      [t("rowTurnout"), pct(twTurnout(year)), pct(usTurnout(year))],
      [t("rowUnemp"), pct(twUnemp(year)), pct(usUnemp(year))],
      [t("rowGdp"), num(gdpTw), num(gdpUs)],
      [t("rowPop"), num(popTw), num(popUs)]
    ];
    const table = document.createElement("table");
    const hr = document.createElement("tr");
    [t("colItem"), t("colTw"), t("colUs")].forEach((label, i) => {
      const th = document.createElement("th");
      if (i) th.className = "num";
      th.textContent = label;
      hr.append(th);
    });
    table.append(hr);
    rows.forEach((row) => {
      const tr = document.createElement("tr");
      row.forEach((text, i) => {
        const td = document.createElement("td");
        if (i) td.className = "num";
        td.textContent = text;
        tr.append(td);
      });
      table.append(tr);
    });
    const host = document.getElementById("yearTable");
    host.innerHTML = "";
    host.append(table);
    if (!inc.base) {
      /* income note is rendered with the income chart */
    }
  }
  function pair(host, id, tw, us, opts) {
    legend(id);
    lineChart(host, YEARS, [
      { color: TW, values: YEARS.map(tw) },
      { color: US_COLOR, values: YEARS.map(us) }
    ], opts);
  }
  function renderAge() {
    const host = document.getElementById("ageChart");
    const tw = shares(FYP.age8[String(year)]);
    const us = shares(US.age8[String(year)]);
    const labels = (US.ageLabels && US.ageLabels.length) ? US.ageLabels : FYP.age8Labels;
    if (!tw && !us) { empty(host); return; }
    const groups = labels.map((lab, i) => ({ lab: lab, tw: tw ? tw[i] : null, us: us ? us[i] : null }));
    const W = 860, H = 280, pad = { l: 46, r: 12, t: 16, b: 46 };
    host.innerHTML = "";
    const s = svg("svg", { viewBox: "0 0 " + W + " " + H, width: "100%", role: "img" });
    host.append(s);
    const max = 36;
    const innerW = W - pad.l - pad.r, innerH = H - pad.t - pad.b;
    const gap = innerW / groups.length;
    for (let g = 0; g <= 4; g++) {
      const v = max * g / 4;
      const y = pad.t + innerH * (1 - v / max);
      s.append(svg("line", { x1: pad.l, x2: W - pad.r, y1: y, y2: y, stroke: "#1c3348" }));
      const tx = svg("text", { x: pad.l - 6, y: y + 4, "text-anchor": "end", "font-size": 11, fill: "#8ea4bb" });
      tx.textContent = Math.round(v) + "%";
      s.append(tx);
    }
    groups.forEach((g, i) => {
      [["tw", TW], ["us", US_COLOR]].forEach((pair, k) => {
        if (g[pair[0]] == null) return;
        const h = innerH * g[pair[0]] / max;
        const x = pad.l + i * gap + gap * (k === 0 ? 0.16 : 0.52);
        s.append(svg("rect", {
          x: x.toFixed(1), y: (pad.t + innerH - h).toFixed(1),
          width: (gap * 0.32).toFixed(1), height: h.toFixed(1), rx: 2, fill: pair[1]
        }));
      });
      const tx = svg("text", { x: (pad.l + i * gap + gap / 2).toFixed(1), y: H - 16, "text-anchor": "middle", "font-size": 11, fill: "#d5e4f2" });
      tx.textContent = g.lab;
      s.append(tx);
    });
  }
  function renderIncome() {
    const inc = incomeIndex();
    const note = document.getElementById("incomeNote");
    note.textContent = inc.base ? tf("incomeNote", { base: inc.base }) : t("incomeMissing");
    legend("legendIncome");
    if (!inc.base) { empty(document.getElementById("incomeChart")); return; }
    lineChart(document.getElementById("incomeChart"), YEARS, [
      { color: TW, values: inc.tw },
      { color: US_COLOR, values: inc.us }
    ], { tick: (v) => Math.round(v) });
  }
  function runCheck() {
    const host = document.getElementById("check");
    const problems = [];
    const tw = twWinner(2024);
    const us = usWinner(2024);
    if (!tw || tw.president !== "賴清德" || Math.abs(Number(tw.share) - 40.05) > 0.02) problems.push("tw2024");
    if (!us || us.party !== "REPUBLICAN" || !(us.votes > 70000000)) problems.push("us2024");
    const g0 = twGdp(1996), g1 = usGdp(1996);
    if (!(g0 > 0 && g1 > 0)) problems.push("gdp base");
    if (problems.length) {
      host.className = "check bad";
      host.textContent = t("checkBad") + problems.join(", ");
      return;
    }
    host.className = "check ok";
    host.textContent = tf("checkOk", { year: year, tw: pct(twWinner(year).share), us: pct(usWinner(year).share) });
  }
  function applyStatic() {
    document.documentElement.lang = lang === "en" ? "en" : "zh-Hant";
    document.title = tf("docTitle", { year: year });
    document.querySelectorAll("[data-k]").forEach((node) => { node.textContent = t(node.getAttribute("data-k")); });
    document.getElementById("brandSub").textContent = t("brandSub");
    const langSel = document.getElementById("uiLang");
    if (langSel.value !== lang) langSel.value = lang;
    const yearSel = document.getElementById("electionYear");
    if (!yearSel.options.length) {
      YEARS.forEach((y) => {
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
    renderTable();
    pair(document.getElementById("winnerChart"), "legendWinner", (y) => twWinner(y).share, (y) => usWinner(y).share, { min: 0, max: 70, tick: (v) => Math.round(v) + "%" });
    pair(document.getElementById("turnoutChart"), "legendTurnout", twTurnout, usTurnout, { min: 0, max: 100, tick: (v) => Math.round(v) + "%" });
    pair(document.getElementById("unempChart"), "legendUnemp", twUnemp, usUnemp, { min: 0, max: 12, tick: (v) => v.toFixed(0) + "%" });
    pair(document.getElementById("gdpChart"), "legendGdp", (y) => indexSeries(twGdp)[YEARS.indexOf(y)], (y) => indexSeries(usGdp)[YEARS.indexOf(y)], { min: 80, tick: (v) => Math.round(v) });
    pair(document.getElementById("popChart"), "legendPop", (y) => indexSeries(twPop)[YEARS.indexOf(y)], (y) => indexSeries(usPop)[YEARS.indexOf(y)], { min: 90, tick: (v) => Math.round(v) });
    renderAge();
    lineChart(document.getElementById("eduTw"), YEARS, [{ color: TW, values: YEARS.map(twTertiary) }], { min: 0, max: 60, tick: (v) => Math.round(v) + "%" });
    lineChart(document.getElementById("eduUs"), YEARS, [{ color: US_COLOR, values: YEARS.map(usEdu) }], { min: 0, max: 60, tick: (v) => Math.round(v) + "%" });
    renderIncome();
    lineChart(document.getElementById("payTw"), YEARS, [{ color: TW, values: YEARS.map(twPay) }], { min: 0, tick: (v) => Math.round(v / 1000) + "k" });
    lineChart(document.getElementById("payUs"), YEARS, [{ color: US_COLOR, values: YEARS.map(usPay) }], { min: 0, tick: (v) => Math.round(v) });
    lineChart(document.getElementById("vacTw"), YEARS, [{ color: TW, values: YEARS.map(twVac) }], { min: 0, tick: (v) => v.toFixed(1) });
    lineChart(document.getElementById("vacUs"), YEARS, [{ color: US_COLOR, values: YEARS.map(usVac) }], { min: 0, tick: (v) => v.toFixed(1) });
    runCheck();
    markSide();
  }
  function setYear(y) { year = Number(y); render(); }
  window.addEventListener("error", (ev) => {
    const host = document.getElementById("check");
    host.className = "check bad";
    host.textContent = t("scriptError") + ev.message;
  });
  document.getElementById("electionYear").addEventListener("change", (ev) => setYear(ev.target.value));
  document.getElementById("uiLang").addEventListener("change", (ev) => {
    lang = ev.target.value === "en" ? "en" : "zh";
    try { localStorage.setItem("fyp-lang", lang); } catch (e) { /* ignore */ }
    render();
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.target.matches("input, textarea, select") || ev.target.closest(".yeardrop-menu")) return;
    const i = YEARS.indexOf(year);
    if (ev.key === "ArrowRight" && i < YEARS.length - 1) setYear(YEARS[i + 1]);
    if (ev.key === "ArrowLeft" && i > 0) setYear(YEARS[i - 1]);
  });
  window.addEventListener("scroll", markSide, { passive: true });
  const params = new URLSearchParams(location.search);
  let stored = "";
  try { stored = localStorage.getItem("fyp-lang") || ""; } catch (e) { /* ignore */ }
  const startLang = params.get("lang");
  lang = startLang === "en" || startLang === "zh" ? startLang : (stored === "en" ? "en" : "zh");
  const startYear = Number(params.get("year"));
  if (YEARS.includes(startYear)) year = startYear;
  render();
})();
