"""Liga cada fornecedor das notas fiscais ao cadastro de pagamentos, só por nome e cidade, e mede o acerto com o gabarito.

Cinco métodos: nome igual, nome limpo, semelhança de texto, palavras com peso e modelo probabilístico (Splink).
Cada corte é escolhido na metade "ajuste" das empresas; o placar sai da metade "teste".
"""
import re
import unicodedata
from collections import Counter
from math import log
from pathlib import Path

import duckdb
import pandas as pd
import splink.comparison_level_library as cll
import splink.comparison_library as cl
from splink import Linker, SettingsCreator, block_on
from splink.backends.duckdb import DuckDBAPI

AQUI = Path(__file__).parent
TIPO = {"LTDA", "LIMITADA", "ME", "EPP", "EIRELI", "SA", "CIA", "COMPANHIA", "MEI", "EM", "RECUPERACAO", "JUDICIAL", "SS", "LT", "LTD"}
LIGA = {"DE", "DA", "DO", "DAS", "DOS", "E", "PARA", "EM", "A", "O"}
INTEIRO = {"COM": "COMERCIO", "IND": "INDUSTRIA", "INDL": "INDUSTRIAL", "INDUST": "INDUSTRIA", "SERV": "SERVICOS", "SERVICO": "SERVICOS", "DIST": "DISTRIBUIDORA", "DISTRIB": "DISTRIBUIDORA", "IMP": "IMPORTACAO", "IMPORT": "IMPORTACAO", "EXP": "EXPORTACAO", "EXPORT": "EXPORTACAO",
           "PROD": "PRODUTOS", "HOSP": "HOSPITALARES", "HOSPITALAR": "HOSPITALARES", "MED": "MEDICOS", "EQUIP": "EQUIPAMENTOS", "EQUIPTOS": "EQUIPAMENTOS", "EQP": "EQUIPAMENTOS", "MAT": "MATERIAIS", "MATERIAL": "MATERIAIS", "CONST": "CONSTRUCAO", "CONSTR": "CONSTRUCAO",
           "REPRES": "REPRESENTACOES", "REPR": "REPRESENTACOES", "REP": "REPRESENTACOES", "TRANSP": "TRANSPORTES", "INFORM": "INFORMATICA", "LAB": "LABORATORIO", "COOP": "COOPERATIVA", "ASSOC": "ASSOCIACAO", "FARM": "FARMACEUTICA", "ALIM": "ALIMENTOS", "MANUT": "MANUTENCAO", "ELETR": "ELETRICOS"}


def limpar(nome):
    t = unicodedata.normalize("NFD", nome.upper()).encode("ascii", "ignore").decode()
    t = re.sub(r"\bS\s*[/.]\s*A\b\.?", " SA ", t)
    t = re.sub(r"[^A-Z0-9 ]", " ", re.sub(r"(?<=\b[A-Z0-9])\.(?=[A-Z0-9]\b)", "", t))
    p = [INTEIRO.get(x, x) for x in t.split()]
    p = [x for x in p if x not in TIPO and x not in LIGA]
    junta, solto = [], ""  # "A B C TECIDOS" vira "ABC TECIDOS"
    for x in p:
        if len(x) == 1:
            solto += x
        else:
            junta += ([solto] if solto else []) + [x]
            solto = ""
    return " ".join(junta + ([solto] if solto else []))


def cidade(x):
    t = unicodedata.normalize("NFD", str(x).upper()).encode("ascii", "ignore").decode()
    return None if "SEM INFORMACAO" in t or t == "NAN" else re.sub(r"[^A-Z]", "", t)


def carregar():
    a = pd.read_csv(AQUI / "dados" / "notas.csv", sep=";", keep_default_na=False)
    b = pd.read_csv(AQUI / "dados" / "cadastro.csv", sep=";", keep_default_na=False)
    g = pd.read_csv(AQUI / "dados" / "gabarito.csv", sep=";").set_index("id")["empresa"]
    for t in (a, b):
        t["limpo"] = t["nome"].map(limpar)
        t["cidade"] = t["municipio"].map(cidade)
        t["uf"] = t["uf"].where(t["uf"].str.fullmatch("[A-Z]{2}"), None)
    freq = Counter(p for t in (a, b) for n in t["limpo"] for p in set(n.split()))
    for t in (a, b):
        t["raro"] = t["limpo"].map(lambda n: min((p for p in n.split() if len(p) > 2), key=lambda p: (freq[p], p), default=None))
        t["raro2"] = t["limpo"].map(lambda n: " ".join(sorted(sorted((p for p in set(n.split()) if len(p) > 2), key=lambda p: (freq[p], p))[:2])) or None)
        t["inicio"] = t["limpo"].str.replace(" ", "").str[:10]
        t["limpo"] = t["limpo"].where(t["limpo"] != "", None)
        t["empresa"] = t["id"].map(g)
    return a, b


def palavras(par, a, b):
    """Semelhança em que palavra rara pesa mais: "Publitek" vale muito, "comércio" quase nada."""
    nomes = pd.concat([a.set_index("id")["limpo"], b.set_index("id")["limpo"]]).fillna("").map(lambda n: frozenset(n.split()))
    freq = Counter(p for n in nomes for p in n)
    peso = {p: log(len(nomes) / f) ** 2 for p, f in freq.items()}
    norma = {i: sum(peso[p] for p in n) for i, n in nomes.items()}
    nomes = nomes.to_dict()
    lugar = pd.Series(0.0, index=par.index).mask(par["uf"], 0.05).mask(par["cidade"], 0.1)
    return pd.Series([sum(peso[p] for p in nomes[n] & nomes[c]) / (norma[n] * norma[c]) ** 0.5 if norma[n] and norma[c] else 0.0 for n, c in zip(par["n"], par["c"])], index=par.index) + lugar


def candidatos(a, b):
    con = duckdb.connect()
    con.register("a", a)
    con.register("b", b)
    bloco = "a.raro = b.raro or a.inicio = b.inicio or a.raro2 = b.raro2"
    q = " union ".join(f"select a.id as n, b.id as c from a join b on {r}" for r in bloco.split(" or "))
    con.execute(f"create table par as {q}")
    return con, con.execute("""select n, c, a.nome = b.nome as igual, a.limpo = b.limpo as limpo, jaro_winkler_similarity(a.limpo, b.limpo) + case when a.cidade = b.cidade then 0.02 when a.uf = b.uf then 0.01 else 0 end as texto, coalesce(a.cidade = b.cidade, false) as cidade, coalesce(a.uf = b.uf, false) as uf
        from par join a on a.id = n join b on b.id = c""").df()


def modelo(a, b):
    api = DuckDBAPI()
    cols = ["id", "limpo", "raro", "raro2", "inicio", "cidade", "uf"]
    pre = [api.register(t[cols], table_name=n) for t, n in ((a, "notas"), (b, "cadastro"))]
    conf = SettingsCreator(link_type="link_only", unique_id_column_name="id",
        comparisons=[cl.JaroWinklerAtThresholds("limpo", [0.97, 0.94, 0.9, 0.85]).configure(term_frequency_adjustments=True),
                     # a cidade define o estado; por isso um só critério de lugar, e não dois que se repetem
                     cl.CustomComparison(output_column_name="lugar", comparison_levels=[cll.NullLevel("uf"), cll.ExactMatchLevel("cidade", term_frequency_adjustments=True), cll.ExactMatchLevel("uf"), cll.ElseLevel()])],
        blocking_rules_to_generate_predictions=[block_on("raro"), block_on("inicio"), block_on("raro2")])
    l = Linker(pre, conf, log_level=40)
    l.training.estimate_probability_two_random_records_match([block_on("limpo", "uf")], recall=0.7)
    l.training.estimate_u_using_random_sampling(max_pairs=5e6, seed=7)
    l.training.estimate_parameters_using_expectation_maximisation(block_on("cidade"), record_sample_proportion=1.0)
    l.training.estimate_parameters_using_expectation_maximisation(block_on("limpo"), record_sample_proportion=1.0)
    p = l.inference.predict(threshold_match_weight=-25).as_pandas_dataframe()
    troca = p["id_l"].str.startswith("C")
    return pd.DataFrame({"n": p["id_l"].where(~troca, p["id_r"]), "c": p["id_r"].where(~troca, p["id_l"]), "peso": p["match_weight"].round(6)}), l


def melhor(p, nota):
    """Um candidato por fornecedor: o de maior nota; no empate, o primeiro número do cadastro."""
    return p.sort_values(["n", nota, "c"], ascending=[True, False, True]).drop_duplicates("n")[["n", "c", nota]].rename(columns={nota: "nota"})


def medir(m, a, b, corte):
    ea, eb = a.set_index("id")["empresa"], b.set_index("id")["empresa"]
    m = m[(m["nota"] >= corte) & m["n"].isin(ea.index)]
    certo = m["n"].map(ea).to_numpy() == m["c"].map(eb).to_numpy()
    tem = a["empresa"].isin(set(b["empresa"]))
    valor = a.set_index("id")["valor"]
    v, p, r = int(certo.sum()), certo.mean() if len(m) else 0, certo.sum() / tem.sum()
    return {"ligados": len(m), "certos": v, "errados": len(m) - v, "existentes": int(tem.sum()), "precisao (%)": 100 * p, "alcance (%)": 100 * r, "F1 (%)": 200 * p * r / (p + r) if p + r else 0, "valor ligado certo (%)": 100 * m[certo]["n"].map(valor).sum() / a[tem]["valor"].sum()}


def tudo():
    a, b = carregar()
    con, par = candidatos(a, b)
    par["palavras"] = palavras(par, a, b).round(6)
    spl, l = modelo(a, b)
    metade = a["empresa"] % 2 == 0
    aj, te = a[metade], a[~metade]
    notas = {"Nome igual": melhor(par[par["igual"]].assign(k=1.0), "k"), "Nome limpo": melhor(par[par["limpo"]].assign(k=1.0), "k"), "Semelhança de texto": melhor(par, "texto"), "Palavras com peso": melhor(par, "palavras"), "Modelo probabilístico": melhor(spl, "peso")}
    placar, curva = [], []
    for nome, m in notas.items():
        cortes = [1.0] if nome.startswith("Nome") else ([x / 200 for x in range(170, 205)] if "texto" in nome else [x / 50 for x in range(20, 56)] if "Palavras" in nome else [x / 2 for x in range(-50, 61)])
        res = [(c, medir(m, aj, b, c)) for c in cortes]
        corte = max(res, key=lambda x: (x[1]["F1 (%)"], x[0]))[0]
        placar.append({"metodo": nome, "corte": corte, **medir(m, te, b, corte)})
        if len(cortes) > 1:
            curva += [{"metodo": nome, "corte": c, **medir(m, te, b, c)} for c in cortes]
    bl = par.merge(a[["id", "empresa"]], left_on="n", right_on="id").merge(b[["id", "empresa"]], left_on="c", right_on="id")
    achavel = bl[bl["empresa_x"] == bl["empresa_y"]]["n"].nunique()
    resumo = {"fornecedores nas notas": len(a), "nomes no cadastro": len(b), "comparacoes possiveis": len(a) * len(b), "comparacoes feitas": len(par), "fornecedores nas duas": int(a["empresa"].isin(set(b["empresa"])).sum()), "alcancaveis pelos blocos": achavel}
    corte = placar[-1]["corte"]
    fim = notas["Modelo probabilístico"].merge(a[["id", "nome", "municipio", "uf", "empresa", "limpo"]], left_on="n", right_on="id").merge(b[["id", "nome", "municipio", "empresa", "limpo"]], left_on="c", right_on="id", suffixes=(" na nota", " no cadastro"))
    fim["certo"] = fim["empresa na nota"] == fim["empresa no cadastro"]
    fim = fim[(fim["empresa na nota"] % 2 == 1)]
    fim["ligado"] = fim["nota"] >= corte
    fim = fim[["n", "c", "nome na nota", "municipio na nota", "uf", "nome no cadastro", "municipio no cadastro", "nota", "ligado", "certo"]].sort_values("n")
    pesos = [{"comparacao": c["output_column_name"] if "output_column_name" in c else c.get("comparison_description", ""), "nivel": v["label_for_charts"], "m": v.get("m_probability"), "u": v.get("u_probability")} for c in l.misc.save_model_to_json()["comparisons"] for v in c["comparison_levels"] if not v.get("is_null_level")]
    return {"placar": pd.DataFrame(placar), "curva": pd.DataFrame(curva), "resumo": pd.DataFrame(resumo.items(), columns=["medida", "valor"]), "ligacoes": fim, "pesos": pd.DataFrame(pesos)}


if __name__ == "__main__":
    for nome, t in tudo().items():
        t.to_csv(AQUI / "saida" / f"{nome}.csv", sep=";", index=False, float_format="%.4f")
        if nome != "ligacoes":
            print(nome, t.to_string(), sep="\n")
