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
    V = {r["medida"]: r["valor"] for r in ler("esperado")}
    an, re_, mu, si = ler("anos"), ler("real"), ler("municipios"), ler("simulacao")
    sus = list(csv.DictReader(open(AQUI / "dados" / "suspeitos.csv", encoding="utf-8"), delimiter=";"))
    a18, a26, fim = an[0], an[-1], re_[-1]
    cima = [r for r in mu if r["situacao"] == "Acima do limite"]
    sempre = sum(r["vezes"] >= 5 for r in cima)
    nat = next(r for r in mu if r["Municipio"] == "Natal")
    s = {int(r["reajuste"]): int(r["acima"]) for r in si}
    ano = lambda r: str(int(r["Ano"]))
    g = [
        {"tipo": "linhas", "titulo": f"A folha não encolheu: cresceu {br(fim['ipessoal'] - 100, 0)}% acima da inflação, enquanto a receita cresceu {br(fim['ireceita'] - 100, 0)}%", "sub": f"Pessoal e receita corrente líquida das mesmas {br(fim['n'], 0)} prefeituras, em preços de novembro de 2026. O ano de 2018 vale 100.",
         "legenda": [["receita", CINZA], ["pessoal", VINHO]], "rotulos": [ano(r) for r in re_], "ymin": 90, "ymax": 160, "passo": 10, "fmt": {}, "series": [{"cor": CINZA, "v": [r["ireceita"] for r in re_]}, {"cor": VINHO, "v": [r["ipessoal"] for r in re_]}],
         "dicas": [f"<b>{ano(r)}</b>receita: R$ {br(r['receita'])} bi<br>pessoal: R$ {br(r['pessoal'])} bi" for r in re_]},
        {"tipo": "colunas", "titulo": f"Por isso as prefeituras acima do limite caíram de {br(a18['acima'], 0)} para {br(an[-2]['acima'], 0)}, e voltaram a {br(a26['acima'], 0)} em 2026", "sub": "Prefeituras com mais de 54% da receita em pessoal. Em 2026, relatório de junho ou agosto.",
         "rotulos": [ano(r) for r in an], "max": 100, "grade": [0, 25, 50, 75, 100], "fmt": {}, "series": [{"cor": VINHO, "v": [r["acima"] for r in an]}],
         "dicas": [f"<b>{ano(r)}</b>acima de 54%: {br(r['acima'], 0)} de {br(r['prefeituras'], 0)}<br>de 51,3% a 54%: {br(r['prudencial'], 0)}<br>prefeitura do meio: {br(r['mediana'])}%" for r in an]},
        {"tipo": "barras", "titulo": f"{cima[0]['Municipio']} gasta {br(cima[0]['percentual'], 0)}% da receita com pessoal; o limite é 54%", "sub": "Prefeituras acima do limite em 2026. A linha tracejada é o limite.",
         "linhas": [{"rotulo": r["Municipio"], "valor": br(r["percentual"]) + "%", "v": r["percentual"], "ref": 54, "cor": VINHO if i == 0 else CINZA, "dica": f"<b>{r['Municipio']}</b>um ano antes: {br(r['antes'])}%<br>acima do limite: R$ {br(r['excesso'])} mi<br>anos acima do limite, de 2018 a 2025: {br(r['vezes'], 0)}"} for i, r in enumerate(cima)]},
        {"tipo": "colunas", "titulo": f"Um reajuste de 10% sem receita nova levaria {s[10]} prefeituras para cima do limite", "sub": "Simulação hipotética: a folha sobe e a receita fica parada. No painel, o reajuste é escolhido na tela.",
         "rotulos": [f"{k}%" for k in range(0, 21, 2)], "max": 75, "grade": [0, 25, 50, 75], "fmt": {}, "series": [{"cor": CINZA, "cores": [VINHO if k == 10 else CINZA for k in range(0, 21, 2)], "v": [s[k] for k in range(0, 21, 2)]}], "dicas": [f"<b>reajuste de {k}%</b>{s[k]} prefeituras acima do limite" for k in range(0, 21, 2)]},
    ]
    return {
        "titulo": "Folha das prefeituras",
        "resumo": "Painel em Power BI com o gasto com pessoal das prefeituras do Rio Grande do Norte de 2018 a 2026: quem passou do limite da lei, por que o número caiu e o que acontece se a folha subir.",
        "kpis": [[br(V["Acima do limite"], 0), f"de {br(V['Prefeituras'], 0)} prefeituras acima do limite de 54% em 2026"], [br(V["Mediana (%)"]) + "%", f"da receita vai para pessoal na prefeitura do meio; em 2018 eram {br(a18['mediana'], 0)}%"],
                 ["R$ " + br(V["Acima do limite (R$ mi)"], 0) + " mi", "é o que passa do limite, somando as 14"], [str(sempre), "das 14 já estavam acima em cinco ou mais dos oito anos anteriores"]],
        "graficos": g,
        "perguntas": [
            ["O que é o limite?", "A Lei de Responsabilidade Fiscal deixa o Executivo municipal gastar até 54% da receita corrente líquida com pessoal. A partir de 51,3% já não pode dar aumento nem contratar, salvo exceções. A partir de 48,6%, o tribunal de contas emite alerta."],
            ["Então as prefeituras melhoraram?", "O indicador melhorou, mas pelo lado da receita. O projeto não separa a origem dela. Se a receita parar de crescer, a folha maior fica."],
            ["Tem gasto fora da conta?", f"Sim. A lei deixa de fora itens como aposentadorias pagas com recursos próprios da previdência. Essa parte foi de R$ {br(re_[0]['fora'] * 1000, 0)} milhões para R$ {br(fim['fora'] * 1000, 0)} milhões, já descontada a inflação. Mesmo contando tudo, a prefeitura do meio caiu de {br(a18['bruta'], 0)}% para {br(an[-2]['bruta'], 0)}% entre 2018 e 2025."],
            ["Os números são confiáveis?", f"São os que cada prefeitura declara. Retirei {len(sus)} relatórios com erro evidente, como um que informava gasto de 220% da receita. O critério e a lista estão na pasta dados. Pureza parece alta demais, mas repete o padrão de anos anteriores, então ficou."],
            ["E Natal?", f"Está em {br(nat['percentual'])}%, abaixo do nível de alerta."],
            ["O painel controla quem vê o quê?", "Não. São dados públicos, então não criei perfis de acesso."],
            ["Quais são os limites?", "Os dados de 2026 misturam junho, das cidades que entregam por semestre, e agosto, das demais. Só o Executivo entra; as câmaras têm limite próprio. Duas prefeituras ainda não entregaram e uma entregou sem o valor da folha."]],
        "passos": [
            ["Baixar os relatórios", "Anexo 1 do Relatório de Gestão Fiscal de 167 prefeituras, pela API do Tesouro Nacional."],
            ["Padronizar", "O nome das contas e a numeração mudaram entre os anos. O código interno da conta liga todos."],
            ["Separar erros de preenchimento", "Receita muito fora dos anos vizinhos ou gasto fora de 15% a 100% da receita."],
            ["Descontar a inflação", "Pessoal e receita em preços de novembro de 2026, pelo IPCA."],
            ["Montar o painel", "Quinze medidas em DAX, três páginas e uma simulação de reajuste."]],
        "conferencia": [
            ["Percentual informado contra o recalculado", "igual em todos os relatórios, com diferença menor que 0,01 ponto"], ["Lista de 2026 contra a imprensa", 'as mesmas 36 prefeituras nas três faixas e a mesma mediana do <a href="https://agorarn.com.br/politica/prefeituras-rn-acima-teto-gasto-pessoal/">levantamento do Agora RN</a>'],
            ["Limites calculados", "54%, 51,3% e 48,6%, iguais aos do relatório"], ["Referências do painel", "um teste confere se todo campo usado existe no modelo"]],
        "arquivos": [["painel/FolhaDasPrefeituras.pbip", "O painel, com três páginas", "Power BI Desktop"], ["dados/", "As tabelas do painel e a lista de relatórios retirados", "Power BI ou Excel"], ["baixar.py e preparar.py", "Baixam e limpam os relatórios", "Python"], ["esperado.py", "Refaz os números das medidas", "Python"], ["saida/", "Números para comparar e situação de cada prefeitura", "Excel"]],
        "rodar": "Extraia o projeto em <code>C:\\ProjetosNovos</code> (não abra de dentro do zip), abra <code>painel/FolhaDasPrefeituras.pbip</code> no Power BI Desktop e clique em Atualizar. Se preferir outra pasta, mude o parâmetro Pasta, com a barra no final.",
        "fonte": 'Fontes: Tesouro Nacional, <a href="https://siconfi.tesouro.gov.br/">Siconfi</a>, consulta em 29 de dezembro de 2026; IBGE, municípios; Banco Central, IPCA.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
