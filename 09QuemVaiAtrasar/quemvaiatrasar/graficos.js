// Gráficos da página em HTML e SVG, com os números num quadro ao passar o mouse (ou tocar, ou focar pelo teclado).
const GR = (() => {
  const css = `
.gr{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin:0 0 18px}
.gr h3{font-size:17px;margin:0 0 4px}
.gr .sub{font-size:13px;color:var(--ink2);margin:0 0 12px}
.leg{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:13px;color:var(--ink2);margin:0 0 12px}
.leg i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.leg i.traco{width:0;height:12px;border-left:2px dashed var(--cool);border-radius:0}
.glin{display:grid;grid-template-columns:minmax(0,200px) minmax(0,1fr) 64px;gap:10px;align-items:center;margin:6px 0;font-size:14px}
.glin .gtr,.gcol .gg{position:relative;cursor:default}
.glin .gtr{display:grid;gap:3px}
.glin .gb{height:14px;border-radius:4px;min-width:2px}
.glin .gv{text-align:right;color:var(--ink2);font-variant-numeric:tabular-nums}
.glin .gtr:focus,.gcol .gg:focus{outline:2px solid var(--wine);outline-offset:2px;border-radius:4px}
.glin .gtr:hover .gb,.glin .gtr:focus .gb,.gcol .gg:hover .gc,.gcol .gg:focus .gc{filter:brightness(1.12)}
.gref{position:absolute;top:-4px;bottom:-4px;border-left:2px dashed var(--cool)}
.gdiv{display:grid;grid-template-columns:1fr 1fr}
.gdiv .gn{display:flex;justify-content:flex-end;border-right:1px solid var(--line)}
.gcol{position:relative;display:flex;align-items:flex-end;gap:6px;height:240px;border-bottom:1px solid var(--line);margin:8px 0 0 34px}
.gcol .gg{flex:1;height:100%;display:flex;align-items:flex-end;justify-content:center;gap:2px}
.gcol .gg.pilha{flex-direction:column-reverse;justify-content:flex-start;align-items:stretch}
.gcol .gc{flex:1;max-width:44px;border-radius:3px 3px 0 0;min-height:1px}
.gcol .gg.pilha .gc{max-width:none;border-radius:0;flex:none}
.gcol .ry{position:absolute;left:-34px;width:30px;text-align:right;font-size:11px;color:var(--ink2);transform:translateY(50%)}
.gcol .rl{position:absolute;left:0;right:0;border-top:1px solid #F0E6DF;pointer-events:none}
.gcol .rf{position:absolute;left:0;right:0;border-top:2px dashed var(--cool);pointer-events:none}
.xs{display:flex;gap:6px;margin:4px 0 0 34px;font-size:11px;color:var(--ink2)}
.xs span{flex:1;text-align:center;min-width:0;overflow:hidden;white-space:nowrap;text-overflow:clip}
.xs.rot span{writing-mode:vertical-rl;transform:rotate(180deg);height:46px;text-align:left}
.tip{position:fixed;z-index:9;pointer-events:none;background:#2A1F1B;color:#fff;font-size:13px;line-height:1.45;padding:8px 10px;border-radius:8px;max-width:280px;box-shadow:0 6px 18px rgba(0,0,0,.18);opacity:0;transition:opacity .1s}
.tip b{display:block;margin-bottom:2px}
svg.lc{display:block;width:100%;height:280px;overflow:visible}
@media(max-width:600px){.glin{grid-template-columns:minmax(0,118px) minmax(0,1fr) 52px;font-size:13px}.gcol{height:200px;gap:3px}.xs{gap:3px}}
@media (prefers-reduced-motion:reduce){.tip{transition:none}}`;
  const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
  const tip = document.createElement("div"); tip.className = "tip"; document.body.appendChild(tip);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
  const br = (x, c = 1) => x.toLocaleString("pt-BR", {minimumFractionDigits: c, maximumFractionDigits: c});
  const pct = (x, c = 1) => br(x * 100, c) + "%";
  function mover(x, y) {
    const w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = Math.max(8, Math.min(x + 14, innerWidth - w - 8)) + "px";
    tip.style.top = (y + h + 20 > innerHeight ? y - h - 12 : y + 14) + "px";
  }
  function dica(el, html) {
    el.tabIndex = 0;
    el.addEventListener("pointerenter", e => { tip.innerHTML = html(); tip.style.opacity = 1; mover(e.clientX, e.clientY); });
    el.addEventListener("pointermove", e => mover(e.clientX, e.clientY));
    el.addEventListener("pointerleave", () => { tip.style.opacity = 0; });
    el.addEventListener("focus", () => { const r = el.getBoundingClientRect(); tip.innerHTML = html(); tip.style.opacity = 1; mover(r.left, r.bottom); });
    el.addEventListener("blur", () => { tip.style.opacity = 0; });
  }
  addEventListener("scroll", () => { tip.style.opacity = 0; }, {passive: true});

  // barras deitadas: linhas = [{rotulo, valor, barras: [{v, cor}], ref, dica}]
  function barras(box, linhas, max) {
    box.innerHTML = linhas.map((l, i) => `<div class="glin"><span>${esc(l.rotulo)}</span><div class="gtr" data-i="${i}">` +
      l.barras.map(b => `<div class="gb" style="width:${Math.max(0.4, b.v / max * 100)}%;background:${b.cor}"></div>`).join("") +
      (l.ref != null ? `<div class="gref" style="left:${l.ref / max * 100}%"></div>` : "") + `</div><span class="gv">${l.valor}</span></div>`).join("");
    box.querySelectorAll(".gtr").forEach(el => dica(el, () => linhas[+el.dataset.i].dica));
  }

  // barras com sinal, a partir do zero no meio: linhas = [{rotulo, valor, v, cor, dica}]
  function divergentes(box, linhas) {
    const max = Math.max(...linhas.map(l => Math.abs(l.v)));
    box.innerHTML = linhas.map((l, i) => `<div class="glin"><span>${esc(l.rotulo)}</span><div class="gtr gdiv" data-i="${i}">` +
      `<div class="gn">${l.v < 0 ? `<div class="gb" style="width:${Math.abs(l.v) / max * 100}%;background:${l.cor}"></div>` : ""}</div>` +
      `<div>${l.v >= 0 ? `<div class="gb" style="width:${l.v / max * 100}%;background:${l.cor}"></div>` : ""}</div>` +
      `</div><span class="gv">${l.valor}</span></div>`).join("");
    box.querySelectorAll(".gtr").forEach(el => dica(el, () => linhas[+el.dataset.i].dica));
  }

  // colunas: {rotulos, series: [{cor, v: [] , cores?: []}], max, pilha, ref, grade: [valores], fy, girar, dica(i)}
  function colunas(box, o) {
    const n = o.rotulos.length, y = v => v / o.max * 100;
    let s = `<div class="gcol">`;
    for (const g of o.grade || []) s += `<div class="rl" style="bottom:${y(g)}%"></div><span class="ry" style="bottom:${y(g)}%">${o.fy(g)}</span>`;
    if (o.ref != null) s += `<div class="rf" style="bottom:${y(o.ref)}%"></div>`;
    for (let i = 0; i < n; i++) {
      s += `<div class="gg${o.pilha ? " pilha" : ""}" data-i="${i}">` + o.series.map(se =>
        `<div class="gc" style="height:${Math.max(0, y(se.v[i]))}%;background:${se.cores ? se.cores[i] : se.cor}"></div>`).join("") + `</div>`;
    }
    s += `</div><div class="xs${o.girar ? " rot" : ""}">` + o.rotulos.map(r => `<span>${esc(r)}</span>`).join("") + `</div>`;
    box.innerHTML = s;
    box.querySelectorAll(".gg").forEach(el => dica(el, () => o.dica(+el.dataset.i)));
  }

  // linhas em SVG, redesenhadas na largura do quadro: {rotulos, series: [{cor, v: [], tracejada}], ymin, ymax, passo, fy, dica(i)}
  function linhas(svg, o) {
    function desenhar() {
      const W = svg.clientWidth, H = 280, ml = 44, mr = 12, mt = 10, mb = 28, n = o.rotulos.length;
      const x = i => ml + i * (W - ml - mr) / (n - 1), y = v => mt + (1 - (v - o.ymin) / (o.ymax - o.ymin)) * (H - mt - mb);
      let s = "";
      for (let v = o.ymin; v <= o.ymax + 1e-9; v += o.passo)
        s += `<line x1="${ml}" x2="${W - mr}" y1="${y(v)}" y2="${y(v)}" stroke="#E8DCD3"/><text x="${ml - 6}" y="${y(v) + 4}" font-size="11" fill="#6B5650" text-anchor="end">${o.fy(v)}</text>`;
      o.rotulos.forEach((r, i) => { s += `<text x="${x(i)}" y="${H - 8}" font-size="11" fill="#6B5650" text-anchor="middle">${esc(r)}</text>`; });
      for (const se of o.series) {
        s += `<polyline fill="none" stroke="${se.cor}" stroke-width="2.5"${se.tracejada ? ' stroke-dasharray="6 5"' : ""} points="${se.v.map((v, i) => `${x(i)},${y(v)}`).join(" ")}"/>`;
        if (!se.tracejada) s += se.v.map((v, i) => `<circle cx="${x(i)}" cy="${y(v)}" r="3.5" fill="${se.cor}"/>`).join("");
      }
      const lw = (W - ml - mr) / (n - 1);
      s += o.rotulos.map((_, i) => `<rect class="hit" data-i="${i}" x="${x(i) - lw / 2}" y="${mt}" width="${lw}" height="${H - mt - mb}" fill="transparent"/>`).join("");
      svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
      svg.innerHTML = s;
      svg.querySelectorAll(".hit").forEach(el => dica(el, () => o.dica(+el.dataset.i)));
    }
    const ro = new ResizeObserver(desenhar); ro.observe(svg);
  }
  return {barras, divergentes, colunas, linhas, esc, br, pct};
})();
