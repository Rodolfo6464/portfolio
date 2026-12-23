"""Gera ../AbraAqui.html: a página do projeto, com a BiGRU e os motivos rodando no navegador.
Uso: python gerarpagina.py (depois de python treinar.py)"""
import base64, json, os
import joblib
import numpy as np
import pandas as pd
import torch

import modelos as Mo
import motivos as Mt

AQUI = os.path.dirname(os.path.abspath(__file__))


def f16(a):
    return np.asarray(a, dtype=np.float16)


def b64(a):
    return base64.b64encode(f16(a).tobytes()).decode()


def demo():
    """Os modelos da página em Python, com os pesos arredondados para float16 como na página."""
    g = torch.load(os.path.join(AQUI, "modelo", "gru.pt"), weights_only=False)
    net = Mo.BiGRU(len(g["vocab"]))
    net.load_state_dict({k: torch.tensor(f16(v.numpy()).astype(np.float32)) for k, v in g["estado"].items()})
    net.eval()
    vocab = Mo.Vocab([])
    vocab.palavras, vocab.idx = g["vocab"], {w: i for i, w in enumerate(g["vocab"])}
    m = joblib.load(os.path.join(AQUI, "modelo", "modelos.joblib"))["motivos"]
    for lr in m.lr.values():
        lr.coef_ = f16(lr.coef_).astype(np.float64)
    return {"net": net, "vocab": vocab, "limite": g["limite"], "motivos": m}


def prever_gru(dm, texto):
    ids = torch.tensor([dm["vocab"].codificar(texto)])
    with torch.no_grad():
        z, a = dm["net"](ids, torch.tensor([ids.shape[1]]), pesos=True)
    return float(torch.sigmoid(z)[0]), a[0].numpy()


def prever_motivos(dm, texto):
    p = dm["motivos"].prever([texto])[0]
    r = Mt.rotular(texto)
    return {m: {"regra": m in r, "p": float(p[j]), "sim": (m in r) or p[j] >= 0.5} for j, m in enumerate(Mt.MOTIVOS)}


def exportar(dm):
    est = dm["net"].state_dict()
    m = dm["motivos"]
    voc = sorted(m.cv.vocabulary_, key=m.cv.vocabulary_.get)
    return {"gru": {"vocab": dm["vocab"].palavras, "dim": int(est["emb.weight"].shape[1]), "oculto": int(est["att.weight"].shape[0]),
                    "limite": dm["limite"], "pesos": {k: b64(v.numpy().ravel()) for k, v in est.items()}},
            "motivos": {"nomes": Mt.MOTIVOS, "rotulos": Mt.NOME, "regras": Mt.REGRAS, "vocab": voc,
                        "coef": [b64(m.lr[k].coef_[0]) for k in Mt.MOTIVOS],
                        "intercepto": [float(m.lr[k].intercept_[0]) for k in Mt.MOTIVOS]}}


def imagem(nome):
    with open(os.path.join(AQUI, "img", nome), "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()


def principal(saida=os.path.join(AQUI, "..", "AbraAqui.html")):
    dm = demo()
    dados = exportar(dm)
    r = json.load(open(os.path.join(AQUI, "saida", "resumo.json"), encoding="utf-8"))
    comp = pd.read_csv(os.path.join(AQUI, "saida", "comparativo.csv"), index_col=0)
    mot = pd.read_csv(os.path.join(AQUI, "saida", "motivos.csv"), index_col=0)
    av = pd.read_csv(os.path.join(AQUI, "saida", "motivosavaliacao.csv"))
    tot = av[av.motivo == "todos"].set_index("metodo").f1
    assert r["motivo escolhido"] == "regras ou modelo", "o texto da página fala dos dois juntos; revise pagina.html"
    br = lambda x, c=0: f"{x:,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    nums = {"COMENTARIOS": br(r["comentarios"]), "RECLAMACOES": br(r["reclamacoes"]), "TESTE": br(r["teste"]),
            "F1GRU": br(r["gru f1"], 3), "F1LOG": br(r["logistica f1"], 3), "F1MEDIA": br(r["media f1"], 3),
            "AUCGRU": br(r["gru roc auc"], 3), "AUCLOG": br(r["logistica roc auc"], 3),
            "NOVO": br(r["texto novo no teste"] * 100), "AUCNOVO": br(r["gru texto novo roc auc"], 3),
            "DISC": br(r["discordancia gru logistica"] * 100, 1),
            "ENTREGA": br(mot.loc["entrega", "parte das reclamacoes"] * 100), "ATEND": br(mot.loc["atendimento", "parte das reclamacoes"] * 100),
            "OUTRO": br(mot.loc["outro", "parte das reclamacoes"] * 100),
            "ENTATRASO": br(mot.loc["entrega", "pedidos atrasados"] * 100), "ENTNAO": br(mot.loc["entrega", "pedidos nao entregues"] * 100),
            "ATRASOGERAL": br(r["atraso geral"] * 100, 1), "F1MOT": br(tot[r["motivo escolhido"]], 2), "F1REGRAS": br(tot["regras"], 2),
            "F1MODELO": br(tot["modelo"], 2), "LIMITE": br(comp.loc["gru", "limite"] * 100)}
    tri = pd.read_csv(os.path.join(AQUI, "saida", "motivostrimestre.csv"))
    dados["graf"] = {
        "nomes": {**Mt.NOME},
        "motivos": [{"m": m, **{k: (None if pd.isna(v) else float(v)) for k, v in mot.loc[m].items()}} for m in mot.index],
        "modelos": [{"m": m, **{k: float(v) for k, v in comp.loc[m].items()}} for m in comp.index],
        "avaliacao": av.to_dict(orient="records"), "escolhido": r["motivo escolhido"],
        "trimestres": tri.to_dict(orient="records"), "atraso geral": r["atraso geral"]}
    html = open(os.path.join(AQUI, "pagina.html"), encoding="utf-8").read()
    for k, v in nums.items():
        html = html.replace("{{" + k + "}}", v)
    html = html.replace("{{MOTOR}}", open(os.path.join(AQUI, "motor.js"), encoding="utf-8").read())
    html = html.replace("{{DADOS}}", json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    with open(saida, "w", encoding="utf-8") as f:
        f.write(html)
    return dm, dados


if __name__ == "__main__":
    principal()
    print("AbraAqui.html gerado")
