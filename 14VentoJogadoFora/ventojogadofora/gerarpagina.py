"""Monta a página AbraAqui.html com os números de dados/ e saida/."""
import json
from pathlib import Path

import polars as pl

import analise

AQUI = Path(__file__).parent
VINHO, ROSA, CINZA = "#7A1F2B", "#C98A93", "#B8C2CC"
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def br(x, c=1):
    return f"{x:,.{c}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def dados():
    d, h, m = (analise.ler(n) for n in ("diario", "horario", "motivo"))
    anos = [r for r in analise.por_ano(d).iter_rows(named=True)]
    a25, a26 = anos[-2], anos[-1]
    mes = list(analise.por_mes(d).filter(pl.col("mes") >= pl.date(2022, 1, 1)).iter_rows(named=True))
    us = list(analise.por_usina(d, 2026).filter(pl.col("dias") >= 300).iter_rows(named=True))
    hora = list(analise.por_hora(h, 2026).iter_rows(named=True))
    mot = list(analise.por_motivo(m, 2026).iter_rows(named=True))
    p = list(pl.read_csv(AQUI / "saida" / "placar2026.csv", separator=";").iter_rows(named=True))
    ontem, modelo = p[0], p[-1]
    e = "erro por usina (MWh por dia)"
    ganho = 100 * (1 - modelo[e] / ontem[e])
    pior, melhor, pico = us[0], us[-1], max(hora, key=lambda r: r["perda"])
    acu = next(x for x in mot if "Açu" in x["grupo"])
    diurno = 100 * sum(r["cortado"] for r in hora if 7 <= r["hora"] <= 15) / sum(r["cortado"] for r in hora)
    dica = lambda r: (f"<b>{r['usina']}</b>perdeu {br(r['perda'])}% do que podia gerar<br>gerou {br(r['gerado'], 0)} GWh e deixou de gerar {br(r['cortado'], 0)}<br>"
                      f"{br(r['energetica'], 0)}% do corte por sobra de energia<br>conexão: {r['ponto']}")
    mostrar = us[:10] + us[-10:]
    g = [
        {"tipo": "linhas", "titulo": f"A perda saiu de quase zero em 2022 e passou de 40% nos piores meses",
         "sub": "Parte da energia possível das eólicas do RN que foi cortada em cada mês, desde 2022.",
         "rotulos": [f"{MESES[r['mes'].month - 1]} {r['mes'].year % 100}" for r in mes], "ymin": 0, "ymax": 50, "passo": 10, "fmt": {"suf": "%"},
         "series": [{"cor": VINHO, "v": [r["perda"] for r in mes]}],
         "dicas": [f"<b>{MESES[r['mes'].month - 1]} de {r['mes'].year}</b>perda: {br(r['perda'])}%<br>cortado: {br(r['cortado'], 0)} GWh<br>gerado: {br(r['gerado'], 0)} GWh" for r in mes]},
        {"tipo": "barras", "titulo": f"No mesmo estado, a perda vai de {br(melhor['perda'], 0)}% a {br(pior['perda'], 0)}%",
         "sub": "As dez usinas ou conjuntos que mais perderam e as dez que menos perderam em 2026, até 27 de dezembro.",
         "linhas": [{"rotulo": r["usina"].replace("Conj. ", ""), "valor": br(r["perda"]) + "%", "v": r["perda"], "cor": VINHO if i < 10 else CINZA, "dica": dica(r)} for i, r in enumerate(mostrar)]},
        {"tipo": "colunas", "titulo": f"Perto do meio-dia, mais da metade da energia é cortada",
         "sub": f"Parte perdida por hora do dia em 2026. Das 7h às 16h, quando o sol também gera, estão {br(diurno, 0)}% do corte.",
         "rotulos": [f"{int(r['hora'])}h" for r in hora], "max": 65, "grade": [0, 20, 40, 60], "fmt": {"suf": "%"},
         "series": [{"cores": [VINHO if r["perda"] > 50 else ROSA if r["perda"] > 30 else CINZA for r in hora], "v": [r["perda"] for r in hora]}],
         "dicas": [f"<b>{int(r['hora'])}h às {int(r['hora']) + 1}h</b>perda: {br(r['perda'])}%<br>cortado no ano: {br(r['cortado'], 0)} GWh" for r in hora]},
        {"tipo": "barras", "titulo": f"{br(acu['parte'], 0)}% do corte vem do limite das linhas que saem de uma única subestação, Açu III",
         "sub": "Motivo escrito pelo operador em cada corte de 2026, agrupado.",
         "linhas": [{"rotulo": r["grupo"], "valor": br(r["parte"], 0) + "%", "v": r["parte"], "cor": VINHO if "Açu" in r["grupo"] else CINZA,
                     "dica": f"<b>{r['grupo']}</b>{br(r['cortado'], 0)} GWh cortados<br>{br(r['parte'])}% do total"} for r in mot]},
        {"tipo": "barras", "titulo": f"Prever o corte de amanhã é difícil: o modelo erra só {br(ganho, 0)}% menos que repetir o dia anterior",
         "sub": "Erro médio por usina em 2026, em MWh por dia. Cada mês foi previsto por um modelo que não o viu.",
         "linhas": [{"rotulo": r["metodo"], "valor": br(r[e], 0), "v": r[e], "cor": VINHO if r is modelo else CINZA,
                     "dica": f"<b>{r['metodo']}</b>erro médio: {br(r[e], 0)} MWh por dia e usina<br>{br(r['erro sobre o corte (%)'], 0)}% do corte real<br>viés: {br(r['vies (%)'])}%"} for r in p]},
    ]
    return {
        "titulo": "O vento jogado fora",
        "resumo": f"Quanto cada usina eólica do Rio Grande do Norte deixou de gerar por ordem do operador do sistema. Em 2026, até 27 de dezembro, foram {br(a26['cortado'])} TWh: {br(a26['perda'], 0)}% do que o vento permitia.",
        "kpis": [[br(a26["perda"], 0) + "%", "da energia eólica possível do RN foi cortada em 2026"], [f"{br(melhor['perda'], 0)}% a {br(pior['perda'], 0)}%", "é a diferença entre a usina menos e a mais cortada"],
                 [br(acu["parte"], 0) + "%", "do corte vem de linhas que saem de uma só subestação"], ["R$ " + br((a25["valor"] + a26["valor"]) / 1e3) + " bi", "é o valor do corte de 2025 e 2026 pelo custo marginal do sistema"]],
        "graficos": g,
        "perguntas": [
            ["Por que se corta energia de graça?", "Por dois motivos. Ou há mais geração do que consumo no país, o que é comum ao meio-dia por causa do sol, ou as linhas não aguentam levar a energia do Nordeste para fora. O operador (ONS) manda reduzir para o sistema não cair."],
            ["Por que usinas vizinhas perdem tão diferente?", f"Depende de onde cada uma se conecta. {pior['usina'].replace('Conj. ', '')} liga na região de João Câmara e perdeu {br(pior['perda'], 0)}%; {melhor['usina'].replace('Conj. ', '')}, ligada em Lagoa Nova, perdeu {br(melhor['perda'], 0)}%, quase só por sobra de energia, que atinge todas."],
            ["Os R$ são o prejuízo das usinas?", "Não. É a energia cortada vezes o custo marginal de operação do Nordeste em cada meia hora, um valor do sistema. A perda de receita depende do contrato de cada usina e de eventual ressarcimento."],
            ["Por que o modelo ajuda pouco?", f"O corte de amanhã depende do vento e do consumo de amanhã, e a base do ONS não traz essas previsões. Só com o histórico, o erro cai {br(ganho, 0)}% frente a repetir o dia anterior, e o modelo ainda prevê {br(-modelo['vies (%)'], 0)}% menos corte do que o real. Serve de base para comparar, não para operar."],
            ["Já existe análise disso?", 'Sim, <a href="https://github.com/CaioNepomuceno2/renewables-curtailment">uma do país inteiro</a>, com previsão para o sistema todo. Esta olha usina por usina no RN e o motivo escrito em cada corte.'],
            ["Quais são os limites?", "O corte é estimado pelo ONS: o que a usina geraria com aquele vento menos o que gerou. Uso o valor final, que desconta indisponibilidade; o bruto é maior. Entram só as usinas acompanhadas pelo operador, e conjuntos mudaram de nome ou foram unidos ao longo dos anos."]],
        "passos": [
            ["Juntar 63 meses", "Dados de meia em meia hora, de outubro de 2021 a dezembro de 2026: 4,9 milhões de linhas do RN, com Polars."],
            ["Medir a perda", "Energia cortada dividida pela soma do que foi gerado e do que foi cortado, por usina, mês e hora."],
            ["Achar o motivo", "O texto livre do operador, disponível desde setembro de 2025, foi agrupado pelas linhas citadas."],
            ["Prever o dia seguinte", "LightGBM com o histórico até a véspera, testado mês a mês em 2026 contra três regras simples."],
            ["Mostrar", "Painel em Streamlit, com escolha de ano e usina."]],
        "conferencia": [
            ["Corte por dois caminhos", "o valor publicado pelo ONS e a conta refeita (referência final menos geração) em DuckDB dão o mesmo total em todos os anos"],
            ["Soma das usinas, dos meses, das horas e dos motivos", f"todas iguais ao total do estado: {br(a26['cortado'], 2)} TWh em 2026"],
            ["Previsão sem ver o futuro", "um teste altera os dados de um dia e confirma que nada muda nas variáveis daquele dia"],
            ["Duplicidade", "nenhuma usina repetida na mesma meia hora"]],
        "arquivos": [["ventojogadofora.ipynb", "A análise completa", "Jupyter ou o próprio GitHub"], ["app.py", "Painel interativo", "Streamlit"], ["preparar.py, analise.py, prever.py", "Preparo, contas e previsão", "Python"],
                     ["dados/", "Tabelas resumidas por dia, hora e motivo", "Python ou DuckDB"], ["baixar.py", "Baixa os arquivos do ONS (215 MB)", "Python"], ["saida/", "Resultados", "Excel"], ["tests/", "Sete testes", "pytest"]],
        "rodar": "Na pasta ventojogadofora: <code>pip install -r requirements.txt</code> e <code>streamlit run app.py</code> abre o painel com os dados que já vêm na pasta. Para refazer do zero: <code>python baixar.py</code>, <code>python preparar.py</code>, <code>python analise.py</code>, <code>python prever.py</code> e <code>python gerarpagina.py</code>. <code>python -m pytest -q</code> roda os testes.",
        "fonte": 'Fonte: ONS, <a href="https://dados.ons.org.br/dataset/restricao_coff_eolica_usi">restrição de operação de usinas eólicas</a> e custo marginal de operação semi-horário. O ONS pode revisar os números depois da publicação.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
