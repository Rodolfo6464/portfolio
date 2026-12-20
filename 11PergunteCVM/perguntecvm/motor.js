// Motor da página: a mesma busca do Python (busca.py), rodando no navegador.
// Tokenização, BM25, LSA, empresa e ano da pergunta, intenção, ranker e resposta com citação.

const INTENCOES = ["auditor", "opiniao", "paa", "continuidade", "enfase"];
const SECAO_INTENCAO = {
  auditor: { opiniao: 1.0, base: 0.5 },
  opiniao: { opiniao: 1.0, base: 1.0 },
  paa: { paa: 1.0 },
  continuidade: { continuidade: 1.0, enfase: 0.5, base: 0.3 },
  enfase: { enfase: 1.0, outros: 1.0, continuidade: 0.5 },
};
const NOME_SECAO = { opiniao: "Opinião", base: "Base para opinião", continuidade: "Continuidade operacional",
  enfase: "Ênfase", paa: "Principais assuntos de auditoria", outros: "Outros assuntos" };
const PADRAO = /Esses assuntos foram tratados no contexto|Examinamos as demonstra|Nossa auditoria foi conduzida|Somos independentes|Acreditamos que a evid|s[aã]o aqueles que, em nosso julgamento/;

function semAcento(t) { return t.normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }

function criarTokens(paradas) {
  const P = new Set(paradas);
  return function tokens(t) {
    const out = [];
    for (let w of semAcento(String(t).toLowerCase()).replace(/[^a-z0-9]+/g, " ").split(" ")) {
      if (!w || P.has(w) || w.length < 2) continue;
      if (w.length > 4 && w.endsWith("s")) w = w.slice(0, -1);
      out.push(w);
    }
    return out;
  };
}

function meia(b64) {  // float16 em base64 -> Float32Array
  const bin = atob(b64), n = bin.length / 2, out = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const h = bin.charCodeAt(2 * i) | (bin.charCodeAt(2 * i + 1) << 8);
    const s = h & 0x8000 ? -1 : 1, e = (h >> 10) & 0x1f, f = h & 0x3ff;
    out[i] = e === 0 ? s * f * 2 ** -24 : e === 31 ? (f ? NaN : s * Infinity) : s * (1 + f / 1024) * 2 ** (e - 15);
  }
  return out;
}

function montar(D) {
  const tokens = criarTokens(D.paradas);
  const T = D.trechos, n = T.length;
  // BM25
  const post = new Map(), dl = new Float64Array(n);
  T.forEach((t, i) => {
    const tk = tokens(t.texto); dl[i] = tk.length;
    const c = new Map(); for (const w of tk) c.set(w, (c.get(w) || 0) + 1);
    for (const [w, k] of c) { if (!post.has(w)) post.set(w, []); post.get(w).push([i, k]); }
  });
  const media = dl.reduce((a, b) => a + b, 0) / n, k1 = 1.2, b = 0.75;
  const norm = Array.from(dl, x => k1 * (1 - b + b * x / media));
  // LSA
  const L = D.lsa, dims = L.dims, comp = meia(L.componentes), V = meia(L.vetores);
  const lvoc = new Map(L.vocab.map((w, i) => [w, i]));
  // intenção
  const I = D.intencao, ivoc = new Map(I.vocab.map((w, i) => [w, i]));
  // empresas
  const E = D.empresas;
  const etk = E.nomes.map(nm => [...new Set(tokens(nm))].sort());
  const df = new Map(); etk.forEach(t => t.forEach(w => df.set(w, (df.get(w) || 0) + 1)));
  const ew = new Map([...df].map(([w, d]) => [w, Math.log(1 + E.nomes.length / d)]));
  const posEmp = T.map(t => t.e);
  const ultimo = {}; T.forEach(t => { ultimo[t.e] = Math.max(ultimo[t.e] || 0, t.ano); });
  return { D, tokens, T, n, post, norm, k1, comp, V, dims, lvoc, ivoc, etk, ew, posEmp, ultimo };
}

function bm25(M, q) {
  const s = new Float64Array(M.n), vistos = new Set();
  for (const w of M.tokens(q)) {
    if (vistos.has(w) || !M.post.has(w)) { vistos.add(w); continue; }
    vistos.add(w);
    const p = M.post.get(w), N = M.n, d = p.length;
    const idf = Math.log(1 + (N - d + 0.5) / (d + 0.5));
    for (const [i, tf] of p) s[i] += idf * tf * (M.k1 + 1) / (tf + M.norm[i]);
  }
  return s;
}

function lsaPergunta(M, q) {
  const c = new Map();
  for (const w of M.tokens(q)) if (M.lvoc.has(w)) { const j = M.lvoc.get(w); c.set(j, (c.get(j) || 0) + 1); }
  let nn = 0; const x = [];
  for (const [j, k] of c) { const v = (1 + Math.log(k)) * M.D.lsa.idf[j]; x.push([j, v]); nn += v * v; }
  nn = Math.sqrt(nn) || 1;
  const z = new Float64Array(M.dims);
  for (const [j, v] of x) for (let d = 0; d < M.dims; d++) z[d] += (v / nn) * M.comp[d * M.D.lsa.vocab.length + j];
  let zn = Math.sqrt(z.reduce((a, b) => a + b * b, 0)); zn = Math.max(zn, 1e-12);
  return z.map(v => v / zn);
}

function intencao(M, q) {
  const tk = M.tokens(q), bi = tk.concat(tk.slice(1).map((w, i) => tk[i] + " " + w));
  const c = new Map(); for (const w of bi) if (M.ivoc.has(w)) { const j = M.ivoc.get(w); c.set(j, (c.get(j) || 0) + 1); }
  let nn = 0; const x = [];
  for (const [j, k] of c) { const v = k * M.D.intencao.idf[j]; x.push([j, v]); nn += v * v; }
  nn = Math.sqrt(nn) || 1;
  const I = M.D.intencao, logit = I.classes.map((_, k) => I.intercepto[k] + x.reduce((a, [j, v]) => a + I.coef[k][j] * v / nn, 0));
  const mx = Math.max(...logit), ex = logit.map(v => Math.exp(v - mx)), s = ex.reduce((a, b) => a + b, 0);
  const prob = {}; I.classes.forEach((c2, k) => { prob[c2] = ex[k] / s; });
  return INTENCOES.map(k => prob[k]);
}

function empresas(M, q) {
  const qs = new Set(M.tokens(q));
  return M.etk.map(t => {
    const tot = t.reduce((a, w) => a + M.ew.get(w), 0);
    return tot > 0 ? t.reduce((a, w) => a + (qs.has(w) ? M.ew.get(w) : 0), 0) / tot : 0;
  });
}

function anoDaPergunta(q) {
  const m = [...q.matchAll(/\b(20[2-3]\d)\b/g)];
  return m.length ? +m[m.length - 1][1] : null;
}

function ordenar(M, q, k = 10) {
  const p = intencao(M, q), b = bm25(M, q), mx = Math.max(...b);
  const z = lsaPergunta(M, q), e = empresas(M, q), a = anoDaPergunta(q), R = M.D.ranker;
  const F = [], s = new Float64Array(M.n);
  for (let i = 0; i < M.n; i++) {
    const t = M.T[i];
    let l = 0; for (let d = 0; d < M.dims; d++) l += M.V[i * M.dims + d] * z[d];
    const bn = mx > 0 ? b[i] / mx : b[i], em = e[M.posEmp[i]];
    const an = a ? (t.ano === a ? 1 : 0) : (t.ano === M.ultimo[t.e] ? 1 : 0);
    let sec = 0; INTENCOES.forEach((it, j) => { sec += p[j] * (SECAO_INTENCAO[it][t.secao] || 0); });
    const f = [bn, l, em, an, sec, t.ordem === 0 ? 1 : 0, em * an, em * sec, em * an * sec];
    F.push(f);
    s[i] = Math.round((R.intercepto + f.reduce((acc, v, j) => acc + v * R.coef[j], 0)) * 1e9) / 1e9;
  }
  const idx = Array.from({ length: M.n }, (_, i) => i).sort((x, y) => s[y] - s[x] || x - y).slice(0, k);
  return { idx, s: idx.map(i => s[i]), p, F: idx.map(i => F[i]), a };
}

function frases(t) {
  return t.split(/(?<=[.;])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9("])/).map(f => f.trim()).filter(f => f.length > 25);
}

function tipoOpiniao(texto) {
  const t = semAcento(texto.toLowerCase());
  if (/abstencao de opiniao|nao expressamos (uma )?opiniao|negativa de opiniao/.test(t)) return "Negativa de Opinião";
  if (/opiniao adversa|em razao da significancia do assunto descrito/.test(t)) return "Adverso";
  if (/opiniao com ressalva|exceto pel/.test(t)) return "Com Ressalva";
  return "Sem Ressalva";
}

function responder(M, q, k = 5) {
  const o = ordenar(M, q, k), T = M.T, top = T[o.idx[0]];
  const intent = INTENCOES[o.p.indexOf(Math.max(...o.p))];
  const rel = M.D.relatorios[`${top.e}|${top.ano}`], emp = rel.empresa;
  const doc = T.filter(t => t.e === top.e && t.ano === top.ano), tem = new Set(doc.map(t => t.secao));
  let abertura, secs;
  if (intent === "auditor") { abertura = `${emp} foi auditada por ${rel.auditor} nas demonstrações de ${top.ano}.`; secs = new Set(); }
  else if (intent === "opiniao") {
    const op = doc.filter(t => t.secao === "opiniao" || t.secao === "base").map(t => t.texto).join(" ");
    abertura = `A opinião do auditor sobre ${emp} em ${top.ano} foi: ${tipoOpiniao(op || top.texto).toLowerCase()}.`;
    secs = new Set(["opiniao", "base"]);
  } else if (intent === "continuidade") {
    if (tem.has("continuidade")) { abertura = `Sim: o relatório de ${top.ano} de ${emp} aponta incerteza relevante sobre a continuidade operacional.`; secs = new Set(["continuidade"]); }
    else { abertura = `Não: o relatório de ${top.ano} de ${emp} não tem seção de incerteza sobre a continuidade operacional.`; secs = new Set([tem.has("enfase") ? "enfase" : "opiniao"]); }
  } else if (intent === "paa") {
    abertura = tem.has("paa") ? `Principais assuntos de auditoria de ${emp} em ${top.ano}:` : `O relatório de ${top.ano} de ${emp} não traz principais assuntos de auditoria.`;
    secs = new Set(["paa"]);
  } else {
    secs = new Set(["enfase", "outros"].filter(x => tem.has(x)));
    abertura = secs.size ? `Ênfases e outros assuntos do relatório de ${emp} em ${top.ano}:` : `O relatório de ${top.ano} de ${emp} não tem ênfase nem outros assuntos.`;
  }
  const qs = new Set(M.tokens(q)); if (intent === "opiniao") { qs.add("opiniao"); qs.add("ressalva"); }
  const cands = [];
  for (const t of doc) if (secs.has(t.secao)) for (const f of frases(t.texto))
    if (!PADRAO.test(f)) cands.push([-M.tokens(f).filter((w, i, a) => a.indexOf(w) === i && qs.has(w)).length, t.id, f]);
  cands.sort((x, y) => x[0] - y[0] || x[1] - y[1]);
  return { intencao: intent, abertura, frases: cands.slice(0, 2).map(c => c[2]), ano: o.a,
    fonte: { empresa: emp, ano: top.ano, auditor: rel.auditor, tipo: rel.tipo },
    trechos: o.idx.map((i, j) => ({ id: T[i].id, empresa: M.D.relatorios[`${T[i].e}|${T[i].ano}`].empresa, ano: T[i].ano, secao: NOME_SECAO[T[i].secao],
      texto: T[i].texto, pontuacao: o.s[j], variaveis: o.F[j] })), probabilidades: o.p };
}

if (typeof module !== "undefined") module.exports = { montar, responder, ordenar, intencao, INTENCOES };
