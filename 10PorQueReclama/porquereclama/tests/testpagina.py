import json, os, shutil, subprocess, sys
import numpy as np
import pytest

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
os.chdir(AQUI)
import dados as D
import gerarpagina as g


@pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node.js")
def test_pagina_igual_ao_pytorch(tmp_path):
    """Em 300 comentários de teste, a página dá a mesma probabilidade, a mesma atenção e os mesmos motivos."""
    dm = g.demo()
    dados = g.exportar(dm)
    d = D.montar()
    textos = d[d.periodo == "teste"].sample(300, random_state=5).texto.tolist() + ["", "!!!", "ótimo produto 😀"]
    py = []
    for t in textos:
        p, a = g.prever_gru(dm, t)
        mo = g.prever_motivos(dm, t)
        py.append((p, a.tolist(), [mo[m]["sim"] for m in mo], [mo[m]["p"] for m in mo]))
    (tmp_path / "d.json").write_text(json.dumps(dados)); (tmp_path / "t.json").write_text(json.dumps(textos))
    js = f"""
global.atob = s => Buffer.from(s, 'base64').toString('binary');
const fs=require('fs'); const M=require({json.dumps(os.path.join(AQUI, 'motor.js'))});
const D=JSON.parse(fs.readFileSync({json.dumps(str(tmp_path / 'd.json'))})); const T=JSON.parse(fs.readFileSync({json.dumps(str(tmp_path / 't.json'))}));
const m=M.montar(D);
console.log(JSON.stringify(T.map(t=>{{const r=M.gru(m,t); const mo=M.motivos(m,t); return [r.p, r.atencao, mo.map(x=>x.sim), mo.map(x=>x.p)];}})));
"""
    out = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    for (pp, pa, ps, pm), (jp, ja, js_, jm) in zip(py, out):
        assert abs(pp - jp) < 1e-5
        assert np.allclose(pa, ja, atol=1e-5)
        assert ps == js_
        assert np.allclose(pm, jm, atol=1e-6)
