/* Extra charts for the tech atlas. Numbers stay in data.js and extra.js. */
let heatMetric = "turnout";

const AGE_COLORS = ["#7ee0ff", "#3ee0c5", "#6ee7a8", "#d6e35c", "#f0c14d", "#f0944a", "#ef6d8a", "#c084fc"];

function heatScale(t) {
  const u = 0.22 + 0.78 * Math.max(0, Math.min(1, t));
  const r = Math.round(8 + u * 90);
  const g = Math.round(32 + u * 200);
  const b = Math.round(52 + u * 150);
  return "rgb(" + r + "," + g + "," + b + ")";
}

function multiLine(host, xs, series, opts) {
  opts = opts || {};
  const usable = [];
  series.forEach((s) => s.points.forEach((y) => { if (y != null) usable.push(y); }));
  if (!xs.length || !usable.length) { empty(host, opts.empty || t("noNumbers")); return; }
  const W = 860, H = opts.h || 280;
  const pad = { l: opts.padL || 48, r: 12, t: 16, b: 36 };
  const s = mountSvg(host, W, H, opts.aria || "");
  let min = opts.min != null ? opts.min : Math.min.apply(null, usable);
  let max = opts.max != null ? opts.max : Math.max.apply(null, usable);
  if (min === max) { min -= 1; max += 1; }
  const span = max - min || 1;
  if (opts.padScale !== false) { min -= span * 0.06; max += span * 0.08; }
  if (opts.zeroFloor && min < 0) min = 0;
  const innerW = W - pad.l - pad.r, innerH = H - pad.t - pad.b;
  const X = (i) => pad.l + (xs.length === 1 ? innerW / 2 : innerW * i / (xs.length - 1));
  const Y = (v) => pad.t + innerH * (1 - (v - min) / (max - min));
  for (let g = 0; g <= 4; g++) {
    const v = min + (max - min) * g / 4;
    const y = Y(v);
    s.append(svg("line", { x1: pad.l, x2: W - pad.r, y1: y, y2: y, stroke: "#1c3348" }));
    const tx = svg("text", { x: pad.l - 6, y: y + 4, "text-anchor": "end", "font-size": 11, fill: "#8ea4bb" });
    tx.textContent = opts.tick ? opts.tick(v) : String(Math.round(v));
    s.append(tx);
  }
  series.forEach((ser) => {
    let d = "";
    ser.points.forEach((y, i) => {
      if (y == null) return;
      const prev = i > 0 ? ser.points[i - 1] : null;
      d += (prev == null ? "M" : "L") + X(i) + "," + Y(y);
    });
    s.append(svg("path", { d: d.trim(), fill: "none", stroke: ser.color, "stroke-width": 2 }));
    ser.points.forEach((y, i) => {
      if (y == null) return;
      const on = xs[i] === electionYear;
      const c = svg("circle", { cx: X(i), cy: Y(y), r: on ? 4.5 : 2.4, fill: ser.color, stroke: on ? "#e8f6ff" : "none", "stroke-width": on ? 1.4 : 0 });
      s.append(c);
      bindTip(c, ser.tips ? ser.tips[i] : (xs[i] + " " + y));
      if (FYP.electionYears.includes(xs[i])) {
        c.style.cursor = "pointer";
        c.addEventListener("click", () => setYear(xs[i]));
      }
    });
  });
  xs.forEach((x, i) => {
    const show = opts.labelEvery ? (i % opts.labelEvery === 0 || x === electionYear) : (FYP.electionYears.includes(x) || x % 4 === 0);
    if (!show) return;
    const tx = svg("text", { x: X(i), y: H - 12, "text-anchor": "middle", "font-size": 11, fill: x === electionYear ? "#3ee0c5" : "#8ea4bb" });
    tx.textContent = String(x);
    if (FYP.electionYears.includes(x)) {
      tx.style.cursor = "pointer";
      tx.addEventListener("click", () => setYear(x));
    }
    s.append(tx);
  });
}

function renderPartyTrend() {
  const years = FYP.electionYears.slice();
  const buckets = [];
  FYP.nationalCandidates.forEach((row) => {
    const split = row.party === "連署" || row.party === "無黨籍及未經政黨推薦";
    const key = split ? row.party + "|" + row.president : row.party;
    let bucket = buckets.find((b) => b.key === key);
    if (!bucket) {
      bucket = {
        key: key,
        party: row.party,
        president: split ? row.president : "",
        color: colorOf(row.party, split ? row.president : row.party),
        byYear: {}
      };
      buckets.push(bucket);
    }
    bucket.byYear[row.year] = row;
  });
  const order = ["民主進步黨", "中國國民黨", "台灣民眾黨", "親民黨", "新黨", "連署", "無黨籍及未經政黨推薦"];
  buckets.sort((a, b) => {
    const ia = order.indexOf(a.party);
    const ib = order.indexOf(b.party);
    if (ia !== ib) return (ia < 0 ? 9 : ia) - (ib < 0 ? 9 : ib);
    const ay = Math.min.apply(null, Object.keys(a.byYear).map(Number));
    const by = Math.min.apply(null, Object.keys(b.byYear).map(Number));
    return ay - by;
  });
  const series = buckets.map((b) => ({
    color: b.color,
    points: years.map((y) => (b.byYear[y] ? b.byYear[y].share : null)),
    tips: years.map((y) => {
      const row = b.byYear[y];
      if (!row) return "";
      return tf("partyTip", {
        year: y,
        name: I18N.who(row.president),
        party: I18N.party(row.party),
        share: pct(row.share)
      });
    })
  }));
  multiLine(document.getElementById("partyChart"), years, series, {
    min: 0, max: 100, zeroFloor: true, padScale: false,
    tick: (v) => Math.round(v) + "%",
    aria: t("partyAria"),
    h: 300
  });
  const legend = document.getElementById("partyTrendLegend");
  legend.replaceChildren(...buckets.map((b) => {
    const sw = el("i");
    sw.style.background = b.color;
    const label = b.president
      ? I18N.party(b.party) + " · " + I18N.who(b.president)
      : I18N.party(b.party);
    return el("span", {}, [sw, label]);
  }));
}

function heatValue(vname) {
  if (heatMetric === "lead") {
    const win = winnerOf(vname);
    return win ? win.share : null;
  }
  const row = (FYP.countyTurnout[String(electionYear)] || []).find((r) => r.name === vname);
  if (!row) return null;
  if (heatMetric === "ballots") return row.ballots;
  if (heatMetric === "eligible") return row.eligible;
  return row.turnout;
}

function heatTip(vname, value) {
  const place = I18N.place(vname);
  if (value == null) return tf("mapNoVotes", { name: place });
  if (heatMetric === "turnout" || heatMetric === "lead") return place + " " + pct(value);
  return place + " " + fmt(value);
}

function renderHeat() {
  const sel = document.getElementById("heatMetric");
  if (sel && sel.value !== heatMetric) sel.value = heatMetric;
  const note = document.getElementById("heatNote");
  note.textContent = t(heatMetric === "lead" ? "heatNoteLead" : "heatNote");
  const host = document.getElementById("heatMap");
  if (!window.TWMAP) { empty(host, t("mapMissing")); return; }
  const values = [];
  mapPack().forEach((place) => {
    const v = heatValue(voteNameFromMap(place.name));
    if (v != null) values.push(v);
  });
  const min = values.length ? Math.min.apply(null, values) : 0;
  const max = values.length ? Math.max.apply(null, values) : 1;
  const span = max - min || 1;
  const [W, H] = TWMAP.view;
  const s = mountSvg(host, W, H, t("heatAria"));
  s.append(svg("rect", { x: 0, y: 0, width: W, height: H, rx: 12, fill: "#071422" }));
  ["penghu", "kinmen", "lienchiang"].forEach((key) => {
    const box = TWMAP.boxes[key];
    s.append(svg("rect", { x: box[0], y: box[1], width: box[2], height: box[3], rx: 12, fill: "#0c1e30", stroke: "#1c3d55" }));
  });
  const nudge = {
    "嘉義市": [-28, -12], "嘉義縣": [20, 18],
    "臺北市": [-8, -12], "新北市": [24, 18], "臺北縣": [24, 20],
    "基隆市": [18, -10], "新竹市": [-20, -6]
  };
  mapPack().forEach((place) => {
    const vname = voteNameFromMap(place.name);
    const value = heatValue(vname);
    const fill = value == null ? "#243246" : heatScale((value - min) / span);
    const on = vname === selectedCounty;
    const path = svg("path", {
      d: place.d,
      fill: fill,
      stroke: on ? "#3ee0c5" : "#071422",
      "stroke-width": on ? 2.4 : 0.7,
      "fill-rule": "evenodd"
    });
    path.style.cursor = "pointer";
    const tipText = heatTip(vname, value);
    bindTip(path, tipText);
    path.addEventListener("click", () => selectCounty(vname));
    const title = svg("title");
    title.textContent = tipText;
    path.append(title);
    s.append(path);
    const shift = nudge[place.name] || [0, 0];
    const label = svg("text", {
      x: place.lx + shift[0], y: place.ly + 4 + shift[1], "text-anchor": "middle", "font-size": 11,
      fill: "#e8f4ff", stroke: "#071422", "stroke-width": 3, "paint-order": "stroke"
    });
    label.textContent = shortPlace(vname);
    label.style.pointerEvents = "none";
    s.append(label);
  });
  const cap = svg("text", { x: 18, y: H - 14, "font-size": 12, fill: "#8ea4bb" });
  cap.textContent = (heatMetric === "turnout" || heatMetric === "lead")
    ? pct(min) + " – " + pct(max)
    : fmt(min) + " – " + fmt(max);
  s.append(cap);
}

function renderBallots() {
  const rows = FYP.nationalTurnout;
  const W = 860, H = 280, pad = { l: 64, r: 16, t: 16, b: 36 };
  const s = mountSvg(document.getElementById("ballotNational"), W, H, t("ballotAria"));
  const innerW = W - pad.l - pad.r, innerH = H - pad.t - pad.b;
  const maxV = Math.max.apply(null, rows.map((d) => d.eligible)) * 1.08;
  const gap = 18;
  const group = (innerW - gap * (rows.length - 1)) / rows.length;
  const barW = group * 0.36;
  const Y = (v) => pad.t + innerH * (1 - v / maxV);
  for (let g = 0; g <= 4; g++) {
    const v = maxV * g / 4;
    const y = Y(v);
    s.append(svg("line", { x1: pad.l, x2: W - pad.r, y1: y, y2: y, stroke: "#1c3348" }));
    const tx = svg("text", { x: pad.l - 6, y: y + 4, "text-anchor": "end", "font-size": 11, fill: "#8ea4bb" });
    tx.textContent = (v / 1000000).toFixed(1);
    s.append(tx);
  }
  rows.forEach((d, i) => {
    const x = pad.l + i * (group + gap);
    const hE = pad.t + innerH - Y(d.eligible);
    const hB = pad.t + innerH - Y(d.ballots);
    const e = svg("rect", { x: x, y: Y(d.eligible), width: barW, height: hE, rx: 3, fill: "#1f4e89" });
    const b = svg("rect", { x: x + barW + 4, y: Y(d.ballots), width: barW, height: hB, rx: 3, fill: d.year === electionYear ? "#3ee0c5" : "#2f9e8f" });
    s.append(e, b);
    bindTip(e, tf("ballotTipEligible", { year: d.year, n: fmt(d.eligible) }));
    bindTip(b, tf("ballotTipBallots", { year: d.year, n: fmt(d.ballots), rate: pct(d.turnout) }));
    e.style.cursor = "pointer";
    b.style.cursor = "pointer";
    e.addEventListener("click", () => setYear(d.year));
    b.addEventListener("click", () => setYear(d.year));
    const tx = svg("text", { x: x + group / 2, y: H - 12, "text-anchor": "middle", "font-size": 12, fill: d.year === electionYear ? "#3ee0c5" : "#d7e7f5" });
    tx.textContent = String(d.year);
    tx.style.cursor = "pointer";
    tx.addEventListener("click", () => setYear(d.year));
    s.append(tx);
  });
  const unit = svg("text", { x: pad.l, y: 12, "font-size": 11, fill: "#8ea4bb" });
  unit.textContent = t("ballotUnit");
  s.append(unit);

  const counties = (FYP.countyTurnout[String(electionYear)] || []).slice().sort((a, b) => geoIndex(a.name) - geoIndex(b.name));
  const host = document.getElementById("ballotCounty");
  if (!counties.length) { empty(host, t("noCountyNumbers")); return; }
  const rowH = 22;
  const Wc = 880, lab = I18N.lang === "en" ? 118 : 72, right = 168;
  const Hc = counties.length * rowH + 8;
  const sc = mountSvg(host, Wc, Hc, t("ballotCountyAria"));
  const maxE = Math.max.apply(null, counties.map((d) => d.eligible)) || 1;
  counties.forEach((d, i) => {
    const y = 4 + i * rowH;
    const track = Math.max(0, (Wc - lab - right) * (d.eligible / maxE));
    const fill = Math.max(0, track * (d.ballots / d.eligible));
    sc.append(svg("rect", { x: lab, y: y, width: track, height: rowH - 6, rx: 3, fill: "#16324a" }));
    const bar = svg("rect", { x: lab, y: y, width: fill, height: rowH - 6, rx: 3, fill: d.name === selectedCounty ? "#3ee0c5" : "#2f9e8f" });
    sc.append(bar);
    bindTip(bar, tf("ballotCountyTip", { name: I18N.place(d.name), ballots: fmt(d.ballots), eligible: fmt(d.eligible), rate: pct(d.turnout) }));
    bar.style.cursor = "pointer";
    bar.addEventListener("click", () => selectCounty(d.name));
    const lt = svg("text", { x: lab - 8, y: y + 11, "text-anchor": "end", "font-size": 12, fill: d.name === selectedCounty ? "#3ee0c5" : "#d7e7f5" });
    lt.textContent = I18N.placeBar(d.name);
    sc.append(lt);
    const rt = svg("text", { x: lab + track + 6, y: y + 11, "font-size": 11, fill: "#8ea4bb" });
    rt.textContent = fmt(d.ballots) + " / " + fmt(d.eligible);
    sc.append(rt);
  });
}

function ageShareRows(counts) {
  const total = counts.reduce((a, b) => a + b, 0);
  if (!total) return null;
  return counts.map((c) => c / total * 100);
}

function heatGrid(host, rowLabels, colLabels, matrix, opts) {
  opts = opts || {};
  const nR = rowLabels.length, nC = colLabels.length;
  if (!nR || !nC) { empty(host, opts.empty || t("noNumbers")); return; }
  const lab = opts.lab != null ? opts.lab : (I18N.lang === "en" ? 108 : 72);
  const top = 28;
  const W = 880, H = top + nR * (opts.cellH || 26) + 8;
  const cellW = (W - lab - 8) / nC;
  const cellH = opts.cellH || 26;
  const s = mountSvg(host, W, H, opts.aria || "");
  let flat = [];
  matrix.forEach((row) => row.forEach((v) => { if (v != null) flat.push(v); }));
  const min = opts.min != null ? opts.min : (flat.length ? Math.min.apply(null, flat) : 0);
  const max = opts.max != null ? opts.max : (flat.length ? Math.max.apply(null, flat) : 1);
  const span = max - min || 1;
  colLabels.forEach((labText, c) => {
    const tx = svg("text", {
      x: lab + c * cellW + cellW / 2, y: 16, "text-anchor": "middle", "font-size": nC > 16 ? 9 : 11,
      fill: String(labText) === String(electionYear) ? "#3ee0c5" : "#8ea4bb"
    });
    tx.textContent = String(labText);
    s.append(tx);
  });
  rowLabels.forEach((name, r) => {
    const ty = svg("text", { x: lab - 6, y: top + r * cellH + cellH * 0.68, "text-anchor": "end", "font-size": 11, fill: "#d7e7f5" });
    ty.textContent = name;
    s.append(ty);
    matrix[r].forEach((v, c) => {
      const fill = v == null ? "#121c28" : heatScale((v - min) / span);
      const rect = svg("rect", {
        x: lab + c * cellW + 1, y: top + r * cellH + 1,
        width: Math.max(cellW - 2, 1), height: cellH - 2, rx: 2, fill: fill
      });
      s.append(rect);
      if (v != null) bindTip(rect, opts.tip(name, colLabels[c], v));
    });
  });
}

let ageBandOn = new Set([0]);

function selectedAgeBands(labels) {
  const picked = labels.map((_, i) => i).filter((i) => ageBandOn.has(i));
  if (picked.length) return picked;
  ageBandOn.add(0);
  return [0];
}

function renderAgeBands() {
  const labels = FYP.age8Labels;
  const picked = selectedAgeBands(labels);
  const pickHost = document.getElementById("ageBandPick");
  pickHost.replaceChildren(...labels.map((band, i) => {
    const button = el("button", { type: "button", "aria-pressed": ageBandOn.has(i) ? "true" : "false", "data-band": String(i) });
    if (ageBandOn.size === 1 && ageBandOn.has(i)) button.title = "至少留一個年齡組";
    const sw = el("i");
    sw.style.background = AGE_COLORS[i];
    button.append(sw, document.createTextNode(band));
    return button;
  }));
  const years = Object.keys(FYP.age8).map(Number).sort((a, b) => a - b);
  const series = picked.map((i) => {
    const points = years.map((y) => {
      const shares = ageShareRows(FYP.age8[String(y)]);
      return shares ? shares[i] : null;
    });
    return {
      color: AGE_COLORS[i],
      points: points,
      tips: years.map((y, k) => tf("ageLineTip", { year: y, band: labels[i], share: pct(points[k]) }))
    };
  });
  multiLine(document.getElementById("ageLines"), years, series, {
    min: 0, max: 36, padScale: false, tick: (v) => Math.round(v) + "%",
    aria: t("ageLineAria"), h: 300, labelEvery: 4
  });
  const electionCols = FYP.electionYears.filter((y) => FYP.age8[String(y)]);
  heatGrid(
    document.getElementById("ageHeatNat"),
    picked.map((i) => labels[i]),
    electionCols,
    picked.map((i) => electionCols.map((y) => ageShareRows(FYP.age8[String(y)])[i])),
    {
      aria: t("ageHeatNatAria"),
      tip: (band, year, v) => tf("ageLineTip", { year: year, band: band, share: pct(v) }),
      min: 0, max: 30
    }
  );
  const note = document.getElementById("ageCountyNote");
  const countyHost = document.getElementById("ageHeatCounty");
  if (!window.FYPEX || !FYPEX.age8County) { empty(countyHost, t("noNumbers")); return; }
  note.textContent = electionYear <= 2008 ? t("ageCountyOld") : t("ageCountyNew");
  const names = Object.keys(FYPEX.age8County).filter((name) => FYPEX.age8County[name][String(electionYear)]).sort((a, b) => geoIndex(a) - geoIndex(b));
  const bandLabels = picked.map((i) => labels[i]);
  heatGrid(
    countyHost,
    names.map((name) => I18N.placeBar(name)),
    bandLabels,
    names.map((name) => {
      const shares = ageShareRows(FYPEX.age8County[name][String(electionYear)]);
      return picked.map((i) => shares[i]);
    }),
    {
      aria: t("ageHeatCountyAria"),
      cellH: 22,
      lab: I18N.lang === "en" ? 118 : 72,
      tip: (place, band, v) => place + " " + band + " " + pct(v),
      min: 0, max: 30
    }
  );
}

function earnSeries() {
  return (FYPEX.earningsAnnual || []).filter((d) => d.year >= 1996 && d.year <= 2025 && d.totalFlag !== "preliminary");
}

function renderMacro() {
  const gdpYears = FYP.gdp.map((d) => d.year);
  multiLine(document.getElementById("macroGdp"), gdpYears, [{
    color: "#4cc3ff",
    points: FYP.gdp.map((d) => d.current),
    tips: FYP.gdp.map((d) => tf("gdpBarTip", { year: d.year, current: fmt(d.current), yoy: pct(d.currentYoy), real: pct(d.real) }))
  }], { min: 0, zeroFloor: true, tick: (v) => (v / 1000000).toFixed(0), aria: t("macroGdpAria"), h: 220 });

  const uYears = Object.keys(FYP.unemployment["臺灣地區"]).map(Number).sort((a, b) => a - b);
  multiLine(document.getElementById("macroUnemp"), uYears, [{
    color: "#ff7a59",
    points: uYears.map((y) => FYP.unemployment["臺灣地區"][String(y)]),
    tips: uYears.map((y) => tf("unempTip", { year: y, rate: pctFlex(FYP.unemployment["臺灣地區"][String(y)]) }))
  }], { tick: (v) => v.toFixed(1) + "%", aria: t("unempAria"), h: 200, zeroFloor: true, labelEvery: 4 });

  const popYears = Object.keys(FYP.pop["區域別總計"]).map(Number).sort((a, b) => a - b);
  multiLine(document.getElementById("macroPop"), popYears, [{
    color: "#d6e35c",
    points: popYears.map((y) => FYP.pop["區域別總計"][String(y)].pop),
    tips: popYears.map((y) => tf("popTip", { year: y, pop: fmt(FYP.pop["區域別總計"][String(y)].pop) }))
  }], { tick: (v) => (v / 1000000).toFixed(1), aria: t("popAria"), h: 200, labelEvery: 4 });

  const earn = earnSeries();
  document.getElementById("macroWageNote").textContent = t("wageNote");
  if (!earn.length) {
    empty(document.getElementById("macroWage"), t("noNumbers"));
  } else {
    const years = earn.map((d) => d.year);
    multiLine(document.getElementById("macroWage"), years, [
      {
        color: "#3ee0c5",
        points: earn.map((d) => d.total),
        tips: earn.map((d) => tf("wageTip", { year: d.year, kind: t("wageTotal"), n: fmt(d.total) }))
      },
      {
        color: "#c084fc",
        points: earn.map((d) => d.regular),
        tips: earn.map((d) => tf("wageTip", { year: d.year, kind: t("wageRegular"), n: fmt(d.regular) }))
      }
    ], { tick: (v) => Math.round(v / 1000) + "k", aria: t("wageAria"), h: 200, labelEvery: 4 });
  }

  document.getElementById("macroVacNote").textContent = t("vacNote");
  const vac = (FYPEX.vacancy || []).filter((d) => d.rate != null);
  const host = document.getElementById("macroVac");
  if (!vac.length) { empty(host, t("noNumbers")); return; }
  const W = 860, H = 200, pad = { l: 42, r: 12, t: 16, b: 32 };
  const s = mountSvg(host, W, H, t("vacAria"));
  const min = 0;
  const max = Math.max.apply(null, vac.map((d) => d.rate)) * 1.15;
  const innerW = W - pad.l - pad.r, innerH = H - pad.t - pad.b;
  const t0 = vac[0].year + (vac[0].month - 1) / 12;
  const t1 = vac[vac.length - 1].year + (vac[vac.length - 1].month - 1) / 12;
  const X = (d) => pad.l + innerW * ((d.year + (d.month - 1) / 12 - t0) / (t1 - t0 || 1));
  const Y = (v) => pad.t + innerH * (1 - (v - min) / (max - min));
  for (let g = 0; g <= 4; g++) {
    const v = min + (max - min) * g / 4;
    const y = Y(v);
    s.append(svg("line", { x1: pad.l, x2: W - pad.r, y1: y, y2: y, stroke: "#1c3348" }));
    const tx = svg("text", { x: pad.l - 6, y: y + 4, "text-anchor": "end", "font-size": 11, fill: "#8ea4bb" });
    tx.textContent = v.toFixed(1);
    s.append(tx);
  }
  let d = "";
  vac.forEach((p, i) => { d += (i ? "L" : "M") + X(p) + "," + Y(p.rate); });
  s.append(svg("path", { d: d, fill: "none", stroke: "#f0c14d", "stroke-width": 2 }));
  vac.forEach((p) => {
    const mark = p.month === 8 && FYP.electionYears.includes(p.year);
    if (!mark && p.month !== 8) return;
    const c = svg("circle", { cx: X(p), cy: Y(p.rate), r: mark ? 4 : 2, fill: mark ? "#3ee0c5" : "#f0c14d" });
    s.append(c);
    bindTip(c, tf("vacTip", { ym: p.ym, rate: pctFlex(p.rate) }));
  });
  FYP.electionYears.forEach((y) => {
    if (y < vac[0].year || y > vac[vac.length - 1].year) return;
    const tx = svg("text", { x: X({ year: y, month: 1 }), y: H - 10, "text-anchor": "middle", "font-size": 11, fill: y === electionYear ? "#3ee0c5" : "#8ea4bb" });
    tx.textContent = String(y);
    tx.style.cursor = "pointer";
    tx.addEventListener("click", () => setYear(y));
    s.append(tx);
  });
}

function renderExtras() {
  renderPartyTrend();
  renderHeat();
  renderBallots();
  renderAgeBands();
  renderMacro();
}

document.getElementById("heatMetric").addEventListener("change", (ev) => {
  heatMetric = ev.target.value;
  renderHeat();
});
document.getElementById("ageBandPick").addEventListener("click", (ev) => {
  const button = ev.target.closest("button");
  if (!button) return;
  const index = Number(button.dataset.band);
  if (ageBandOn.has(index)) {
    if (ageBandOn.size === 1) return;
    ageBandOn.delete(index);
  } else {
    ageBandOn.add(index);
  }
  renderAgeBands();
});
