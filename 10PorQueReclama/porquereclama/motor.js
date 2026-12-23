// Motor da página: a mesma BiGRU com atenção do PyTorch e os mesmos motivos (regras e regressão logística),
// rodando no navegador. Os pesos vêm do Python em float16.

function meia(b64) {
  const bin = atob(b64), n = bin.length / 2, out = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const h = bin.charCodeAt(2 * i) | (bin.charCodeAt(2 * i + 1) << 8);
    const s = h & 0x8000 ? -1 : 1, e = (h >> 10) & 0x1f, f = h & 0x3ff;
    out[i] = e === 0 ? s * f * 2 ** -24 : e === 31 ? (f ? NaN : s * Infinity) : s * (1 + f / 1024) * 2 ** (e - 15);
  }
  return out;
}

function semAcento(t) { return t.normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }
function tokens(t) { return (semAcento(String(t).toLowerCase()).match(/[a-z0-9]+|[!?]/g) || []).slice(0, 60); }
function comBigramas(t) { const tk = tokens(t); return tk.concat(tk.slice(1).map((w, i) => tk[i] + " " + w)); }
function normalizar(t) { return semAcento(String(t).toLowerCase()).replace(/\s+/g, " "); }
const sig = x => 1 / (1 + Math.exp(-x));
const VAZIAS = new Set("a o e de da do das dos em no na um uma que se me ja ate pra para com por mas nao foi".split(" "));  // só para exibir as palavras

function montar(D) {
  const G = D.gru, W = {};
  for (const [k, v] of Object.entries(G.pesos)) W[k] = meia(v);
  const idx = new Map(G.vocab.map((w, i) => [w, i]));
  const mv = new Map(D.motivos.vocab.map((w, i) => [w, i]));
  const coef = D.motivos.coef.map(meia);
  const regras = Object.fromEntries(Object.entries(D.motivos.regras).map(([k, r]) => [k, new RegExp(r)]));
  return { D, W, idx, mv, coef, regras, E: G.dim, H: G.oculto };
}

function passo(W, pre, x, h, E, H) {  // um passo da GRU, mesma ordem de portas do PyTorch: r, z, n
  const wi = W[`gru.weight_ih_l0${pre}`], wh = W[`gru.weight_hh_l0${pre}`], bi = W[`gru.bias_ih_l0${pre}`], bh = W[`gru.bias_hh_l0${pre}`];
  const gi = new Float64Array(3 * H), gh = new Float64Array(3 * H);
  for (let j = 0; j < 3 * H; j++) {
    let a = bi[j], b = bh[j];
    for (let k = 0; k < E; k++) a += wi[j * E + k] * x[k];
    for (let k = 0; k < H; k++) b += wh[j * H + k] * h[k];
    gi[j] = a; gh[j] = b;
  }
  const out = new Float64Array(H);
  for (let j = 0; j < H; j++) {
    const r = sig(gi[j] + gh[j]), z = sig(gi[H + j] + gh[H + j]);
    const n = Math.tanh(gi[2 * H + j] + r * gh[2 * H + j]);
    out[j] = (1 - z) * n + z * h[j];
  }
  return out;
}

function gru(M, texto) {
  const { W, E, H } = M;
  let tk = tokens(texto);
  const ids = tk.length ? tk.map(w => M.idx.has(w) ? M.idx.get(w) : 1) : [1];
  if (!tk.length) tk = ["<desc>"];
  const T = ids.length, x = ids.map(i => W["emb.weight"].subarray(i * E, (i + 1) * E));
  const fw = [], bw = new Array(T);
  let h = new Float64Array(H);
  for (let t = 0; t < T; t++) { h = passo(W, "", x[t], h, E, H); fw.push(h); }
  h = new Float64Array(H);
  for (let t = T - 1; t >= 0; t--) { h = passo(W, "_reverse", x[t], h, E, H); bw[t] = h; }
  const hs = fw.map((f, t) => Float64Array.from([...f, ...bw[t]]));
  const aw = W["att.weight"], ab = W["att.bias"], v = W["v.weight"];
  const s = hs.map(ht => {
    let tot = 0;
    for (let j = 0; j < H; j++) { let u = ab[j]; for (let k = 0; k < 2 * H; k++) u += aw[j * 2 * H + k] * ht[k]; tot += v[j] * Math.tanh(u); }
    return tot;
  });
  const mx = Math.max(...s), ex = s.map(a => Math.exp(a - mx)), sum = ex.reduce((a, b) => a + b, 0), a = ex.map(e => e / sum);
  const c = new Float64Array(2 * H);
  hs.forEach((ht, t) => { for (let k = 0; k < 2 * H; k++) c[k] += a[t] * ht[k]; });
  let z = W["saida.bias"][0]; for (let k = 0; k < 2 * H; k++) z += W["saida.weight"][k] * c[k];
  return { p: sig(z), tokens: tk, atencao: a, conhecida: ids.map(i => i !== 1) };
}

function motivos(M, texto) {
  const t = normalizar(texto), feats = [...new Set(comBigramas(texto))].filter(f => M.mv.has(f)).map(f => M.mv.get(f));
  return M.D.motivos.nomes.map((m, j) => {
    const regra = M.regras[m].test(t);
    let z = M.D.motivos.intercepto[j];
    const contrib = feats.map(f => [M.D.motivos.vocab[f], M.coef[j][f]]);
    for (const [, c] of contrib) z += c;
    const p = sig(z);
    return { motivo: m, regra, p, modelo: p >= 0.5, sim: regra || p >= 0.5,
      palavras: contrib.filter(([w, c]) => c > 0.5 && w.split(" ").some(x => !VAZIAS.has(x)))
        .sort((a, b) => b[1] - a[1]).slice(0, 4).map(([w]) => w) };
  });
}

if (typeof module !== "undefined") module.exports = { montar, gru, motivos, tokens };
