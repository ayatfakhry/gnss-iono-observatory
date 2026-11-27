/* Page logic: overview (hero chart + sparklines) and dashboard. Reads data/dashboard.json (built by scripts/build_dashboard_data.py). */
(function () {
  "use strict";
  const C = window.Charts, S = window.SITE, $ = id => document.getElementById(id);
  const pad2 = C.pad2, fmt = C.fmt, esc = C.esc;
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const fdate = iso => { const p = iso.split("-"); return +p[2] + " " + MON[+p[1] - 1] + " " + p[0]; };
  const avg = a => { const v = a.filter(x => x != null); return v.length ? v.reduce((p, q) => p + q, 0) / v.length : null; };
  const cols = (arrs, f) => arrs[0].map((_, i) => { const v = arrs.map(a => a[i]).filter(x => x != null); return v.length ? f(v) : null; });
  const mean = a => cols(a, v => v.reduce((p, q) => p + q, 0) / v.length), lo = a => cols(a, v => Math.min(...v)), hi = a => cols(a, v => Math.max(...v));
  const pk = a => { const v = a.slice(12).filter(x => x != null); return v.length ? Math.max(...v) : null; };
  const pkHour = a => { let b = -1; for (let h = 12; h < 24; h++) if (a[h] != null && (b < 0 || a[h] > a[b])) b = h; return b; };
  const rx = r => r >= 10 ? r.toFixed(0) + "×" : r >= 0.1 ? r.toFixed(1) + "×" : r.toFixed(2) + "×";
  const dark = () => window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches;
  const sname = id => (S.stations[id] ? S.stations[id][0] + ", " + S.stations[id][1] : id);
  const sshort = id => (S.stations[id] ? S.stations[id][0] : id);
  const latlon = x => x.lat == null ? "" : Math.abs(x.lat).toFixed(1) + "°" + (x.lat >= 0 ? "N" : "S") + ", " + Math.abs(x.lon).toFixed(1) + "°" + (x.lon >= 0 ? "E" : "W");
  const zone = lat => lat == null ? "" : Math.abs(lat) >= 30 ? "mid-latitude" : Math.abs(lat) >= 15 ? "low-latitude" : "equatorial region";
  const localHour = (h, lon) => ((h + lon / 15) % 24 + 24) % 24;
  let D = null;
  const ST = { ev: S.defaultEvent, stn: "RABT", day: 0, log: false, win: [0, 23], hidden: {} };

  /* ---------- data helpers */
  function stats(ev, x, di) {
    const qd = ev.quiet.filter(d => x.roti[d]), qp = qd.map(d => pk(x.roti[d])).filter(v => v != null), sd = ev.storm[di == null ? ST.day : di], sr = x.roti[sd];
    if (!sr || !qp.length) return null;
    const qm = avg(qp), sp = pk(sr);
    return { qm, qmin: Math.min(...qp), qmax: Math.max(...qp), qn: qp.length, sp, sh: pkHour(sr), r: sp / qm };
  }
  // project rules of thumb (see methods page): strong = factor test AND outside the range of every quiet day
  function verdict(s) {
    if (s.sp > 0.1 && s.r >= 3 && s.sp > s.qmax) return "up";
    if (s.qm > 0.1 && s.r <= 0.5 && s.sp < s.qmin) return "down";
    if (s.sp > 0.1 && s.sp > s.qmax) return "mup";
    if (s.qm > 0.1 && s.sp < s.qmin) return "mdown";
    return "flat";
  }
  const TAGTXT = { up: "higher", down: "lower", mup: "somewhat higher", mdown: "somewhat lower", flat: "little change" };
  const tag = v => `<span class="tag t-${v}">${TAGTXT[v]}</span>`;
  function kpOnDay(ev, iso) { const v = ev.kp.filter(k => k[0].slice(0, 10) === iso).map(k => k[1]); return v.length ? Math.max(...v) : null; }
  function stormShade(ev) { const iso = ev.dates[ev.storm[ST.day]]; return ev.kp.filter(k => k[0].slice(0, 10) === iso && k[1] >= 5).map(k => { const h = +k[0].slice(11, 13); return [h - 0.5, h + 2.5]; }); }
  function legend(el, items, hidden, onToggle) {
    el.innerHTML = ""; items.forEach(it => {
      const b = document.createElement("button"); b.type = "button"; b.setAttribute("aria-pressed", hidden[it.id] ? "false" : "true");
      b.innerHTML = it.band ? `<i class="sw bandsw"></i>${esc(it.label)}` : `<i class="sw${it.dash ? " dash" : ""}" style="--c:${it.color}"></i>${esc(it.label)}`;
      b.onclick = () => onToggle(it.id); el.appendChild(b);
    });
  }
  function rotiSeries(ev, x, di) {
    const q = ev.quiet.filter(d => x.roti[d]).map(d => x.roti[d]), ser = [];
    if (q.length) ser.push({ id: "qm", label: "quiet-day average (" + q.length + " days)", y: mean(q), color: "var(--c-quiet)", dash: 1, width: 2 });
    ev.storm.forEach((d, i) => { if (x.roti[d] && (di == null || i === di || ev.storm.length > 1)) ser.push({ id: "s" + d, label: "storm " + fdate(ev.dates[d]), y: x.roti[d], color: i ? "var(--c-storm2)" : "var(--c-storm)", peak: true, width: 2.6 }); });
    return { ser, band: q.length > 1 ? { lo: lo(q), hi: hi(q), label: "range of quiet days" } : null, q };
  }
  function loadData() {
    return fetch("data/dashboard.json").then(r => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); }).then(j => { D = j; return j; });
  }
  function fail(e) {
    const m = document.querySelector("[data-fail]");
    const html = `<div class="err"><b>The data file could not be loaded.</b> (${esc(e.message || e)}) If you opened this page by double-clicking the file, browsers block local data files. Run <code>python -m http.server</code> in the docs folder and open <code>http://localhost:8000</code>, or use the published GitHub Pages address.</div>`;
    if (m) m.innerHTML = html; else document.body.insertAdjacentHTML("afterbegin", html);
  }

  /* ---------- OVERVIEW PAGE */
  function sparkline(el, ev, x) {
    const W = 220, H = 54, q = ev.quiet.filter(d => x.roti[d]).map(d => x.roti[d]), s = x.roti[ev.storm[0]], top = Math.max(...s.filter(v => v != null), ...hi(q).filter(v => v != null), 0.1);
    const X = i => 2 + i / 23 * (W - 4), Y = v => H - 3 - v / top * (H - 8);
    const bt = hi(q).map((v, i) => X(i) + "," + Y(v)), bb = lo(q).map((v, i) => X(i) + "," + Y(v)).reverse();
    const line = s.map((v, i) => (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(v ?? 0).toFixed(1)).join("");
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Small chart: storm day (line) against the range of quiet days (grey band) at ${esc(sshort(ST.featured))}"><polygon class="q" points="${bt.concat(bb).join(" ")}"/><path class="l" d="${line}"/></svg>`;
  }
  function renderHome() {
    const ev = D.events.may2024, x = ev.stations.RABT, hero = $("herochart");
    if (hero) {
      const o = rotiSeries(ev, x, 0), key = "hero";
      const draw = () => {
        legend($("lg-hero"), (o.band ? [{ id: "band", label: o.band.label, band: 1 }] : []).concat(o.ser), ST.hidden[key] || {}, id => { ST.hidden[key] = Object.assign({}, ST.hidden[key], { [id]: !(ST.hidden[key] || {})[id] }); draw(); });
        C.lineChart(hero, { x: [...Array(24).keys()], series: o.ser, band: o.band, yTitle: "ROTI (TECU/min)", unit: "TECU/min", log: document.querySelector("#hero-scale [aria-pressed=true]").dataset.v === "log", hidden: ST.hidden[key] || {}, local: x.lon, shade: stormShade(Object.assign({}, ev, { storm: ev.storm })), aria: "Hourly ROTI at Rabat on 10 May 2024 against the range of three quiet days. A sharp peak appears at about 20 to 22 UTC on the storm day.", onReset() { } });
      };
      ST.day = 0; draw(); window.__heroDraw = draw;
      document.querySelectorAll("#hero-scale button").forEach(b => b.onclick = () => { document.querySelectorAll("#hero-scale button").forEach(n => n.setAttribute("aria-pressed", n === b ? "true" : "false")); draw(); });
    }
    document.querySelectorAll("[data-spark]").forEach(el => { const e = D.events[el.dataset.spark]; ST.featured = el.dataset.stn; sparkline(el, e, e.stations[el.dataset.stn]); });
  }

  /* ---------- DASHBOARD PAGE */
  function hash() { const p = ["event=" + ST.ev, "station=" + ST.stn]; if (ST.day) p.push("day=" + ST.day); history.replaceState(null, "", "#" + p.join("&")); }
  function fillStations(pref) {
    const ev = D.events[ST.ev], ids = Object.keys(ev.stations).sort((a, b) => (ev.stations[b].lat ?? -99) - (ev.stations[a].lat ?? -99));
    $("st").innerHTML = ids.map(n => `<option value="${n}">${esc(sshort(n))} (${n})</option>`).join("");
    ST.stn = pref && ev.stations[pref] ? pref : (ev.stations.RABT ? "RABT" : ids[0]); $("st").value = ST.stn;
    const sd = $("day-wrap"); sd.hidden = ev.storm.length < 2;
    $("day").innerHTML = ev.storm.map((d, i) => `<option value="${i}">${fdate(ev.dates[d])}</option>`).join(""); $("day").value = ST.day;
  }
  function renderIntro(ev) {
    const t = S.events[ST.ev], sd = ev.dates[ev.storm[ST.day]], kp = kpOnDay(ev, sd);
    $("ev-title").innerHTML = `${esc(t.name)} <span class="tag t-${t.verdict[0]}">${esc(t.verdict[1])}</span>`;
    $("ev-sub").textContent = `Storm day ${fdate(sd)}${kp != null ? ", highest Kp that day " + kp.toFixed(1) : ""}. Quiet days for comparison: ${ev.quiet.map(d => fdate(ev.dates[d]).replace(/ \d{4}$/, "")).join(", ")}. ${Object.keys(ev.stations).length} stations.`;
    $("ev-lede").textContent = t.lede;
    $("ev-saw").innerHTML = t.saw.map(s => `<li>${esc(s)}</li>`).join(""); $("ev-notsaw").innerHTML = t.notsaw.map(s => `<li>${esc(s)}</li>`).join("");
    $("ev-caution").textContent = t.caution; $("ev-note").textContent = ev.note;
    document.querySelectorAll(".chip").forEach(c => c.setAttribute("aria-pressed", c.dataset.e === ST.ev && c.dataset.s === ST.stn ? "true" : "false"));
  }
  function renderKp(ev) {
    const sd = new Set(ev.storm.map(d => ev.dates[d])), ds = Object.values(ev.dates).sort();
    const t0 = Date.parse(ds[0] + "T00:00:00Z"), t1 = Date.parse(ds[ds.length - 1] + "T00:00:00Z") + 864e5;
    C.kpChart($("kp"), { t0, t1, items: ev.kp.map(k => ({ t: Date.parse(k[0]), v: k[1], storm: sd.has(k[0].slice(0, 10)) })), days: ds.map(d => ({ t: Date.parse(d + "T00:00:00Z"), label: fdate(d).replace(/ \d{4}$/, "") + (sd.has(d) ? " (storm)" : ""), storm: sd.has(d) })), aria: "Kp index for the event days. Bars at or above 5 are storm level." });
  }
  function seqColor(v) {
    const R = dark() ? ["#16233a", "#1d4a78", "#2f80c4", "#72b9f0", "#d4ebff"] : ["#eef3f8", "#c6dbef", "#6baed6", "#2171b5", "#08306b"];
    return ramp(R, Math.min(Math.max((Math.log10(Math.max(v, 0.001)) - Math.log10(0.02)) / (Math.log10(2.5) - Math.log10(0.02)), 0), 1));
  }
  function divColor(s, q) {
    const R = dark() ? ["#2a8fd0", "#2a5f8f", "#1f2b40", "#9a5426", "#ff8a3d"] : ["#0072b2", "#8fbfe0", "#eceff3", "#f0b48a", "#d55e00"];
    if (q == null || q <= 0 || Math.max(s, q) < 0.1) return R[2];
    return ramp(R, Math.min(Math.max(Math.log10(s / q), -1), 1) * 0.5 + 0.5);
  }
  function ramp(R, t) { const p = t * (R.length - 1), i = Math.min(Math.floor(p), R.length - 2), f = p - i, a = hex(R[i]), b = hex(R[i + 1]); return "rgb(" + a.map((v, k) => Math.round(v + (b[k] - v) * f)).join(",") + ")"; }
  function hex(h) { return [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)); }
  function renderBig(ev) {
    const ids = Object.keys(ev.stations).sort((a, b) => (ev.stations[b].lat ?? -99) - (ev.stations[a].lat ?? -99)), sd = ev.storm[ST.day], mode = ST.hm || "ratio";
    const rows = ids.map(id => { const x = ev.stations[id], q = ev.quiet.filter(d => x.roti[d]).map(d => x.roti[d]), qa = mean(q), s = x.roti[sd] || Array(24).fill(null), st = stats(ev, x);
      return { id, label: sshort(id) + " (" + id + ")", q: qa, s, v: mode === "storm" ? s : mode === "quiet" ? qa : s.map((v, h) => v == null || qa[h] == null ? null : v / qa[h]), st }; });
    C.heatmap($("heat"), { rows, selected: ST.stn, aria: "Heatmap of hourly ROTI for every station, ordered from north to south. Use the table below for exact numbers.",
      color: (v, r, h) => mode === "ratio" ? divColor(r.s[h], r.q[h]) : seqColor(v),
      tip: (r, h) => `<b>${esc(sname(r.id))}, ${pad2(h)}:00 UTC</b><span>Storm day: <b>${fmt(r.s[h])}</b></span><span>Quiet-day average: <b>${fmt(r.q[h])}</b></span>${r.s[h] != null && r.q[h] > 0 && Math.max(r.s[h], r.q[h]) >= 0.1 ? `<span>Ratio: <b>${rx(r.s[h] / r.q[h])}</b></span>` : `<span class="lt">both below 0.1, ratio not meaningful</span>`}`,
      onRow: id => { ST.stn = id; $("st").value = id; renderStation(); renderBig(ev); renderTable(ev); hash(); scrollToStation(); } });
    const R = dark() ? ["#16233a", "#1d4a78", "#2f80c4", "#72b9f0", "#d4ebff"] : ["#eef3f8", "#c6dbef", "#6baed6", "#2171b5", "#08306b"], Dv = dark() ? ["#2a8fd0", "#2a5f8f", "#1f2b40", "#9a5426", "#ff8a3d"] : ["#0072b2", "#8fbfe0", "#eceff3", "#f0b48a", "#d55e00"];
    $("heat-legend").innerHTML = mode === "ratio" ? `<span>lower than quiet</span><i class="grad" style="background:linear-gradient(90deg,${Dv.join(",")})"></i><span>higher than quiet (10× or more)</span><span>Grey: both values below 0.1</span>` : `<span class="lgl"><span>0.02</span><i class="grad" style="background:linear-gradient(90deg,${R.join(",")})"></i><span>2.5 or more (TECU/min, log scale)</span></span>`;
    document.querySelectorAll("#hm-mode button").forEach(b => b.setAttribute("aria-pressed", b.dataset.m === mode ? "true" : "false"));
    const items = rows.filter(r => r.st).map(r => ({ id: r.id, label: r.label, q: r.st.qm, qmin: r.st.qmin, qmax: r.st.qmax, s: r.st.sp, st: r.st }));
    C.dumbbell($("dumb"), { items, selected: ST.stn, yTitle: "highest hourly ROTI, 12–23 UTC", aria: "Storm-day peak ROTI against quiet-day peak at each station, ordered north to south, log scale.", onPick: id => { ST.stn = id; $("st").value = id; renderStation(); renderBig(ev); renderTable(ev); hash(); scrollToStation(); },
      tip: d => `<b>${esc(sname(d.id))}</b><span><i class="dot" style="background:var(--c-storm)"></i>Storm day: <b>${fmt(d.s)}</b></span><span>Quiet days: <b>${fmt(d.q)}</b> (range ${fmt(d.qmin)} to ${fmt(d.qmax)})</span><span>${rx(d.st.r)} • ${TAGTXT[verdict(d.st)]}</span>` });
  }
  function scrollToStation() { const e = $("station-h"); if (e && window.matchMedia("(max-width:900px)").matches) e.scrollIntoView({ behavior: "smooth", block: "start" }); }
  function renderTable(ev) {
    const ids = Object.keys(ev.stations).sort((a, b) => (ev.stations[b].lat ?? -99) - (ev.stations[a].lat ?? -99));
    let h = `<table><thead><tr><th>Station</th><th class="l">Place</th><th>Latitude</th><th>Quiet peak</th><th>Storm peak</th><th>Ratio</th><th class="l">Result</th></tr></thead><tbody>`;
    ids.forEach(n => { const x = ev.stations[n], s = stats(ev, x); if (!s) return; h += `<tr tabindex="0" data-s="${n}" class="${n === ST.stn ? "sel" : ""}" aria-label="Open ${esc(sshort(n))}"><td>${n}</td><td class="l">${esc(sname(n))}</td><td>${x.lat != null ? x.lat.toFixed(1) : ""}</td><td>${fmt(s.qm)}</td><td>${fmt(s.sp)}</td><td>${rx(s.r)}</td><td class="l">${tag(verdict(s))}</td></tr>`; });
    $("tbl").innerHTML = h + "</tbody></table>";
    $("tbl").querySelectorAll("tr[data-s]").forEach(r => { const go = () => { ST.stn = r.dataset.s; $("st").value = ST.stn; renderStation(); renderBig(ev); renderTable(ev); hash(); scrollToStation(); }; r.onclick = go; r.onkeydown = e => { if (e.key === "Enter") go(); }; });
  }
  function setWin(a, b) { ST.win = [a, b]; $("w0").value = a; $("w1").value = b; $("w0v").textContent = pad2(a) + ":00"; $("w1v").textContent = pad2(b) + ":00"; document.querySelectorAll("#win-presets button").forEach(n => n.setAttribute("aria-pressed", (+n.dataset.a === a && +n.dataset.b === b) ? "true" : "false")); renderStation(true); }
  function lineBlock(key, cfg, tableId, items) {
    const draw = () => {
      const hid = ST.hidden[key] || {};
      legend($("lg-" + key), (cfg.band ? [{ id: "band", label: cfg.band.label, band: 1 }] : []).concat(cfg.series), hid, id => { ST.hidden[key] = Object.assign({}, hid, { [id]: !hid[id] }); draw(); });
      C.lineChart($("ch-" + key), Object.assign({}, cfg, { hidden: hid, domain: ST.win, onZoom: (a, b) => setWin(a, b), onReset: () => setWin(0, 23) }));
    };
    draw();
    const t = `<table><thead><tr><th>UTC hour</th>${cfg.series.map(s => `<th>${esc(s.label)}</th>`).join("")}</tr></thead><tbody>${[...Array(24).keys()].map(i => `<tr><td>${pad2(i)}:00</td>${cfg.series.map(s => `<td>${fmt(s.y[i])}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
    $(tableId).innerHTML = t;
  }
  function renderStation(keepHead) {
    const ev = D.events[ST.ev], x = ev.stations[ST.stn]; if (!x) return;
    const st = stats(ev, x), v = st ? verdict(st) : "flat", H = [...Array(24).keys()], shade = stormShade(ev);
    $("st-name").textContent = sname(ST.stn) + " (" + ST.stn + ")";
    $("st-meta").textContent = `${latlon(x)} • ${zone(x.lat)} • local solar time is about UTC${x.lon / 15 >= 0 ? "+" : "−"}${Math.abs(x.lon / 15).toFixed(1)} h`;
    if (st) {
      $("sum").innerHTML = `<div><div class="big">${fmt(st.sp)}</div><div class="k">storm-day peak ROTI, 12–23 UTC (at ${pad2(st.sh)}:00 UTC)</div></div><div><div class="big" style="color:var(--mute)">${fmt(st.qm)}</div><div class="k">quiet-day peak, average of ${st.qn} days</div></div><div><div class="big">${rx(st.r)}</div><div class="k">${tag(v)} on the storm day</div></div>`;
      let t = `At ${esc(sshort(ST.stn))} the highest hourly ROTI between 12:00 and 23:00 UTC on ${fdate(ev.dates[ev.storm[ST.day]])} was <b>${fmt(st.sp)}</b>, at ${pad2(st.sh)}:00 UTC (about ${pad2(Math.floor(localHour(st.sh, x.lon)))}:00 local solar time). On the quiet days the same peak averaged <b>${fmt(st.qm)}</b> (from ${fmt(st.qmin)} to ${fmt(st.qmax)}). `;
      if (v === "up") t += `That is about ${rx(st.r)} higher and above every quiet day, a clear rise. It is consistent with the storm stirring up irregularities here, but one event cannot show that the storm was the cause.${st.sp < 0.3 ? " The value is still low in absolute terms." : ""}`;
      else if (v === "down") t += `That is about ${Math.round((1 - st.r) * 100)} percent lower and below every quiet day: the evening peak that normally appears here was much weaker. We report this as an observation and do not claim a mechanism.`;
      else if (v === "mup") t += `That is above every quiet day (${rx(st.r)} the average) but short of the 3\u00d7 we call a clear rise.${st.sp < 0.3 ? " The value is still low in absolute terms." : ""}`;
      else if (v === "mdown") t += `That is about ${Math.round((1 - st.r) * 100)} percent below the quiet-day average and below every quiet day, but not by the factor of two we call a clear drop.`;
      else if (st.sp < 0.1 && st.qm < 0.1) t += `Both values are low. The signal was calm at this station on both kinds of day.`;
      else if (st.sp >= st.qmin * 0.999 && st.sp <= st.qmax * 1.001) t += `The storm-day value sits inside the range of the quiet days, so there is no clear storm signal here.${st.qmax > 5 * st.qmin ? " The quiet days themselves vary a lot at this station, which makes the comparison weak." : ""}`;
      else t += `That is a small change compared with the normal day-to-day spread, not a clear storm signal.`;
      $("sum-text").innerHTML = t;
    }
    const o = rotiSeries(ev, x), shadeCfg = shade.length ? shade : null;
    lineBlock("roti", { x: H, series: o.ser, band: o.band, yTitle: "ROTI (TECU/min)", unit: "TECU/min", log: ST.log, local: x.lon, shade: shadeCfg, aria: `Hourly ROTI at ${sname(ST.stn)}: storm day against quiet days.` }, "dt-roti");
    $("shade-note").hidden = !shadeCfg;
    // constellations
    const m = x.multi || {}, sd = ev.storm[ST.day], nm = { G: "GPS", E: "Galileo", C: "BeiDou" }, ms = [];
    ["G", "E", "C"].forEach(sy => { const q = ev.quiet.filter(d => m[d] && m[d][sy]).map(d => m[d][sy]); if (q.length) ms.push({ id: "q" + sy, label: nm[sy] + " quiet days", y: mean(q), color: `var(--c-${sy.toLowerCase()})`, dash: 1, width: 1.8 }); if (m[sd] && m[sd][sy]) ms.push({ id: "s" + sy, label: nm[sy] + " storm day", y: m[sd][sy], color: `var(--c-${sy.toLowerCase()})`, width: 2.6, endLabel: nm[sy] }); });
    $("p-multi").hidden = !ms.length; if (ms.length) lineBlock("multi", { x: H, series: ms, yTitle: "ROTI (TECU/min)", unit: "TECU/min", log: true, local: x.lon, shade: shadeCfg, aria: "ROTI from GPS, Galileo and BeiDou at this station, storm day against quiet-day average." }, "dt-multi");
    // TEC
    const tk = Object.keys(x.tec || {}); $("p-tec").hidden = !tk.length;
    if (tk.length) { const q = ev.quiet.filter(d => x.tec[d]).map(d => x.tec[d]), ts = []; if (q.length) ts.push({ id: "qm", label: "quiet-day average", y: mean(q), color: "var(--c-quiet)", dash: 1, width: 2 }); ev.storm.forEach((d, i) => { if (x.tec[d]) ts.push({ id: "s" + d, label: "storm " + fdate(ev.dates[d]), y: x.tec[d], color: i ? "var(--c-storm2)" : "var(--c-storm)", width: 2.6 }); }); lineBlock("tec", { x: H, series: ts, band: q.length > 1 ? { lo: lo(q), hi: hi(q), label: "range of quiet days" } : null, yTitle: "VTEC from CODE map (TECU)", unit: "TECU", local: x.lon, shade: shadeCfg, aria: "Vertical total electron content from the CODE map at this station." }, "dt-tec"); }
    // SPP
    const sk = Object.keys(x.spp || {}).filter(d => x.spp[d]["if"]); $("p-spp").hidden = !sk.length;
    if (sk.length) { const ps = sk.map(d => ({ id: "d" + d, label: (ev.storm.includes(+d) ? "storm " : "quiet ") + fdate(ev.dates[d]), y: x.spp[d]["if"], color: ev.storm.includes(+d) ? "var(--c-storm)" : "var(--c-quiet)", dash: !ev.storm.includes(+d), width: ev.storm.includes(+d) ? 2.6 : 2 })); lineBlock("spp", { x: H, series: ps, yTitle: "3D position error, RMS (m)", unit: "m", local: x.lon, shade: shadeCfg, aria: "Dual-frequency positioning error by hour at this station." }, "dt-spp"); }
    $("reset").hidden = ST.win[0] === 0 && ST.win[1] === 23;
    document.querySelectorAll(".chip").forEach(c => c.setAttribute("aria-pressed", c.dataset.e === ST.ev && c.dataset.s === ST.stn ? "true" : "false"));
    $("dl").onclick = () => download(ev, x);
    if (!keepHead) hash();
  }
  function download(ev, x) {
    const rows = [["event", "station", "date", "doy", "hour_utc", "roti_gps_tecu_min", "roti_G", "roti_E", "roti_C", "vtec_tecu", "spp_if_3d_rms_m", "role"]];
    Object.keys(x.roti).forEach(d => { for (let h = 0; h < 24; h++) { const m = (x.multi || {})[d] || {}; rows.push([ST.ev, ST.stn, ev.dates[d], d, h, x.roti[d][h], (m.G || [])[h], (m.E || [])[h], (m.C || [])[h], ((x.tec || {})[d] || [])[h], (((x.spp || {})[d] || {})["if"] || [])[h], ev.storm.includes(+d) ? "storm" : "quiet"].map(v => v == null ? "" : v)); } });
    const blob = new Blob([rows.map(r => r.join(",")).join("\n")], { type: "text/csv" }), a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = `gnss-iono_${ST.ev}_${ST.stn}.csv`; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }
  function renderAll() { const ev = D.events[ST.ev]; renderIntro(ev); renderKp(ev); renderBig(ev); renderTable(ev); renderStation(); }
  const HL = [["may2024", "RABT", "Rabat, May 2024: spike"], ["aug2024", "MBAR", "Mbarara, Aug 2024: weaker peak"], ["mar2015", "NKLG", "Libreville, Mar 2015: weaker peak"], ["oct2024", "RABT", "Rabat, Oct 2024: no clear spike"], ["oct2024", "HRAO", "Hartebeesthoek, Oct 2024"]];
  function initDash() {
    const q = Object.fromEntries(location.hash.slice(1).split("&").filter(Boolean).map(p => p.split("=")));
    if (q.event && D.events[q.event]) ST.ev = q.event; ST.day = +q.day || 0; if (ST.day >= D.events[ST.ev].storm.length) ST.day = 0;
    $("ev").innerHTML = S.order.filter(k => D.events[k]).map(k => `<option value="${k}">${esc(S.events[k].label)}</option>`).join(""); $("ev").value = ST.ev;
    $("chips").innerHTML = HL.map(h => `<button class="chip" type="button" data-e="${h[0]}" data-s="${h[1]}" aria-pressed="false">${esc(h[2])}</button>`).join("");
    fillStations(q.station);
    $("ev").onchange = () => { ST.ev = $("ev").value; ST.day = 0; ST.hidden = {}; fillStations(); hash(); renderAll(); };
    $("st").onchange = () => { ST.stn = $("st").value; renderBig(D.events[ST.ev]); renderTable(D.events[ST.ev]); renderStation(); };
    $("day").onchange = () => { ST.day = +$("day").value; hash(); renderAll(); };
    document.querySelectorAll(".chip").forEach(c => c.onclick = () => { ST.ev = c.dataset.e; $("ev").value = ST.ev; ST.day = 0; ST.hidden = {}; fillStations(c.dataset.s); renderAll(); hash(); });
    document.querySelectorAll("#hm-mode button").forEach(b => b.onclick = () => { ST.hm = b.dataset.m; renderBig(D.events[ST.ev]); });
    document.querySelectorAll("#scale button").forEach(b => b.onclick = () => { ST.log = b.dataset.v === "log"; document.querySelectorAll("#scale button").forEach(n => n.setAttribute("aria-pressed", n === b ? "true" : "false")); renderStation(true); });
    document.querySelectorAll("#win-presets button").forEach(b => b.onclick = () => setWin(+b.dataset.a, +b.dataset.b));
    $("w0").oninput = () => { let a = +$("w0").value, b = ST.win[1]; if (b - a < 2) { b = Math.min(23, a + 2); if (b - a < 2) a = b - 2; } setWin(a, b); };
    $("w1").oninput = () => { let b = +$("w1").value, a = ST.win[0]; if (b - a < 2) { a = Math.max(0, b - 2); if (b - a < 2) b = a + 2; } setWin(a, b); };
    $("reset").onclick = () => setWin(0, 23);
    $("copy").onclick = () => { const done = () => { $("copy").textContent = "Link copied"; setTimeout(() => $("copy").textContent = "Copy link", 1800); }; if (navigator.share && matchMedia("(pointer:coarse)").matches) navigator.share({ title: document.title, url: location.href }).catch(() => { }); else if (navigator.clipboard) navigator.clipboard.writeText(location.href).then(done, done); else done(); };
    ST.hm = "ratio"; renderAll(); hash();
    let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(renderAll, 160); });
    if (window.matchMedia) matchMedia("(prefers-color-scheme: dark)").addEventListener && matchMedia("(prefers-color-scheme: dark)").addEventListener("change", renderAll);
    addEventListener("hashchange", () => { const p = Object.fromEntries(location.hash.slice(1).split("&").filter(Boolean).map(s => s.split("="))); if (p.event && D.events[p.event] && (p.event !== ST.ev || p.station !== ST.stn)) { ST.ev = p.event; $("ev").value = ST.ev; fillStations(p.station); renderAll(); } });
    document.body.dataset.ready = "1";
  }

  document.addEventListener("DOMContentLoaded", () => {
    const page = document.body.dataset.page; if (page !== "home" && page !== "dash") return;
    loadData().then(() => { if (page === "home") { renderHome(); let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => window.__heroDraw && window.__heroDraw(), 160); }); } else initDash(); document.body.dataset.ready = "1"; }).catch(fail);
  });
})();
