"""Gera ../AbraAqui.html: a página do projeto com o buscador rodando no navegador, sobre as maiores empresas.
Uso: python gerarpagina.py (depois de python avaliar.py)"""
import base64, copy, glob, json, os, zipfile
import joblib
import numpy as np
import pandas as pd

import corpus as C
import busca as B

AQUI = os.path.dirname(os.path.abspath(__file__))
N_EMPRESAS = 25
INCLUIR = ["NATURA &CO", "AMERICANAS", "OI S.A", "LIGHT S.A", "VALE S.A", "PETROLEO BRASILEIRO"]


def maiores(pasta, rel, n=N_EMPRESAS):
    """As n empresas com maior ativo total consolidado em 2024, mais as dos exemplos."""
    arq = glob.glob(os.path.join(pasta, "dfp*cia*aberta*2024.zip"))[0]
    with zipfile.ZipFile(arq) as z:
        nome = next(x for x in z.namelist() if "BPA_con" in x or "BPAcon" in x)
        with z.open(nome) as f:
            b = pd.read_csv(f, sep=";", encoding="latin-1", dtype=str, usecols=["CNPJ_CIA", "CD_CONTA", "ORDEM_EXERC", "VL_CONTA"])
    b = b[(b.CD_CONTA == "1") & (b.ORDEM_EXERC.str.startswith("Ú"))]
    b["v"] = b.VL_CONTA.astype(float)
    ok = set(rel[rel.ano == 2024].cnpj)
    top = [c for c in b.sort_values("v", ascending=False).CNPJ_CIA if c in ok][:n]
    extra = rel[rel.empresa.str.upper().str.contains("|".join(INCLUIR), regex=True)].cnpj.unique().tolist()
    return list(dict.fromkeys(top + extra))


def f16(a):
    return np.asarray(a, dtype=np.float16).astype(np.float64)


def b64(a):
    return base64.b64encode(np.asarray(a, dtype=np.float16).tobytes()).decode()


def demo(rel=None, tr=None, pasta=None):
    """O buscador da página em Python: amostra de empresas, LSA do corpus inteiro arredondado como na página."""
    if rel is None:
        rel, tr = C.montar(pasta)
    m = joblib.load(os.path.join(AQUI, "modelo", "modelos.joblib"))
    cn = maiores(pasta or C.achar_pasta(), rel)
    st = tr[tr.cnpj.isin(cn)].reset_index(drop=True)
    sr = rel[rel.cnpj.isin(cn)].reset_index(drop=True)
    lsa = copy.deepcopy(m["lsa"])
    lsa.svd.components_ = f16(lsa.svd.components_)
    bus = B.Buscador().fit(st, sr, lsa=lsa)
    bus.lsa.V = f16(bus.lsa.V)
    bus.intencao, bus.ranker = m["intencao"], m["ranker"]
    return bus


def exportar(bus):
    t = bus.t
    pos = {c: i for i, c in enumerate(bus.cnpjs)}
    tv, it = bus.lsa.tv, bus.intencao
    voc = sorted(tv.vocabulary_, key=tv.vocabulary_.get)
    ivoc = sorted(it.tv.vocabulary_, key=it.tv.vocabulary_.get)
    rel = {f"{pos[r.cnpj]}|{r.ano}": {"empresa": r.empresa, "auditor": r.auditor, "tipo": r.tipo}
           for r in bus.rel.itertuples() if r.cnpj in pos}
    return {
        "paradas": sorted(B.PARADAS),
        "trechos": [{"id": int(r.id), "e": pos[r.cnpj], "ano": int(r.ano), "secao": r.secao, "ordem": int(r.ordem), "texto": r.texto}
                    for r in t.itertuples()],
        "relatorios": rel,
        "empresas": {"nomes": [n for n in t.drop_duplicates("cnpj").nome]},
        "lsa": {"dims": int(bus.lsa.V.shape[1]), "vocab": voc, "idf": [float(x) for x in tv.idf_],
                "componentes": b64(bus.lsa.svd.components_), "vetores": b64(bus.lsa.V)},
        "intencao": {"vocab": ivoc, "idf": [float(x) for x in it.tv.idf_], "classes": list(it.lr.classes_),
                     "coef": it.lr.coef_.tolist(), "intercepto": it.lr.intercept_.tolist()},
        "ranker": {"coef": bus.ranker.coef_[0].tolist(), "intercepto": float(bus.ranker.intercept_[0])},
    }


def imagem(nome):
    with open(os.path.join(AQUI, "img", nome), "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()


def principal(saida=os.path.join(AQUI, "..", "AbraAqui.html")):
    bus = demo()
    dados = exportar(bus)
    res = json.load(open(os.path.join(AQUI, "saida", "resumo.json"), encoding="utf-8"))
    por = pd.read_csv(os.path.join(AQUI, "saida", "porintencao.csv"), index_col=0)
    br = lambda x, c=0: f"{x:,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    nums = {"RELATORIOS": br(res["relatorios"]), "EMPRESAS": br(res["empresas"]), "TRECHOS": br(res["trechos"]),
            "ACERTO1": br(res["ranker acerto 1"] * 100), "ACERTO1BM25": br(res["bm25 acerto 1"] * 100),
            "ACERTO1REGRAS": br(res["regras acerto 1"] * 100), "RECALL5": br(res["ranker recall 5"] * 100),
            "RESPOSTA": br(res["resposta certa"] * 100), "INTENCAO": br(res["acuracia intencao"] * 100),
            "NAVAL": br(res["perguntas avaliacao"]), "NTREINO": br(res["perguntas treino"]),
            "EMPTESTE": br(res["empresas teste"]), "NDEMO": br(len(bus.cnpjs)), "TDEMO": br(len(bus.t)),
            "OPINIAO": br(por.loc["opiniao", "resposta certa"] * 100), "AUDITOR": br(por.loc["auditor", "resposta certa"] * 100)}
    ler = lambda n, **k: pd.read_csv(os.path.join(AQUI, "saida", n), **k)
    dados["graf"] = {"comparativo": ler("comparativo.csv").to_dict(orient="records"),
                     "porintencao": ler("porintencao.csv").to_dict(orient="records"),
                     "pesos": [{"v": k, "peso": float(x)} for k, x in ler("pesosranker.csv", index_col=0).peso.items()],
                     "auditores": ler("auditores.csv").to_dict(orient="records"),
                     "continuidade": ler("continuidade.csv").to_dict(orient="records"),
                     "resposta": res["resposta certa"], "naval": res["perguntas avaliacao"]}
    html = open(os.path.join(AQUI, "pagina.html"), encoding="utf-8").read()
    for k, v in nums.items():
        html = html.replace("{{" + k + "}}", v)
    html = html.replace("{{GRAFICOS}}", open(os.path.join(AQUI, "graficos.js"), encoding="utf-8").read())
    html = html.replace("{{MOTOR}}", open(os.path.join(AQUI, "motor.js"), encoding="utf-8").read())
    html = html.replace("{{DADOS}}", json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    with open(saida, "w", encoding="utf-8") as f:
        f.write(html)
    return bus, dados


if __name__ == "__main__":
    bus, dados = principal()
    print("AbraAqui.html gerado:", len(bus.cnpjs), "empresas,", len(bus.t), "trechos")
