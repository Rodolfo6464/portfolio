"""Simula, numa pasta temporária, o que costuma dar errado numa rotina diária."""
import importlib
import json
import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import duckdb
import pytest

RAIZ = Path(__file__).parent.parent
DBT = shutil.which("dbt") or str(Path(sys.executable).parent / "dbt")
HOJE = date(2026, 12, 29)


@pytest.fixture()
def rotina(tmp_path, monkeypatch):
    monkeypatch.setenv("ROTINA_RAIZ", str(tmp_path))
    monkeypatch.setenv("ROTINA_BANCO", str(tmp_path / "dados" / "energia.duckdb"))
    monkeypatch.syspath_prepend(str(RAIZ / "pipeline"))
    # os testes valem para qualquer dia: usam uma cópia dos dados que para em 26/12/2026, mesmo que a rotina já tenha baixado dias novos
    recebido = tmp_path / "dados" / "recebido"
    recebido.mkdir(parents=True)
    for arq in (RAIZ / "dados" / "recebido").glob("balanco202[56].parquet"):
        duckdb.execute(f"copy (select * from '{arq.as_posix()}' where din_instante::date <= '2026-12-26') to '{(recebido / arq.name).as_posix()}' (format parquet)")
    shutil.copytree(RAIZ / "dbt", tmp_path / "dbt", ignore=shutil.ignore_patterns("alvo", "logs"))
    for m in ("comum", "carregar", "publicar"):
        sys.modules.pop(m, None)
    c, p = importlib.import_module("carregar"), importlib.import_module("publicar")

    class R:
        pasta, banco = tmp_path, tmp_path / "dados" / "energia.duckdb"
        carregar = staticmethod(lambda: c.carregar(HOJE))

        @staticmethod
        def transformar(hoje=HOJE):
            return subprocess.run([DBT, "build", "--profiles-dir", ".", "--target-path", "alvo", "--vars", f'{{hoje: "{hoje}"}}'], cwd=tmp_path / "dbt", capture_output=True, env=os.environ).returncode

        @staticmethod
        def rodar(hoje=HOJE):
            c.carregar(hoje)
            if R.transformar(hoje) == 0:
                return p.publicar(hoje)

        @staticmethod
        def ler(sql):
            con = duckdb.connect(str(R.banco), read_only=True)
            r = con.execute(sql).fetchall()
            con.close()
            return r

        @staticmethod
        def mudar(troca, onde):
            arq = tmp_path / "dados" / "recebido" / "balanco2026.parquet"
            novo = arq.with_suffix(".novo")
            duckdb.execute(f"copy (select * replace ({troca} as val_gereolica) from '{arq}' where {onde}) to '{novo}' (format parquet)")
            novo.replace(arq)
    return R


def test_rodar_duas_vezes_nao_duplica(rotina):
    novos, _ = rotina.carregar()
    linhas = rotina.ler("select count(*) from bruto.balanco")[0][0]
    assert novos == 725 and linhas == 725 * 24 * 5
    assert rotina.carregar() == (0, 0)
    assert rotina.ler("select count(*) from bruto.balanco")[0][0] == linhas


def test_correcao_do_ons_troca_so_o_dia_corrigido(rotina):
    rotina.carregar()
    antes = rotina.ler("select sum(eolica) from bruto.balanco where dia <> '2026-06-10'")
    rotina.mudar("case when din_instante::date = '2026-06-10' then val_gereolica + 1 else val_gereolica end", "true")
    assert rotina.carregar() == (0, 1)
    assert rotina.ler("select max(versao) from bruto.cargas where dia = '2026-06-10'") == [(2,)]
    assert rotina.ler("select count(*) from bruto.balanco") == [(725 * 24 * 5,)]
    assert rotina.ler("select sum(eolica) from bruto.balanco where dia <> '2026-06-10'") == antes


def test_dia_com_vento_faltando_vai_para_quarentena(rotina):
    """Some com o vento do último dia: o boletim tem de mostrar o dia anterior, não uma queda falsa."""
    rotina.mudar("case when din_instante::date = '2026-12-26' then 0 else val_gereolica end", "true")
    b = rotina.rodar()
    assert b["dia"] == "2026-12-25"
    assert rotina.ler("select situacao from analise.qualidade where dia = '2026-12-26'") == [("não fecha",)]


def test_dia_faltando_para_a_rotina_e_mantem_o_boletim(rotina):
    assert rotina.rodar()["dia"] == "2026-12-26"
    boletim = (rotina.pasta / "saida" / "boletim.json").read_text(encoding="utf-8")
    con = duckdb.connect(str(rotina.banco))
    con.execute("delete from bruto.balanco where dia = '2026-10-05'")
    con.close()
    assert rotina.transformar() != 0
    assert (rotina.pasta / "saida" / "boletim.json").read_text(encoding="utf-8") == boletim


def test_dado_velho_para_a_rotina(rotina):
    assert rotina.rodar(date(2027, 1, 20)) is None
    assert not (rotina.pasta / "saida" / "boletim.json").exists()


def test_codigo_com_espacos_nao_perde_2026(rotina):
    rotina.carregar()
    rotina.transformar()
    sem_limpar = rotina.ler("select count(distinct dia) from bruto.balanco where subsistema = 'NE'")[0][0]
    limpo = rotina.ler("select count(distinct dia) from analise.horario where subsistema = 'NE'")[0][0]
    assert (sem_limpar, limpo) == (365, 725)


def test_boletim_refeito_na_mao(rotina):
    b = rotina.rodar()
    pasta = (rotina.pasta / "dados" / "recebido").as_posix()
    dias = ", ".join(f"date '2026-12-26' - {7 * k}" for k in range(1, 5))
    vento, media = duckdb.execute(f"""select sum(val_gereolica) filter (din_instante::date = '2026-12-26') / 1000,
        sum(val_gereolica) filter (din_instante::date in ({dias})) / 4000 from '{pasta}/balanco2026.parquet' where id_subsistema like 'NE%'""").fetchone()
    f = next(x for x in b["fontes"] if x["fonte"] == "vento")
    assert abs(f["GWh"] - vento) < 0.06 and abs(f["media"] - media) < 0.06


def test_boletim_publicado_e_json_valido():
    b = json.loads((RAIZ / "saida" / "boletim.json").read_text(encoding="utf-8"))
    assert len(b["fontes"]) == 6 and b["resumo"].startswith("Em ")


def test_dag_tem_os_quatro_passos_em_ordem():
    pytest.importorskip("airflow.sdk")
    sys.path.insert(0, str(RAIZ / "dags"))
    dag = importlib.import_module("rotinaenergia").dag
    assert [t.task_id for t in dag.topological_sort()] == ["baixar", "carregar", "transformaretestar", "publicar"]
