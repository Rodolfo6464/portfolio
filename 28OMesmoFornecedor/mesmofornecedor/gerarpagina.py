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
    pl, cu, li = ler("placar"), ler("curva"), ler("ligacoes")
    R = {r["medida"]: r["valor"] for r in ler("resumo")}
    P = {r["metodo"]: r for r in pl}
    igual, limpo, txt, prob = P["Nome igual"], P["Nome limpo"], P["Semelhança de texto"], P["Modelo probabilístico"]
    c = [r for r in cu if r["metodo"] == "Semelhança de texto" and r["corte"] <= 1.0]
    corta = lambda x, n=52: x if len(x) <= n else x[:n].rsplit(" ", 1)[0] + "…"
    acha = lambda n: next(r for r in li if r["nome na nota"].startswith(n))
    bons = [r for r in li if r["certo"] == "True" and r["ligado"] == "True" and r["nome na nota"] != r["nome no cadastro"] and 28 < len(r["nome na nota"]) < 56 and len(r["nome no cadastro"]) < 60]
    bons = sorted(bons, key=lambda r: (r["nome na nota"][:12] == r["nome no cadastro"][:12], -abs(len(r["nome na nota"]) - len(r["nome no cadastro"])), r["n"]))[:7]
    maus = [r for r in li if r["certo"] == "False" and r["ligado"] == "True" and len(r["nome na nota"]) < 50 and len(r["nome no cadastro"]) < 50 and r["municipio no cadastro"] != "Sem informação"]
    maus = sorted(maus, key=lambda r: (-r["nota"], r["n"]))[:6]
    faixa = min(c, key=lambda r: abs(r["corte"] - 0.9))
    g = [
        {"tipo": "barras", "titulo": f"Limpar o nome levou o alcance de {br(igual['alcance (%)'], 0)}% para {br(limpo['alcance (%)'], 0)}%; o método mais sofisticado não passou da regra simples", "sub": "Metade das empresas, separada para o teste. Alcance é quantos dos que existem foram achados; precisão, quantos dos achados estão certos.",
         "legenda": [["alcance", VINHO], ["precisão", CINZA]], "linhas": [{"rotulo": r["metodo"], "valor": f"{br(r['alcance (%)'], 0)}% e {br(r['precisao (%)'], 0)}%", "barras": [{"v": r["alcance (%)"], "cor": VINHO}, {"v": r["precisao (%)"], "cor": CINZA}], "dica": f"<b>{r['metodo']}</b>certos: {br(r['certos'], 0)} de {br(r['existentes'], 0)}<br>errados: {br(r['errados'], 0)}<br>nota combinada (F1): {br(r['F1 (%)'])}"} for r in pl]},
        {"tipo": "linhas", "titulo": f"Baixar o corte acha mais, mas erra muito mais: a precisão cai de {br(txt['precisao (%)'], 0)}% para {br(faixa['precisao (%)'], 0)}%", "sub": "Semelhança de texto, por corte exigido. O escolhido foi " + br(txt["corte"], 3) + ".", "legenda": [["alcance", VINHO], ["precisão", CINZA]],
         "rotulos": [br(r["corte"], 3) for r in c], "ymin": 50, "ymax": 100, "passo": 10, "fmt": {"suf": "%"}, "series": [{"cor": VINHO, "v": [r["alcance (%)"] for r in c]}, {"cor": CINZA, "v": [r["precisao (%)"] for r in c]}],
         "dicas": [f"<b>corte {br(r['corte'], 3)}</b>alcance: {br(r['alcance (%)'])}%<br>precisão: {br(r['precisao (%)'])}%<br>errados: {br(r['errados'], 0)}" for r in c]},
        {"tipo": "tabela", "titulo": "A mesma empresa, escrita de dois jeitos", "sub": "Pares que o modelo probabilístico ligou e o CNPJ confirmou.", "cab": ["Na nota fiscal", "No cadastro de pagamentos"], "linhas": [[corta(r["nome na nota"]), corta(r["nome no cadastro"])] for r in bons]},
        {"tipo": "tabela", "titulo": "E empresas diferentes que parecem a mesma", "sub": "Erros do modelo probabilístico: nomes quase iguais, CNPJ diferente.", "cab": ["Na nota fiscal", "No cadastro de pagamentos"], "linhas": [[f"{corta(r['nome na nota'])} ({r['municipio na nota'].title()})", f"{corta(r['nome no cadastro'])} ({r['municipio no cadastro'].title()})"] for r in maus]},
    ]
    return {
        "titulo": "O mesmo fornecedor com vários nomes",
        "resumo": "Duas bases do governo escrevem o nome da mesma empresa de jeitos diferentes. Este projeto liga uma à outra só por nome e cidade e usa o CNPJ, escondido do modelo, para medir o acerto.",
        "kpis": [[br(igual["alcance (%)"], 0) + "%", "é o que se acha procurando o nome exatamente igual"], [br(txt["alcance (%)"], 0) + "%", f"com nome limpo e semelhança de texto, com {br(txt['precisao (%)'], 0)}% de precisão"], [br(R["comparacoes possiveis"] / R["comparacoes feitas"], 0) + "x", "menos comparações, sem perder quase nada: 0,8 milhão em vez de 1,5 bilhão"], [br(R["fornecedores nas duas"], 0), "fornecedores estão mesmo nas duas bases"]],
        "graficos": g,
        "perguntas": [
            ["Para que serve ligar sem CNPJ?", "Planilhas de fornecedor, contratos antigos e cadastros de sistemas diferentes muitas vezes não têm CNPJ. Aqui ele existe, e por isso dá para medir se o método funciona antes de usá-lo onde não existe."],
            ["Por que o modelo mais sofisticado perdeu?", "O Splink combina várias pistas, como nome, nascimento e endereço. Aqui só há nome e cidade, e a cidade muda quando a empresa tem filial. Com pouca pista, uma boa limpeza resolve quase tudo. Minha primeira configuração estava errada e dava peso quase infinito ao estado; corrigi, e mesmo assim ele não passou da regra simples."],
            ["O que a limpeza faz?", "Tira acento, pontuação e o tipo da empresa, abre abreviações como IND, COM e HOSP e junta letras soltas."],
            ["Quanto erra?", f"Com o corte escolhido, {br(txt['errados'], 0)} de {br(txt['ligados'], 0)} ligações estão erradas. Para pagar ou punir alguém, eu exigiria nome e cidade iguais: a precisão passa de 99%, e o alcance cai para {br(next(r for r in cu if r['metodo'] == 'Semelhança de texto' and r['corte'] == 1.02)['alcance (%)'], 0)}%."],
            ["Escolhi o corte olhando o resultado?", "Não. O corte sai de metade das empresas, e o placar, da outra metade."],
            ["Tem dado de pessoa?", "Não. Saíram CPFs, empresários individuais e nomes sem palavra de empresa. O CNPJ foi trocado por um número."],
            ["Quais são os limites?", "A lista de abreviações foi feita olhando nomes reais, então ajuda mais em compras públicas. Três meses de notas. Mudança completa de nome não tem como ser achada por texto."]],
        "passos": [
            ["Juntar as bases", "501 mil notas fiscais de agosto a outubro de 2026 e 849 mil pagamentos do Portal da Transparência."],
            ["Limpar os nomes", f"Sobram {br(R['fornecedores nas notas'], 0)} fornecedores nas notas e {br(R['nomes no cadastro'], 0)} no cadastro."],
            ["Comparar só o que faz sentido", f"Três filtros mantêm {br(100 * R['alcancaveis pelos blocos'] / R['fornecedores nas duas'], 1)}% dos pares certos ao alcance."],
            ["Ligar de cinco jeitos", "Do nome igual ao modelo probabilístico treinado sem gabarito."],
            ["Medir com o CNPJ", "Ajuste em metade das empresas e teste na outra."]],
        "conferencia": [
            ["Placar refeito em Python puro", "igual, a partir das ligações gravadas"], ["O modelo não enxerga o gabarito", "um teste embaralha o CNPJ e as ligações não mudam"],
            ["Nome igual e cidade igual", "99,9% de acerto, como se espera"], ["Dados sem CPF nem CNPJ", "um teste varre os arquivos"]],
        "arquivos": [["ligar.py", "Limpeza, cinco métodos e placar", "Python"], ["preparar.py", "Monta as listas sem CNPJ e sem pessoas", "Python"], ["dados/", "Notas, cadastro e gabarito", "Excel"], ["saida/", "Placar, curva e ligações", "Excel"], ["tests/", "Testes", "pytest"]],
        "rodar": "Na pasta mesmofornecedor: <code>pip install -r requirements.txt</code>, <code>python ligar.py</code> (menos de um minuto) e <code>python gerarpagina.py</code>. <code>python -m pytest -q</code> roda os testes. Para refazer os dados, <code>python baixar.py</code> e <code>python preparar.py</code>.",
        "fonte": 'Fonte: Controladoria-Geral da União, Portal da Transparência, <a href="https://portaldatransparencia.gov.br/download-de-dados/notas-fiscais">notas fiscais</a> e <a href="https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares">emendas por favorecido</a>.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
