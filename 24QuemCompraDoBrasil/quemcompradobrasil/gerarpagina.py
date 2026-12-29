"""Monta a página AbraAqui.html com os números de saida/."""
import csv
import json
from pathlib import Path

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
    esp, est, mes, pot, pro = ler("esperado"), ler("estados"), ler("meses"), ler("potiguar"), ler("potiguarproduto")
    V = {r["medida"]: r["valor"] for r in esp}
    est = [r for r in est if r["UF"] != "ND"]
    rn = next(r for r in est if r["UF"] == "RN")
    m = [r for r in mes if r["mes"] >= "2024"]
    ab = lambda d: f"{MESES[int(d[5:7]) - 1]} {d[2:4]}"
    baixa = min((r for r in m if "2025-08" <= r["mes"] <= "2026-01"), key=lambda r: r["eua"])
    pares = sorted(est, key=lambda r: -r["parte par"])[:10]
    perdas = sorted(est, key=lambda r: -r["milhoes"] * r["parte comprador"])[:8]
    topo = []
    for a in sorted({r["ano"] for r in pot}):
        r = next(x for x in pot if x["ano"] == a)
        topo.append([str(int(a)), r["pais"], br(r["parte"]) + "%", br(r["milhoes"], 0)])
    trocas = sum(a[1] != b[1] for a, b in zip(topo, topo[1:]))
    ouro = next(r for r in pro if r["Pais"] == "Canadá")
    acima = int(V["Estados com um comprador acima de 40%"])
    pi = pares[0]
    g = [
        {"tipo": "barras", "titulo": f"Em {acima} estados, um só país compra mais de 40% do que é exportado", "sub": "Parte da exportação que vai para o maior comprador, de janeiro a novembro de 2026. Os dez mais dependentes e o Rio Grande do Norte.",
         "linhas": [{"rotulo": f"{r['UF']} · {r['maior comprador']}", "valor": br(r["parte comprador"], 0) + "%", "v": r["parte comprador"], "cor": VINHO if r["UF"] == "RN" else CINZA,
                     "dica": f"<b>{r['Estado']}</b>exporta US$ {br(r['milhoes'] / 1000)} bi<br>países que somam 80%: {br(r['80% comprador'], 0)}<br>um ano antes: {r['maior antes']}, {br(r['parte antes'], 0)}%"} for r in est[:10] + [rn]]},
        {"tipo": "barras", "titulo": f"{pi['maior par'].replace(' para ', ' para a ')} é {br(pi['parte par'], 0)}% de tudo o que o {pi['Estado']} exporta", "sub": "Maior combinação de produto e país em cada estado, em parte da exportação. Janeiro a novembro de 2026.",
         "linhas": [{"rotulo": f"{r['UF']} · {r['maior par']}", "valor": br(r["parte par"], 0) + "%", "v": r["parte par"], "cor": VINHO if r is pi else CINZA, "dica": f"<b>{r['Estado']}</b>{r['maior par']}<br>US$ {br(r['parte par'] * r['milhoes'] / 100, 0)} mi"} for r in pares]},
        {"tipo": "linhas", "titulo": f"A venda aos Estados Unidos caiu para US$ {br(baixa['eua'])} bi em {ab(baixa['mes'])} e voltou a US$ {br(max(r['eua'] for r in m if r['mes'] >= '2026-06'))} bi em 2026", "sub": "Exportação do Brasil por mês, em US$ bilhões.",
         "legenda": [["China", CINZA], ["Estados Unidos", VINHO]], "rotulos": [ab(r["mes"]) for r in m], "ymin": 0, "ymax": 14, "passo": 2, "fmt": {}, "series": [{"cor": CINZA, "v": [r["china"] for r in m]}, {"cor": VINHO, "v": [r["eua"] for r in m]}],
         "dicas": [f"<b>{ab(r['mes'])}</b>China: US$ {br(r['china'])} bi<br>Estados Unidos: US$ {br(r['eua'])} bi" for r in m]},
        {"tipo": "tabela", "titulo": f"O maior comprador do Rio Grande do Norte mudou {trocas} vezes desde 2019", "sub": "De janeiro a novembro de cada ano.", "cab": ["Ano", "Maior comprador", "Parte", "US$ milhões"], "linhas": topo},
        {"tipo": "barras", "titulo": f"Se o maior comprador cortasse 20%, o {perdas[0]['Estado']} perderia US$ {br(0.2 * perdas[0]['parte comprador'] * perdas[0]['milhoes'] / 1e5)} bilhões em 11 meses", "sub": "Simulação hipotética, em US$ milhões: ninguém compra no lugar e o preço não muda. No painel, o tamanho do corte é escolhido na tela.",
         "linhas": [{"rotulo": f"{r['UF']} · {r['maior comprador']}", "valor": br(0.2 * r["parte comprador"] * r["milhoes"] / 100, 0), "v": 0.2 * r["parte comprador"] * r["milhoes"] / 100, "cor": VINHO if r is perdas[0] else CINZA,
                     "dica": f"<b>{r['Estado']}</b>{br(0.2 * r['parte comprador'])}% da própria exportação"} for r in perdas]},
    ]
    return {
        "titulo": "Quem compra do Brasil",
        "resumo": "Painel em Power BI que mostra de quais países e produtos cada estado depende para exportar, com uma simulação de corte do maior comprador.",
        "kpis": [["US$ " + br(V["Exportação (US$ mi)"] / 1000, 0) + " bi", f"exportados de janeiro a novembro de 2026, {br(V['Variação (%)'], 0)}% a mais que um ano antes"], [br(V["Parte do maior comprador (%)"], 0) + "%", "foram para a China"],
                 [str(acima), "estados com mais de 40% nas mãos de um só país"], [br(rn["parte comprador"], 0) + "%", f"do que o RN exporta vai para o {rn['maior comprador']}"]],
        "graficos": g,
        "perguntas": [
            ["O RN vende mesmo para o Panamá?", "O país é o destino declarado no embarque. O que vai para lá é petróleo e combustível, e o Panamá é um ponto de passagem e armazenagem. O consumidor final pode ser outro, e a base não mostra."],
            ["O que mais mudou no RN?", f"O ouro. A venda de ouro e pedras para o Canadá chegou a US$ {br(ouro['milhoes'], 0)} milhões em 2026, e o Canadá virou o segundo comprador. As frutas seguem para Países Baixos, Reino Unido e Espanha."],
            ["A queda para os Estados Unidos foi a tarifa?", "Os meses coincidem com a sobretaxa de agosto de 2025, mas o painel só mostra o valor. Provar a causa exige separar produtos taxados e isentos, e isso não foi feito aqui."],
            ["Depender de um país é ruim?", "É um risco, não um defeito. Soja para a China é bom negócio, mas uma mudança de regra lá atinge o Piauí muito mais que Santa Catarina, onde o maior comprador leva 10%."],
            ["Como o índice de concentração funciona?", "Soma o quadrado da parte de cada comprador. Perto de zero, as vendas são pulverizadas; 10.000 é um comprador só. O Brasil está em " + br(V["Índice de concentração"], 0) + "."],
            ["Por que não usou o arquivo completo?", "O certificado de segurança do servidor de arquivos estava vencido em dezembro de 2026. Usei a API oficial do mesmo ministério, que tem os mesmos totais."],
            ["Quais são os limites?", "Valor em dólar mistura preço e quantidade. O estado é o de origem do produto. A parte sem estado declarado fica no total, mas fora do ranking. Produto só existe por ano, porque a API não entrega esse detalhe por mês."]],
        "passos": [
            ["Buscar na API", "Exportação por estado, país e capítulo, de 2019 a novembro de 2026."],
            ["Montar a estrela", "Duas tabelas de fatos, uma mensal e outra por produto, que dividem estado, país e calendário."],
            ["Escrever as medidas", "Treze medidas em DAX, como o maior comprador, o índice de concentração e quantos países somam 80%."],
            ["Simular", "Um parâmetro na tela escolhe o corte, e as medidas refazem a perda de cada estado."],
            ["Conferir fora do Power BI", "Python calcula os mesmos números, e a tabela para comparar vem na pasta saida."]],
        "conferencia": [
            ["Soma dos estados e países contra o total da API", "igual nos 95 meses"], ["Tabela por produto contra a mensal", "mesmo total em cada ano, com diferença menor que 0,01%"],
            ["Data dos dados", "o Comex Stat informa atualização até novembro de 2026"], ["Referências do painel", "um teste confere se todo campo usado existe no modelo"]],
        "arquivos": [["painel/QuemCompraDoBrasil.pbip", "O painel, com três páginas", "Power BI Desktop"], ["dados/", "As tabelas que o painel lê", "Power BI"], ["baixar.py e preparar.py", "Buscam na API e montam as tabelas", "Python"], ["esperado.py", "Refaz os números das medidas", "Python"], ["saida/esperado.csv", "Números para comparar com o painel", "Excel"]],
        "rodar": "Extraia o projeto em <code>C:\\ProjetosNovos</code> (não abra de dentro do zip), abra <code>painel/QuemCompraDoBrasil.pbip</code> no Power BI Desktop e clique em Atualizar. Se preferir outra pasta, mude o parâmetro Pasta, com a barra no final.",
        "fonte": 'Fonte: Ministério do Desenvolvimento, Indústria, Comércio e Serviços, <a href="https://comexstat.mdic.gov.br/">Comex Stat</a>, consulta em dezembro de 2026.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
