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
    rit, des, vir, cal, uf, rn, tip, con = (ler(n) for n in ("ritmo", "destinos", "virada", "calendario", "porestado", "potiguar", "tipos", "conferencia"))
    P = {(int(r["ano"]), r["destino"]): r for r in des}
    anos = list(range(2016, 2027))
    J = {int(r["ano"]): r["acumulado (%)"] for r in cal if r["mes"] == 7}
    eleicao = [2022, 2024, 2026]
    comum = [2019, 2021, 2023, 2025]
    r25 = next(r for r in rit if r["ano"] == 2025)
    banco = sum(P[a, "Banco intermediário"]["R$ bi"] for a in range(2016, 2025))
    todos = sum(r["R$ bi"] for r in des if r["ano"] <= 2024)
    T = {r["destino"]: r["R$ bi"] for r in tip if r["tipo"] == "Todas"}
    df, eu = (next(r for r in uf if r["uf"] == u) for u in ("DF", "RN"))
    nat = next(r for r in rn if r["municipio"] == "Natal")
    ab = lambda m: f"{MESES[int(m[5:7]) - 1]} {m[2:4]}"
    m24 = [r for r in vir if "2023-07" <= r["mes"] <= "2025-06-30"]
    estados = uf[:6] + [r for r in uf[6:] if r["uf"] == "RN"] + uf[-4:]
    g = [
        {"tipo": "colunas", "titulo": f"Até 2024, o Banco do Brasil e a Caixa apareciam como destino de {br(100 * banco / todos, 0)}% das emendas pagas", "sub": "Parte do dinheiro pago em cada ano que o Portal da Transparência registra em nome de um banco, que só repassa.",
         "rotulos": anos, "max": 80, "grade": [0, 20, 40, 60, 80], "fmt": {"suf": "%"}, "series": [{"cor": VINHO, "v": [P[a, "Banco intermediário"]["parte (%)"] for a in anos]}],
         "dicas": [f"<b>{a}</b>em nome de banco: {br(P[a, 'Banco intermediário']['parte (%)'])}%, R$ {br(P[a, 'Banco intermediário']['R$ bi'])} bi<br>prefeituras: {br(P[a, 'Prefeitura']['parte (%)'])}%" for a in anos]},
        {"tipo": "linhas", "titulo": "O banco sumiu da lista em agosto de 2024, mês em que o STF exigiu rastreabilidade", "sub": "R$ bilhões pagos por mês. A distância entre as linhas é o dinheiro com destino visível.", "legenda": [["total pago", CINZA], ["em nome de banco", VINHO]],
         "rotulos": [ab(r["mes"]) for r in m24], "ymin": 0, "ymax": 10, "passo": 2, "fmt": {}, "series": [{"cor": CINZA, "v": [r["R$ mi"] / 1000 for r in m24]}, {"cor": VINHO, "v": [r["banco (R$ mi)"] / 1000 for r in m24]}],
         "dicas": [f"<b>{ab(r['mes'])}</b>total: R$ {br(r['R$ mi'], 0)} mi<br>em nome de banco: R$ {br(r['banco (R$ mi)'], 0)} mi" for r in m24]},
        {"tipo": "barras", "titulo": f"Agora dá para ver: {br(100 * T['Prefeitura'] / T['Total'], 0)}% vai para prefeituras", "sub": f"Destino dos R$ {br(T['Total'], 0)} bilhões pagos em 2025 e 2026, até meados de dezembro.",
         "linhas": [{"rotulo": n, "valor": br(100 * v / T["Total"]) + "%", "v": 100 * v / T["Total"], "cor": VINHO if n == "Prefeitura" else CINZA, "dica": f"<b>{n}</b>R$ {br(v)} bi"} for n, v in sorted(T.items(), key=lambda x: -x[1]) if n != "Total"]},
        {"tipo": "colunas", "titulo": f"Em ano de eleição, de {br(min(J[a] for a in eleicao), 0)}% a {br(max(J[a] for a in eleicao), 0)}% do dinheiro sai até julho; nos outros, de {br(min(J[a] for a in comum), 0)}% a {br(max(J[a] for a in comum), 0)}%", "sub": "Parte do total do ano paga de janeiro a julho. A lei restringe repasses nos três meses antes do voto. Em 2020, ano de pandemia, foram " + br(J[2020], 0) + "%.",
         "legenda": [["ano de eleição", VINHO], ["demais", CINZA]], "rotulos": sorted(J), "max": 100, "grade": [0, 25, 50, 75, 100], "fmt": {"suf": "%"}, "series": [{"cor": VINHO, "cores": [VINHO if a % 2 == 0 else CINZA for a in sorted(J)], "v": [J[a] for a in sorted(J)]}],
         "dicas": [f"<b>{a}</b>até julho: {br(J[a])}%" for a in sorted(J)]},
        {"tipo": "barras", "titulo": f"Por morador, o {uf[0]['nome']} recebeu {br(uf[0]['por morador'] / uf[-1]['por morador'], 0)} vezes o que {uf[-1]['nome']} recebeu", "sub": "R$ por morador em 2025 e 2026. Seis maiores, Rio Grande do Norte e quatro menores.",
         "linhas": [{"rotulo": r["nome"], "valor": "R$ " + br(r["por morador"], 0), "v": r["por morador"], "cor": VINHO if r["uf"] == "RN" else CINZA, "dica": f"<b>{r['nome']}</b>{br(r['posicao'], 0)}º lugar<br>total: R$ {br(r['R$ mi 2025 e 2026'], 0)} mi"} for r in estados]},
        {"tipo": "tabela", "titulo": f"No Rio Grande do Norte, vai de R$ {br(rn[0]['por morador'], 0)} por morador em {rn[0]['municipio']} a R$ {br(rn[-1]['por morador'], 0)} em {rn[-1]['municipio']}", "sub": "Prefeituras do RN em 2025 e 2026. As oito maiores por morador, Natal e a menor.", "cab": ["Município", "Moradores", "R$ milhões", "R$ por morador"],
         "linhas": [[r["municipio"], br(r["populacao"], 0), br(r["R$ mi"]), br(r["por morador"], 0)] for r in rn[:8] + [nat, rn[-1]]]},
    ]
    return {
        "titulo": "Para onde foi a emenda",
        "resumo": "O caminho do dinheiro das emendas parlamentares, da reserva no orçamento até quem recebeu. Refeito em PostgreSQL com 944 mil registros do Portal da Transparência.",
        "kpis": [["R$ " + br(banco, 0) + " bi", "pagos de 2016 a 2024 aparecem em nome de um banco, sem o destino final"], ["1%", "é essa parte em 2025 e 2026, depois da exigência do STF"],
                 [br(r25["no ano (%)"], 0) + "%", "do que foi reservado em 2025 foi pago no próprio ano"], ["R$ " + br(eu["por morador"], 0), f"por morador no RN em 2025 e 2026, {br(eu['posicao'], 0)}º do país"]],
        "graficos": g,
        "perguntas": [
            ["O dinheiro ficou com o banco?", "Não. O banco recebia a ordem de pagamento e creditava a conta do convênio ou do município. O problema é outro: no arquivo público, quem procurava o destino final encontrava o nome do banco."],
            ["Foi a decisão do STF que mudou isso?", 'A mudança coincide com ela. Em 1º de agosto de 2024 o tribunal <a href="https://www12.senado.leg.br/noticias/arquivos/2025/02/28/nota-informativa-decisoes-stf-versao-final.pdf">condicionou a execução à rastreabilidade</a>, e naquele mês o banco quase sumiu do arquivo. Não encontrei documento que descreva a troca técnica, então trato como coincidência forte, não como prova.'],
            ["Por que isso é uma armadilha?", f"Porque o banco fica em Brasília. Um ranking de 2022 e 2023 daria {br(df['parte 2022 e 2023 (%)'], 0)}% das emendas ao Distrito Federal. Em 2025 e 2026, com o destino certo, são {br(df['parte 2025 e 2026 (%)'], 0)}%. Por isso só comparo estados a partir de 2025."],
            ["Quanto do prometido é pago?", f"De cada R$ 100 reservados em 2025, R$ {br(r25['no ano (%)'], 0)} saíram no ano e R$ {br(r25['ate hoje (%)'], 0)} até dezembro de 2026. O resto está na fila ou foi cancelado."],
            ["Por que estados pequenos recebem mais por morador?", "Todo estado tem três senadores e no mínimo oito deputados, e cada parlamentar tem valor parecido para indicar. Com poucos moradores, sobra mais para cada um."],
            ["Tem nome de político aqui?", "Não. Retirei autores, pessoas e empresas antes de carregar. A análise é do sistema, não de quem indicou."],
            ["Quais são os limites?", "Chegar à prefeitura não mostra em que ela gastou. Parte das emendas antigas não tem código. Entre 2020 e 2021, os dois arquivos do Portal diferem de 5% a 8%. Dezembro de 2026 está incompleto."]],
        "passos": [
            ["Baixar e anonimizar", "Dois arquivos do Portal, com 95 mil e 849 mil linhas. Cada emenda vira um número."],
            ["Classificar mais de 50 naturezas jurídicas", "Expressões regulares levam cada favorecido a um de seis destinos. Banco é tratado à parte."],
            ["Seguir o dinheiro", "Reservado, pago no ano, pago depois, cancelado e pendente, com a conta fechando."],
            ["Comparar por morador", "População de 2026 do IBGE. Dois municípios do RN ainda aparecem com o nome antigo e foram ligados ao atual."],
            ["Conciliar os arquivos", "O que uma emenda pagou tem de ser o que os favorecidos receberam."]],
        "conferencia": [
            ["Pago em 2025 contra a imprensa", 'R$ 31,5 bilhões, igual ao <a href="https://www.cnnbrasil.com.br/politica/governo-encerra-2025-com-pagamento-recorde-de-r-315-bilhoes-em-emendas/">divulgado</a>'],
            ["Resumo da emenda contra favorecidos", f"diferença de {br(abs(con[-1]['diferenca (%)']))}% a {br(max(abs(r['diferenca (%)']) for r in con))}% por ano; {br(100 * sum(r['iguais'] for r in con) / sum(r['emendas'] for r in con), 0)}% das emendas batem até R$ 1"],
            ["Pendente calculado contra o inscrito para o ano seguinte", "R$ 8,39 bilhões em 2025 nas duas contas"], ["Destinos refeitos em DuckDB", "iguais aos do PostgreSQL"]],
        "arquivos": [["sql/", "Esquema, classificação, análise e conferência", "PostgreSQL"], ["preparar.py", "Tira nomes e resume os arquivos do Portal", "Python"], ["carregar.py", "Carrega, roda o SQL e grava saida/", "Python"], ["dados/", "Tabelas sem nomes, prontas para carregar", "PostgreSQL"], ["saida/", "Resultados", "Excel"]],
        "rodar": "Com um PostgreSQL ligado, na pasta paraondefoiaemenda: <code>pip install -r requirements.txt</code>, <code>python carregar.py</code> e <code>python gerarpagina.py</code>. <code>python -m pytest -q</code> roda os testes. A conexão usa as variáveis PGHOST, PGPORT, PGUSER, PGDATABASE e PGPASSWORD.",
        "fonte": 'Fontes: Controladoria-Geral da União, <a href="https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares">Portal da Transparência</a>, arquivo de 17 de dezembro de 2026; IBGE, estimativa de população de 2026.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
