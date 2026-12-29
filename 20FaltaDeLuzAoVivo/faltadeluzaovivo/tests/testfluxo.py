import csv
import os
import shutil
from datetime import datetime
from pathlib import Path

import duckdb
import pytest

import noite
import regras
import simular

DADOS = regras.DADOS
TEM_JAVA = bool(os.environ.get("JAVA_HOME") or shutil.which("java"))
APAGAO = datetime(2025, 10, 14, 0, 30)


def test_um_unico_alerta_nacional_em_dois_anos():
    assert regras.janelas(2024, regras.PARTE, regras.QUANTAS) == []
    r = regras.janelas(2025, regras.PARTE, regras.QUANTAS)
    assert len(r) == 1 and r[0][0] == APAGAO and r[0][1] > 30


def test_sem_corrigir_o_fuso_haveria_alerta_falso():
    janelas = [j for j, _ in noite.sem_corrigir_o_fuso()]
    assert janelas == [datetime(2025, 10, 13, 23, 30), APAGAO]


def test_estados_de_fuso_diferente_caem_no_mesmo_minuto():
    r = duckdb.execute(f"""select distribuidora, arg_max(date_trunc('minute', inicio), consumidores) from '{(DADOS / 'noite.parquet').as_posix()}'
                           where distribuidora in ('EAC', 'EMT', 'EMS', 'ERO', 'Âmbar Amazonas', 'Âmbar Roraima', 'COSERN', 'ENEL CE') and inicio between '2025-10-14 00:20' and '2025-10-14 00:40' group by 1""").fetchall()
    assert len(r) == 8 and all(datetime(2025, 10, 14, 0, 30) <= t <= datetime(2025, 10, 14, 0, 33) for _, t in r)


def test_simulacao_reproduz_e_chega_fora_de_ordem():
    a, b = list(simular.avisos()), list(simular.avisos())
    assert a == b
    ordem = [x["inicio"] for _, x in sorted(a, key=lambda x: x[0])]
    assert ordem != sorted(ordem)
    assert all(t >= datetime.fromisoformat(x["inicio"]) for t, x in a)


def test_ninguem_fica_sem_luz_antes_do_comeco():
    c = noite.curva()
    assert c[0][1] == 0 and max(x for _, x in c) > 9e6 and c[-1][1] < 0.1 * max(x for _, x in c)


@pytest.mark.skipif(not TEM_JAVA, reason="o Spark precisa de Java 17")
def test_fluxo_igual_ao_calculo_em_lote(tmp_path):
    """Com espera longa, nada é descartado e o Spark tem de chegar aos mesmos números do DuckDB."""
    import fluxo
    simular.gravar(pasta=tmp_path / "entrada")
    visto, nacional, estado, descartados = fluxo.rodar(tmp_path / "entrada", tmp_path / "saida", tmp_path / "trabalho", "5 hours")
    esperado = {}
    for _, a in simular.avisos():
        t = datetime.fromisoformat(a["inicio"])
        j = f"{t.replace(minute=t.minute // 5 * 5, second=0):%Y-%m-%d %H:%M}", a["distribuidora"]
        n, q = esperado.get(j, (0, 0))
        esperado[j] = (n + a["consumidores"], q + 1)
    assert descartados == 0 and estado == esperado
    assert {j: str(t) for j, t in nacional.items()} == {"2025-10-14 00:30": "2025-10-14 00:33:00"}


def test_alertas_gravados():
    a = list(csv.DictReader(open(regras.SAIDA / "alertas.csv", encoding="utf-8"), delimiter=";"))
    assert len(a) >= 30 and all(int(x["atingidos no fim"]) >= int(x["atingidos no alerta"]) for x in a)


def test_descartados_pela_regra_de_espera():
    """Refaz em Python puro a regra do Spark: aviso de janela que terminou antes de (hora mais recente vista - 30 minutos) é descartado.
    Para descartar, o Spark usa o limite calculado um lote antes."""
    from datetime import timedelta
    minutos = {}
    for chegada, a in simular.avisos():
        minutos.setdefault(chegada.replace(second=0, microsecond=0), []).append(datetime.fromisoformat(a["inicio"]))
    recente, limites, fora, t = datetime.min, [datetime.min, datetime.min], 0, simular.COMECO
    while t < simular.FINAL:
        inicios = minutos.get(t, [])
        fora += sum(i.replace(minute=i.minute // 5 * 5, second=0, microsecond=0) + timedelta(minutes=5) <= limites[-2] for i in inicios)
        recente = max([recente, *inicios])
        limites.append(max(limites[-1], recente - timedelta(minutes=30)) if recente > datetime.min else limites[-1])
        t += timedelta(minutes=1)
    gravado = next(csv.DictReader(open(regras.SAIDA / "nacional.csv", encoding="utf-8"), delimiter=";"))
    assert fora == int(gravado["descartados por atraso"])
