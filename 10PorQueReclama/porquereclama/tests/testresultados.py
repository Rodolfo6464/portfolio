import json, os
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_resultados_coerentes():
    r = json.load(open(os.path.join(AQUI, "saida", "resumo.json"), encoding="utf-8"))
    assert r["gru roc auc"] > 0.9 and r["logistica roc auc"] > 0.9
    assert abs(r["gru texto novo roc auc"] - r["gru roc auc"]) < 0.01  # sem ganho por textos repetidos
    assert r["reclamacoes"] < r["comentarios"]
