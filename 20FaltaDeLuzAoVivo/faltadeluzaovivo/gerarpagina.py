"""Monta a página AbraAqui.html com os números de saida/."""
import csv
import json
from pathlib import Path

import duckdb

from regras import DADOS, SAIDA

AQUI = Path(__file__).parent
VINHO, ROSA, CINZA = "#7A1F2B", "#C98A93", "#B8C2CC"
ESTADO = {"COSERN": "Cosern (RN)", "COELBA": "Coelba (BA)", "ELETROPAULO": "Enel São Paulo", "ERO": "Energisa Rondônia", "EMT": "Energisa Mato Grosso", "EMS": "Energisa Mato Grosso do Sul", "EPB": "Energisa Paraíba",
          "ESE": "Energisa Sergipe", "EAC": "Energisa Acre", "ESS": "Energisa Sul-Sudeste", "ETO": "Energisa Tocantins", "LIGHT SESA": "Light (RJ)", "CEMIG-D": "Cemig (MG)", "ENEL CE": "Enel Ceará", "ENEL RJ": "Enel Rio",
          "CELESC": "Celesc (SC)", "CEEE-D": "CEEE (RS)", "EQUATORIAL MA": "Equatorial Maranhão", "EQUATORIAL AL": "Equatorial Alagoas", "EQUATORIAL GO": "Equatorial Goiás", "EQUATORIAL PA": "Equatorial Pará", "EQUATORIAL PI": "Equatorial Piauí"}


def br(x, c=1):
    return f"{x:,.{c}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def ler(n):
    return list(csv.DictReader(open(SAIDA / f"{n}.csv", encoding="utf-8"), delimiter=";"))


def dados():
    curva = [(r["instante"][11:16], int(r["sem luz"])) for r in ler("curva")]
    rel = [{**r, "atingidos": int(r["atingidos"]), "parte": float(r["parte"]), "quase": float(r["quase"]), "metade": float(r["metade"])} for r in ler("religamento")]
    al = [r for r in ler("alertas") if r["janela"] == "2025-10-14 00:30"]
    nac, lim, loc = ler("nacional")[0], ler("limites"), ler("locais2025")
    total = duckdb.execute(f"select sum(consumidores) from '{(DADOS / 'distribuidoras.parquet').as_posix()}'").fetchone()[0]
    pico = max(c for _, c in curva)
    h130 = next(c for t, c in curva if t == "01:30")
    porhora = {}
    for r in al:
        porhora.setdefault(r["alerta"][11:16], []).append(r["distribuidora"])
    acum, passos = 0, []
    for t in sorted(porhora):
        acum += len(porhora[t])
        passos.append((t, acum, porhora[t]))
    maiores = sorted(rel, key=lambda r: -r["atingidos"])[:16]
    maiores = sorted(maiores, key=lambda r: r["quase"])
    cos = next(r for r in rel if r["distribuidora"] == "COSERN")
    nome = lambda d: ESTADO.get(d, d)
    g = [
        {"tipo": "linhas", "titulo": f"Em cinco minutos, {br(pico / 1e6)} milhões de consumidores ficaram sem luz; uma hora depois, {br(h130 / 1e6)} milhão" if h130 < 2e6 else f"Em cinco minutos, {br(pico / 1e6)} milhões de consumidores ficaram sem luz; uma hora depois, {br(h130 / 1e6)} milhões",
         "sub": "Consumidores sem luz por causa das faltas que começaram entre 00:30 e 00:35 de 14/10/2025, em milhões. Horário de Brasília.", "rotulos": [t for t, _ in curva if t <= "03:30"], "ymin": 0, "ymax": 12, "passo": 3, "fmt": {"suf": " mi"},
         "series": [{"cor": VINHO, "v": [round(c / 1e6, 3) for t, c in curva if t <= "03:30"]}], "dicas": [f"<b>{t}</b>{br(c / 1e6, 2)} milhões sem luz" for t, c in curva if t <= "03:30"]},
        {"tipo": "colunas", "titulo": f"O detector daria o alerta nacional às {nac['alerta'][11:16]}, dois minutos depois do início",
         "sub": "Distribuidoras em alerta a cada minuto do replay. Os avisos chegam atrasados e fora de ordem, com atrasos hipotéticos. O alerta nacional pede cinco.", "rotulos": [t for t, _, _ in passos], "max": 40, "grade": [0, 10, 20, 30, 40], "ref": 5, "fmt": {},
         "series": [{"v": [n for _, n, _ in passos], "cor": VINHO}], "dicas": [f"<b>{t}</b>{n} distribuidoras em alerta<br>novas: {', '.join(nome(x) for x in l[:6])}{' e mais ' + str(len(l) - 6) if len(l) > 6 else ''}" for t, n, l in passos]},
        {"tipo": "barras", "titulo": f"Religar 90% levou de {br(min(r['quase'] for r in maiores), 0)} a {br(max(r['quase'] for r in maiores), 0)} minutos entre as mais atingidas; na Cosern, {br(cos['quase'], 0)}",
         "sub": "Minutos até a luz voltar para 90% dos consumidores atingidos, nas 16 distribuidoras com mais gente sem luz.",
         "linhas": [{"rotulo": nome(r["distribuidora"]), "valor": br(r["quase"], 0) + " min", "v": r["quase"], "cor": VINHO if r["distribuidora"] == "COSERN" else CINZA,
                     "dica": f"<b>{nome(r['distribuidora'])}</b>atingidos: {br(r['atingidos'], 0)} ({br(r['parte'])}% dos consumidores)<br>metade religada em {br(r['metade'], 0)} min<br>90% em {br(r['quase'], 0)} min"} for r in maiores]},
        {"tipo": "tabela", "titulo": "Nenhum alerta nacional falso em 2024, e só o apagão real em 2025", "sub": "Alertas nacionais em cada ano conforme a regra: parte dos consumidores que perde a luz em 5 minutos e número de distribuidoras ao mesmo tempo. Usei 2% e cinco.",
         "cab": ["Parte dos consumidores", "Distribuidoras", "Alertas em 2024", "Alertas em 2025"], "linhas": [[br(100 * float(l["parte"])) + "%", l["distribuidoras"], l["alertas nacionais 2024"], l["alertas nacionais 2025"]] for l in lim if float(l["parte"]) <= 0.02]},
    ]
    return {
        "titulo": "Falta de luz ao vivo",
        "resumo": "Detector de apagão que processa os avisos minuto a minuto, com Spark Structured Streaming. Testado com o apagão nacional de 14 de outubro de 2025, reproduzido a partir dos registros da ANEEL.",
        "kpis": [["2 min", "do início do apagão ao alerta nacional, no replay"], [br(pico / 1e6) + " mi", f"de consumidores sem luz no pico, {br(100 * pico / total, 0)}% do total das distribuidoras analisadas"], ["0", "alertas nacionais falsos em dois anos de dados"], [str(len(al)), "distribuidoras em alerta na mesma janela de 5 minutos"]],
        "graficos": g,
        "perguntas": [
            ["Isto roda com dados ao vivo?", "Não. A ANEEL publica as interrupções meses depois. É um replay: os registros de 14/10/2025 são enviados ao programa minuto a minuto, como se estivessem acontecendo. O atraso de cada aviso é hipotético."],
            ["Qual foi a armadilha?", "Cada distribuidora registra na própria hora local. Mato Grosso, Mato Grosso do Sul, Rondônia, Amazonas e Roraima aparecem às 23:31 e o Acre às 22:31. Sem corrigir, o mesmo apagão viraria dois, com um alerta nacional falso uma hora antes."],
            ["Como o detector decide?", "A cada janela de 5 minutos, soma os consumidores que perderam a luz em cada distribuidora. Se passar de 2% do total dela, é um alerta local. Com cinco distribuidoras em alerta na mesma janela, é nacional."],
            ["E os avisos atrasados?", f"A janela fica aberta por 30 minutos. {nac['descartados por atraso']} dos 7.486 avisos chegaram depois disso e foram descartados. O alerta não muda, porque sai com os primeiros avisos."],
            ["Por que não Kafka?", "Kafka seria a entrada natural numa empresa, mas eu não o executei neste projeto. O programa lê arquivos de um minuto; para usar Kafka, muda só a linha de leitura."],
            ["Quais são os limites?", f"Só há um apagão nacional nos dois anos, então não dá para medir quantos o detector perderia. Os alertas locais são muitos, {br(sum(int(x['alertas']) for x in loc), 0)} em 2025, porque quedas grandes em uma distribuidora são comuns. O horário depende do que cada empresa registrou."]],
        "passos": [
            ["Preparar", "18,9 milhões de registros de 2024 e 2025, sem as linhas repetidas de 2025 e com todas as horas em Brasília."],
            ["Escolher os limites", "A regra foi escolhida para não dar alarme falso em 2024 e depois conferida em 2025."],
            ["Simular a chegada", "7.486 avisos com atraso sorteado, fora de ordem, em arquivos de um minuto, das 23:50 às 02:00."],
            ["Processar em fluxo", "Spark Structured Streaming com janelas de 5 minutos, espera por atrasados e estado gravado em disco."],
            ["Medir a noite", "Com os dados completos: quantos sem luz a cada momento e quanto cada distribuidora levou para religar."]],
        "conferencia": [
            ["Fluxo no Spark contra cálculo em lote", "mesmos consumidores e mesmos avisos em todas as janelas, quando nada é descartado"],
            ["Tamanho e hora do apagão", f'{br(100 * pico / total, 0)}% dos consumidores na base; o ONS informou <a href="https://agenciainfra.com/blog/apagao-em-14-de-outubro-afetou-11-da-demanda-de-energia-diz-ons/">11% da demanda</a>, com início às 0h31, o mesmo minuto da base'],
            ["Fuso horário", "seis distribuidoras de outros fusos caem no mesmo intervalo de três minutos depois da correção"],
            ["Dois anos de janelas", "um único alerta nacional, na hora do apagão real"]],
        "arquivos": [["fluxo.py", "O detector em Spark", "Python e Java 17"], ["simular.py", "Reproduz a chegada dos avisos", "Python"], ["regras.py", "Regras e escolha dos limites", "Python"], ["noite.py", "Curva da noite e religamento", "Python"], ["preparar.py e baixar.py", "Base completa da ANEEL (680 MB)", "Python"],
                     ["dados/", "A noite do apagão e as janelas de dois anos, já prontas", "DuckDB ou Python"], ["saida/", "Alertas, curva e religamento", "Excel"], ["tests/", "Oito testes", "pytest"]],
        "rodar": "Instale o Java 17. Na pasta faltadeluzaovivo: <code>pip install -r requirements.txt</code>, <code>python simular.py</code> e <code>python fluxo.py</code> (cerca de um minuto). Os outros programas não precisam de Java. <code>python -m pytest -q</code> roda os testes. O Spark foi testado em Linux.",
        "fonte": 'Fonte: ANEEL, <a href="https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao">interrupções de energia elétrica nas redes de distribuição</a>, 39 distribuidoras com 100 mil consumidores ou mais.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
