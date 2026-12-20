import os, sys
from types import SimpleNamespace

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
import llm

TRECHOS = [{"empresa": "EMPRESA A S.A.", "ano": 2024, "secao": "Opinião", "texto": "Opinião sem ressalva."},
           {"empresa": "EMPRESA A S.A.", "ano": 2024, "secao": "Principais assuntos de auditoria", "texto": "Impairment do ágio."}]


class Falso:
    """Cliente simulado: guarda o pedido e devolve um texto fixo."""
    def __init__(self, texto):
        self.texto, self.pedidos = texto, []
        self.messages = self

    def create(self, **kw):
        self.pedidos.append(kw)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=self.texto)])


def test_gerar_cita_trechos_existentes():
    c = Falso("A opinião foi sem ressalva [1] e o PAA foi impairment [2] [7].")
    r = llm.gerar("Qual a opinião?", TRECHOS, cliente=c)
    assert r["citacoes"] == [1, 2] and len(r["fontes"]) == 2 and not r["sem citacao"]
    conteudo = c.pedidos[0]["messages"][0]["content"]
    assert "[1] EMPRESA A S.A., 2024, Opinião" in conteudo and "Pergunta: Qual a opinião?" in conteudo


def test_gerar_sem_citacao_e_marcado():
    assert llm.gerar("x", TRECHOS, cliente=Falso("Não sei."))["sem citacao"]


def test_juiz_le_json_e_tolera_formato_errado():
    ok = llm.julgar("p", "r", TRECHOS, cliente=Falso('Aqui: {"fiel": true, "responde": false, "motivo": "incompleta"}'))
    assert ok == {"fiel": True, "responde": False, "motivo": "incompleta"}
    ruim = llm.julgar("p", "r", TRECHOS, cliente=Falso("sem json"))
    assert ruim["fiel"] is False and "formato" in ruim["motivo"]
