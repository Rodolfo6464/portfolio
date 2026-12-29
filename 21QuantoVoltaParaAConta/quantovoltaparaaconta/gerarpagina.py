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
    an, rep, per, ph, em, me, re_, co, rn, of, vh = (ler(n) for n in ("anual", "repeticao", "perfil", "porhora", "emergencia", "mensal", "reincidentes", "concentracao", "potiguar", "oficial", "valorhora"))
    a25, r25 = next(r for r in an if r["ano"] == 2025), next(r for r in rep if r["ano"] == 2025)
    grandes = [r for r in ph if r["consumidores"] >= 1e6]
    cos = next(r for r in ph if r["distribuidora"] == "COSERN")
    pg = grandes[:6] + [r for r in grandes[6:] if r["distribuidora"] == "COSERN"] + grandes[-6:]
    emt = sum(r["milhoes"] for r in em)
    qt = sum(r["compensacoes"] or 0 for r in em)
    m26 = [r for r in me if r["ano"] >= 2025 and not (r["ano"] == 2026 and r["mes"] > 9)]
    ab = lambda r: f"{MESES[int(r['mes']) - 1]} {int(r['ano']) % 100}"
    bu, bn = next(r for r in per if r["tensao"] == "baixa" and r["area"] == "urbana"), next(r for r in per if r["tensao"] == "baixa" and r["area"] == "rural")
    mr = next(r for r in per if r["tensao"] == "média" and r["area"] == "rural")
    v25 = vh[-1]["reais por hora"]
    nomes = {("baixa", "urbana"): "Casas e comércio na cidade", ("baixa", "rural"): "Casas e comércio no campo", ("média", "urbana"): "Média tensão na cidade", ("média", "rural"): "Média tensão no campo", ("alta", ""): "Alta tensão"}
    g = [
        {"tipo": "barras", "titulo": f"Uma hora sem luz rende de R$ {br(min(r['por hora total'] for r in grandes), 2)} a R$ {br(max(r['por hora total'] for r in grandes), 2)} ao consumidor, conforme a distribuidora",
         "sub": f"Compensação de 2025 dividida por todas as horas sem luz, em R$ por hora. Seis maiores e seis menores entre as que têm mais de 1 milhão de consumidores, e a Cosern. Média do país: R$ {br(v25, 2)}.",
         "linhas": [{"rotulo": r["distribuidora"], "valor": "R$ " + br(r["por hora total"], 2), "v": r["por hora total"], "ref": v25, "cor": VINHO if r["distribuidora"] == "COSERN" else CINZA,
                     "dica": f"<b>{r['distribuidora']}</b>horas sem luz por consumidor: {br(r['horas sem luz'])}<br>devolvido por consumidor: R$ {br(r['por consumidor'], 2)}<br>total: R$ {br(r['milhoes'])} mi"} for r in pg]},
        {"tipo": "barras", "titulo": f"Na cidade, casas e comércio recebem em média R$ {br(bu['media por compensacao'], 0)} por compensação; a média tensão no campo, R$ {br(mr['media por compensacao'], 0)}",
         "sub": "Dinheiro pago a consumidores em 2025, em R$ milhões, por tipo de ligação. O valor acompanha a tarifa de uso da rede de cada um.",
         "linhas": [{"rotulo": nomes[r["tensao"], r["area"]], "valor": br(r["milhoes"], 0) + " mi", "v": r["milhoes"], "cor": VINHO if r is bu else CINZA,
                     "dica": f"<b>{nomes[r['tensao'], r['area']]}</b>{br(r['compensacoes'], 0)} compensações<br>média: R$ {br(r['media por compensacao'], 2)}"} for r in per]},
        {"tipo": "colunas", "titulo": f"A nova compensação por emergência já devolveu R$ {br(emt, 0)} milhões em 2026", "sub": "R$ milhões por mês. Desde 2026, quem passa mais de 24 horas sem luz na cidade ou 48 no campo recebe mesmo em emergência. Outubro e novembro ainda incompletos na base, fora do gráfico.", "pilha": True,
         "legenda": [["demais motivos", CINZA], ["emergência", VINHO]], "rotulos": [ab(r) for r in m26], "girar": True, "max": 150, "grade": [0, 50, 100, 150], "fmt": {},
         "series": [{"cor": CINZA, "v": [round(r["milhoes"] - r["emergencia"], 1) for r in m26]}, {"cor": VINHO, "v": [r["emergencia"] for r in m26]}],
         "dicas": [f"<b>{ab(r)}</b>total: R$ {br(r['milhoes'])} mi<br>emergência: R$ {br(r['emergencia'])} mi" for r in m26]},
        {"tipo": "tabela", "titulo": "Somar o arquivo como ele vem daria quase o dobro", "sub": "Compensações por ano, em R$ milhões. A maior parte das linhas aparece duas vezes no arquivo da ANEEL.",
         "cab": ["Ano", "Somando tudo", "Sem repetição", "Compensações (mi)", "Média (R$)"], "linhas": [[str(int(a["ano"])) + (" até nov" if a["ano"] == 2026 else ""), br(r["R$ milhões somando tudo"], 0), br(a["milhoes"], 0), br(a["milhoes de compensacoes"]), br(a["media por compensacao"], 2)] for a, r in zip(an, rep)]},
        {"tipo": "tabela", "titulo": f"{len(re_)} conjuntos estão há três anos entre os que mais devolvem por consumidor", "sub": "Os dez primeiros, entre conjuntos com mil consumidores ou mais. Valores médios de 2023 a 2025.",
         "cab": ["Conjunto", "Distribuidora", "Consumidores", "R$ por consumidor e ano"], "linhas": [[r["nome"].title(), r["distribuidora"], br(r["consumidores"], 0), br(r["por consumidor e ano"], 0)] for r in re_[:10]]},
    ]
    return {
        "titulo": "Quanto volta para a conta",
        "resumo": "Quando falta luz além do limite, a distribuidora tem de devolver dinheiro na conta. Este projeto mede, em PostgreSQL, quanto volta, para quem e quanto dá por hora sem luz, de 2020 a 2026.",
        "kpis": [["R$ " + br(a25["milhoes"] / 1000, 2) + " bi", "devolvidos em 2025, somando consumidores e geradores"], ["R$ " + br(v25, 2), "por hora sem luz, na média do país em 2025"], [br(co[0]["parte (%)"], 0) + "%", f"dos conjuntos elétricos concentram metade do dinheiro"], ["R$ " + br(emt, 0) + " mi", "pagos em 2026 pela nova regra de emergência"]],
        "graficos": g,
        "perguntas": [
            ["Preciso pedir para receber?", "Não. O valor vem como desconto na conta, depois da apuração. A regra olha o limite de cada endereço, não a média da cidade."],
            ["Por que varia tanto entre distribuidoras?", "Porque só recebe quem passa do limite individual, e o valor depende da tarifa de uso da rede e do tipo de ligação. Onde há muitas ligações em média tensão no campo, como em Goiás e Mato Grosso, o valor por hora sobe."],
            ["Hora sem luz não é a do DEC?", "Aqui entram todas as horas, inclusive as de emergência e dias críticos, que o DEC deixa de fora. É a mesma conta do projeto Horas sem luz, e os números dos dois batem."],
            ["Por que o número difere do divulgado?", f"A ANEEL divulgou R$ 1,002 bilhão em 2025. A base tem R$ {br(of[1]['tudo (R$ mi)'] / 1000, 3)} bilhão porque inclui geradores e cooperativas. Só com consumidores das concessionárias, a diferença cai para {br(of[1]['diferenca (%)'])}%. Meu primeiro palpite, de que eram só as cooperativas, estava errado."],
            ["O que mudou em 2022?", "As compensações por trimestre e por ano acabaram. O número de pagamentos caiu de 81 para 20 milhões, e o valor médio subiu de R$ 9 para R$ 38."],
            ["Como está o Rio Grande do Norte?", f"A Cosern devolveu R$ {br(rn[-2]['milhoes'])} milhões em 2025, R$ {br(cos['por consumidor'], 2)} por consumidor, com {br(cos['horas sem luz'])} horas sem luz em média."],
            ["Quais são os limites?", "Nas horas de 2025, o arquivo de indicadores é a referência. O ano de 2026 está incompleto. A média por hora mistura quem recebeu e quem não recebeu nada."]],
        "passos": [
            ["Carregar sem julgar", "2,8 milhões de linhas entram como vieram, em uma área de chegada."],
            ["Medir e tirar a repetição", "O SQL conta as linhas repetidas antes de limpar. Nas poucas chaves com dois valores diferentes, fica o maior."],
            ["Traduzir as siglas", "PGUCMTNUDS vira valor pago, consumidor, média tensão, rural, emergência. Uma expressão regular separa as 96 siglas em colunas."],
            ["Modelar em estrela", "Chaves, restrições e índices no PostgreSQL. Se uma sigla nova não for entendida, a carga para."],
            ["Analisar", "Funções de janela, média móvel, participação acumulada, reincidência e uma função pronta para consultar qualquer distribuidora."]],
        "conferencia": [
            ["Total pago a consumidores em 2024", f"R$ {br(of[0]['consumidores (R$ mi)'])} milhões e {br(of[0]['compensacoes (mi)'])} milhões de compensações; <a href=\"https://cenarioenergia.com.br/2026/04/15/qualidade-do-fornecimento-melhora-no-brasil-mas-compensacoes-ainda-superam-r-1-bilhao-aponta-aneel/\">divulgado</a>: 1.122 e 27,3"],
            ["Total pago a consumidores em 2025", f"R$ {br(of[1]['consumidores (R$ mi)'])} milhões; divulgado: 1.002"],
            ["Mesmas somas em DuckDB", "iguais nos sete anos"],
            ["Horas sem luz contra o projeto 12", "cinco distribuidoras comparadas, diferença menor que 0,15 hora"]],
        "arquivos": [["sql/", "Os quatro arquivos SQL, em ordem", "Qualquer editor ou pgAdmin"], ["carregar.py", "Carrega os dados e roda o SQL", "Python e PostgreSQL"], ["compose.yml", "Sobe um PostgreSQL local", "Docker"], ["dados/", "Compensações e indicadores, com as repetições", "Qualquer programa que abra gz"],
                     ["saida/", "Resultados", "Excel"], ["tests/", "Sete testes", "pytest"]],
        "rodar": "Com um PostgreSQL 14 ou mais novo (ou <code>docker compose up</code>), defina PGHOST, PGUSER e PGDATABASE e, na pasta quantovoltaparaaconta: <code>pip install -r requirements.txt</code> e <code>python carregar.py</code>. O programa recria os esquemas chegada e analise do banco escolhido. <code>python -m pytest -q</code> roda os testes. Exemplo de consulta: <code>select * from analise.devolucao('COSERN', 2025);</code>",
        "fonte": 'Fonte: ANEEL, <a href="https://dadosabertos.aneel.gov.br/dataset/indicadores-coletivos-de-continuidade-dec-e-fec">indicadores e compensações de continuidade</a>, arquivo de dezembro de 2026. Regra de emergência: <a href="https://www.osetoreletrico.com.br/aneel-amplia-direitos-do-consumidor-em-interrupcoes-de-energia-em-situacoes-de-emergencia-por-eventos-climaticos/">O Setor Elétrico</a>.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
