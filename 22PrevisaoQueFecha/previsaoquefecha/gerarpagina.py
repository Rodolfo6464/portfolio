"""Monta a página AbraAqui.html com os números de saida/."""
import json
from pathlib import Path

import pandas as pd

from previsao import AJUSTES, MODELOS, SAIDA

AQUI = Path(__file__).parent
VINHO, ROSA, CINZA = "#7A1F2B", "#C98A93", "#B8C2CC"
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def br(x, c=1):
    return f"{x:,.{c}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def dados():
    ler = lambda n: pd.read_csv(SAIDA / f"{n}.csv", sep=";")
    esc, tes, val, bur, fut, det, his = (ler(n) for n in ("escolha", "teste", "validacao", "buraco", "previsao", "testedetalhe", "historico"))
    m, a = esc.iloc[0]
    e = tes[(tes["modelo"] == m) & (tes["ajuste"] == a)].iloc[0]
    n = tes[(tes["modelo"] == "MesmoMes") & (tes["ajuste"] == "sem ajuste")].iloc[0]
    sem = tes[(tes["modelo"] == m) & (tes["ajuste"] == "sem ajuste")].iloc[0]
    niveis = [("País", "pais"), ("Regiões", "pais/regiao"), ("Estados", "pais/regiao/estado")]
    his["ds"], fut["ds"], det["ds"] = pd.to_datetime(his["ds"]), pd.to_datetime(fut["ds"]), pd.to_datetime(det["ds"])
    b = his[his["unique_id"] == "Brasil"].set_index("ds")["y"]
    fb = fut[fut["unique_id"] == "Brasil"].set_index("ds")["previsto"]
    dm = det[det["modelo"] == m]
    db = dm[dm["unique_id"] == "Brasil"].set_index("ds")
    eixo = pd.date_range("2024-01-01", fb.index.max(), freq="MS")
    pega = lambda s: [None if d not in s.index else round(float(s[d])) for d in eixo]
    ab = lambda d: f"{MESES[d.month - 1]} {d.year % 100}"
    ano = b[-12:].sum()
    est = fut[fut["unique_id"].str.count("/") == 2].groupby("unique_id")["previsto"].sum()
    ult = his[his["ds"] > his["ds"].max() - pd.DateOffset(months=12)].groupby("unique_id")["y"].sum()
    top = est.sort_values(ascending=False).head(12)
    rn = est["Brasil/Nordeste/RN"]
    faixa = {c: ((g["previsto"] - g["y"]).abs() / g["y"].clip(lower=1)).quantile(0.8) for c, g in dm.assign(n=dm["unique_id"].str.count("/")).groupby("n")}
    ajustes = tes[tes["modelo"] == m].sort_values("media")
    g = [
        {"tipo": "linhas", "titulo": f"De dezembro de 2026 a novembro de 2027, a previsão é de {br(fb.sum() / 1000)} mil vítimas graves; nos últimos 12 meses foram {br(ano / 1000)} mil",
         "sub": "Mortos e feridos graves por mês nas rodovias federais. Cada previsão usou só os dados anteriores ao seu período.", "legenda": [["real", CINZA], ["previsto no teste e daqui para a frente", VINHO]],
         "rotulos": [ab(d) for d in eixo], "ymin": 1500, "ymax": 3000, "passo": 500, "fmt": {},
         "series": [{"cor": CINZA, "v": pega(b)}, {"cor": VINHO, "v": pega(pd.concat([db["previsto"], fb]))}],
         "dicas": [f"<b>{ab(d)}</b>" + (f"real: {br(b[d], 0)}" if d in b.index else "") + (f"{'<br>' if d in b.index else ''}previsto: {br(pd.concat([db['previsto'], fb])[d], 0)}" if d in db.index or d in fb.index else "") for d in eixo]},
        {"tipo": "barras", "titulo": f"O modelo erra {br(100 * (1 - e['pais/regiao/estado'] / n['pais/regiao/estado']), 0)}% menos nos estados, mas empata no total do país",
         "sub": "Erro em 24 meses de teste, em parte do total real. A comparação é repetir o mesmo mês do ano anterior.", "legenda": [["repetir o ano anterior", CINZA], ["modelo", VINHO]],
         "linhas": [{"rotulo": r, "valor": f"{br(n[c])}% e {br(e[c])}%", "barras": [{"v": n[c], "cor": CINZA}, {"v": e[c], "cor": VINHO}], "dica": f"<b>{r}</b>repetir o ano anterior: {br(n[c], 2)}%<br>modelo: {br(e[c], 2)}%"} for r, c in niveis]},
        {"tipo": "barras", "titulo": "Fazer a soma fechar quase não muda o acerto; o ganho é ter um número só", "sub": f"Erro médio dos três níveis no teste, para o mesmo modelo ({MODELOS[m].lower()}), com cada forma de ajuste.",
         "linhas": [{"rotulo": AJUSTES[r["ajuste"]].capitalize(), "valor": br(r["media"], 2) + "%", "v": r["media"], "cor": VINHO if r["ajuste"] == a else CINZA,
                     "dica": f"<b>{AJUSTES[r['ajuste']].capitalize()}</b>país: {br(r['pais'], 2)}%<br>regiões: {br(r['pais/regiao'], 2)}%<br>estados: {br(r['pais/regiao/estado'], 2)}%" + ("<br>escolhido na validação" if r["ajuste"] == a else "")} for _, r in ajustes.iterrows()]},
        {"tipo": "tabela", "titulo": f"{top.index[0].split('/')[-1]} deve seguir como o estado com mais vítimas graves", "sub": "Doze estados com maior previsão para os próximos 12 meses, contra os 12 últimos.", "cab": ["Estado", "Últimos 12 meses", "Previsão", "Variação"],
         "linhas": [[i.split("/")[-1], br(ult[i], 0), br(x, 0), f"{'+' if x > ult[i] else ''}{br(100 * (x / ult[i] - 1))}%"] for i, x in top.items()]},
    ]
    mb = bur[bur["modelo"] == "ARIMA"].iloc[0]
    return {
        "titulo": "Previsão que fecha a conta",
        "resumo": "Previsão de mortos e feridos graves nas rodovias federais para cada estado, cada região e o país, em que a soma das partes é sempre igual ao todo.",
        "kpis": [[br(e["pais/regiao/estado"]) + "%", f"de erro nos estados, contra {br(n['pais/regiao/estado'])}% ao repetir o ano anterior"], [br(e["pais"]) + "%", f"de erro no país, empate com os {br(n['pais'])}% da regra simples"],
                 [br(mb["max"], 0) + "%", "foi a maior diferença entre a soma dos estados e o país antes do ajuste, no ARIMA"], ["33", "séries que somam certo em todos os meses"]],
        "graficos": g,
        "perguntas": [
            ["Por que a soma não fecha sozinha?", "Porque cada série é prevista em separado. O total do país pode dizer uma coisa e a soma dos estados, outra. Quem recebe os dois números não sabe em qual confiar."],
            ["Como o ajuste funciona?", "Ele combina as previsões de todos os níveis e dá mais peso às que costumam errar menos. O resultado é o conjunto coerente mais próximo do que cada nível previu."],
            ["Então a regra simples bastaria?", f"Para o país, sim: repetir o ano anterior erra {br(n['pais'])}%, e o modelo, {br(e['pais'])}%. O modelo compensa nos estados, onde o ano anterior tem muito ruído."],
            ["O método escolhido foi o melhor no teste?", f"Não. Na validação venceu a combinação ótima; no teste, somar os estados foi um pouco melhor ({br(ajustes.iloc[0]['media'], 2)}% contra {br(e['media'], 2)}%). Mantive a escolha feita antes de ver o teste."],
            ["Qual a margem?", f"No teste, em oito de cada dez meses o erro ficou dentro de {br(100 * faixa[0], 0)}% no país, {br(100 * faixa[1], 0)}% nas regiões e {br(100 * faixa[2], 0)}% nos estados."],
            ["E o Rio Grande do Norte?", f"A previsão é de {br(rn, 0)} vítimas graves em 12 meses, contra {br(ult['Brasil/Nordeste/RN'], 0)} nos últimos 12."],
            ["Quais são os limites?", "O modelo só conhece o passado: não sabe de obras, fiscalização, feriados que mudam de mês nem mudança de velocidade. São quatro períodos de avaliação, dois para escolher e dois para testar."]],
        "passos": [
            ["Montar a hierarquia", "Um país, cinco regiões e 27 estados, mês a mês desde janeiro de 2007."],
            ["Prever cada série", "Suavização exponencial, ARIMA e Theta, a média dos três e a regra simples, com a biblioteca StatsForecast."],
            ["Fazer a soma fechar", "Quatro formas de ajuste, do somar os estados à combinação ótima (MinTrace)."],
            ["Escolher sem olhar o teste", "O método sai de dois períodos de 12 meses; os dois seguintes ficam só para medir."],
            ["Prever 12 meses", "Com o método escolhido e todos os dados até novembro de 2026."]],
        "conferencia": [
            ["Vítimas de 2025 contra o projeto 16", "26.061 nas duas contas"], ["Soma dos estados, regiões e país", "igual em todos os meses, métodos e ajustes"],
            ["Ajuste refeito com álgebra de matrizes", "igual ao da biblioteca"], ["Previsão sem ver o futuro", "um teste multiplica por cinco os dados posteriores ao corte e nada muda"]],
        "arquivos": [["previsao.py", "Hierarquia, modelos, ajuste e placar", "Python"], ["dados/vitimas.csv", "Mortos e feridos graves por estado e mês", "Excel"], ["saida/", "Previsões e placares", "Excel"], ["tests/", "Seis testes", "pytest"]],
        "rodar": "Na pasta previsaoquefecha: <code>pip install -r requirements.txt</code>, <code>python previsao.py</code> (cerca de cinco minutos) e <code>python gerarpagina.py</code>. <code>python -m pytest -q</code> roda os testes. A base por estado foi tirada dos arquivos do projeto Onde a estrada mata.",
        "fonte": 'Fonte: Polícia Rodoviária Federal, <a href="https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf">dados abertos de acidentes</a>, janeiro de 2007 a novembro de 2026.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
