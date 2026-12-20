"""Busca e resposta: tokenização, BM25, vetores LSA, empresa e ano da pergunta, intenção, ranker aprendido e
resposta extrativa com citação. Tudo aqui tem uma versão idêntica em motor.js, usada pela página."""
import math, re
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from corpus import sem_acento, NOME_SECAO

SEMENTE = 42
PARADAS = set("""a o as os um uma uns umas de do da dos das em no na nos nas por pelo pela pelos pelas para pra com sem
sob sobre e ou que se ao aos à às foi foram ser sao é era sua seu suas seus nao não mais como qual quais quem quando
onde isso esta este essa esse nesta neste nessa nesse ja já tem ter teve houve ha há me nos lhe dele dela deles
qualquer muito entre ate até apos após também tambem eles elas ele ela sa ltda cia companhia s""".split())
PARADAS = {sem_acento(p) for p in PARADAS}
INTENCOES = ["auditor", "opiniao", "paa", "continuidade", "enfase"]
SECAO_INTENCAO = {  # quanto cada seção serve a cada intenção
    "auditor": {"opiniao": 1.0, "base": 0.5},
    "opiniao": {"opiniao": 1.0, "base": 1.0},
    "paa": {"paa": 1.0},
    "continuidade": {"continuidade": 1.0, "enfase": 0.5, "base": 0.3},
    "enfase": {"enfase": 1.0, "outros": 1.0, "continuidade": 0.5},
}
RELEVANTE = {k: {s for s, v in d.items() if v >= 1.0} for k, d in SECAO_INTENCAO.items()}
VARIAVEIS = ["bm25", "lsa", "empresa", "ano", "secao", "primeiro", "empresa ano", "empresa secao", "empresa ano secao"]


def tokens(t):
    """Minúsculas, sem acento, só letras e números, sem palavras vazias, sem o 's' final das palavras longas."""
    t = re.sub(r"[^a-z0-9]+", " ", sem_acento(str(t).lower()))
    out = []
    for w in t.split():
        if w in PARADAS or len(w) < 2:
            continue
        if len(w) > 4 and w.endswith("s"):
            w = w[:-1]
        out.append(w)
    return out


def bigramas(t):
    tk = tokens(t)
    return tk + [a + " " + b for a, b in zip(tk, tk[1:])]


class BM25:
    def __init__(self, k1=1.2, b=0.75):
        self.k1, self.b = k1, b

    def fit(self, textos):
        self.cv = CountVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None)
        tf = self.cv.fit_transform(textos).tocsc().astype(float)
        n = tf.shape[0]
        df = np.diff(tf.indptr)
        self.idf = np.log(1 + (n - df + 0.5) / (df + 0.5))
        dl = np.asarray(tf.sum(axis=1)).ravel()
        self.norm = self.k1 * (1 - self.b + self.b * dl / dl.mean())
        self.tf, self.vocab = tf, self.cv.vocabulary_
        return self

    def scores(self, pergunta):
        s = np.zeros(self.tf.shape[0])
        for w in set(tokens(pergunta)):
            j = self.vocab.get(w)
            if j is None:
                continue
            col = self.tf[:, j]
            idx, tf = col.indices, col.data
            s[idx] += self.idf[j] * tf * (self.k1 + 1) / (tf + self.norm[idx])
        return s


class LSA:
    """TF-IDF limitado às 8.000 palavras mais frequentes, reduzido a 96 dimensões com SVD."""

    def __init__(self, dims=96, vocab=8000):
        self.dims, self.vocab = dims, vocab

    def fit(self, textos):
        self.tv = TfidfVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None, sublinear_tf=True,
                                  max_features=self.vocab)
        X = self.tv.fit_transform(textos)
        self.svd = TruncatedSVD(self.dims, random_state=SEMENTE, algorithm="arpack").fit(X)
        self.V = self.vetores(textos, X)
        return self

    def vetores(self, textos, X=None):
        X = self.tv.transform(textos) if X is None else X
        Z = X @ self.svd.components_.T
        return Z / np.maximum(np.linalg.norm(Z, axis=1, keepdims=True), 1e-12)


class Intencao:
    """O que a pergunta quer saber: TF-IDF de palavras e pares de palavras e regressão logística."""

    def fit(self, perguntas, rotulos):
        self.tv = TfidfVectorizer(tokenizer=bigramas, lowercase=False, token_pattern=None, max_features=3000)
        self.lr = LogisticRegression(max_iter=2000, C=4.0).fit(self.tv.fit_transform(perguntas), rotulos)
        return self

    def proba(self, perguntas):
        p = self.lr.predict_proba(self.tv.transform(perguntas))
        return pd.DataFrame(p, columns=self.lr.classes_)[INTENCOES].values


class Empresas:
    """Acha a empresa citada: peso de cada palavra do nome pela raridade entre os nomes, e a fração do nome presente."""

    def fit(self, nomes):
        self.nomes = list(nomes)
        self.tk = [sorted(set(tokens(n))) for n in self.nomes]
        df = {}
        for t in self.tk:
            for w in t:
                df[w] = df.get(w, 0) + 1
        n = len(self.nomes)
        self.w = {w: math.log(1 + n / d) for w, d in df.items()}
        return self

    def scores(self, pergunta):
        q = set(tokens(pergunta))
        out = np.zeros(len(self.nomes))
        for i, t in enumerate(self.tk):
            tot = sum(self.w[w] for w in t)
            if tot > 0:
                out[i] = sum(self.w[w] for w in t if w in q) / tot
        return out


def ano_da_pergunta(p):
    m = re.findall(r"\b(20[2-3]\d)\b", p)
    return int(m[-1]) if m else None


class Buscador:
    def fit(self, trechos, relatorios, lsa=None):
        """lsa: um LSA já treinado (a página usa o do corpus inteiro sobre uma amostra de empresas)."""
        self.t = trechos.reset_index(drop=True)
        self.rel = relatorios
        self.bm25 = BM25().fit(self.t.texto)
        if lsa is None:
            self.lsa = LSA().fit(self.t.texto)
        else:
            self.lsa = lsa
            self.lsa.V = lsa.vetores(self.t.texto)
        nomes = self.t.drop_duplicates("cnpj")[["cnpj", "nome"]]
        self.cnpjs = nomes.cnpj.tolist()
        self.emp = Empresas().fit(nomes.nome)
        self.pos_emp = self.t.cnpj.map({c: i for i, c in enumerate(self.cnpjs)}).values
        self.ultimo = self.t.groupby("cnpj").ano.transform("max").values
        self.anos = self.t.ano.values
        self.secoes = self.t.secao.values
        self.primeiro = (self.t.ordem.values == 0).astype(float)
        return self

    def variaveis(self, pergunta, p_int):
        b = self.bm25.scores(pergunta)
        b = b / b.max() if b.max() > 0 else b
        q = self.lsa.vetores([pergunta])[0]
        l = self.lsa.V @ q
        e = self.emp.scores(pergunta)[self.pos_emp]
        a = ano_da_pergunta(pergunta)
        an = (self.anos == a).astype(float) if a else (self.anos == self.ultimo).astype(float)
        s = np.zeros(len(self.t))
        for k, intent in enumerate(INTENCOES):
            for sec, v in SECAO_INTENCAO[intent].items():
                s += p_int[k] * v * (self.secoes == sec)
        return np.column_stack([b, l, e, an, s, self.primeiro, e * an, e * s, e * an * s])

    def treinar_ranker(self, perguntas, intencao, alvos, negativos=200):
        """Ranker: regressão logística sobre as variáveis, com os trechos certos contra os mais parecidos errados."""
        self.intencao = intencao
        P = intencao.proba(perguntas)
        X, y = [], []
        rng = np.random.default_rng(SEMENTE)
        for q, p, (cnpj, ano, intent) in zip(perguntas, P, alvos):
            F = self.variaveis(q, p)
            rel = self.relevantes(cnpj, ano, intent)
            pre = F[:, 0] + F[:, 1] + F[:, 2] + F[:, 4]
            cand = np.argsort(-pre)[:negativos]
            cand = np.union1d(cand, rel)
            cand = np.union1d(cand, rng.choice(len(self.t), 20, replace=False))
            X.append(F[cand]); y.append(np.isin(cand, rel).astype(int))
        self.ranker = LogisticRegression(max_iter=3000, C=1.0, class_weight="balanced").fit(np.vstack(X), np.concatenate(y))
        return self

    def relevantes(self, cnpj, ano, intent):
        """Trechos que respondem: as seções da intenção; se o relatório não tem essa seção, a opinião e a base,
        onde está a resposta 'não há'."""
        doc = (self.t.cnpj.values == cnpj) & (self.anos == ano)
        r = np.where(doc & np.isin(self.secoes, list(RELEVANTE[intent])))[0]
        return r if len(r) else np.where(doc & np.isin(self.secoes, ["opiniao", "base"]))[0]

    def ordenar(self, pergunta, modo="ranker", k=10):
        """Índices dos k melhores trechos. Modos: bm25, lsa, hibrido, regras e ranker."""
        p = self.intencao.proba([pergunta])[0]
        F = self.variaveis(pergunta, p)
        if modo == "bm25":
            s = F[:, 0]
        elif modo == "lsa":
            s = F[:, 1]
        elif modo == "hibrido":
            s = F[:, 0] + F[:, 1]
        elif modo == "regras":
            s = F[:, 0] + F[:, 1] + F[:, 2] + F[:, 3] + F[:, 4]
        else:
            s = F @ self.ranker.coef_[0] + self.ranker.intercept_[0]
        s = np.round(s, 9)  # empates decididos pela ordem do trecho, igual na página
        ordem = np.lexsort((np.arange(len(s)), -s))[:k]
        return ordem, s[ordem], p


def frases(texto):
    return [f.strip() for f in re.split(r"(?<=[.;])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9(\"])", texto) if len(f.strip()) > 25]


def tipo_opiniao(texto):
    t = sem_acento(texto.lower())
    if re.search(r"abstencao de opiniao|nao expressamos (uma )?opiniao|negativa de opiniao", t):
        return "Negativa de Opinião"
    if re.search(r"opiniao adversa|em razao da significancia do assunto descrito", t):
        return "Adverso"
    if re.search(r"opiniao com ressalva|exceto pel", t):
        return "Com Ressalva"
    return "Sem Ressalva"


PADRAO = r"Esses assuntos foram tratados no contexto|Examinamos as demonstra|Nossa auditoria foi conduzida|Somos independentes|Acreditamos que a evid|s[aã]o aqueles que, em nosso julgamento"


def responder(buscador, pergunta, k=5):
    """Resposta extrativa: uma abertura com o fato pedido e as duas frases do relatório mais ligadas à pergunta,
    sempre com a fonte (empresa, ano e seção)."""
    idx, sc, p = buscador.ordenar(pergunta, k=k)
    t = buscador.t.iloc[idx]
    top = t.iloc[0]
    intent = INTENCOES[int(np.argmax(p))]
    rel = buscador.rel[(buscador.rel.cnpj == top.cnpj) & (buscador.rel.ano == top.ano)].iloc[0]
    doc = buscador.t[(buscador.t.cnpj == top.cnpj) & (buscador.t.ano == top.ano)]
    tem = set(doc.secao)
    if intent == "auditor":
        abertura, secs = f"{rel.empresa} foi auditada por {rel.auditor} nas demonstrações de {top.ano}.", set()
    elif intent == "opiniao":
        texto_op = " ".join(doc[doc.secao.isin(["opiniao", "base"])].texto)
        abertura = f"A opinião do auditor sobre {rel.empresa} em {top.ano} foi: {tipo_opiniao(texto_op or top.texto).lower()}."
        secs = {"opiniao", "base"}
    elif intent == "continuidade":
        if "continuidade" in tem:
            abertura = f"Sim: o relatório de {top.ano} de {rel.empresa} aponta incerteza relevante sobre a continuidade operacional."
            secs = {"continuidade"}
        else:
            abertura = f"Não: o relatório de {top.ano} de {rel.empresa} não tem seção de incerteza sobre a continuidade operacional."
            secs = {"enfase"} if "enfase" in tem else {"opiniao"}
    elif intent == "paa":
        abertura = f"Principais assuntos de auditoria de {rel.empresa} em {top.ano}:" if "paa" in tem else \
            f"O relatório de {top.ano} de {rel.empresa} não traz principais assuntos de auditoria."
        secs = {"paa"}
    else:
        secs = {"enfase", "outros"} & tem
        abertura = f"Ênfases e outros assuntos do relatório de {rel.empresa} em {top.ano}:" if secs else \
            f"O relatório de {top.ano} de {rel.empresa} não tem ênfase nem outros assuntos."
    q = set(tokens(pergunta))
    if intent == "opiniao":
        q |= {"opiniao", "ressalva"}
    cands = []
    for r in doc[doc.secao.isin(secs)].itertuples():
        for f in frases(r.texto):
            if not re.search(PADRAO, f):
                cands.append((-len(q & set(tokens(f))), int(r.id), f))
    cands.sort(key=lambda x: (x[0], x[1]))
    trechos = [{"id": int(r.id), "empresa": r.empresa, "ano": int(r.ano), "secao": NOME_SECAO[r.secao], "texto": r.texto}
               for r in t.itertuples()]
    return {"intencao": intent, "abertura": abertura, "frases": [f for _, _, f in cands[:2]],
            "fonte": {"empresa": rel.empresa, "ano": int(top.ano), "auditor": rel.auditor, "tipo": rel.tipo},
            "trechos": trechos, "pontuacao": [float(x) for x in sc]}
