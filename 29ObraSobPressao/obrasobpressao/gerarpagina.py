"""Monta a página AbraAqui.html com a planilha calculada e os números de saida/."""
import csv
import json
from pathlib import Path

from openpyxl import load_workbook

AQUI = Path(__file__).parent
VINHO, ROSA, CINZA = "#7A1F2B", "#C98A93", "#B8C2CC"
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def br(x, c=1):
    return f"{x:,.{c}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def ler(n):
    def num(v):
        try:
            return float(v)
        except ValueError:
            return v
    return [{k: num(v) for k, v in r.items()} for r in csv.DictReader(open(AQUI / "saida" / f"{n}.csv", encoding="utf-8"), delimiter=";")]


def dados():
    p = load_workbook(AQUI / "ObraSobPressao.xlsx", data_only=True)["Painel"]
    pm, rs, an, es, at = (ler(n) for n in ("pormes", "reserva", "ano", "estados", "atraso"))
    R = {int(r["reserva"]): r for r in rs}
    k90, k90a = (next(k for k in R if R[k][c] >= 90) for c in ("no prazo", "atraso de 4 meses"))
    orc, tot = p["B19"].value, p["F8"].value
    causa = [(p.cell(n, 4).value, p.cell(n, 5).value, p.cell(n, 6).value) for n in (5, 6, 7)]
    ab = lambda m: f"{MESES[int(m) % 100 - 1]} {int(m) // 100 % 100}"
    pior = max(pm, key=lambda r: r["meio"])
    zero, quatro = at[0], at[4]
    porat = 100 * (at[12]["estouro"] - at[0]["estouro"]) / 12
    g = [
        {"tipo": "barras", "titulo": f"Uma obra começada no RN em julho de 2020 custaria {br(100 * tot, 0)}% a mais, e {br(100 * causa[0][1] / p['E8'].value, 0)}% desse estouro é material", "sub": f"Prédio hipotético de 1.000 m², orçado em R$ {br(orc / 1e6, 2)} milhão, 18 meses de prazo e 4 de atraso. Em R$ mil.",
         "linhas": [{"rotulo": n, "valor": br(v / 1000, 0), "v": v / 1000, "cor": VINHO if i == 0 else CINZA, "dica": f"<b>{n}</b>R$ {br(v / 1000, 0)} mil<br>{br(100 * f)}% do orçado"} for i, (n, v, f) in enumerate(causa)]},
        {"tipo": "linhas", "titulo": f"O mês de começo decide: de {br(min(r['meio'] for r in pm), 0)}% a {br(pior['meio'], 0)}% de estouro, sem nenhum atraso", "sub": "A mesma obra de 18 meses, no prazo, começando em cada mês. Estado do meio e estado com maior estouro.", "legenda": [["maior", CINZA], ["estado do meio", VINHO]],
         "rotulos": [ab(r["inicio"]) for r in pm], "ymin": 0, "ymax": 25, "passo": 5, "fmt": {"suf": "%"}, "series": [{"cor": CINZA, "v": [r["maior"] for r in pm]}, {"cor": VINHO, "v": [r["meio"] for r in pm]}],
         "dicas": [f"<b>começo em {ab(r['inicio'])}</b>estado do meio: {br(r['meio'])}%<br>maior: {br(r['maior'])}%<br>Rio Grande do Norte: {br(r['rn'])}%" for r in pm]},
        {"tipo": "linhas", "titulo": f"Reserva de 5% basta em {br(R[5]['no prazo'], 0)}% das obras no prazo, e em só {br(R[5]['atraso de 4 meses'], 0)}% das que atrasam 4 meses", "sub": "Parte das obras simuladas em que a reserva cobre o estouro, por tamanho da reserva. 27 estados e todos os meses de começo possíveis.", "legenda": [["no prazo", CINZA], ["4 meses de atraso", VINHO]],
         "rotulos": [f"{k}%" for k in R], "ymin": 0, "ymax": 100, "passo": 25, "fmt": {"suf": "%"}, "series": [{"cor": CINZA, "v": [r["no prazo"] for r in rs]}, {"cor": VINHO, "v": [r["atraso de 4 meses"] for r in rs]}],
         "dicas": [f"<b>reserva de {k}%</b>no prazo: {br(r['no prazo'], 0)}%<br>com atraso: {br(r['atraso de 4 meses'], 0)}%" for k, r in R.items()]},
        {"tipo": "tabela", "titulo": "Em 2020 o vilão foi o material; em 2022 e 2023, a mão de obra", "sub": "Obras de 18 meses no prazo, por ano de começo. Mediana dos 27 estados, em parte do orçado. 2025 só até junho.", "cab": ["Começo", "Estouro", "Do material", "Da mão de obra"], "linhas": [[str(int(r["ano"])), br(r["meio"]) + "%", br(r["material"]) + "%", br(r["mao"]) + "%"] for r in an]},
        {"tipo": "barras", "titulo": f"A mesma obra estouraria {br(100 * es[0]['estouro'], 0)}% na Bahia e {br(100 * es[-1]['estouro'], 0)}% no Amapá", "sub": "Começo em julho de 2020, 4 meses de atraso. Cinco maiores, Rio Grande do Norte e três menores.",
         "linhas": [{"rotulo": r["uf"], "valor": br(100 * r["estouro"]) + "%", "v": 100 * r["estouro"], "cor": VINHO if r["uf"] == "RN" else CINZA, "dica": f"<b>{r['uf']}</b>orçado: R$ {br(r['orcado'] / 1e6, 2)} mi<br>final: R$ {br(r['final'] / 1e6, 2)} mi"} for r in es[:5] + [x for x in es[5:-3] if x["uf"] == "RN"] + es[-3:]]},
    ]
    return {
        "titulo": "Obra sob pressão",
        "resumo": "Planilha que separa o estouro do orçamento de uma obra em três causas: material, mão de obra e atraso. Usa o custo do metro quadrado do IBGE, mês a mês, nos 27 estados.",
        "kpis": [[br(100 * tot, 0) + "%", "de estouro no exemplo: RN, começo em julho de 2020 e 4 meses de atraso"], [f"{k90}%", "de reserva cobriria 9 em cada 10 obras que terminam no prazo"], [f"{k90a}%", "seria a reserva para as que atrasam 4 meses"], [br(porat) + " pt", "é o que cada mês de atraso soma ao estouro no exemplo"]],
        "graficos": g,
        "perguntas": [
            ["O que é real e o que é hipotético?", "Real: o preço do metro quadrado, em material e mão de obra, por estado e mês. Hipotético: a obra, a divisão em dez etapas, o prazo e o gasto de canteiro. As etapas ficam em uma aba, com células amarelas para trocar pelas suas."],
            ["Por que o atraso custa dinheiro?", "Por dois motivos: parte da obra é comprada mais tarde, já mais cara, e o canteiro continua funcionando. No exemplo, os 4 meses custam R$ " + br(quatro["atraso"] / 1000, 0) + " mil."],
            ["Então reserva de 5% é errada?", "Depende da época. Fora de 2020 e 2021, ela resolve a maioria das obras no prazo. O problema é que ninguém sabe antes em que época está, e atraso é comum."],
            ["Dá para usar em uma obra de hoje?", "Sim. Depois de novembro de 2026, os preços seguem a inflação que você escolher no painel. O painel avisa quando usa preço projetado."],
            ["Tem macro?", "Não. São fórmulas comuns, e funciona no Excel a partir de 2010."],
            ["Quais são os limites?", "O preço do IBGE é uma média de projetos residenciais. O projeto não mede erro de quantidade, mudança de projeto nem desperdício, que também estouram orçamento. As simulações de meses vizinhos se parecem, então não são obras independentes."]],
        "passos": [
            ["Buscar o preço", "Custo do metro quadrado do SINAPI, de janeiro de 2017 a novembro de 2026."],
            ["Montar a obra", "Dez etapas com começo, fim e peso em material e em mão de obra."],
            ["Pagar mês a mês", "O que foi feito em cada mês é pago pelo preço daquele mês."],
            ["Separar as causas", "Primeiro a obra no prazo com preço real; depois, o que o atraso acrescenta."],
            ["Repetir em outras épocas", "A planilha refaz a obra para cada mês de começo e para os 27 estados."]],
        "conferencia": [
            ["Planilha contra Python", "iguais nas escolhas gravadas e em outras cinco, recalculadas"], ["Sete testes dentro da planilha", "todos ok, como custo por causa contra soma dos meses"],
            ["Material mais mão de obra contra o total do IBGE", "iguais em todos os estados e meses"], ["Preço parado", "o estouro dá zero, como deve"]],
        "arquivos": [["ObraSobPressao.xlsx", "Painel, etapas, mês a mês, estados, histórico e preços", "Excel"], ["montarplanilha.py", "Monta a planilha", "Python"], ["conferir.py", "Refaz as contas e simula todas as obras", "Python"], ["saida/", "Resultados das simulações", "Excel"], ["tests/", "Testes", "pytest"]],
        "rodar": "Abra <code>ObraSobPressao.xlsx</code> e mude as células amarelas da aba Painel. Para refazer, na pasta obrasobpressao: <code>pip install -r requirements.txt</code>, <code>python montarplanilha.py</code> e <code>python conferir.py</code>; abra e salve a planilha no Excel antes de <code>python gerarpagina.py</code>.",
        "fonte": 'Fonte: IBGE, <a href="https://sidra.ibge.gov.br/tabela/6586">SINAPI, tabela 6586</a>, custo médio do metro quadrado sem desoneração da folha.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
