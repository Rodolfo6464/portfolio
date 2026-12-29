"""Roda a rotina inteira uma vez, sem Airflow. python rodar.py ou python rodar.py 2026-12-28"""
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).parent
dia = sys.argv[1] if len(sys.argv) > 1 else str(date.today())
dbt = shutil.which("dbt") or str(Path(sys.executable).parent / "dbt")
for comando, pasta in (([sys.executable, "pipeline/extrair.py", "--dia", dia], RAIZ), ([sys.executable, "pipeline/carregar.py", "--dia", dia], RAIZ),
                       ([dbt, "build", "--profiles-dir", ".", "--target-path", "alvo", "--vars", f'{{hoje: "{dia}"}}'], RAIZ / "dbt"), ([sys.executable, "pipeline/publicar.py", "--dia", dia], RAIZ)):
    print(">", " ".join(Path(c).name if i == 0 else c for i, c in enumerate(comando)))
    if subprocess.run(comando, cwd=pasta).returncode:
        sys.exit("A rotina parou aqui. O boletim anterior foi mantido.")
