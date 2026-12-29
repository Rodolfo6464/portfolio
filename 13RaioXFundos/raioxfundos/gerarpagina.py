"""Monta a página AbraAqui.html com os números de esperado.py, os mesmos das medidas do painel."""
import json
from pathlib import Path

import esperado

AQUI = Path(__file__).parent
VINHO, ROSA, CINZA = "#7A1F2B", "#C98A93", "#B8C2CC"
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def br(x, c=1):
    return f"{x:,.{c}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def dados():
    e = esperado.tudo()
    v = dict(zip(e["esperado"]["medida"], e["esperado"]["valor"]))
    mes = list(e["mes"].iter_rows(named=True))
    cat = sorted((r for r in e["categoria"].iter_rows(named=True) if r["fundos"] >= 20), key=lambda r: -r["acima"])
    taxa = list(e["taxarendafixa"].iter_rows(named=True))
    sit = {r["Situacao"]: r for r in e["situacao"].iter_rows(named=True)}
    f = e["fundos"]
    maior = f.sort("PatrimonioInicial", descending=True).row(0, named=True)
    grandes = list(f.sort("PatrimonioInicial", descending=True).head(10).iter_rows(named=True))
    pico = max(mes[12:], key=lambda r: r["acima"])
    out = next(r for r in mes if r["mes"].year == 2026 and r["mes"].month == 10)
    ab = lambda d: f"{MESES[d.month - 1]} {d.year % 100}"
    fl = {}
    for r in e["fluxo"].iter_rows(named=True):
        fl.setdefault(r["categoria"], 0)
        fl[r["categoria"]] += r["liquida"]
    g = [
        {"tipo": "linhas", "titulo": f"A resposta muda com a data: em {ab(pico['mes'])}, {br(pico['acima'], 0)}% dos fundos ganhavam do CDI; em nov 26, {br(mes[-1]['acima'], 0)}%",
         "sub": "Parte dos fundos com retorno acima do CDI desde 31/12/2024, contada no fim de cada mês. Em 26/10/2026 a bolsa caiu 13,9% em um dia.",
         "rotulos": [ab(r["mes"]) for r in mes], "ymin": 0, "ymax": 80, "passo": 20, "fmt": {"suf": "%"}, "series": [{"cor": VINHO, "v": [r["acima"] for r in mes]}],
         "dicas": [f"<b>{ab(r['mes'])}</b>acima do CDI: {br(r['acima'])}%<br>fundo do meio: {br(r['retorno'])}%<br>CDI: {br(r['cdi'])}%" for r in mes]},
        {"tipo": "barras", "titulo": f"Mesmo com a queda de outubro, {br(cat[0]['acima'], 0)}% dos fundos de ações ganharam do CDI; na renda fixa, {br(next(r for r in cat if r['Categoria'] == 'Renda fixa')['acima'], 0)}%",
         "sub": "Parte dos fundos acima do CDI no período inteiro, por categoria com pelo menos 20 fundos.", "max": 100,
         "linhas": [{"rotulo": r["Categoria"], "valor": br(r["acima"], 0) + "%", "v": r["acima"], "cor": VINHO if i == 0 else CINZA,
                     "dica": f"<b>{r['Categoria']}</b>{r['fundos']} fundos<br>fundo do meio: {br(r['retorno'])}%<br>contra o CDI: {br(r['diferenca'])}%"} for i, r in enumerate(cat)]},
        {"tipo": "barras", "titulo": f"Na renda fixa, a taxa pesa: com até 0,3% ao ano, {br(taxa[0]['acima'], 0)}% ganharam do CDI; de 1,2% a 2%, {br(taxa[3]['acima'], 0)}%",
         "sub": f"Fundos de renda fixa por taxa de administração. Acima de 2% há só {taxa[4]['fundos']} fundos, pouco para concluir.", "max": 45,
         "linhas": [{"rotulo": r["FaixaTaxa"][3:].capitalize(), "valor": br(r["acima"], 0) + "%", "v": r["acima"], "cor": CINZA if i == 4 else VINHO,
                     "dica": f"<b>{r['FaixaTaxa'][3:]}</b>{r['fundos']} fundos, R$ {br(r['patrimonio'], 0)} bi<br>fundo do meio: {br(r['retorno'])}%<br>contra o CDI: {br(r['diferenca'])}%"} for i, r in enumerate(taxa)]},
        {"tipo": "tabela", "titulo": f"O maior fundo cobra {br(maior['TaxaAdm'], 0)}% ao ano e ficou {br(-maior['diferenca'])}% atrás do CDI",
         "sub": "Dez maiores fundos do grupo em 31/12/2024.", "cab": ["Fundo", "Taxa (% ao ano)", "R$ bi", "Retorno", "Contra o CDI"],
         "linhas": [[r["Fundo"].title().replace(" Fif", " FIF").replace(" Fic", " FIC").replace("Bb ", "BB ").replace(" Di ", " DI ").replace(" Da ", " da ").replace(" De ", " de "), br(r["TaxaAdm"], 2), br(r["PatrimonioInicial"] / 1e9, 0), br(r["retorno"]) + "%", br(r["diferenca"]).replace("-0,0", "0,0") + "%"] for r in grandes]},
        {"tipo": "barras", "titulo": f"Os multimercados perderam R$ {br(-fl['Multimercado'], 0)} bilhões em resgates",
         "sub": "Resgates menos aplicações de janeiro de 2025 a novembro de 2026, em R$ bilhões. Só fundos que já existiam no fim de 2024.",
         "linhas": [{"rotulo": k, "valor": br(-x), "v": max(-x, 0), "cor": VINHO if k == "Multimercado" else CINZA, "dica": f"<b>{k}</b>saída líquida: R$ {br(-x)} bi"} for k, x in sorted(fl.items(), key=lambda z: z[1])]},
    ]
    return {
        "titulo": "Raio X dos fundos",
        "resumo": f"Painel em Power BI com {br(v['Fundos'], 0)} fundos ao alcance do público geral: quem ganhou do CDI, quanto a taxa pesa e para onde foi o dinheiro. Inclui os fundos que fecharam no caminho.",
        "kpis": [[br(v["Fundos acima do CDI (%)"], 0) + "%", "dos fundos ganharam do CDI de 31/12/2024 a 30/11/2026"], [br(v["Retorno mediano (%)"]) + "%", f"rendeu o fundo do meio; o CDI, {br(v['CDI no período (%)'])}%"],
                 [str(sit["Encerrado"]["fundos"]), "fundos fecharam no período e continuam na conta"], ["R$ " + br(v["Patrimônio no fim (R$ trilhões)"]) + " tri", "é o patrimônio do grupo em novembro de 2026, com dupla contagem"]],
        "graficos": g,
        "perguntas": [
            ["Quais fundos entram?", "Os abertos ao público geral que, em 31/12/2024, tinham pelo menos R$ 10 milhões e 100 cotistas. A escolha usa só o que se sabia naquela data."],
            ["Por que incluir fundos que fecharam?", f"Porque olhar só os que sobraram pode enganar. Aqui o efeito foi pequeno: {br(sit['Ativo']['acima'], 0)}% de acerto entre os ativos e {br(v['Fundos acima do CDI (%)'], 0)}% com todos. Mas isso só se sabe depois de medir."],
            ["O retorno já desconta as taxas?", "Sim. A cota divulgada já vem sem as taxas de administração e performance. Não desconta imposto de renda nem taxa de entrada ou saída."],
            ["Então fundo de ações é melhor?", "Não dá para concluir isso. São 23 meses, um período bom para a bolsa até outubro de 2026. O resultado muda muito com a data final, como mostra o primeiro gráfico."],
            ["Como o CDI foi comparado?", "Cada fundo é comparado com o CDI dos mesmos dias em que teve cota. Um fundo que fechou em junho de 2025 é comparado com o CDI até junho de 2025."],
            ["Quais são os limites?", "Fundos que investem em outros fundos contam duas vezes no patrimônio. A taxa é a do extrato vigente no fim de 2024 e, em fundos que investem em outros, pode não incluir a do fundo de baixo. Ficaram de fora 39 fundos que se dividiram em subclasses e os que não tinham extrato na base."],
            ["Isto é recomendação?", "Não. É uma análise de dados públicos do passado."]],
        "passos": [
            ["Ler 12,7 milhões de linhas", "Informe diário da CVM de 24 meses. No dia em que um fundo migra para a norma nova, ele aparece duas vezes; só um registro fica."],
            ["Montar a foto de 2024", "Público-alvo, categoria e taxa vêm do extrato mais recente até 31/12/2024. O cadastro atual não serve: quem fechou some dele."],
            ["Modelar em estrela", "Uma tabela de fundos, um calendário, o fator mensal de cada fundo e o do CDI."],
            ["Escrever as medidas", "Doze medidas em DAX. O retorno multiplica fatores mensais, então vale para qualquer período escolhido no filtro."],
            ["Conferir fora do Power BI", "Os mesmos números são calculados em Python, e a tabela para comparar vem na pasta saida."]],
        "conferencia": [
            ["Fundos de Tesouro Selic sem taxa", "andam junto com o CDI, com menos de 0,6% de diferença em 23 meses"],
            ["Patrimônio = anterior x cota + entradas e saídas", "fecha em 99,8% dos dias"],
            ["Retornos em dois caminhos", f"SQL sobre a base diária e Python sobre a tabela mensal dão {br(v['Fundos acima do CDI (%)'], 2)}% acima do CDI"],
            ["Referências do painel", "um teste confere se todo campo usado nos gráficos e nas medidas existe no modelo"]],
        "arquivos": [["painel/RaioXFundos.pbip", "O painel, com três páginas", "Power BI Desktop"], ["dados/", "As três tabelas que o painel lê", "Power BI ou Excel"], ["preparar.py", "Transforma os arquivos da CVM nas tabelas", "Python"], ["esperado.py", "Refaz os números das medidas", "Python"],
                     ["saida/esperado.csv", "Números para comparar com o painel", "Excel"], ["baixar.py", "Baixa os arquivos da CVM e do Banco Central", "Python"], ["tests/", "Dez testes", "pytest"]],
        "rodar": "Extraia o projeto em <code>C:\\ProjetosNovos</code> (não abra de dentro do zip), abra <code>painel/RaioXFundos.pbip</code> no Power BI Desktop. Clique em Atualizar. Se preferir outra pasta, mude o parâmetro Pasta em Transformar dados, Editar parâmetros, com a barra no final. Para refazer os dados: <code>pip install -r requirements.txt</code>, <code>python baixar.py</code> e <code>python preparar.py</code>.",
        "fonte": 'Fontes: CVM, <a href="https://dados.cvm.gov.br/dataset/fi-doc-inf_diario">informe diário</a> e <a href="https://dados.cvm.gov.br/dataset/fi-doc-extrato">extrato</a> de fundos; Banco Central, CDI diário; <a href="https://infomoney.com.br/mercados/da-euforia-ao-circuit-breaker-os-momentos-que-marcaram-o-ibovespa-em-2026">queda da bolsa em 26/10/2026</a>.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
