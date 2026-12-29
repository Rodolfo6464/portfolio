"""Cria e executa ventojogadofora.ipynb."""
from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient

AQUI = Path(__file__).parent
T, C = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
nb = nbf.v4.new_notebook(cells=[
    T("# O vento jogado fora\nQuanta energia cada usina eólica do RN deixou de gerar por ordem do operador, e por quê."),
    C("import polars as pl\nimport analise, prever\nd, h, m = (analise.ler(n) for n in ('diario', 'horario', 'motivo'))\nd.shape"),
    T("## Quanto se perdeu por ano (TWh)\n2021 começa em outubro e 2026 vai até 27 de dezembro."), C("analise.por_ano(d)"),
    T("## Quais usinas perdem mais"), C("analise.por_usina(d, 2026).head(10)"), C("analise.por_usina(d, 2026).tail(10)"),
    T("## A que horas"), C("analise.por_hora(h, 2026).sort('perda', descending=True).head(8)"),
    T("## Por quê"), C("analise.por_motivo(m, 2026)"),
    T("## Dá para prever o corte de amanhã?\nCada mês de 2026 é previsto por um modelo treinado só com os dias anteriores ao mês."),
    C("t, modelo = prever.testar(prever.base(), 2026)\nprever.placar(t)"),
    T("O modelo reduz pouco o erro da regra mais simples, que é repetir o dia anterior, e ainda prevê menos corte do que o real. O corte depende do vento e do consumo do dia seguinte, e essas previsões não estão na base do ONS."),
])
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(AQUI)}}).execute()
nbf.write(nb, AQUI / "ventojogadofora.ipynb")
