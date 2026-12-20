import os, sys
import numpy as np
import pandas as pd
import pytest

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
os.chdir(AQUI)
import corpus as C
import busca as B
import perguntas as P


def test_limpar_repoe_espacos_sem_quebrar_siglas():
    assert C.limpar("consolidadasAos Administradores") == "consolidadas Aos Administradores"
    assert C.limpar("nessa data.Em nossa opinião") == "nessa data. Em nossa opinião"
    assert C.limpar("Natura S.A. e Oi S.A.") == "Natura S.A. e Oi S.A."


def test_secoes_e_auditor():
    t = ("Relatório do auditor independente Aos Acionistas Opinião Examinamos as demonstrações. Base para opinião Nossa auditoria. "
         "Incerteza relevante relacionada com a continuidade operacional A companhia tem prejuízos. "
         "Principais Assuntos de Auditoria Receita. Responsabilidades da administração texto. "
         "São Paulo, 1 de março de 2025. KPMG Auditores Independentes Ltda.")
    s = dict(C.secoes(t))
    assert {"opiniao", "base", "continuidade", "paa", "padrao"} <= set(s)
    assert C.auditor(t) == "KPMG"
    assert C.auditor("... ERNST amp YOUNGAuditores Independentes") == "EY"


def test_tokens_e_ano():
    assert B.tokens("Quais os Principais Assuntos de Auditoria da Petrobrás?") == ["principai", "assunto", "auditoria", "petrobra"]
    assert B.ano_da_pergunta("Quem auditou a Vale em 2023?") == 2023
    assert B.ano_da_pergunta("Quem auditou a Vale?") is None


def test_tipo_opiniao():
    assert B.tipo_opiniao("Abstenção de opinião ... não expressamos opinião") == "Negativa de Opinião"
    assert B.tipo_opiniao("Opinião com ressalva Em nossa opinião, exceto pelos efeitos") == "Com Ressalva"
    assert B.tipo_opiniao("Em nossa opinião, as demonstrações apresentam adequadamente") == "Sem Ressalva"


def test_bm25_prefere_documento_com_o_termo():
    b = B.BM25().fit(["auditoria de receita", "impairment do ágio e impairment", "texto padrão"])
    s = b.scores("impairment")
    assert s.argmax() == 1 and s[0] == 0 and s[2] == 0


def test_empresas_pesa_palavras_raras():
    e = B.Empresas().fit(["Petroleo Brasileiro Petrobras", "Brasileiro Energia", "Vale"])
    s = e.scores("Quem auditou a Petrobras?")
    assert s.argmax() == 0 and s[2] == 0


@pytest.fixture(scope="module")
def base():
    rel, tr = C.montar()
    return rel, tr


def test_corpus_um_relatorio_por_empresa_ano(base):
    rel, tr = base
    assert not rel.duplicated(["cnpj", "ano"]).any()
    assert set(rel.ano) == set(C.ANOS)
    assert tr.id.is_unique and set(tr.secao) <= set(C.GUARDADAS)


def test_empresas_de_avaliacao_fora_do_treino(base):
    rel, _ = base
    a, b = P.dividir_empresas(rel)
    assert not (a & b) and len(b) > 100
    assert set(P.gerar(rel, b, P.AVALIACAO, 50, 2, "avaliacao").cnpj) <= b


def test_relevantes_cai_na_opiniao_quando_falta_a_secao(base):
    rel, tr = base
    bus = B.Buscador().fit(tr[tr.cnpj.isin(rel.cnpj.unique()[:30])], rel)
    sem = rel[(rel.cnpj.isin(bus.cnpjs)) & (rel.continuidade == 0)].iloc[0]
    r = bus.relevantes(sem.cnpj, sem.ano, "continuidade")
    assert len(r) and set(bus.t.secao.iloc[r]) <= {"opiniao", "base"}
