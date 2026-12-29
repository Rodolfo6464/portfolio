"""Rotina diária: baixar, carregar, transformar e testar, publicar. Se um passo falha, os seguintes não rodam e o boletim anterior continua no ar."""
import os
from datetime import datetime, timedelta
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

RAIZ = os.environ.get("ROTINA_RAIZ", str(Path(__file__).resolve().parent.parent))
PYTHON = os.environ.get("ROTINA_PYTHON", "python")   # ambiente com duckdb e dbt
DBT = os.environ.get("ROTINA_DBT", "dbt")


def avisar(contexto):
    ti = contexto["task_instance"]
    with open(Path(RAIZ) / "saida" / "avisos.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%d/%m/%Y %H:%M} falhou: {ti.task_id}\n")


with DAG(
    dag_id="rotinaenergia",
    description="Balanço de energia do Nordeste, todo dia às 8h de Brasília",
    schedule="0 11 * * *",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 3, "retry_delay": timedelta(minutes=10), "retry_exponential_backoff": True, "on_failure_callback": avisar, "cwd": RAIZ, "append_env": True},
    tags=["energia", "ONS"],
) as dag:
    dia = "{{ (dag_run.logical_date or dag_run.run_after).strftime('%Y-%m-%d') }}"
    baixar = BashOperator(task_id="baixar", bash_command=f"{PYTHON} pipeline/extrair.py --dia {dia}")
    carregar = BashOperator(task_id="carregar", bash_command=f"{PYTHON} pipeline/carregar.py --dia {dia}")
    transformar = BashOperator(task_id="transformaretestar", bash_command=f"cd dbt && {DBT} build --profiles-dir . --target-path alvo --vars '{{hoje: \"{dia}\"}}'", retries=0)
    publicar = BashOperator(task_id="publicar", bash_command=f"{PYTHON} pipeline/publicar.py --dia {dia}")
    baixar >> carregar >> transformar >> publicar
