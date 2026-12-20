import json, os
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_ranker_supera_as_alternativas():
    r = json.load(open(os.path.join(AQUI, "saida", "resumo.json"), encoding="utf-8"))
    assert r["ranker acerto 1"] > r["regras acerto 1"] > r["bm25 acerto 1"]
    assert r["ranker recall 5"] >= r["regras recall 5"]
