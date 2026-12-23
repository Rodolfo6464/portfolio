import os, sys
import numpy as np
import pytest

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
os.chdir(AQUI)
import modelos as Mo
import motivos as Mt


def test_tokens():
    assert Mo.tokens("Não CHEGOU!! Péssimo") == ["nao", "chegou", "!", "!", "pessimo"]
    assert len(Mo.tokens("a " * 100)) == Mo.MAX_TOKENS
    assert Mo.com_bigramas("muito bom") == ["muito", "bom", "muito bom"]


@pytest.mark.parametrize("texto,motivo", [
    ("Até agora não recebi o produto", "entrega"), ("Comprei 2 e recebi apenas 1", "incompleto"),
    ("Pedi preto e veio branco, produto errado", "errado"), ("Chegou quebrado e não funciona", "defeito"),
    ("Ninguém responde e não fazem o reembolso", "atendimento")])
def test_regras(texto, motivo):
    assert motivo in Mt.rotular(texto)


def test_regras_nao_marcam_elogio():
    assert Mt.rotular("Produto excelente, recomendo") == set()


def test_limite_e_metricas():
    y = np.array([0, 0, 1, 1]); p = np.array([0.1, 0.4, 0.35, 0.9])
    assert Mo.metricas(y, p, 0.3)["f1"] == pytest.approx(0.8)
    assert 0.05 <= Mo.melhor_limite(y, p) <= 0.95


def test_bigru_reprodutivel_e_atencao_soma_um():
    textos = ["não chegou", "ótimo produto", "veio quebrado", "recomendo muito"] * 30
    y = np.array([1, 0, 1, 0] * 30)
    a = Mo.Rede("gru", epocas=2).fit(textos, y, textos[:8], y[:8])
    b = Mo.Rede("gru", epocas=2).fit(textos, y, textos[:8], y[:8])
    assert np.array_equal(a.prever(textos[:8]), b.prever(textos[:8]))
    p, tk, at = a.atencao("produto não chegou ainda")
    assert len(tk) == len(at) and abs(at.sum() - 1) < 1e-5
