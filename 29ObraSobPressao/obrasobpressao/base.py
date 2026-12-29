"""Lê os dados do SINAPI e guarda as premissas hipotéticas da obra, usadas pela planilha e pela conferência."""
import json
from pathlib import Path

DADOS = Path(__file__).parent / "dados"
UF = {"11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO", "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL", "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR", "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF"}
# etapa, parte do material, parte da mão de obra, começo e fim no prazo (hipotéticos)
ETAPAS = [("Canteiro e terreno", 0.02, 0.05, 0.00, 0.10), ("Fundação", 0.08, 0.09, 0.05, 0.25), ("Estrutura", 0.24, 0.20, 0.15, 0.55), ("Paredes", 0.08, 0.12, 0.30, 0.65), ("Cobertura", 0.06, 0.04, 0.50, 0.70),
          ("Instalações elétricas e hidráulicas", 0.15, 0.13, 0.35, 0.90), ("Portas e janelas", 0.11, 0.04, 0.60, 0.90), ("Revestimento e piso", 0.15, 0.19, 0.55, 0.95), ("Pintura", 0.05, 0.10, 0.80, 1.00), ("Louças, metais e limpeza", 0.06, 0.04, 0.85, 1.00)]
PADRAO = {"uf": "RN", "inicio": 202007, "area": 1000, "prazo": 18, "atraso": 4, "reserva": 0.05, "canteiro": 0.10, "projecao": 0.05}
MESES_OBRA = 36
FIM_DADO = 202611


def meses(ini, n):
    a, m = divmod(ini, 100)
    return [(a + (m - 1 + i) // 12) * 100 + (m - 1 + i) % 12 + 1 for i in range(n)]


def custos():
    """{uf: {mes: (material, mão de obra)}} em R$ por m²."""
    r = {x["id"]: {s["localidade"]["id"]: s["serie"] for s in x["resultados"][0]["series"]} for x in json.loads((DADOS / "sinapi.json").read_text(encoding="utf-8"))}
    return {u: {int(m): (float(r["9328"][c][m]), float(r["9329"][c][m])) for m in r["9328"][c]} for c, u in UF.items()}
