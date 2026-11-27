/* Tiny dependency-free SVG charts for the GNSS Ionosphere Observatory.
   Line chart (hover, drag-zoom, legend toggles), Kp bars, heatmap, dumbbell (peaks by station).
   Colours come from CSS variables so light/dark mode and print just work. */
(function (g) {
  "use strict";
  const pad2 = n => String(n).padStart(2, "0");
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const fmt = v => (v == null || Number.isNaN(v)) ? "–" : (Math.abs(v) >= 100 ? v.toFixed(0) : Math.abs(v) >= 10 ? v.toFixed(1) : v.toFixed(2));
  const clamp = (v, a, b) => Math.min(Math.max(v, a), b);
  function niceStep(r) { const p = Math.pow(10, Math.floor(Math.log10(r))), f = r / p; return (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * p; }
  function tickLabel(v) { return v >= 10 ? v.toFixed(0) : v >= 1 ? String(+v.toFixed(1)) : String(+v.toFixed(2)); }
  function logTicks(lo, hi) { const t = []; for (let p = Math.pow(10, Math.floor(Math.log10(lo))); p <= hi * 1.001; p *= 10) { [1, 3].forEach(k => { const v = p * k; if (v >= lo * 0.999 && v <= hi * 1.001) t.push(v); }); } return t; }

  // one tooltip per chart container; touch keeps it until the next tap elsewhere
  function tooltip(box) {
    let tip = box.querySelector(".tip");
    if (!tip) { tip = document.createElement("div"); tip.className = "tip"; tip.setAttribute("aria-hidden", "true"); box.appendChild(tip); }
    return {
      show(html, px, py) {
        tip.innerHTML = html; tip.style.display = "block";
        const tw = tip.offsetWidth, bw = box.clientWidth;
        let left = px + 14; if (left + tw > bw - 4) left = px - tw - 14;
        tip.style.left = clamp(left, 4, Math.max(4, bw - tw - 4)) + "px"; tip.style.top = (py == null ? 6 : py) + "px";
      },
      hide() { tip.style.display = "none"; }
    };
  }
  document.addEventListener("pointerdown", e => { document.querySelectorAll(".tip").forEach(t => { if (!t.parentNode.contains(e.target)) t.style.display = "none"; }); });

  /* ---------------------------------------------------------------- line chart
     cfg: {x:[...], xFormat, xTitle, series:[{id,label,y,color,dash,width,peak}], band:{lo,hi,label},
           yTitle, unit, log, domain:[a,b], hidden:{id:true}, onZoom(a,b), onReset(), local:lonDegrees, aria}   */
  function lineChart(el, cfg) {
    const W = Math.max(300, el.clientWidth || 640), H = W < 520 ? 270 : 310;
    const m = { l: W < 520 ? 46 : 56, r: 14, t: 14, b: 46 };
    const xs = cfg.x, xf = cfg.xFormat || (v => pad2(v)), hid = cfg.hidden || {};
    const dom = cfg.domain || [xs[0], xs[xs.length - 1]];
    const x0 = dom[0], x1 = dom[1] === dom[0] ? dom[0] + 1 : dom[1];
    const idx = []; xs.forEach((v, i) => { if (v >= x0 && v <= x1) idx.push(i); });
    const vis = cfg.series.filter(s => !hid[s.id]);
    const vals = []; vis.forEach(s => idx.forEach(i => { const v = s.y[i]; if (v != null) vals.push(v); }));
    if (cfg.band && !hid.band) idx.forEach(i => { if (cfg.band.hi[i] != null) vals.push(cfg.band.hi[i]); });
    const log = !!cfg.log;
    let ymin = 0, ymax = Math.max(...(vals.length ? vals : [0.1]), cfg.minTop || 0.1) * 1.1;
    if (log) { ymin = cfg.logMin || 0.01; ymax = Math.max(ymax * 1.25, ymin * 10); }
    else if (cfg.yFloor != null) { const lo = Math.min(...vals); ymin = Math.max(0, Math.floor((lo * 0.9) / 5) * 5); }
    const pw = W - m.l - m.r, ph = H - m.t - m.b;
    const X = v => m.l + (v - x0) / (x1 - x0) * pw;
    const Y = v => { if (log) { v = Math.max(v, ymin); return m.t + ph - Math.log10(v / ymin) / Math.log10(ymax / ymin) * ph; } return m.t + ph - (v - ymin) / (ymax - ymin) * ph; };
    const ticks = log ? logTicks(ymin, ymax) : (() => { const st = niceStep((ymax - ymin) / 4), t = []; for (let v = Math.ceil(ymin / st) * st; v <= ymax; v += st) t.push(+v.toFixed(6)); return t; })();
    let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(cfg.aria || cfg.yTitle)}">`;
    ticks.forEach(v => { s += `<line class="grid" x1="${m.l}" x2="${W - m.r}" y1="${Y(v)}" y2="${Y(v)}"/><text class="ax" x="${m.l - 7}" y="${Y(v) + 4}" text-anchor="end">${tickLabel(v)}</text>`; });
    const span = idx.length, every = span > 18 ? 3 : span > 9 ? 2 : 1;
    idx.forEach((i, k) => { if (k % every === 0) s += `<text class="ax" x="${X(xs[i])}" y="${H - 26}" text-anchor="middle">${xf(xs[i])}</text>`; });
    s += `<text class="ax" x="${m.l + pw / 2}" y="${H - 6}" text-anchor="middle">${esc(cfg.xTitle || "UTC hour")}</text>`;
    s += `<text class="ax" transform="translate(13 ${m.t + ph / 2}) rotate(-90)" text-anchor="middle">${esc(cfg.yTitle)}</text>`;
    if (cfg.shade) cfg.shade.forEach(([a, b]) => { const A = Math.max(a, x0), B = Math.min(b, x1); if (B > A) s += `<rect class="shade" x="${X(A)}" y="${m.t}" width="${X(B) - X(A)}" height="${ph}"/>`; });
    if (cfg.band && !hid.band) {
      let top = [], bot = [];
      idx.forEach(i => { if (cfg.band.lo[i] != null && cfg.band.hi[i] != null) { top.push(X(xs[i]) + "," + Y(cfg.band.hi[i])); bot.unshift(X(xs[i]) + "," + Y(cfg.band.lo[i])); } });
      if (top.length > 1) s += `<polygon class="band" points="${top.concat(bot).join(" ")}"/>`;
    }
    vis.forEach(se => {
      let d = "", pen = false;
      idx.forEach(i => { const v = se.y[i]; if (v == null) { pen = false; return; } d += (pen ? "L" : "M") + X(xs[i]).toFixed(1) + " " + Y(v).toFixed(1); pen = true; });
      s += `<path d="${d}" fill="none" style="stroke:${se.color}" stroke-width="${se.width || 2.2}" stroke-linejoin="round" stroke-linecap="round"${se.dash ? ' stroke-dasharray="6 4"' : ""}/>`;
      if (idx.length <= 14) idx.forEach(i => { if (se.y[i] != null) s += `<circle cx="${X(xs[i])}" cy="${Y(se.y[i])}" r="3" style="fill:${se.color}" class="ring"/>`; });
    });
    vis.filter(se => se.peak).forEach(se => { // label the highest point, in text colour
      let bi = -1; idx.forEach(i => { if (se.y[i] != null && (bi < 0 || se.y[i] > se.y[bi])) bi = i; });
      if (bi < 0) return; const px = X(xs[bi]), py = Y(se.y[bi]), txt = `peak ${fmt(se.y[bi])} at ${xf(xs[bi])}`, anchor = px > W - 120 ? "end" : "start";
      s += `<circle cx="${px}" cy="${py}" r="5" style="fill:${se.color}" class="ring"/><text class="lab" x="${px + (anchor === "end" ? -9 : 9)}" y="${Math.max(py - 8, m.t + 10)}" text-anchor="${anchor}">${txt}</text>`;
    });
    { // direct end labels (secondary encoding for colour), nudged apart
      const L = []; vis.filter(se => se.endLabel).forEach(se => { let li = -1; idx.forEach(i => { if (se.y[i] != null) li = i; }); if (li >= 0) L.push({ y: Y(se.y[li]), txt: se.endLabel, x: X(xs[li]) }); });
      L.sort((a, b) => a.y - b.y); for (let i = 1; i < L.length; i++) if (L[i].y - L[i - 1].y < 14) L[i].y = L[i - 1].y + 14;
      L.forEach(l => { s += `<text class="lab" x="${Math.min(l.x, W - m.r) - 6}" y="${l.y - 6}" text-anchor="end">${esc(l.txt)}</text>`; });
    }
    s += `<line class="cur" y1="${m.t}" y2="${m.t + ph}" visibility="hidden"/><rect class="sel" y="${m.t}" height="${ph}" visibility="hidden"/>`;
    s += `<rect class="hit" x="${m.l}" y="${m.t}" width="${pw}" height="${ph}" fill="transparent" tabindex="0" role="application" aria-label="${esc((cfg.aria || cfg.yTitle) + ". Use left and right arrow keys to read values.")}"/></svg>`;
    el.querySelectorAll("svg").forEach(n => n.remove()); el.insertAdjacentHTML("afterbegin", s);
    const svg = el.querySelector("svg"), hit = svg.querySelector(".hit"), cur = svg.querySelector(".cur"), sel = svg.querySelector(".sel"), tip = tooltip(el);
    const k = () => W / svg.getBoundingClientRect().width;
    const nearest = cx => { const r = svg.getBoundingClientRect(), v = x0 + ((cx - r.left) * k() - m.l) / pw * (x1 - x0); let b = idx[0], bd = 1e9; idx.forEach(i => { const d = Math.abs(xs[i] - v); if (d < bd) { bd = d; b = i; } }); return b; };
    const show = i => {
      const px = X(xs[i]); cur.setAttribute("x1", px); cur.setAttribute("x2", px); cur.setAttribute("visibility", "visible");
      let h = `<b>${xf(xs[i])}${cfg.xTitle ? "" : ":00 UTC"}</b>`;
      if (cfg.local != null && !cfg.xTitle) { const lt = ((xs[i] + cfg.local / 15) % 24 + 24) % 24; h += `<span class="lt">≈ ${pad2(Math.floor(lt))}:${pad2(Math.round((lt % 1) * 60) % 60)} local solar time</span>`; }
      if (cfg.band && !hid.band && cfg.band.lo[i] != null) h += `<span><i class="sw band"></i>${esc(cfg.band.label)}: ${fmt(cfg.band.lo[i])} to ${fmt(cfg.band.hi[i])}</span>`;
      vis.forEach(se => { h += `<span><i class="sw${se.dash ? " dash" : ""}" style="--c:${se.color}"></i>${esc(se.label.replace(/ \(.*\)/, ""))}: <b>${fmt(se.y[i])}</b></span>`; });
      if (cfg.unit) h += `<span class="lt">unit: ${esc(cfg.unit)}</span>`;
      tip.show(h, px / W * el.clientWidth);
    };
    const hide = () => { cur.setAttribute("visibility", "hidden"); tip.hide(); };
    let down = null, moved = false;
    hit.addEventListener("keydown", () => hit.classList.remove("ptr"));
    hit.addEventListener("pointerdown", e => { hit.classList.add("ptr"); moved = false; if (e.pointerType !== "touch") { down = e.clientX; hit.setPointerCapture(e.pointerId); } show(nearest(e.clientX)); });
    hit.addEventListener("pointermove", e => {
      show(nearest(e.clientX));
      if (down != null && Math.abs(e.clientX - down) > 8) { moved = true; const r = svg.getBoundingClientRect(), a = Math.min(down, e.clientX), b = Math.max(down, e.clientX); sel.setAttribute("x", (a - r.left) * k()); sel.setAttribute("width", (b - a) * k()); sel.setAttribute("visibility", "visible"); }
    });
    hit.addEventListener("pointerup", e => { if (down != null && moved && cfg.onZoom) { const a = xs[nearest(Math.min(down, e.clientX))], b = xs[nearest(Math.max(down, e.clientX))]; if (b - a >= 2) cfg.onZoom(a, b); } down = null; sel.setAttribute("visibility", "hidden"); if (e.pointerType !== "touch") hide(); });
    hit.addEventListener("pointerleave", e => { if (e.pointerType !== "touch" && down == null) hide(); });
    hit.addEventListener("pointercancel", () => { down = null; hide(); });
    hit.addEventListener("dblclick", () => cfg.onReset && cfg.onReset());
    let kb = idx[Math.floor(idx.length / 2)];
    hit.addEventListener("keydown", e => { const p = idx.indexOf(kb); if (e.key === "ArrowRight") kb = idx[Math.min(idx.length - 1, p + 1)]; else if (e.key === "ArrowLeft") kb = idx[Math.max(0, p - 1)]; else return; e.preventDefault(); show(kb); });
    hit.addEventListener("blur", hide);
  }

  /* ---------------------------------------------------------------- Kp bars  cfg:{items:[{t,v}], t0,t1, days:[{t,label,storm}], aria} */
  function kpChart(el, cfg) {
    const W = Math.max(300, el.clientWidth || 640), H = 170, m = { l: 30, r: 8, t: 8, b: 36 }, pw = W - m.l - m.r, ph = H - m.t - m.b;
    const X = t => m.l + (t - cfg.t0) / (cfg.t1 - cfg.t0) * pw, Y = v => m.t + ph - v / 9 * ph, bw = pw * (3 * 3600e3) / (cfg.t1 - cfg.t0);
    let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(cfg.aria)}">`;
    [0, 3, 5, 7, 9].forEach(v => { s += `<line class="grid${v === 5 ? " thr" : ""}" x1="${m.l}" x2="${W - m.r}" y1="${Y(v)}" y2="${Y(v)}"/><text class="ax" x="${m.l - 6}" y="${Y(v) + 4}" text-anchor="end">${v}</text>`; });
    cfg.items.forEach(it => { const x = X(it.t), high = it.v >= 5; s += `<rect class="${high ? "kp-hi" : it.storm ? "kp-st" : "kp-lo"}" x="${x + 1}" y="${Y(it.v)}" width="${Math.max(bw - 2, 1)}" height="${Math.max(Y(0) - Y(it.v), 1)}" rx="2"/>`; });
    cfg.days.forEach(d => { const x = X(d.t); s += `<line class="daysep" x1="${x}" x2="${x}" y1="${m.t}" y2="${m.t + ph}"/><text class="ax${d.storm ? " strong" : ""}" x="${x + 4}" y="${H - 18}">${esc(d.label)}</text>`; });
    s += `<text class="ax" x="${m.l + pw / 2}" y="${H - 3}" text-anchor="middle">Kp index, one bar per 3 hours (UTC). Red bars: Kp 5 or higher (storm level).</text>`;
    s += `<rect class="hit" x="${m.l}" y="${m.t}" width="${pw}" height="${ph}" fill="transparent"/></svg>`;
    el.querySelectorAll("svg").forEach(n => n.remove()); el.insertAdjacentHTML("afterbegin", s);
    const svg = el.querySelector("svg"), hit = svg.querySelector(".hit"), tip = tooltip(el);
    const f = e => { const r = svg.getBoundingClientRect(), v = cfg.t0 + (((e.clientX - r.left) * (W / r.width)) - m.l) / pw * (cfg.t1 - cfg.t0); let b = null, bd = 1e18; cfg.items.forEach(it => { const d = Math.abs(it.t + 1.5 * 3600e3 - v); if (d < bd) { bd = d; b = it; } }); if (b) tip.show(`<b>${new Date(b.t).toISOString().slice(0, 16).replace("T", " ")} UTC</b><span>Kp <b>${fmt(b.v)}</b>${b.v >= 5 ? " (storm level)" : ""}</span>`, (X(b.t) + bw / 2) / W * el.clientWidth); };
    hit.addEventListener("pointermove", f); hit.addEventListener("pointerdown", f); hit.addEventListener("pointerleave", e => { if (e.pointerType !== "touch") tip.hide(); });
  }

  /* ---------------------------------------------------------------- heatmap  cfg:{rows:[{id,label,sub,v:[24 values]}], color(v,row,col)->css, tip(row,col)->html, selected, onRow(id)} */
  function heatmap(el, cfg) {
    const W = Math.max(300, el.clientWidth || 640), lw = W < 520 ? 48 : 150, rh = W < 520 ? 22 : 24, top = 22, cw = (W - lw - 6) / 24, H = top + cfg.rows.length * rh + 4;
    let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(cfg.aria)}">`;
    for (let h = 0; h < 24; h += 3) s += `<text class="ax" x="${lw + h * cw + cw / 2}" y="14" text-anchor="middle">${pad2(h)}</text>`;
    cfg.rows.forEach((r, i) => {
      const y = top + i * rh, sel = r.id === cfg.selected;
      s += `<text class="ax rowlab${sel ? " strong" : ""}" data-r="${r.id}" x="${lw - 6}" y="${y + rh / 2 + 4}" text-anchor="end" tabindex="0" role="button" aria-label="Open ${esc(r.label)}">${W < 520 ? esc(r.id) : esc(r.label)}</text>`;
      r.v.forEach((v, h) => { s += `<rect x="${lw + h * cw + .5}" y="${y + .5}" width="${cw - 1}" height="${rh - 1}" rx="2" style="fill:${v == null ? "transparent" : cfg.color(v, r, h)}" data-i="${i}" data-h="${h}"/>`; });
      if (sel) s += `<rect class="selrow" x="${lw - 1}" y="${y}" width="${24 * cw + 2}" height="${rh}" rx="3" fill="none"/>`;
    });
    el.querySelectorAll("svg").forEach(n => n.remove()); el.insertAdjacentHTML("afterbegin", s + "</svg>");
    const svg = el.querySelector("svg"), tip = tooltip(el);
    svg.querySelectorAll(".rowlab").forEach(t => { const go = () => cfg.onRow(t.dataset.r); t.addEventListener("click", go); t.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } }); });
    const f = e => { const t = e.target; if (t.dataset && t.dataset.i != null) { const r = svg.getBoundingClientRect(), i = +t.dataset.i, h = +t.dataset.h; tip.show(cfg.tip(cfg.rows[i], h), (e.clientX - r.left), (top + i * rh) / H * r.height - 4); } else tip.hide(); };
    svg.addEventListener("pointermove", f); svg.addEventListener("pointerdown", f); svg.addEventListener("pointerleave", e => { if (e.pointerType !== "touch") tip.hide(); });
    svg.addEventListener("click", e => { const t = e.target; if (t.dataset && t.dataset.i != null && e.pointerType === "mouse") cfg.onRow(cfg.rows[+t.dataset.i].id); });
  }

  /* ---------------------------------------------------------------- dumbbell: quiet vs storm peak per station (log y)
     cfg:{items:[{id,label,q,qmin,qmax,s}], selected,onPick,yTitle} */
  function dumbbell(el, cfg) {
    const W = Math.max(300, el.clientWidth || 640), H = 300, m = { l: 56, r: 10, t: 12, b: W < 520 ? 52 : 40 }, pw = W - m.l - m.r, ph = H - m.t - m.b, n = cfg.items.length, step = pw / n;
    const ymin = 0.01, top = Math.max(...cfg.items.flatMap(d => [d.s, d.qmax]).filter(v => v != null), 0.1), ymax = Math.max(top * 1.4, 0.2);
    const Y = v => m.t + ph - Math.log10(Math.max(v, ymin) / ymin) / Math.log10(ymax / ymin) * ph, X = i => m.l + step * (i + .5), rot = step < 38;
    let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(cfg.aria)}">`;
    logTicks(ymin, ymax).forEach(v => { s += `<line class="grid" x1="${m.l}" x2="${W - m.r}" y1="${Y(v)}" y2="${Y(v)}"/><text class="ax" x="${m.l - 7}" y="${Y(v) + 4}" text-anchor="end">${tickLabel(v)}</text>`; });
    s += `<text class="ax" transform="translate(12 ${m.t + ph / 2}) rotate(-90)" text-anchor="middle">${esc(cfg.yTitle)}</text>`;
    cfg.items.forEach((d, i) => {
      const x = X(i), sel = d.id === cfg.selected;
      if (sel) s += `<rect class="selcol" x="${x - step / 2}" y="${m.t}" width="${step}" height="${ph}"/>`;
      s += `<line class="range" x1="${x}" x2="${x}" y1="${Y(d.qmin)}" y2="${Y(d.qmax)}"/>`;
      if (d.q != null && d.s != null) s += `<line class="link" x1="${x}" x2="${x}" y1="${Y(d.q)}" y2="${Y(d.s)}"/>`;
      if (d.q != null) s += `<circle class="dq" cx="${x}" cy="${Y(d.q)}" r="5"/>`;
      if (d.s != null) s += `<circle class="ds ring" cx="${x}" cy="${Y(d.s)}" r="6"/>`;
      const ty = H - m.b + 16; s += rot ? `<text class="ax${sel ? " strong" : ""}" transform="translate(${x + 3} ${ty - 4}) rotate(-55)" text-anchor="end">${d.id}</text>` : `<text class="ax${sel ? " strong" : ""}" x="${x}" y="${ty}" text-anchor="middle">${d.id}</text>`;
      s += `<rect class="hitcol" data-i="${i}" x="${x - step / 2}" y="${m.t}" width="${step}" height="${ph + m.b - 8}" fill="transparent"/>`;
    });
    el.querySelectorAll("svg").forEach(n => n.remove()); el.insertAdjacentHTML("afterbegin", s + "</svg>");
    const svg = el.querySelector("svg"), tip = tooltip(el);
    svg.querySelectorAll(".hitcol").forEach(r => {
      const d = cfg.items[+r.dataset.i], show = e => { const b = svg.getBoundingClientRect(); tip.show(cfg.tip(d), (X(+r.dataset.i)) / W * b.width); };
      r.addEventListener("pointermove", show); r.addEventListener("pointerdown", show); r.addEventListener("pointerleave", e => { if (e.pointerType !== "touch") tip.hide(); });
      r.addEventListener("click", () => cfg.onPick(d.id));
    });
  }

  g.Charts = { lineChart, kpChart, heatmap, dumbbell, fmt, pad2, esc };
})(window);
