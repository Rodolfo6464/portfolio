"""Monta a página AbraAqui.html com os números de saida/."""
import csv
import json
from pathlib import Path

AQUI = Path(__file__).parent
VINHO, ROSA, CINZA = "#7A1F2B", "#C98A93", "#B8C2CC"
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
RURAL = ("Rural a taxa de mercado", "Rural a taxa regulada")


def br(x, c=1):
    return f"{x:,.{c}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def ler(n):
    def num(v):
        try:
            return float(v)
        except ValueError:
            return v
    return [{k: num(v) for k, v in r.items()} for r in csv.DictReader(open(AQUI / "saida" / f"{n}.csv", encoding="utf-8"), delimiter=";")]


def ab(m):
    a, b = m.split("-")[:2]
    return f"{MESES[int(b) - 1]} {a[2:]}"


def dados():
    dec, vir, ant, est, his, con = (ler(n) for n in ("decomposicao", "virada", "antecedencia", "estado", "historico", "conferencia"))
    H = {(r["nome"], r["mes"]): r for r in his}
    fim = max(r["mes"] for r in his)
    ini = f"{int(fim[:4]) - 2}{fim[4:]}"
    taxa = lambda n, m=fim: H[n, m]["taxa"]
    d24 = {}
    for r in dec:
        if r["meses"] == 24:
            g = d24.setdefault("Crédito rural" if r["nome"] in RURAL else r["nome"], {"efeito": 0, "atraso": 0, "peso": 0})
            g["efeito"] += r["efeito taxa"] + r["efeito peso"]
            g["atraso"] += r["atraso a mais (R$ mi)"] / 1000
            g["peso"] += r["peso (%)"]
    total = next(r["variacao geral"] for r in dec if r["meses"] == 24)
    ordem = sorted(d24.items(), key=lambda x: -x[1]["efeito"])
    resto = {k: sum(v[k] for _, v in ordem[7:]) for k in ("efeito", "atraso", "peso")}
    barras = ordem[:7] + [("Outras dez modalidades" if len(ordem) - 7 == 10 else f"Outras {len(ordem) - 7} modalidades", resto)]
    rural = d24["Crédito rural"]
    meses = sorted(r["mes"] for r in his if r["nome"] == "Pessoas" and r["mes"] >= "2011-03")
    serie = lambda n: [taxa(n, m) for m in meses]
    linhas = [("Rural a taxa de mercado", VINHO), ("Pessoal sem consignação", ROSA), ("Cartão de crédito", CINZA)]
    rn = next(r for r in est if r["uf"] == "RN")
    mostra = est[:8] + [rn] + est[-4:]
    rec = [r["uf"] for r in est if r["mes do recorde"] == r["mes"]]
    A = {(r["periodo"], r["nome"]): r for r in ant}
    k = lambda r: "junto" if not r["meses de antecedencia"] else f"{br(abs(r['meses de antecedencia']), 0)} {'mês' if abs(r['meses de antecedencia']) == 1 else 'meses'} {'antes' if r['meses de antecedencia'] > 0 else 'depois'}"
    nomes = ["Cartão de crédito", "Pessoal sem consignação", "Veículos", "Cheque especial", "Outros bens", "Rural a taxa de mercado"]
    atraso = lambda m: H["Pessoas", m]["saldo"] * taxa("Pessoas", m) / 1e5
    g = [
        {"tipo": "barras", "titulo": f"O crédito rural explica {br(100 * rural['efeito'] / total, 0)}% da piora, com só {br(rural['peso'], 0)}% da carteira",
         "sub": f"Pontos que cada modalidade somou à inadimplência das pessoas, de {br(taxa('Pessoas', ini), 2)}% em {ab(ini)} para {br(taxa('Pessoas'), 2)}% em {ab(fim)}.",
         "linhas": [{"rotulo": n, "valor": br(r["efeito"], 2), "v": max(r["efeito"], 0), "cor": VINHO if n == "Crédito rural" else CINZA,
                     "dica": f"<b>{n}</b>{br(r['efeito'], 2)} ponto<br>peso na carteira: {br(r['peso'])}%<br>atraso a mais: R$ {br(r['atraso'])} bi"} for n, r in barras]},
        {"tipo": "linhas", "titulo": f"O rural a taxa de mercado saiu de {br(vir_de(vir, 'Rural a taxa de mercado')['taxa no fundo'])}% em 2022 para {br(taxa('Rural a taxa de mercado'))}% e passou o cartão",
         "sub": "Parte do saldo com atraso acima de 90 dias, pessoas, por mês.", "legenda": linhas, "rotulos": [ab(m) for m in meses], "ymin": 0, "ymax": 20, "passo": 5, "fmt": {"suf": "%"},
         "series": [{"cor": c, "v": serie(n)} for n, c in linhas], "dicas": [f"<b>{ab(m)}</b>" + "<br>".join(f"{n}: {br(taxa(n, m), 2)}%" for n, _ in linhas) for m in meses]},
        {"tipo": "barras", "titulo": f"Tocantins e Maranhão passam de 10%; o Rio Grande do Norte está em {br(rn['taxa'])}%",
         "sub": f"Inadimplência das pessoas em {ab(rn['mes'])}: os oito maiores, o RN e os quatro menores.",
         "linhas": [{"rotulo": r["uf"], "valor": br(r["taxa"]) + "%", "v": r["taxa"], "cor": VINHO if r["uf"] == "RN" else CINZA,
                     "dica": f"<b>{r['uf']}</b>{br(r['posicao'], 0)}º lugar<br>em 12 meses: +{br(r['em 12 meses'], 2)} ponto<br>em atraso: R$ {br(r['atraso (R$ bi)'])} bi"} for r in mostra]},
        {"tipo": "tabela", "titulo": "Veículos, cartão e cheque especial viraram em 2021; o rural, em 2022; o consignado do INSS, só em 2025", "sub": "Mês do ponto mais baixo nos últimos cinco anos, pela média de três meses.",
         "cab": ["Modalidade", "Ponto mais baixo", "Taxa lá", "Taxa agora", "Vezes"], "linhas": [[r["nome"], ab(r["fundo"]), br(r["taxa no fundo"], 2) + "%", br(r["taxa agora"], 2) + "%", br(r["vezes"])] for r in vir if r["nome"] not in ("Arrendamento", "Desconto de cheques", "Demais direcionados", "BNDES")]},
        {"tipo": "tabela", "titulo": "Nenhuma modalidade serviu de aviso antecipado nos dois períodos", "sub": "Quando a variação em 12 meses de cada uma mais combina com a do resto da carteira. Entre parênteses, a correlação.",
         "cab": ["Modalidade", "2012 a meados de 2019", "Desde meados de 2019"], "linhas": [[n] + [f"{k(A[p, n])} ({br(A[p, n]['correlacao'], 2)})" for p in ("primeira metade", "segunda metade")] for n in nomes]},
    ]
    return {
        "titulo": "Crédito em 15 anos",
        "resumo": "Onde e em que tipo de crédito a inadimplência das pessoas piora. Uso, em PostgreSQL, 242 séries mensais do Banco Central, refeitas a partir das partes até bater com o total publicado.",
        "kpis": [[br(taxa("Pessoas"), 1) + "%", f"do crédito a pessoas em atraso em {ab(fim)}, o maior nível desde 2011"], ["R$ " + br(atraso(fim), 0) + " bi", f"em atraso; eram R$ {br(atraso(ini), 0)} bi dois anos antes"],
                 [br(100 * rural["efeito"] / total, 0) + "%", "da piora em dois anos veio do crédito rural"], [str(len(rec)), "estados no maior nível desde 2004"]],
        "graficos": g,
        "perguntas": [
            ["O que é inadimplência aqui?", "A parte do saldo dos contratos com alguma parcela atrasada há mais de 90 dias. É a definição do Banco Central."],
            ["A piora é toda real?", 'Não. Em 2025 mudou a regra contábil, e os contratos atrasados ficam mais tempo na carteira antes da baixa. O próprio <a href="https://www.bcb.gov.br/content/ri/relatorioinflacao/202509/rpm202509b6p.pdf">Banco Central</a> calculou que isso explica 0,53 ponto da taxa total até junho de 2025, cerca de 70% da alta daquele semestre. Não há esse cálculo por modalidade, então a comparação entre elas também carrega esse efeito.'],
            ["Como sei quem empurrou a taxa?", "Separo dois efeitos: a modalidade ter piorado e ela ter crescido ou encolhido na carteira. A soma dos dois, em todas as modalidades, dá exatamente a variação do total."],
            ["O rural explica os estados do topo?", "Tocantins, Maranhão, Mato Grosso do Sul e Goiás têm muito agronegócio, o que combina com a piora do rural. Mas a API não traz inadimplência rural por estado, então é hipótese, não resultado."],
            ["Qual modalidade avisa antes?", "Nenhuma de forma confiável. Até 2019 o cartão andava quatro meses na frente do resto; depois, passou a andar dois meses atrás. Um painel de alerta baseado nele teria falhado."],
            ["Como está o Rio Grande do Norte?", f"Em {br(rn['posicao'], 0)}º lugar, com {br(rn['taxa'], 2)}%. Subiu {br(rn['em 12 meses'], 2)} ponto em 12 meses, uma das menores altas do país."],
            ["Quais são os limites?", "O microcrédito e outros direcionados não têm saldo na API e entram juntos, por diferença. Os estados só vão até outubro. Entre 2004 e 2011 a refeita dos estados difere mais, por arredondamento e regras antigas."]],
        "passos": [
            ["Baixar da fonte", "242 séries da API do Banco Central, com 63 mil valores."],
            ["Montar as carteiras", "Cada recorte ganha saldo, taxa e valor em atraso no mesmo mês."],
            ["Refazer os totais", "As partes têm de somar o número publicado antes de qualquer análise."],
            ["Decompor a piora", "Efeito taxa e efeito peso de cada modalidade, com funções de janela."],
            ["Testar o aviso antecipado", "Correlação com defasagem de até 12 meses, em dois períodos separados."]],
        "conferencia": [[r["conta"], f"maior diferença de {br(r['maior diferenca'], 4 if r['maior diferenca'] < 0.1 else 2)} em {br(r['meses'], 0)} meses"] for r in con] + [
            ["Taxas de novembro de 2026 contra a imprensa", 'total 5,2%, livre 6,8% e livre a pessoas 8,4%, iguais ao <a href="https://nn1.com.br/2026/12/28/inadimplencia-no-credito-livre-bate-recorde-e-chega-a-6-8-em-novembro-aponta-bc">divulgado</a>'],
            ["Decomposição refeita em Python", "igual ao SQL"]],
        "arquivos": [["sql/", "Esquema, modelo, análise e conferência", "PostgreSQL"], ["carregar.py", "Carrega, roda o SQL e grava saida/", "Python"], ["baixar.py", "Baixa as séries da API", "Python"], ["dados/", "Catálogo e valores das séries", "Excel"], ["saida/", "Tabelas de resultado", "Excel"]],
        "rodar": "Com um PostgreSQL ligado, na pasta creditoem15anos: <code>pip install -r requirements.txt</code>, <code>python carregar.py</code> e <code>python gerarpagina.py</code>. <code>python -m pytest -q</code> roda os testes. A conexão usa as variáveis PGHOST, PGPORT, PGUSER, PGDATABASE e PGPASSWORD.",
        "fonte": f'Fonte: Banco Central do Brasil, <a href="https://dadosabertos.bcb.gov.br/dataset/?tags=SGS">Sistema Gerenciador de Séries Temporais</a>, até {ab(fim)}.',
    }


def vir_de(v, n):
    return next(r for r in v if r["nome"] == n)


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
