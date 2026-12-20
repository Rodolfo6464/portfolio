import json, os, shutil, subprocess, sys
import numpy as np
import pytest

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
os.chdir(AQUI)
import modelo as m
import gerarpagina as g


@pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node.js")
def test_simulador_igual_ao_python(tmp_path):
    """O motor em JavaScript da página dá a mesma probabilidade e as mesmas contribuições do modelo em Python."""
    dados, meta, mod, d = g.dados_modelo()
    X = d[d.compra >= "2018-05-01"].sample(300, random_state=3)
    p = mod.predict_proba(X)[:, 1]
    c = mod.shap(X)
    linhas = json.loads(X[m.VARIAVEIS].to_json(orient="records"))
    (tmp_path / "dados.json").write_text(json.dumps(dados))
    (tmp_path / "linhas.json").write_text(json.dumps(linhas))
    js = f"""
const fs=require('fs'); const M=require({json.dumps(os.path.join(AQUI, 'motor.js'))});
const D=JSON.parse(fs.readFileSync({json.dumps(str(tmp_path / 'dados.json'))}));
const L=JSON.parse(fs.readFileSync({json.dumps(str(tmp_path / 'linhas.json'))}));
console.log(JSON.stringify(L.map(x=>{{const r=M.prever(D,x); return [r.p, D.variaveis.map(v=>r.contrib[v])];}})));
"""
    out = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    pj = np.array([o[0] for o in out]); cj = np.array([o[1] for o in out])
    assert np.allclose(pj, p, atol=1e-6)
    assert np.allclose(cj, c[m.VARIAVEIS].values, atol=1e-5)
