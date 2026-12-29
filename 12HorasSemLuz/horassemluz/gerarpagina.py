"""Monta a página AbraAqui.html com os números de saida/brasil."""
import csv
import json
from pathlib import Path

AQUI = Path(__file__).parent
VINHO, ROSA, CINZA = "#7A1F2B", "#C98A93", "#B8C2CC"


def ler(nome):
    def num(v):
        try:
            return float(v)
        except ValueError:
            return v
    with open(AQUI / "saida" / "brasil" / f"{nome}.csv", encoding="utf-8") as f:
        return [{k: num(v) for k, v in l.items()} for l in csv.DictReader(f, delimiter=";")]


def br(x, c=1):
    return f"{x:,.{c}f}".replace(",", "#").replace(".", ",").replace("#", ".")


NOMES = {"ARVORE OU VEGETACAO": "Árvore ou vegetação", "VENTO": "Vento", "DESCARGA ATMOSFERICA": "Raio",
         "FALHA DE MATERIAL OU EQUIPAMENTO": "Falha de material ou equipamento", "NAO IDENTIFICADA": "Causa não identificada",
         "ANIMAIS": "Animais", "NAO CLASSIFICADA": "Não classificada", "OBJETO NA REDE": "Objeto na rede", "PREVENTIVA": "Manutenção preventiva",
         "DESLIGAMENTO PARA MANUTENCAO EMERGENCIAL": "Manutenção emergencial", "PARA MELHORIA": "Obra de melhoria", "ABALROAMENTO": "Batida em poste"}
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def dados():
    b24, b25 = ler("brasil")
    c24, c25 = ler("conferencia")
    s25 = ler("conferenciasemlacunas")[1]
    l25 = ler("limites")[1]
    k25 = ler("concentracao")[1]
    rep = ler("repeticao")[1]
    dist = [d for d in ler("distribuidoras") if d["ano"] == 2025]
    grandes = sorted([d for d in dist if d["consumidores"] >= 1e6], key=lambda d: -d["total sem luz"])[:15]
    cos = next(d for d in dist if d["distribuidora"] == "COSERN")
    causas = [c for c in ler("causas") if c["ano"] == 2025]
    meses = ler("meses")
    rn = [r for r in ler("potiguar") if r["ano"] == 2025][:10]
    lac = ler("lacunas")
    fora = b25["total sem luz"] - b25["conta no DEC"]
    tres = sum(c["parte (%)"] for c in causas[:3])
    g = [
        {"tipo": "colunas", "titulo": f"O consumidor médio ficou {br(b25['total sem luz'])} horas sem luz em 2025, e {br(fora)} delas não entram no indicador",
         "sub": "Horas por consumidor no ano, por motivo registrado pela distribuidora.", "pilha": True,
         "legenda": [["conta no DEC", VINHO], ["situação de emergência", ROSA], ["dia crítico", CINZA], ["origem externa", "#7C8B99"]],
         "rotulos": ["2024", "2025"], "max": 22, "grade": [0, 5, 10, 15, 20], "fmt": {"suf": " h"},
         "series": [{"cor": c, "v": [b24[k], b25[k]]} for c, k in ((VINHO, "conta no DEC"), (ROSA, "emergencia"), (CINZA, "dia critico"), ("#7C8B99", "origem externa"))],
         "dicas": [f"<b>{int(b['ano'])}: {br(b['total sem luz'], 2)} horas</b>conta no DEC: {br(b['conta no DEC'], 2)}<br>emergência: {br(b['emergencia'], 2)}<br>dia crítico: {br(b['dia critico'], 2)}<br>origem externa: {br(b['origem externa'], 2)}" for b in (b24, b25)]},
        {"tipo": "barras", "titulo": f"Entre as grandes, {grandes[0]['distribuidora']} teve o maior tempo real sem luz em 2025",
         "sub": "Distribuidoras com mais de 1 milhão de consumidores. Horas por consumidor: o que conta no indicador e o total.",
         "legenda": [["conta no DEC", ROSA], ["total sem luz", VINHO]],
         "linhas": [{"rotulo": d["distribuidora"], "valor": br(d["total sem luz"]) + " h", "barras": [{"v": d["dec refeito"], "cor": ROSA}, {"v": d["total sem luz"], "cor": VINHO}],
                     "dica": f"<b>{d['distribuidora']}</b>conta no DEC: {br(d['dec refeito'], 2)} h<br>total sem luz: {br(d['total sem luz'], 2)} h<br>posição entre as 52: {int(d['posicao pelo dec'])}ª pelo DEC, {int(d['posicao pelo total'])}ª pelo total (1ª é a melhor)<br>{br(d['consumidores'] / 1e6)} milhões de consumidores"} for d in grandes]},
        {"tipo": "linhas", "titulo": "O que fica fora da conta varia com os temporais; o indicador quase não se mexe",
         "sub": "Horas por consumidor em cada mês, no Brasil.", "legenda": [["conta no DEC", ROSA], ["fora da conta", VINHO]],
         "rotulos": [f"{MESES[int(m['mes']) - 1]} {int(m['ano']) % 100}" for m in meses], "ymin": 0, "ymax": 2, "passo": 0.5, "fmt": {"c": 1, "suf": " h"},
         "series": [{"cor": ROSA, "v": [m["conta no DEC"] for m in meses]}, {"cor": VINHO, "v": [m["fora da conta"] for m in meses]}],
         "dicas": [f"<b>{MESES[int(m['mes']) - 1]} de {int(m['ano'])}</b>conta no DEC: {br(m['conta no DEC'], 2)} h<br>fora da conta: {br(m['fora da conta'], 2)} h" for m in meses]},
        {"tipo": "barras", "titulo": f"Árvore, vento e falha de equipamento somam {br(tres, 0)}% das horas sem luz de 2025",
         "sub": "Parte do total de horas, já com as grafias diferentes da mesma causa unificadas.",
         "linhas": [{"rotulo": NOMES.get(c["fato"], c["fato"].capitalize()), "valor": br(c["parte (%)"]) + "%", "v": c["parte (%)"], "cor": VINHO if i < 3 else CINZA,
                     "dica": f"<b>{NOMES.get(c['fato'], c['fato'].capitalize())}</b>{br(c['milhoes de horas'], 0)} milhões de horas de consumidor<br>{br(c['interrupcoes'], 0)} registros"} for i, c in enumerate(causas[:10])]},
        {"tipo": "tabela", "titulo": f"No Rio Grande do Norte, {rn[0]['nome'].title()} foi o conjunto com mais horas sem luz em 2025",
         "sub": "Dez conjuntos da Cosern com maior tempo total. O limite da ANEEL vale para o DEC, não para o total.",
         "cab": ["Conjunto", "Consumidores", "DEC (h)", "Limite (h)", "Total sem luz (h)"],
         "linhas": [[r["nome"].title(), br(r["consumidores"], 0), br(r["dec"]), br(r["limite"], 0), br(r["total sem luz"])] for r in rn]},
    ]
    return {
        "titulo": "Horas sem luz",
        "resumo": f"Refiz do zero, em SQL, o indicador oficial de falta de energia a partir de {br((rep['linhas unicas'] + ler('repeticao')[0]['linhas unicas']) / 1e6)} milhões de registros da ANEEL. O cálculo bate com o oficial e mostra o que ele não conta.",
        "kpis": [[br(b25["conta no DEC"]) + " h", f"sem luz por consumidor em 2025 na regra do indicador (oficial: {br(c25['dec oficial'])})"], [br(b25["total sem luz"]) + " h", "somando emergências, dias críticos e causas externas"],
                 [br(s25["iguais ate 3 minutos (%)"]) + "%", "dos conjuntos e meses de 2025 iguais ao oficial, com até 3 minutos de diferença"], ["2x", "é quanto o resultado de 2025 dobraria sem tirar as linhas repetidas"]],
        "graficos": g,
        "perguntas": [
            ["O que é o DEC?", "É o número de horas que cada consumidor ficou sem energia, em média. Soma-se consumidores atingidos vezes horas e divide-se pelo total de consumidores do conjunto elétrico. Só contam interrupções de 3 minutos ou mais."],
            ["A distribuidora está escondendo horas?", f"Não. A regra da ANEEL permite separar emergências e dias críticos, e a própria ANEEL publica essas parcelas. O ponto é outro: quem olha só o DEC vê {br(b25['conta no DEC'])} horas, e o consumidor viveu {br(b25['total sem luz'])}."],
            ["Qual foi o erro na base oficial?", f"O arquivo de 2025 traz {br(rep['linhas'] / 1e6)} milhões de linhas, mas só {br(rep['linhas unicas'] / 1e6)} milhões são diferentes: todas aparecem em número par. Conferi no Parquet e no ZIP, e os dois vêm assim. O de 2024 não tem esse problema."],
            ["Onde o cálculo não bate?", f"Em {len(lac)} meses de distribuidoras que têm DEC publicado e nenhum registro no arquivo, como Copel em junho e Enel RJ em novembro de 2025. Por isso o total dessas duas está subestimado. Sobram diferenças pontuais, como na Cooperaliança."],
            ["Quantos conjuntos passam do limite?", f"Pelo DEC, {br(l25['acima do limite pelo dec (%)'])}% dos {br(l25['conjuntos'], 0)} conjuntos passaram do limite em 2025. Pelo tempo total seriam {br(l25['acima do limite pelo total (%)'])}%, mas o limite não foi feito para essa conta: serve só de comparação."],
            ["As faltas são muitas ou poucas grandes?", f"Poucas grandes. O 1% maior das interrupções responde por {br(k25['1% maiores (%)'])}% das horas, e os 10% maiores, por {br(k25['10% maiores (%)'])}%."],
            ["Como está o Rio Grande do Norte?", f"Em 2025 a Cosern teve {br(cos['dec refeito'])} horas pelo DEC e {br(cos['total sem luz'])} no total, a {int(cos['posicao pelo total'])}ª melhor entre as 52 distribuidoras do arquivo. Nenhum dos 59 conjuntos passou do limite no ano."]],
        "passos": [
            ["Ler e desconfiar", "O primeiro SQL conta as cópias de cada linha antes de qualquer soma. Foi assim que a duplicação de 2025 apareceu."],
            ["Limpar", "Duração em horas, corte de 3 minutos, motivo agrupado e causa padronizada: a mesma causa vem escrita com ponto e vírgula, hífen ou barra, com e sem acento."],
            ["Refazer o indicador", "Consumidores vezes horas, por conjunto e mês, dividido pelos consumidores do conjunto."],
            ["Comparar com o oficial", "Diferença por conjunto e mês, lista das distribuidoras que divergem e dos meses que faltam no arquivo."],
            ["Analisar", "Funções de janela para posição, concentração e causas; limite da ANEEL por conjunto."]],
        "conferencia": [
            ["DEC do Brasil em 2024", f"{br(c24['dec oficial'], 2)} h na base, igual às <a href='https://www.folhape.com.br/economia/consumidores-ficaram-em-media-1024-horas-sem-energia-no-ano-de/401915/'>10,24 h divulgadas pela ANEEL</a>; {br(c24['dec refeito'], 2)} h refeito".replace("'", '"')],
            ["DEC do Brasil em 2025", f'{br(c25["dec oficial"], 2)} h na base, igual às <a href="https://mercadoeconsumo.com.br/15/04/2026/economia/consumidores-ficaram-93-horas-em-media-sem-energia-em-2025-diz-aneel/amp/">9,3 h divulgadas pela ANEEL</a>; {br(c25["dec refeito"], 2)} h refeito'],
            ["Diferença de 2025 sem os meses que faltam", f"{br(s25['diferenca (%)'], 2)}% no total de {br(s25['conjuntos mes'], 0)} conjuntos e meses"],
            ["Mesmo cálculo refeito em Polars", "igual ao SQL na amostra do Rio Grande do Norte, em teste automatizado"]],
        "arquivos": [["sql/", "Os cinco arquivos SQL, em ordem", "Qualquer editor"], ["rodar.py", "Executa o SQL no DuckDB", "Python"], ["baixar.py", "Baixa a base completa da ANEEL (780 MB)", "Python"],
                     ["dados/amostra/", "Base do Rio Grande do Norte, pronta para rodar", "DuckDB ou Python"], ["saida/brasil/", "Resultados do Brasil", "Excel"], ["tests/", "Seis testes", "pytest"]],
        "rodar": "Na pasta horassemluz: <code>pip install -r requirements.txt</code> e <code>python rodar.py</code> roda a amostra do RN em segundos. Para o Brasil: <code>python baixar.py</code> e <code>python rodar.py completo</code>. <code>python -m pytest -q</code> roda os testes.",
        "fonte": 'Fonte: ANEEL, <a href="https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao">interrupções</a> e <a href="https://dadosabertos.aneel.gov.br/dataset/indicadores-coletivos-de-continuidade-dec-e-fec">indicadores de continuidade</a>, arquivos de novembro e dezembro de 2026.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
