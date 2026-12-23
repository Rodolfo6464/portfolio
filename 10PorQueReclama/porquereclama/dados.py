"""Base: comentários das avaliações da Olist, com nota, data, atraso do pedido e período (treino, validação, teste)."""
import hashlib, os
import numpy as np
import pandas as pd

PASTAS = ["dados", os.path.join("..", "..", "02CustoDoAtraso", "custodoatraso", "dados")]
CORTE_VALIDACAO = pd.Timestamp("2018-03-01")
CORTE_TESTE = pd.Timestamp("2018-05-01")


def ler(nome, pastas=PASTAS):
    for p in pastas:
        for n in (nome, nome.replace("_", "")):
            if os.path.exists(os.path.join(p, n)):
                return pd.read_csv(os.path.join(p, n), encoding="utf-8-sig")
    raise FileNotFoundError(f"{nome} não encontrado; veja dados/LEIAME.md")


def marca(t):
    return hashlib.md5(str(t).encode()).hexdigest()[:10]


def montar():
    """Um registro por avaliação com comentário. Título e comentário juntos, como o cliente escreveu."""
    r = ler("olist_order_reviews_dataset.csv")
    r = r[r.review_comment_message.notna()].copy()
    r["texto"] = (r.review_comment_title.fillna("") + ". " + r.review_comment_message.fillna("")).str.strip(". ").str.strip()
    r["data"] = pd.to_datetime(r.review_creation_date)
    o = ler("olist_orders_dataset.csv")
    for c in ["order_delivered_customer_date", "order_estimated_delivery_date"]:
        o[c] = pd.to_datetime(o[c])
    o["atrasou"] = np.where(o.order_delivered_customer_date.isna(), np.nan,
                            (o.order_delivered_customer_date.dt.normalize() > o.order_estimated_delivery_date).astype(float))
    o["entregue"] = (o.order_status == "delivered").astype(int)
    d = r.merge(o[["order_id", "atrasou", "entregue"]], on="order_id", how="left")
    d = d.rename(columns={"review_id": "avaliacao", "order_id": "pedido", "review_score": "nota"})
    d["baixa"] = (d.nota <= 2).astype(int)
    d["periodo"] = np.select([d.data < CORTE_VALIDACAO, d.data < CORTE_TESTE], ["treino", "validacao"], "teste")
    d["trecho"] = d.texto.map(marca)
    d = d[d.texto.str.len() > 0].sort_values(["data", "avaliacao", "pedido"]).reset_index(drop=True)
    return d[["avaliacao", "pedido", "data", "nota", "baixa", "texto", "trecho", "atrasou", "entregue", "periodo"]]
