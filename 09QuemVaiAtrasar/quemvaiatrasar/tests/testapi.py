import os, sys
import pytest
from fastapi.testclient import TestClient

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
os.chdir(AQUI)
import api

cliente = TestClient(api.app)
PEDIDO = {"uf_cliente": "RJ", "uf_vendedor": "SP", "categoria": "cama_mesa_banho", "prazo_prometido": 20,
          "preco": 120, "frete": 25, "rota_dias_60d": 14, "rota_taxa_60d": 0.08}


def test_saude():
    r = cliente.get("/saude")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_prever_devolve_probabilidade_e_motivos():
    r = cliente.post("/prever", json=PEDIDO).json()
    assert 0 <= r["probabilidade"] <= 1
    assert isinstance(r["alerta"], bool)
    assert 1 <= len(r["motivos"]) <= 3


def test_prazo_curto_aumenta_o_risco():
    folgado = cliente.post("/prever", json={**PEDIDO, "prazo_prometido": 35}).json()["probabilidade"]
    apertado = cliente.post("/prever", json={**PEDIDO, "prazo_prometido": 8}).json()["probabilidade"]
    assert apertado > folgado


def test_pedido_invalido_recusado():
    assert cliente.post("/prever", json={**PEDIDO, "prazo_prometido": -1}).status_code == 422
    assert cliente.post("/prever", json={"uf_cliente": "RJ"}).status_code == 422
