"""Monta a página AbraAqui.html com os números de saida/."""
import csv
import json
from pathlib import Path

AQUI = Path(__file__).parent
VINHO, ROSA, CINZA = "#7A1F2B", "#C98A93", "#B8C2CC"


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
    Q = {r["resultado"]: r["count"] for r in ler("qualidade")}; P = {r["item"]: r["linhas"] for r in ler("prata")}; T = ler("tempos"); st = ler("situacao"); an = ler("ano"); fa = ler("faltarn")
    total = sum(Q.values()); val = Q["passou"]; som = lambda **k: sum(r["count"] for r in st if all(r[c] == v for c, v in k.items()))
    ativos = som(situacao=2); matriz = som(matriz="True"); ma = som(matriz="True", situacao=2); mei = som(matriz="True", situacao=2, mei="True")
    A = lambda y, f, m=None: sum(r["count"] for r in an if r["ano"] == y and r["fato"] == f and (m is None or r["mei"] == m))
    anos = list(range(2010, 2027)); mi = lambda x, c=1: br(x / 1e6, c)
    bronze = [r for r in T if r["etapa"].startswith("bronze")]; seg = sum(r["segundos"] for r in T); lidas = sum(r["linhas"] for r in bronze)
    ult = 2025; topo = fa[:10]
    funil = [("Empresas no cadastro", matriz, CINZA, "uma linha por empresa, só a matriz"), ("Ainda ativas", ma, ROSA, "situação cadastral ativa"), ("Ativas que não são MEI", ma - mei, VINHO, "ativas, sem o microempreendedor individual")]
    return {
        "titulo": "70 milhões de empresas",
        "resumo": "Todo o cadastro de CNPJ do país processado em três camadas com PySpark: o que veio, o que passou nos testes e o que responde perguntas. Usa os arquivos públicos da Receita Federal de dezembro de 2026.",
        "kpis": [[f"{mi(lidas, 0)} mi", "de linhas lidas, em 21 arquivos"], [f"{mi(matriz, 0)} mi", "empresas já registradas no país"], [f"{br(100 * ma / matriz, 0)}%", "delas seguem ativas"], [f"{br(seg / 60, 0)} min", "para rodar tudo em 2 núcleos"]],
        "graficos": [
            {"tipo": "barras", "titulo": f"De {mi(matriz, 0)} milhões de empresas do cadastro, {mi(ma, 0)} milhões estão ativas, e só {mi(ma - mei, 0)} milhões delas não são MEI", "sub": "Quantidade de empresas, contando só a matriz.",
             "linhas": [{"rotulo": n, "valor": f"{mi(v)} mi", "v": v / 1e6, "cor": c, "dica": f"<b>{n}</b>{br(v, 0)} empresas<br>{d}"} for n, v, c, d in funil]},
            {"tipo": "linhas", "titulo": f"Em {ult}, abriram {mi(A(ult, 'abriu'))} milhões de empresas e fecharam {mi(A(ult, 'fechou'))} milhões", "sub": "Milhões de empresas por ano. Fechamento é a baixa do CNPJ. 2026 vai até meados de dezembro.",
             "legenda": [["abriram", VINHO], ["fecharam", ROSA]], "rotulos": [str(y) for y in anos], "ymin": 0, "ymax": 6, "passo": 2, "fmt": {"c": 0, "suf": " mi"},
             "series": [{"cor": VINHO, "v": [A(y, "abriu") / 1e6 for y in anos]}, {"cor": ROSA, "v": [A(y, "fechou") / 1e6 for y in anos]}],
             "dicas": [f"<b>{y}</b>abriram: {mi(A(y, 'abriu'), 2)} mi<br>fecharam: {mi(A(y, 'fechou'), 2)} mi<br>das que abriram, {br(100 * A(y, 'abriu', 'True') / A(y, 'abriu'), 0)}% são MEI hoje" for y in anos]},
            {"tipo": "barras", "titulo": f"No RN, a maior distância para cidades parecidas é a de {topo[0]['tipo'].lower()} em {topo[0]['cidade']}", "sub": "Quantos existem a menos do que haveria com a taxa das 40 cidades do Nordeste de população mais próxima. Dez maiores casos.",
             "linhas": [{"rotulo": f"{r['cidade']}: {r['tipo'].lower()}", "valor": br(r["falta"], 0), "v": r["falta"], "cor": VINHO if i == 0 else CINZA,
                         "dica": f"<b>{r['cidade']}, {br(r['populacao'], 0)} moradores</b>{r['tipo']}: existem {br(r['existem'], 0)}<br>em cidades parecidas haveria {br(r['esperado'], 0)}<br>das 40 parecidas, {br(r['abaixo dela'], 0)} têm menos por morador"} for i, r in enumerate(topo)]},
            {"tipo": "tabela", "titulo": f"De {mi(total)} milhões de linhas, {br(total - val, 0)} foram barradas nos testes da camada prata", "sub": "Cada linha barrada fica guardada com o motivo. As outras quatro regras (dígito do CNPJ, situação, data de abertura e município) não barraram nenhuma." , "cab": ["Resultado", "Linhas"],
             "linhas": [["Passou em todos os testes" if k == "passou" else k[0].upper() + k[1:], br(v, 0)] for k, v in Q.items()]},
        ],
        "perguntas": [
            ["Por que PySpark?", "Porque são cerca de 26 GB de texto numa máquina com 8 GB de memória. O Spark divide o trabalho em partes e usa o disco quando a memória acaba. O mesmo código roda num conjunto de máquinas."],
            ["Precisava mesmo de Spark?", "Para um arquivo só por mês, não. Com as colunas certas já separadas, o DuckDB responde na mesma máquina em segundos, e foi assim que os totais foram conferidos. O Spark se paga quando o volume cresce ou já existe um conjunto de máquinas."],
            ["Que problema real os testes pegaram?", f"Uma empresa estava duas vezes no cadastro, uma delas vazia. Sem o teste, seus 51 estabelecimentos seriam contados em dobro. Também havia 7 registros partidos em duas linhas."],
            ["O CNPJ com letras já aparece?", f"Sim. A Receita passou a emitir CNPJ com letras em julho de 2026, e a base já traz {br(P['CNPJ com letra'], 0)}. Sistema que guarda CNPJ como número vai falhar; aqui ele é texto, e o dígito é calculado pela regra nova."],
            ["Falta comércio quer dizer oportunidade?", "É uma pista, não uma prova. Parnamirim, Macaíba e Extremoz são vizinhas de Natal, e o morador pode comprar lá. Vale só o CNPJ e a atividade principal: quem vende sem registro não aparece. E, em qualquer lista de 41 cidades, alguém fica entre as últimas."],
            ["E os dados pessoais?", "Nome, endereço, telefone e email são barrados na leitura: não chegam nem à primeira camada."],
        ],
        "passos": [["Bronze", "Lê o texto original, guarda só as colunas necessárias e confere a contagem de linhas."], ["Prata", "Seis regras. O que falha vai para a quarentena com o motivo."], ["Junção", "Liga estabelecimento, empresa e MEI, e para se alguma linha for criada ou perdida."], ["Ouro", "Tabelas pequenas, prontas para responder."], ["Comparação", "Cada cidade contra as 40 mais próximas em população, na mesma região."]],
        "conferencia": [["Contagem de cada arquivo", "linhas do texto iguais às da camada bronze, nos 21 arquivos"], ["Refeito com DuckDB, a partir de outra leitura", "mesmos números nas 5.572 cidades e 12 tipos de comércio, e em todos os anos desde 2010"], ["Única diferença", "7 estabelecimentos ativos, dos registros partidos, que aqui vão para a quarentena"], ["Dígito do CNPJ", "conferido em todas as linhas, com a regra nova, que aceita letras"], ["Defeitos plantados", "arquivos inventados com 13 linhas ruins de 6 tipos: todas pegas, com o motivo certo"]],
        "arquivos": [["camadas.py", "Leitura, regras e tipos de comércio", "PySpark"], ["rodar.py", "Executa as três camadas", "PySpark"], ["perguntas.py", "Compara as cidades", "Python"], ["miniatura.py", "Cria arquivos pequenos inventados para testar", "Python"], ["saida/", "Resultados", "Excel"], ["tests/", "Testes", "pytest"]],
        "rodar": "Na pasta setentamilhoesdecnpjs, com Java 17: <code>pip install -r requirements.txt</code>. Para ver funcionar em um minuto, <code>python miniatura.py mini</code> e <code>python rodar.py mini lago saidamini</code>. Com os arquivos da Receita, <code>python rodar.py PASTA lago</code>, <code>python perguntas.py</code> e <code>python gerarpagina.py</code>. <code>python -m pytest -q</code> roda os testes.",
        "fonte": 'Fonte: Receita Federal, <a href="https://arquivos.receitafederal.gov.br/">cadastro de CNPJ</a>, dezembro de 2026, e IBGE, <a href="https://sidra.ibge.gov.br/tabela/6579">população estimada de 2026</a>.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
