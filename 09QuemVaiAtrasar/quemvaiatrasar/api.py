"""API de risco de atraso. Uso: uvicorn api:app --port 8000 (documentação em /docs)."""
import json, os
from typing import Annotated, Optional

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, Query
from pydantic import BaseModel, Field

import modelo as m

PASTA = os.environ.get("PASTA_MODELO", os.path.join(os.path.dirname(os.path.abspath(__file__)), "modelo"))
MODELO = joblib.load(os.path.join(PASTA, "modelo.joblib"))
with open(os.path.join(PASTA, "metadados.json"), encoding="utf-8") as f:
    META = json.load(f)

app = FastAPI(title="Quem vai atrasar?", version="1.0",
              description="Risco de atraso de um pedido da Olist na hora da compra.")


class Pedido(BaseModel):
    """Dados conhecidos na hora da compra. Os históricos vêm do sistema de pedidos."""
    uf_cliente: str = Field(examples=["RJ"])
    uf_vendedor: str = Field(examples=["SP"])
    categoria: str = Field("sem categoria", examples=["cama_mesa_banho"])
    pagamento: str = Field("credit_card", examples=["credit_card"])
    prazo_prometido: float = Field(gt=0, description="dias entre a compra e a data prometida", examples=[20])
    prazo_vendedor: float = Field(6, description="dias para o vendedor despachar", examples=[6])
    dia_semana: int = Field(0, ge=0, le=6, description="0 = segunda")
    hora: int = Field(12, ge=0, le=23)
    preco: float = Field(ge=0, examples=[120])
    frete: float = Field(ge=0, examples=[25])
    itens: int = Field(1, ge=1)
    vendedores: int = Field(1, ge=1)
    peso_g: Optional[float] = Field(None, ge=0)
    volume_cm3: Optional[float] = Field(None, ge=0)
    parcelas: float = Field(1, ge=0)
    vendedor_taxa: float = Field(0.05, ge=0, le=1, description="atraso histórico do vendedor")
    vendedor_entregas: float = Field(0, ge=0)
    vendedor_taxa_60d: float = Field(0.05, ge=0, le=1)
    rota_taxa_60d: float = Field(0.05, ge=0, le=1)
    rota_entregas_60d: float = Field(0, ge=0)
    rota_dias_60d: float = Field(12, gt=0, description="média de dias de entrega da rota")
    plataforma_taxa_14d: Optional[float] = Field(None, ge=0, le=1)
    plataforma_dias_14d: Optional[float] = Field(None, gt=0)


def montar(p: Pedido) -> pd.DataFrame:
    x = p.model_dump()
    x["mesma_uf"] = int(x["uf_cliente"] == x["uf_vendedor"])
    x["frete_razao"] = x["frete"] / max(x["preco"], 1)
    x["folga"] = x["prazo_prometido"] - x["rota_dias_60d"]
    x["folga_plataforma"] = x["prazo_prometido"] - (x["plataforma_dias_14d"] or 12.0)
    return pd.DataFrame([x])[m.VARIAVEIS]


class Recentes(BaseModel):
    """Riscos previstos dos pedidos dos últimos dias, na ordem que for."""
    probabilidades: list[Annotated[float, Field(ge=0, le=1)]] = Field(min_length=m.MINIMO_LIMITE)


@app.get("/saude")
def saude():
    return {"status": "ok", "modelo": META["modelo"], "dados ate": META["dados ate"], "limite alerta": META["limite alerta"],
            "limite calculado em": META["limite calculado em"], "janela do limite em dias": META["janela do limite em dias"]}


@app.post("/limite")
def limite_do_dia(recentes: Recentes):
    """Recalcula o limite do alerta. Chame uma vez por dia com os riscos dos pedidos dos últimos dias
    e passe o resultado em /prever?limite=..."""
    return {"limite": m.limite_recente(recentes.probabilidades), "pedidos": len(recentes.probabilidades)}


@app.post("/prever")
def prever(pedido: Pedido, limite: Optional[float] = Query(None, ge=0, le=1, description="limite do dia, vindo de /limite")):
    X = montar(pedido)
    p = float(MODELO.predict_proba(X)[0, 1])
    c = MODELO.shap(X).drop(columns="base").iloc[0].sort_values(ascending=False)
    motivos = [{"variavel": m.NOMES.get(k, k), "efeito": round(float(v), 3)} for k, v in c.head(3).items() if v > 0]
    corte = META["limite alerta"] if limite is None else limite
    origem = f"limite de {META['limite calculado em']}; recalcule em /limite" if limite is None else "limite informado"
    return {"probabilidade": round(p, 4), "alerta": p >= corte, "limite": round(corte, 4),
            "regra": f"alerta para os {int(META['faixa alerta'] * 100)}% de maior risco dos últimos "
                     f"{META['janela do limite em dias']} dias ({origem})",
            "motivos": motivos}
