"""Monta a página AbraAqui.html com os números de saida/ e o desenho da rede."""
import json
import math
from pathlib import Path

import numpy as np
import polars as pl

import rede

AQUI = Path(__file__).parent
VINHO, ROSA, CINZA = "#7A1F2B", "#C98A93", "#B8C2CC"
SIGLAS = {"FIF", "FIC", "BB", "BTG", "SPX", "RF", "DI", "FI", "TPF", "LP", "CI", "BNP", "XP", "BEM", "FIM"}


def br(x, c=1):
    return f"{x:,.{c}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def curto(n):
    corte = [" FUNDO DE", " FIF ", " FI ", " CLASSE DE", " CI ", " - ", " FUNDO INCENTIVADO", " RESP"]
    for c in corte:
        i = n.find(c)
        if i > 8:
            n = n[:i]
    return " ".join(p if p in SIGLAS else p.capitalize() for p in n.split())[:46]


def desenho(r, no):
    """Anéis: no centro o fundo que cai; em cada anel, quem perde 10% ou mais, conforme a distância até ele."""
    x = r.queda({no: 1.0})
    atingidos = [int(i) for i in np.where((x >= 0.1) & (r.pl >= rede.MINIMO))[0] if i != no]
    dentro = set(atingidos) | {no}
    filhos = {}
    for o, d in zip(r.o.tolist(), r.d.tolist()):
        if o in dentro and d in dentro and o != d:
            filhos.setdefault(d, []).append(o)
    pai, nivel, fila = {}, {no: 0}, [no]
    for f in fila:
        for i in sorted(filhos.get(f, []), key=lambda k: -r.pl[k]):
            if i not in nivel:
                nivel[i], pai[i] = nivel[f] + 1, f
                fila.append(i)
    arvore = {}
    for i, p in pai.items():
        arvore.setdefault(p, []).append(i)

    def folhas(i):
        return sum(folhas(j) for j in arvore.get(i, [])) or 1
    fundo, pos = max(nivel.values()), {no: (50.0, 50.0)}

    def abrir(i, a, b):
        total, ini = folhas(i), a
        for j in arvore.get(i, []):
            fim = ini + (b - a) * folhas(j) / total
            raio, ang = 47 * (nivel[j] / fundo) ** 0.55, (ini + fim) / 2
            pos[j] = (50 + raio * math.cos(ang), 50 + raio * math.sin(ang))
            abrir(j, ini, fim)
            ini = fim
    abrir(no, 0, 2 * math.pi)
    ordem = sorted(pos, key=lambda i: nivel[i], reverse=True)
    idx = {i: k for k, i in enumerate(ordem)}
    nome, pess = r.nos["nome"].to_list(), r.nos["cotistas"].to_list()
    cores = [VINHO, "#5E1620", ROSA, "#D3A7AE", CINZA]
    pontos = [{"x": round(pos[i][0], 2), "y": round(pos[i][1], 2), "r": round(12 if i == no else 2.2 + min(6, math.sqrt(r.pl[i] / 1e9) * 2.2), 1), "cor": cores[min(nivel[i], 4)],
               "dica": f"<b>{curto(nome[i])}</b>" + ("o fundo que cai no teste" if i == no else f"perderia {br(100 * x[i], 0)}%<br>{nivel[i]} {'passo' if nivel[i] == 1 else 'passos'} até o centro") + f"<br>patrimônio: R$ {br(r.pl[i] / 1e6, 0)} mi" + (f"<br>{br(pess[i], 0)} cotistas" if pess[i] else "")} for i in ordem]
    return {"pontos": pontos, "fios": [[idx[i], idx[p]] for i, p in pai.items()]}, len(atingidos), sum(1 for i in nivel.values() if i == 1), fundo


def dados():
    r = rede.Rede()
    g = dict(pl.read_csv(AQUI / "saida" / "geral.csv", separator=";").iter_rows())
    cam = list(pl.read_csv(AQUI / "saida" / "camadas.csv", separator=";").iter_rows(named=True))
    prev = list(pl.read_csv(AQUI / "saida" / "previsao.csv", separator=";").iter_rows(named=True))
    s = pl.read_csv(AQUI / "saida" / "sistemicos.csv", separator=";", schema_overrides={"fundo": pl.String}).filter(pl.col("pl").is_not_null())
    esc = s.sort(["escondidos", "fundo"], descending=[True, False]).head(12)
    lider = esc.row(0, named=True)
    no = int(r.nos.filter(pl.col("fundo") == lider["fundo"])["no"][0])
    des, atingidos, _, passos = desenho(r, no)
    out = prev[1]
    q = pl.read_csv(AQUI / "saida" / "quedaoutubro.csv", separator=";", schema_overrides={"fundo": pl.String})
    faixas = [(-100, -20, "caiu mais de 20%"), (-20, -10, "caiu de 10% a 20%"), (-10, -3, "caiu de 3% a 10%"), (-3, 0, "caiu até 3%"), (0, 100, "não caiu")]
    fx = [(n, q.filter((pl.col("real") >= a) & (pl.col("real") < b))) for a, b, n in faixas]
    tres = sum(c["fundos"] for c in cam if c["camadas"] >= 3)
    todos = sum(c["fundos"] for c in cam)
    graf = [
        {"tipo": "rede", "titulo": f"Só {lider['atingidos direto']} fundos dependem diretamente do {curto(lider['nome'])}, mas {br(atingidos, 0)} seriam atingidos",
         "sub": f"Teste hipotético: o fundo do centro perde tudo. Cada ponto é um fundo que perderia 10% ou mais; cada anel é um passo a mais na cadeia. O tamanho acompanha o patrimônio.",
         "legenda": [["fundo do centro", VINHO], ["1 passo", "#5E1620"], ["2 passos", ROSA], ["3 passos", "#D3A7AE"], ["4 ou mais", CINZA]], **des},
        {"tipo": "barras", "titulo": "Quem mais tem dependentes que não aparecem no primeiro olhar",
         "sub": "Fundos que perderiam 10% ou mais se o fundo da linha fosse a zero: os que investem direto nele e o total na cadeia. Mede alcance, não risco de o fundo cair.",
         "legenda": [["direto", CINZA], ["na cadeia", VINHO]],
         "linhas": [{"rotulo": curto(x["nome"]), "valor": br(x["atingidos na cadeia"], 0), "barras": [{"v": x["atingidos direto"], "cor": CINZA}, {"v": x["atingidos na cadeia"], "cor": VINHO}],
                     "dica": f"<b>{curto(x['nome'])}</b>direto: {x['atingidos direto']} fundos<br>na cadeia: {x['atingidos na cadeia']} fundos<br>recebe R$ {br(x['R$ bi recebidos'])} bi de outros fundos"} for x in esc.iter_rows(named=True)]},
        {"tipo": "colunas", "titulo": f"Quatro em cada dez fundos têm três ou mais camadas de fundos embaixo" if 0.35 < tres / todos < 0.45 else f"{br(100 * tres / todos, 0)}% dos fundos têm três ou mais camadas de fundos embaixo",
         "sub": "Quantos fundos há empilhados abaixo de cada um. Zero: não investe em outros fundos.", "rotulos": [c["camadas"] for c in cam], "max": 6000, "grade": [0, 2000, 4000, 6000], "fmt": {},
         "series": [{"cores": [VINHO if c["camadas"] >= 3 else CINZA for c in cam], "v": [c["fundos"] for c in cam]}],
         "dicas": [f"<b>{c['camadas']} camadas</b>{br(c['fundos'], 0)} fundos<br>R$ {br(c['trilhoes'], 2)} trilhões" for c in cam]},
        {"tipo": "barras", "titulo": f"A rede previu a queda de 26/10/2026 com erro típico de {br(out['erro mediano (pontos)'], 3)} ponto",
         "sub": f"Queda média real e prevista de {br(out['fundos'], 0)} fundos que investem em fundos. A previsão usa as carteiras de junho e só o resultado dos fundos da ponta da cadeia.",
         "legenda": [["real", CINZA], ["previsto pela rede", VINHO]],
         "linhas": [{"rotulo": n.capitalize(), "valor": br(-t["previsto"].mean()) + "%", "barras": [{"v": max(-t["real"].mean(), 0), "cor": CINZA}, {"v": max(-t["previsto"].mean(), 0), "cor": VINHO}],
                     "dica": f"<b>{n}</b>{br(t.height, 0)} fundos<br>real: {br(t['real'].mean(), 2)}%<br>previsto: {br(t['previsto'].mean(), 2)}%"} for n, t in fx if t.height and n != "não caiu"]},
    ]
    return {
        "titulo": "Quem quebra junto",
        "resumo": f"Fundos brasileiros investem uns nos outros em até {int(g['maior pilha'])} camadas. Este projeto monta essa rede com {br(g['ligacoes'], 0)} ligações e mostra quem seria atingido se um fundo caísse.",
        "kpis": [["R$ " + br(g["investido em fundos da base"]) + " tri", f"dos R$ {br(g['patrimonio somado'])} tri de patrimônio são fundos dentro de fundos, contados duas vezes"], [str(int(g["maior pilha"])), "camadas tem a pilha mais alta de fundos"],
                 [f"{lider['atingidos direto']} viram {atingidos}", "fundos atingidos no caso com mais dependentes escondidos"], [br(out["correlacao"], 3), "é a correlação entre a queda prevista e a real em 26/10/2026"]],
        "graficos": graf,
        "perguntas": [
            ["Para que serve?", "Para ver a exposição que não aparece no extrato. Um fundo pode não citar outro na carteira e ainda assim depender dele, porque os dois se ligam por fundos no meio do caminho."],
            ["O projeto diz que algum fundo vai quebrar?", "Não. O teste supõe a perda e mede até onde ela chega. Um fundo de títulos públicos pode ter muito alcance e risco muito baixo."],
            ["Como a perda passa de um fundo a outro?", "Se um fundo tem 50% do patrimônio em outro que perde 80%, ele perde 40%. A conta segue camada por camada até parar de mudar."],
            ["Como sei que a rede está certa?", f"Com as carteiras de junho e as cotas dos fundos da ponta, calculei quanto cada fundo de cima deveria cair em 26/10/2026, dia em que a bolsa caiu 13,9%. {br(out['ate 0,5 ponto (%)'], 0)}% dos {br(out['fundos'], 0)} fundos ficaram a menos de meio ponto do valor real, quatro meses depois da foto."],
            ["E as posições em sigilo?", "Gestores podem esconder posições por até 180 dias. Usei junho de 2026 porque quase todo esse prazo já venceu. O que restou em sigilo aparece só pelo valor total."],
            ["Quais são os limites?", f"A rede é a foto de um dia. {br(g['investido em outros fundos'] - g['investido em fundos da base'])} trilhão investido em fundos fechados, imobiliários e outros de fora da base não pode ser aberto. Não considero resgates em massa nem venda forçada, que piorariam uma crise real.".replace("0,5 trilhão", "R$ 0,5 trilhão")]],
        "passos": [
            ["Ler as carteiras", "Nove arquivos da CVM por mês, com cerca de 1 milhão de posições. Dívidas do fundo entram com sinal negativo; sem isso, a carteira não fecha com o patrimônio."],
            ["Montar a rede", f"{br(g['nos'], 0)} fundos e {br(g['ligacoes'], 0)} ligações, com peso igual à parte do patrimônio investida."],
            ["Medir camadas", "Teoria dos grafos com NetworkX: pilhas de fundos e um único ciclo, em que dois fundos investem um no outro."],
            ["Simular a queda", "Matriz esparsa com SciPy: cerca de 600 fundos testados, um por vez, na rede inteira."],
            ["Testar com um dia real", "A previsão pela rede foi comparada com as cotas de julho e de 26/10/2026."]],
        "conferencia": [
            ["Soma das posições contra o patrimônio informado", f"diferença de até 1% em {br(g['fecha ate 1% (%)'], 0)}% dos fundos"],
            ["Queda camada por camada contra sistema de equações", "iguais, em teste automatizado"],
            ["Queda prevista contra a real em 26/10/2026", f"correlação de {br(out['correlacao'], 3)} e erro mediano de {br(out['erro mediano (pontos)'], 3)} ponto"],
            ["Exemplo de três fundos feito à mão", "igual ao do programa"]],
        "arquivos": [["rede.py", "A rede, as simulações e o teste", "Python"], ["preparar.py", "Monta a rede com os arquivos da CVM", "Python"], ["baixar.py", "Baixa os arquivos da CVM (65 MB)", "Python"], ["dados/", "Fundos, ligações, carteiras e cotas, já limpos", "Python ou DuckDB"],
                     ["saida/", "Resultados, inclusive o alcance de cada fundo testado", "Excel"], ["tests/", "Sete testes", "pytest"]],
        "rodar": "Na pasta quemquebrajunto: <code>pip install -r requirements.txt</code>, <code>python rede.py</code> e <code>python gerarpagina.py</code>. Para refazer os dados: <code>python baixar.py</code> e <code>python preparar.py</code>. <code>python -m pytest -q</code> roda os testes.",
        "fonte": 'Fonte: CVM, <a href="https://dados.cvm.gov.br/dataset/fi-doc-cda">composição das carteiras</a> de junho de 2026 e <a href="https://dados.cvm.gov.br/dataset/fi-doc-inf_diario">informe diário</a>. Análise de estrutura, não recomendação de investimento.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
