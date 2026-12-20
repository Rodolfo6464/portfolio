import json, os, shutil, subprocess, sys
import numpy as np
import pandas as pd
import pytest

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
os.chdir(AQUI)
import busca as B
import gerarpagina as g
import perguntas as P


@pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node.js")
def test_pagina_responde_igual_ao_python(tmp_path):
    """Para 120 perguntas, o motor em JavaScript devolve os mesmos 10 trechos, a mesma abertura e as mesmas frases."""
    bus = g.demo()
    dados = g.exportar(bus)
    qs = P.gerar(bus.rel, set(bus.cnpjs), P.AVALIACAO, 100, 7, "avaliacao").pergunta.tolist()
    qs += P.gerar(bus.rel, set(bus.cnpjs), P.TREINO, 14, 8, "treino").pergunta.tolist()
    qs += ["Quem auditou a Natura em 2024?", "Quais os principais assuntos de auditoria da Petrobras em 2025?",
           "A Americanas tem incerteza sobre continuidade operacional em 2023?", "Como foi a opinião do auditor sobre a Oi em 2022?",
           "O auditor destacou alguma ênfase na Light em 2024?", "Quem auditou a Vale?"]
    py = []
    for q in qs:
        r = B.responder(bus, q, k=10)
        py.append([[t["id"] for t in r["trechos"]], r["abertura"], r["frases"]])
    (tmp_path / "d.json").write_text(json.dumps(dados))
    (tmp_path / "q.json").write_text(json.dumps(qs))
    js = f"""
const fs=require('fs'); const M=require({json.dumps(os.path.join(AQUI, 'motor.js'))});
const D=JSON.parse(fs.readFileSync({json.dumps(str(tmp_path / 'd.json'))})); const Q=JSON.parse(fs.readFileSync({json.dumps(str(tmp_path / 'q.json'))}));
const m=M.montar(D);
console.log(JSON.stringify(Q.map(q=>{{const r=M.responder(m,q,10); return [r.trechos.map(t=>t.id), r.abertura, r.frases];}})));
"""
    out = json.loads(subprocess.run(["node", "--max-old-space-size=4096", "-e", js], capture_output=True, text=True, check=True).stdout)
    difs = [(q, a, b) for q, a, b in zip(qs, py, out) if a != b]
    assert not difs, difs[:3]
