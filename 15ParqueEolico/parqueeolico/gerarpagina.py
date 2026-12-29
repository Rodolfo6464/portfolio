"""Monta a página AbraAqui.html com os valores calculados na planilha."""
import json
from pathlib import Path

from openpyxl import load_workbook

AQUI = Path(__file__).parent
VINHO, ROSA, CINZA = "#7A1F2B", "#C98A93", "#B8C2CC"


def br(x, c=1):
    return f"{x:,.{c}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def pct(x, c=1):
    return br(100 * x, c) + "%" if isinstance(x, (int, float)) else "não recupera"


def dados():
    w = load_workbook(AQUI / "ParqueEolicoRN.xlsx", data_only=True)
    r, m = w["Resumo"], w["Mensal"]
    cen = [{"nome": r.cell(n, 1).value, "corte": r.cell(n, 2).value, "tir": r.cell(n, 3).value, "preco": r.cell(n, 4).value} for n in range(16, 21)]
    precos, prazos = ([r.cell(l, c).value for c in range(2, 7)] for l in (25, 34))
    gp, gd = ([[r.cell(l + i, c).value for c in range(2, 7)] for i in range(5)] for l in (26, 35))
    mes = [{"mes": m.cell(n, 1).value, "possivel": m.cell(n, 4).value, "corte": m.cell(n, 5).value, "sobra": m.cell(n, 10).value} for n in range(5, 17)]
    media, vp, cob = cen[2], r["B10"].value, r["B11"].value
    pico = max(mes, key=lambda x: x["corte"])
    cor = lambda t: VINHO if not isinstance(t, float) or t < 0.12 else CINZA
    g = [
        {"tipo": "barras", "titulo": f"O corte médio do RN derruba o retorno de {pct(cen[0]['tir'], 0)} para {pct(media['tir'], 0)} ao ano",
         "sub": "Retorno real do acionista por cenário. A linha tracejada é o exigido, 12% ao ano.", "max": 14,
         "linhas": [{"rotulo": c["nome"], "valor": pct(c["tir"]) if isinstance(c["tir"], float) else "perde", "v": 100 * c["tir"] if isinstance(c["tir"], float) else 0, "ref": 12, "cor": cor(c["tir"]),
                     "dica": f"<b>{c['nome']}</b>corte: {pct(c['corte'])}<br>retorno: {pct(c['tir'])}{'' if isinstance(c['tir'], float) else ' o que investiu'}"} for c in cen]},
        {"tipo": "barras", "titulo": f"Para compensar o corte médio, a energia teria de custar R$ {br(media['preco'], 0)}, e não R$ {br(cen[0]['preco'], 0)}",
         "sub": "Preço por MWh que devolve o retorno exigido, com o corte durando os 20 anos.",
         "linhas": [{"rotulo": c["nome"], "valor": "R$ " + br(c["preco"], 0), "v": c["preco"], "cor": VINHO if i == 2 else CINZA,
                     "dica": f"<b>{c['nome']}</b>R$ {br(c['preco'], 0)} por MWh<br>{br(100 * (c['preco'] / cen[0]['preco'] - 1), 0)}% acima do preço sem corte"} for i, c in enumerate(cen)]},
        {"tipo": "tabela", "titulo": "Reforçar a rede cedo ajuda, mas não devolve o retorno perdido",
         "sub": "Retorno do acionista conforme o número de anos de operação com corte, a R$ 270 por MWh.",
         "cab": ["Cenário"] + [f"{p} anos" for p in prazos], "linhas": [[cen[i]["nome"]] + [pct(x) for x in gd[i]] for i in range(5)]},
        {"tipo": "tabela", "titulo": "Só preços bem mais altos sustentam o parque com o corte de hoje",
         "sub": "Retorno do acionista conforme o preço de venda por MWh, com corte nos 20 anos.",
         "cab": ["Cenário"] + [f"R$ {p}" for p in precos], "linhas": [[cen[i]["nome"]] + [pct(x) for x in gp[i]] for i in range(5)]},
        {"tipo": "colunas", "titulo": f"Os meses de mais vento são os de mais corte: em {dict(jan='janeiro', fev='fevereiro', mar='março', abr='abril', mai='maio', jun='junho', jul='julho', ago='agosto', set='setembro', out='outubro', nov='novembro', dez='dezembro')[pico['mes']]}, {pct(pico['corte'], 0)} da energia se perde",
         "sub": "Parte cortada por mês no cenário médio, com o perfil real do RN em 2025.", "rotulos": [x["mes"] for x in mes], "max": 60, "grade": [0, 20, 40, 60], "fmt": {"suf": "%"},
         "series": [{"v": [100 * x["corte"] for x in mes], "cores": [VINHO if x["corte"] > 0.4 else ROSA if x["corte"] > 0.2 else CINZA for x in mes]}],
         "dicas": [f"<b>{x['mes']}</b>corte: {pct(x['corte'])}<br>energia possível: {br(x['possivel'])} GWh<br>sobra depois da dívida: R$ {br(x['sobra'], 2)} mi" for x in mes]},
    ]
    return {
        "titulo": "Parque eólico no RN",
        "resumo": "Modelo financeiro em Excel de um parque eólico hipotético de 60 MW. Os cortes de geração são os que as usinas do estado sofreram de verdade em 2026.",
        "kpis": [[pct(cen[0]["tir"], 0), "de retorno real do acionista sem corte"], [pct(media["tir"], 0), f"com o corte médio do RN, de {pct(media['corte'], 0)}"],
                 ["R$ " + br(-vp, 0) + " mi", "de valor destruído para o acionista no cenário médio"], [br(cob, 2) + "x", "é a menor cobertura da dívida no cenário médio"]],
        "graficos": g,
        "perguntas": [
            ["O que a planilha responde?", "Quanto corte de geração um parque novo aguenta antes de deixar de valer a pena, que preço compensaria e quanto adianta a rede ser reforçada."],
            ["De onde vêm os números?", "O corte e o fator de capacidade vêm das 53 usinas do RN em 2026, medidas pelo ONS. Investimento, operação, uso da rede, dívida e retorno exigido são referências da EPE. A potência, o preço de venda e o prazo da dívida são hipóteses, marcadas na aba Premissas."],
            ["Por que R$ 270 por MWh?", "É o preço que paga o projeto quando não há corte. Assim, toda a queda de retorno que aparece vem do corte. Não é uma estimativa de mercado; a aba Resumo testa outros preços."],
            ["A dívida é paga no cenário médio?", f"Sim, por pouco: a operação gera {br(cob, 2)} vez a parcela. Quem perde é o acionista. No cenário de usina muito cortada, a operação não cobre a parcela."],
            ["O que ficou de fora?", "Ressarcimento de cortes (entra como opção, em zero), inflação, capital de giro, custo de desmontagem, reforma tributária e perda de desempenho das máquinas. O corte de um único ano pode não se repetir."],
            ["Serve para decidir um investimento?", "Não. É um estudo com um parque hipotético, para mostrar o método e o tamanho do efeito."]],
        "passos": [
            ["Trazer o corte real", 'Percentis de corte por usina, do projeto <a href="https://github.com/Rodolfo6464/portfolio">O vento jogado fora</a>, viram cinco cenários.'],
            ["Montar o fluxo", "Dois anos de obra e vinte de operação: energia, receita, impostos do lucro presumido, dívida em parcelas iguais e fluxo do acionista."],
            ["Descer ao mês", "O primeiro ano é aberto por mês, porque o corte se concentra na época de mais vento."],
            ["Testar 50 combinações", "Cada combinação de corte com preço ou prazo é um fluxo completo na aba Grade, com fórmula viva, sem macro nem tabela de dados."],
            ["Achar o limite", "O corte máximo sai de uma fórmula fechada, e a planilha confirma que ele leva exatamente ao retorno exigido."]],
        "conferencia": [
            ["Modelo refeito em Python, sem ler as fórmulas", "igual nas 50 combinações, no fluxo ano a ano e no corte máximo"],
            ["Conferências dentro da planilha", f"oito testes, situação: {w['Conferencia']['D14'].value}"],
            ["Troca de cenário", "os cinco cenários recalculados e comparados com o Python"],
            ["Erros de fórmula", "nenhum em mais de 2.200 fórmulas"]],
        "arquivos": [["ParqueEolicoRN.xlsx", "O modelo, com cenário na célula amarela", "Excel"], ["montarplanilha.py", "Código que monta a planilha", "Python"], ["conferir.py", "Segundo cálculo, independente", "Python"],
                     ["dados/", "Corte real por usina e por mês", "Excel"], ["tests/", "Seis testes", "pytest"]],
        "rodar": "Abra <code>ParqueEolicoRN.xlsx</code> no Excel e troque o cenário na célula amarela da aba Resumo. Para conferir: <code>pip install -r requirements.txt</code> e <code>python -m pytest -q</code>. Se rodar <code>montarplanilha.py</code>, abra e salve o arquivo no Excel antes dos testes, para as fórmulas serem calculadas.",
        "fonte": 'Fontes: ONS (cortes) e <a href="https://uploads.eixos.com.br/2024/09/Caderno-de-Custos-Geracao-e-Transmissao_PDE2034-1.pdf">EPE, Caderno de Parâmetros de Custos do PDE 2034</a>. Parque hipotético.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
