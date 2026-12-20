// Motor do simulador: a mesma regressão logística e o mesmo LightGBM do Python, rodando no navegador.
// As contribuições do LightGBM usam o algoritmo TreeSHAP; as da logística são coeficiente x desvio da média.

function numero(v) {
  return v === null || v === undefined || v === "" || Number.isNaN(Number(v)) ? NaN : Number(v);
}

function logistica(L, x) {
  const c = {};
  for (const n of L.numericas) {
    let v = numero(x[n.v]);
    if (Number.isNaN(v)) v = n.mediana;
    c[n.v] = ((v - n.media) / n.escala - n.mz) * n.coef;
  }
  for (const k of L.categoricas) {
    const v = x[k.v] === null || x[k.v] === undefined ? "?" : String(x[k.v]);
    const coef = Object.prototype.hasOwnProperty.call(k.valores, v) ? k.valores[v] : k.padrao;
    c[k.v] = coef + k.desloc;
  }
  return c;
}

// nó interno: [variável, limite, padrão à esquerda, tipo de ausente (0 nenhum, 1 zero, 2 NaN), contagem, esquerda, direita]
// folha: [valor, contagem]
function esquerda(no, v) {
  const [, t, dl, mt] = no;
  if (Array.isArray(t)) {
    if (Number.isNaN(v)) { if (mt === 2) return false; v = 0; }
    else if (v < 0) return false;
    return t.includes(Math.trunc(v));
  }
  if (Number.isNaN(v) && mt !== 2) v = 0;
  if ((mt === 1 && Math.abs(v) <= 1e-35) || (mt === 2 && Number.isNaN(v))) return dl === 1;
  return v <= t;
}

function folha(no) { return no.length === 2; }
function cobertura(no) { return folha(no) ? no[1] : no[4]; }

function estender(cam, pz, po, pi) {
  cam.push({ d: pi, z: pz, o: po, w: cam.length === 0 ? 1 : 0 });
  const l = cam.length - 1;
  for (let i = l - 1; i >= 0; i--) {
    cam[i + 1].w += po * cam[i].w * (i + 1) / (l + 1);
    cam[i].w = pz * cam[i].w * (l - i) / (l + 1);
  }
}

function desfazer(cam, i) {
  const l = cam.length - 1, o = cam[i].o, z = cam[i].z;
  let n = cam[l].w;
  for (let j = l - 1; j >= 0; j--) {
    if (o !== 0) {
      const t = cam[j].w;
      cam[j].w = n * (l + 1) / ((j + 1) * o);
      n = t - cam[j].w * z * (l - j) / (l + 1);
    } else {
      cam[j].w = cam[j].w * (l + 1) / (z * (l - j));
    }
  }
  for (let j = i; j < l; j++) { cam[j].d = cam[j + 1].d; cam[j].z = cam[j + 1].z; cam[j].o = cam[j + 1].o; }
  cam.pop();
}

function somaDesfeita(cam, i) {
  const l = cam.length - 1, o = cam[i].o, z = cam[i].z;
  let n = cam[l].w, total = 0;
  for (let j = l - 1; j >= 0; j--) {
    if (o !== 0) {
      const t = n * (l + 1) / ((j + 1) * o);
      total += t;
      n = cam[j].w - t * z * (l - j) / (l + 1);
    } else {
      total += (cam[j].w / z) / ((l - j) / (l + 1));
    }
  }
  return total;
}

function treeShap(no, x, phi, cam, pz, po, pi) {
  cam = cam.map(e => ({ ...e }));
  estender(cam, pz, po, pi);
  if (folha(no)) {
    for (let i = 1; i < cam.length; i++) phi[cam[i].d] += somaDesfeita(cam, i) * (cam[i].o - cam[i].z) * no[0];
    return;
  }
  const f = no[0], esq = esquerda(no, x[f]);
  const quente = esq ? no[5] : no[6], frio = esq ? no[6] : no[5];
  let iz = 1, io = 1;
  const k = cam.findIndex((e, i) => i > 0 && e.d === f);
  if (k > 0) { iz = cam[k].z; io = cam[k].o; desfazer(cam, k); }
  const cn = cobertura(no);
  treeShap(quente, x, phi, cam, iz * cobertura(quente) / cn, io, f);
  treeShap(frio, x, phi, cam, iz * cobertura(frio) / cn, 0, f);
}

function lightgbm(G, x) {
  const v = G.variaveis.map(n => {
    if (G.categorias[n]) { const i = G.categorias[n].indexOf(String(x[n])); return i < 0 ? NaN : i; }
    return numero(x[n]);
  });
  const phi = new Array(v.length).fill(0);
  for (const a of G.arvores) treeShap(a, v, phi, [], 1, 1, -1);
  const c = {};
  G.variaveis.forEach((n, i) => { c[n] = phi[i]; });
  return c;
}

// previsão do modelo combinado: média, em log-odds, da logística e do LightGBM
function prever(D, x) {
  const cl = logistica(D.log, x), cg = lightgbm(D.lgb, x);
  const c = {};
  let z = (D.log.base + D.lgb.base) / 2;
  for (const n of D.variaveis) { c[n] = (cl[n] + cg[n]) / 2; z += c[n]; }
  return { p: 1 / (1 + Math.exp(-z)), z, contrib: c };
}

// variáveis derivadas, iguais às da API
function completar(D, e) {
  const x = { ...e };
  const rota = D.hist.rotas[`${x.uf_vendedor}>${x.uf_cliente}`] || [D.hist.plataforma_taxa_14d, 0, D.hist.plataforma_dias_14d];
  x.rota_taxa_60d ??= rota[0]; x.rota_entregas_60d ??= rota[1]; x.rota_dias_60d ??= rota[2];
  x.plataforma_taxa_14d ??= D.hist.plataforma_taxa_14d; x.plataforma_dias_14d ??= D.hist.plataforma_dias_14d;
  x.mesma_uf = x.uf_cliente === x.uf_vendedor ? 1 : 0;
  x.frete_razao = numero(x.frete) / Math.max(numero(x.preco), 1);
  x.folga = numero(x.prazo_prometido) - x.rota_dias_60d;
  x.folga_plataforma = numero(x.prazo_prometido) - x.plataforma_dias_14d;
  return x;
}

if (typeof module !== "undefined") module.exports = { prever, completar, logistica, lightgbm };
