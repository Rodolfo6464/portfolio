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
    con, cid, pla, ida, abe, riv, est = (ler(n) for n in ("concentracao", "cidade", "plataforma", "idade", "abertura", "rivais", "estado"))
    R = {r["medida"]: r["valor"] for r in ler("resumo")}
    C, L, V = ({r["mercado"]: r for r in t} for t in (con, cid, riv))
    P = {r["quem"]: r for r in pla}
    tres = sum(P[k]["parte (%)"] for k in ("Facebook", "Dlocal", "Adyen"))
    nova = [r for r in ida if r["mercado"] == "Todos" and r["idade"][0] in "12"]
    ate = {m: sum(r["parte (%)"] for r in ida if r["mercado"] == m and r["idade"][0] in "12") for m in {r["mercado"] for r in ida} - {"Todos"}}
    ab = [r for r in abe if r["mes"] >= "2023-01" and r["mes"] < "2024-10"]
    ago = next(r["empresas"] for r in ab if r["mes"] == "2024-08-01")
    antes = [r["empresas"] for r in ab if "2024-01" <= r["mes"] <= "2024-06-30"]
    media = sum(antes) / len(antes)
    rot = lambda m: f"{MESES[int(m[5:7]) - 1]} {m[2:4]}"
    rn = next(r for r in est if r["uf"] == "RN")
    novas = sorted(ate.items(), key=lambda x: -x[1])
    g = [
        {"tipo": "barras", "titulo": f"No país, só o anúncio em rede social é concentrado: dez empresas levam {br(C['Anúncio em rede social']['dez maiores (%)'], 0)}%", "sub": "Parte das dez maiores empresas em cada mercado das campanhas de 2024.",
         "linhas": [{"rotulo": r["mercado"], "valor": br(r["dez maiores (%)"], 0) + "%", "v": r["dez maiores (%)"], "cor": VINHO if i == 0 else CINZA, "dica": f"<b>{r['mercado']}</b>R$ {br(r['R$ mi'], 0)} mi em {br(r['empresas'], 0)} empresas<br>maior empresa: {br(r['maior (%)'])}%<br>índice de concentração: {br(r['indice'], 0)}"} for i, r in enumerate(sorted((x for x in con if x["mercado"] != "Outros"), key=lambda r: -r["dez maiores (%)"]))]},
        {"tipo": "barras", "titulo": f"Na cidade é o contrário: na contabilidade, a maior empresa fica com {br(L['Contabilidade']['parte da maior (%)'], 0)}% do gasto", "sub": "Parte da maior empresa no que os candidatos da cidade gastaram. Cidade do meio, entre as que têm dez ou mais candidatos comprando naquele mercado.",
         "linhas": [{"rotulo": r["mercado"], "valor": br(r["parte da maior (%)"], 0) + "%", "v": r["parte da maior (%)"], "cor": VINHO if i == 0 else CINZA, "dica": f"<b>{r['mercado']}</b>{br(r['cidades'], 0)} cidades<br>empresas na cidade do meio: {br(r['empresas na cidade do meio'], 0)}<br>uma empresa com mais da metade: {br(r['cidades com maioria em uma (%)'], 0)}% das cidades"} for i, r in enumerate(cid)]},
        {"tipo": "barras", "titulo": f"Em {br(V['Gráfica e adesivos']['parte (%)'], 0)}% das cidades, rivais na disputa pela prefeitura usaram a mesma gráfica; o mesmo advogado, em {br(V['Advocacia']['parte (%)'])}%", "sub": "Cidades em que dois ou mais candidatos a prefeito compraram da mesma empresa, entre as que têm ao menos dois comprando naquele mercado.",
         "linhas": [{"rotulo": r["mercado"], "valor": br(r["parte (%)"], 0) + "%", "v": r["parte (%)"], "cor": VINHO if i == 0 else CINZA, "dica": f"<b>{r['mercado']}</b>{br(r['com rivais na mesma empresa'], 0)} de {br(r['cidades'], 0)} cidades"} for i, r in enumerate(riv)]},
        {"tipo": "colunas", "titulo": f"Agosto de 2024, mês em que a campanha começou, teve {br(ago / media)} vezes mais empresas abertas que a média do semestre", "sub": "Mês de abertura das empresas que venderam para campanhas em 2024. A propaganda foi liberada em 16 de agosto.",
         "rotulos": [rot(r["mes"]) for r in ab], "girar": True, "max": 3500, "grade": [0, 1000, 2000, 3000], "fmt": {}, "series": [{"cor": CINZA, "cores": [VINHO if r["mes"] == "2024-08-01" else CINZA for r in ab], "v": [r["empresas"] for r in ab]}], "dicas": [f"<b>{rot(r['mes'])}</b>{br(r['empresas'], 0)} empresas" for r in ab]},
        {"tipo": "barras", "titulo": f"Empresas com menos de um ano receberam R$ {br(sum(r['R$ mi'] for r in nova), 0)} milhões, {br(sum(r['parte (%)'] for r in nova), 0)}% do total", "sub": "Parte do gasto de cada mercado que foi para empresa aberta havia menos de um ano no mês da venda. Sem Facebook, Dlocal e Adyen.",
         "linhas": [{"rotulo": m, "valor": br(v, 0) + "%", "v": v, "cor": VINHO if i == 0 else CINZA, "dica": f"<b>{m}</b>{br(v)}% do gasto"} for i, (m, v) in enumerate(novas)]},
    ]
    return {
        "titulo": "O mercado das campanhas",
        "resumo": "Quem vende para as campanhas eleitorais. São R$ 6,3 bilhões gastos em 5.569 cidades em 2024, cruzados em PostgreSQL com a data de abertura das 163 mil empresas que receberam.",
        "kpis": [[br(tres, 0) + "%", "do anúncio em rede social vai para o Facebook e dois meios de pagamento"], [br(V["Gráfica e adesivos"]["parte (%)"], 0) + "%", "das cidades têm rivais à prefeitura na mesma gráfica"], ["R$ " + br(sum(r["R$ mi"] for r in nova), 0) + " mi", "foram para empresas com menos de um ano"], ["R$ " + br(rn["R$ mi"], 0) + " mi", f"gastos no RN; {br(rn['fica no estado (%)'], 0)}% do que foi para empresas ficou no estado"]],
        "graficos": g,
        "perguntas": [
            ["Usar a mesma gráfica que o rival é irregular?", "Não. Em cidade pequena pode haver uma gráfica só. O número mostra como o mercado é, não aponta problema. Advogado quase nunca se repete; uma explicação provável é o conflito de interesse."],
            ["Empresa nova é sinal de fraude?", "Também não. Campanha é um trabalho que dura dois meses, e é comum abrir empresa para isso. O dado serve para escolher o que olhar primeiro, não para acusar."],
            ["Quem são Dlocal e Adyen?", "Empresas que processam pagamento. Elas aparecem como quem recebeu, mas o anúncio foi comprado em alguma plataforma que o arquivo não diz qual é. Sozinho, o Facebook tem " + br(P["Facebook"]["parte (%)"], 0) + "%."],
            ["Aparece nome de candidato ou de empresa?", "Não. Candidatos, partidos, cidades e empresas viraram números, fora essas três plataformas. Pessoas físicas entram só como soma."],
            ["Por que não bate com os R$ 6,6 bilhões da imprensa?", "Tirei doações entre candidatos, que não são compra, e este arquivo não inclui o gasto feito pelos partidos."],
            ["Quais são os limites?", "A data da despesa é a declarada, e uso o meio do mês para calcular a idade da empresa. Os R$ " + br(R["venda antes da abertura (R$ mi)"]) + " milhões em vendas mais de um mês antes da abertura podem ser erro de data. Filiais contam como empresas separadas. Candidatos substituídos podem contar como rivais."]],
        "passos": [
            ["Ler as contas", "4,5 milhões de linhas do TSE, de todas as cidades."],
            ["Ligar à Receita", "Data de abertura das empresas, buscada entre 74,8 milhões de estabelecimentos do cadastro de dezembro de 2026."],
            ["Tirar os nomes", "Antes de carregar no banco, tudo vira número."],
            ["Reunir 9 mercados", "Expressões regulares juntam os tipos de despesa do TSE."],
            ["Medir no país e na cidade", "Funções de janela calculam parte das maiores, índice de concentração e rivais em comum."]],
        "conferencia": [
            ["Facebook contra a imprensa", 'R$ ' + br(P["Facebook"]["R$ mi"], 0) + ' milhões em anúncios; a <a href="https://www.infomoney.com.br/politica/facebook-foi-a-empresa-que-mais-recebeu-verbas-eleitorais-em-2024/">notícia</a> fala em quase R$ 200 milhões'],
            ["Empresas ligadas à Receita", "99,9% das empresas e 99,99% do valor"], ["Concentração, rivais, idade e abertura", "refeitas em DuckDB e Python, iguais"], ["Arquivos sem nome nem documento", "um teste confere os cabeçalhos"]],
        "arquivos": [["sql/", "Esquema, mercados e análises", "PostgreSQL"], ["carregar.py", "Carrega, roda o SQL e grava saida/", "Python"], ["preparar.py", "Junta TSE e Receita e tira os nomes", "Python"], ["dados/", "Despesas e empresas, em números", "PostgreSQL"], ["saida/", "Resultados", "Excel"], ["tests/", "Oito testes", "pytest"]],
        "rodar": "Com um PostgreSQL ligado, na pasta mercadodascampanhas: <code>pip install -r requirements.txt</code>, <code>python carregar.py</code> e <code>python gerarpagina.py</code>. <code>python -m pytest -q</code> roda os testes. A conexão usa as variáveis PGHOST, PGPORT, PGUSER, PGDATABASE e PGPASSWORD.",
        "fonte": 'Fontes: TSE, <a href="https://dadosabertos.tse.jus.br/dataset/prestacao-de-contas-eleitorais-2024">prestação de contas de 2024</a>, arquivo de 28 de dezembro de 2026; Receita Federal, cadastro do CNPJ de dezembro de 2026.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
