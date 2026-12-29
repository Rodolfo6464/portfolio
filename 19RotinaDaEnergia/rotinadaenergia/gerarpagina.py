"""Monta a página AbraAqui.html com o boletim e as tabelas de saida/."""
import csv
import json
from pathlib import Path

AQUI = Path(__file__).parent
VINHO, ROSA, CINZA = "#7A1F2B", "#C98A93", "#B8C2CC"
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def br(x, c=1):
    return f"{x:,.{c}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def ler(p):
    return list(csv.DictReader(open(AQUI / p, encoding="utf-8"), delimiter=";"))


def dados():
    b = json.loads((AQUI / "saida" / "boletim.json").read_text(encoding="utf-8"))
    mes = [r for r in ler("saida/mensal.csv") if r["subsistema"] == "NE"]
    dia = [r for r in ler("saida/diario.csv") if r["subsistema"] == "NE"]
    q = [r for r in ler("saida/qualidade.csv") if r["situacao"] != "ok"]
    outra = {r["dia"]: float(r["vento na outra base (GWh)"]) for r in ler("dados/ventooutrabase.csv")}
    por = {r["dia"]: r for r in dia}
    ok = [r for r in dia if r["situacao"] == "ok"]
    a26 = [r for r in ok if r["dia"][:4] == "2026"]
    p26 = 100 * sum(float(r["eolica"]) + float(r["solar"]) for r in a26) / sum(float(r["carga"]) for r in a26)
    h26 = 100 * sum(int(r["horascobertas"]) for r in a26) / (24 * len(a26))
    f = {x["fonte"]: x for x in b["fontes"]}
    ab = lambda d: f"{MESES[int(d[5:7]) - 1]} {d[2:4]}"
    dbr = lambda d: f"{d[8:10]}/{d[5:7]}/{d[:4]}"
    falta = [(d, float(por[d]["eolica"]), v) for d, v in outra.items()]
    acima = sum(float(r["ventoesol"]) > 100 for r in mes)
    ordem = ["vento", "sol", "água", "térmicas", "consumo", "energia enviada a outras regiões"]
    g = [
        {"tipo": "barras", "titulo": f"Boletim de {dbr(b['dia'])}: " + b["resumo"].split(", ", 1)[1].split(". ")[0],
         "sub": "Energia do Nordeste no último dia confiável, em GWh, e média dos mesmos dias da semana nas quatro semanas anteriores.", "legenda": [["média", CINZA], ["no dia", VINHO]],
         "linhas": [{"rotulo": n.capitalize(), "valor": br(f[n]["GWh"], 0), "barras": [{"v": f[n]["media"], "cor": CINZA}, {"v": f[n]["GWh"], "cor": VINHO}],
                     "dica": f"<b>{n.capitalize()}</b>no dia: {br(f[n]['GWh'])} GWh<br>média: {br(f[n]['media'])} GWh<br>variação: {br(f[n]['variacao'])}%"} for n in ordem]},
        {"tipo": "barras", "titulo": "Sem os testes, a rotina anunciaria três quedas de vento que não existiram",
         "sub": "Vento do Nordeste, em GWh, no arquivo do balanço e em outra base do próprio ONS, usada no projeto O vento jogado fora.", "legenda": [["arquivo do balanço", VINHO], ["outra base do ONS", CINZA]],
         "linhas": [{"rotulo": dbr(d), "valor": f"{br(v, 0)} e {br(o, 0)}", "barras": [{"v": v, "cor": VINHO}, {"v": o, "cor": CINZA}], "dica": f"<b>{dbr(d)}</b>arquivo do balanço: {br(v)} GWh<br>outra base: {br(o, 0)} GWh<br>o dia ficou em quarentena"} for d, v, o in falta]},
        {"tipo": "colunas", "titulo": f"Vento e sol superaram o consumo do Nordeste em {acima} dos {len(mes)} meses",
         "sub": "Geração de vento e sol sobre o consumo da região, por mês, sem os dias em quarentena. O que sobra vai para outras regiões.", "rotulos": [ab(r["mes"]) for r in mes], "girar": True, "max": 160, "grade": [0, 50, 100, 150], "ref": 100, "fmt": {"suf": "%"},
         "series": [{"v": [float(r["ventoesol"]) for r in mes], "cores": [VINHO if float(r["ventoesol"]) > 100 else CINZA for r in mes]}],
         "dicas": [f"<b>{ab(r['mes'])}</b>vento e sol: {br(float(r['ventoesol']))}% do consumo<br>horas em que cobriram todo o consumo: {br(100 * int(r['horascobertas']) / int(r['horas']), 0)}%<br>dias em quarentena: {r['emquarentena']}" for r in mes]},
        {"tipo": "tabela", "titulo": f"{len(q)} dias de 2026 foram para a quarentena automática", "sub": "Diferença entre geração, consumo e troca de energia, em parte do consumo do dia. O limite é 2%.",
         "cab": ["Dia", "Situação", "Onde", "Diferença"], "linhas": [[dbr(r["dia"]), r["situacao"], "Nordeste" if r["onde"] == "NE" else r["onde"], br(100 * float(r["piorsobra"]), 0) + "%"] for r in q]},
    ]
    return {
        "titulo": "Rotina diária da energia",
        "resumo": "Todo dia, a rotina baixa os dados do operador do sistema elétrico, testa, separa o que veio errado e publica um boletim do Nordeste. Se algo falha, ela para e mantém o boletim anterior.",
        "kpis": [["22", "passos do dbt por dia, 17 deles testes de qualidade"], [str(len(q)), "dias com dado errado barrados em 2026"], [br(p26, 0) + "%", "foi quanto vento e sol geraram frente ao consumo do Nordeste em 2026, até 26 de dezembro"], [br(h26, 0) + "%", "das horas de 2026 tiveram vento e sol acima do consumo da região"]],
        "graficos": g,
        "perguntas": [
            ["O que acontece quando o dado vem errado?", "O dia vai para quarentena: continua guardado, mas não entra em médias nem no boletim. O teste compara geração, consumo e troca de energia de cada região; quando não fecham em 2%, algo está faltando."],
            ["E quando o ONS corrige um dia antigo?", "A rotina guarda uma assinatura de cada dia. Se o conteúdo muda, só aquele dia é trocado, e a versão anterior fica registrada. Rodar duas vezes não duplica nada."],
            ["Qual foi a armadilha mais escondida?", "Desde 2026 o código da região vem com espaços no fim. Quem filtra por NE perde o ano inteiro, sem nenhuma mensagem de erro. Um teste garante que os 725 dias aparecem."],
            ["O Airflow foi executado de verdade?", "Sim, com o Airflow 3.4. A execução normal passou nos quatro passos. Em outra, provoquei uma falha: ele não publicou, gravou o aviso e manteve o boletim."],
            ["Dá para rodar sem Airflow?", "Dá. O arquivo rodar.py executa os mesmos passos em qualquer computador com Python. O Airflow serve para agendar, tentar de novo e avisar; no Windows, ele precisa do WSL."],
            ["A rotina está no ar todo dia?", "Não. Ela está pronta para agendar; a página mostra a última execução, de 29/12/2026."]],
        "passos": [
            ["Baixar", "Só baixa se o servidor disser que o arquivo mudou. O arquivo novo troca o antigo de uma vez, para ninguém ler pela metade."],
            ["Carregar", "DuckDB recebe apenas os dias novos ou corrigidos, dentro de uma transação."],
            ["Transformar e testar", "dbt com cinco modelos e 17 testes: horas repetidas, dias faltando, dado velho, soma das regiões e balanço de energia."],
            ["Publicar", "Só acontece se nenhum teste falhar."],
            ["Agendar", "Airflow com três novas tentativas, espera crescente e aviso de falha."]],
        "conferencia": [
            ["Boletim refeito direto do arquivo do ONS", "vento do dia e média iguais, em teste automatizado"],
            ["Dias barrados conferidos em outra base", "o vento existiu: 316, 256 e 284 GWh, contra 11, 4 e 5 no arquivo"],
            ["Falhas simuladas", "dado repetido, corrigido, faltando, velho e com vento zerado: todas tratadas"],
            ["Soma das quatro regiões contra o total do Brasil", "consumo igual em todos os 725 dias"]],
        "arquivos": [["rodar.py", "Roda a rotina inteira uma vez", "Python"], ["dags/rotinaenergia.py", "O agendamento", "Airflow"], ["pipeline/", "Baixar, carregar e publicar", "Python"], ["dbt/", "Modelos e testes em SQL", "dbt"],
                     ["saida/", "Boletim e tabelas do último dia", "Excel ou navegador"], ["tests/", "Nove testes, com falhas simuladas", "pytest"]],
        "rodar": "Na pasta rotinadaenergia: <code>pip install -r requirements.txt</code> e <code>python rodar.py</code>. O teste de dado recente para a rotina se o ONS estiver mais de quatro dias atrasado. <code>python -m pytest -q</code> roda os testes. Para agendar, em Linux ou WSL: instale <code>requirementsairflow.txt</code> em outro ambiente, aponte a pasta de DAGs para <code>dags</code> e defina ROTINA_PYTHON e ROTINA_DBT com os caminhos do primeiro ambiente.",
        "fonte": 'Fonte: ONS, <a href="https://dados.ons.org.br/dataset/balanco-energia-subsistema">balanço de energia nos subsistemas</a>, dados horários até 26/12/2026.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
