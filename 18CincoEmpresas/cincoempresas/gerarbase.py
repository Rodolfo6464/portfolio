"""Gera os lançamentos de 2025 de um grupo fictício, em partidas dobradas, com semente fixa e dois erros plantados.

Débito positivo, crédito negativo. A empresa americana lança em dólar. Mês 0 é o saldo de abertura.
"""
import csv
import random
from collections import defaultdict
from pathlib import Path

AQUI = Path(__file__).parent
random.seed(2025)
EMPRESAS = {"HOL": ("Aroeira Participações", 1.0, "BRL"), "ALI": ("Aroeira Alimentos", 1.0, "BRL"), "LOG": ("Aroeira Logística", 0.8, "BRL"),
            "VAR": ("Aroeira Varejo", 0.6, "BRL"), "USA": ("Aroeira Foods USA", 1.0, "USD")}
CONTAS = [  # código, nome, grupo, entre empresas do grupo?
    ("1.01", "Caixa e bancos", "Ativo", ""), ("1.02", "Clientes", "Ativo", ""), ("1.03", "Clientes do grupo", "Ativo", "sim"), ("1.04", "Estoques", "Ativo", ""),
    ("1.06", "Empréstimos a empresas do grupo", "Ativo", "sim"), ("1.07", "Dividendos a receber do grupo", "Ativo", "sim"), ("1.08", "Imobilizado", "Ativo", ""),
    ("1.09", "Depreciação acumulada", "Ativo", ""), ("1.10", "Investimentos em controladas", "Ativo", ""), ("1.11", "Ágio", "Ativo", ""),
    ("2.01", "Fornecedores", "Passivo", ""), ("2.02", "Fornecedores do grupo", "Passivo", "sim"), ("2.03", "Empréstimos bancários", "Passivo", ""), ("2.04", "Empréstimos de empresas do grupo", "Passivo", "sim"),
    ("2.05", "Salários a pagar", "Passivo", ""), ("2.06", "Tributos a pagar", "Passivo", ""), ("2.07", "Dividendos a pagar ao grupo", "Passivo", "sim"), ("2.08", "Dividendos a pagar a terceiros", "Passivo", ""),
    ("3.01", "Capital social", "Patrimônio", ""), ("3.02", "Reservas de lucros", "Patrimônio", ""), ("3.03", "Ajuste de conversão", "Patrimônio", ""),
    ("4.01", "Receita de clientes", "Resultado", ""), ("4.02", "Venda de mercadorias ao grupo", "Resultado", "sim"), ("4.03", "Serviços prestados ao grupo", "Resultado", "sim"), ("4.04", "Impostos sobre vendas", "Resultado", ""),
    ("5.01", "Custo das vendas", "Resultado", ""), ("5.02", "Fretes contratados do grupo", "Resultado", "sim"), ("5.03", "Pessoal", "Resultado", ""), ("5.04", "Despesas administrativas", "Resultado", ""), ("5.05", "Depreciação", "Resultado", ""),
    ("6.01", "Juros recebidos do grupo", "Resultado", "sim"), ("6.02", "Juros pagos ao grupo", "Resultado", "sim"), ("6.03", "Juros bancários", "Resultado", ""), ("6.04", "Variação cambial", "Resultado", ""),
    ("6.05", "Equivalência patrimonial", "Resultado", ""), ("7.01", "Imposto de renda", "Resultado", "")]
SAZONAL = [0.90, 0.88, 0.96, 1.0, 1.04, 0.98, 1.0, 1.02, 1.0, 1.05, 1.08, 1.22]
MARGEM = 0.25          # margem de Alimentos na venda ao grupo
FRETE_ESQUECIDO = 380000.0   # erro 1: nota da Logística de 30/12 que Alimentos não lançou
JUROS_ERRADO = 6600.0        # erro 2: Varejo lançou juros de dezembro a menos


def gerar():
    cambio = [(float(r["media"]), float(r["fechamento"])) for r in csv.DictReader(open(AQUI / "dados" / "cambio.csv", encoding="utf-8"), delimiter=";")]
    L, saldo = [], defaultdict(float)

    def lancar(emp, mes, historico, *partidas):
        partidas = [(c, round(v, 2), g) for c, v, g in partidas]
        assert abs(sum(v for _, v, _ in partidas)) < 0.005, (emp, mes, historico, sum(v for _, v, _ in partidas))
        for c, v, g in partidas:
            if v:
                L.append((emp, mes, c, g, v, historico))
                saldo[emp, c] += v

    def abertura(emp, itens):
        itens = dict(itens)
        lancar(emp, 0, "Saldo de abertura", *[(c, v, "") for c, v in itens.items()], ("3.02", -sum(itens.values()), ""))

    abertura("ALI", {"1.01": 6.2e6, "1.02": 19.5e6, "1.04": 14.8e6, "1.08": 42e6, "1.09": -11.5e6, "2.01": -9.8e6, "2.03": -15e6, "2.05": -1.1e6, "2.06": -2.3e6, "3.01": -25e6})
    abertura("LOG", {"1.01": 1.9e6, "1.02": 4.1e6, "1.08": 27e6, "1.09": -8.2e6, "2.01": -1.6e6, "2.03": -4e6, "2.05": -0.9e6, "2.06": -0.5e6, "3.01": -8e6})
    abertura("VAR", {"1.01": 2.4e6, "1.02": 5.6e6, "1.04": 7.9e6, "1.08": 9.5e6, "1.09": -2.6e6, "2.01": -4.2e6, "2.05": -0.8e6, "2.06": -0.9e6, "3.01": -6e6})
    abertura("USA", {"1.01": 0.42e6, "1.02": 0.61e6, "1.04": 0.55e6, "1.08": 0.38e6, "1.09": -0.09e6, "2.01": -0.21e6, "2.05": -0.04e6, "3.01": -1.0e6})
    # empréstimos da holding às controladas, já existentes na abertura
    for emp, v in (("LOG", 10e6), ("VAR", 6e6)):
        lancar(emp, 0, "Empréstimo recebido da holding em 2024", ("1.01", v * 0.1, ""), ("1.08", v * 0.9, ""), ("2.04", -v, "HOL"))
    pl = lambda e: -sum(saldo[e, c] for c in ("3.01", "3.02", "3.03"))
    HIST_CAP, HIST_RES = 4.90, 5.30     # câmbio histórico do capital e das reservas da empresa americana (hipotético)
    pl_usa = pl("USA") * cambio[0][1]
    ajuste0 = round(pl_usa - (-saldo["USA", "3.01"] * HIST_CAP - saldo["USA", "3.02"] * HIST_RES), 2)
    inv = {"ALI": pl("ALI"), "LOG": pl("LOG") * 0.8, "VAR": pl("VAR") * 0.6, "USA": pl_usa}
    lancar("HOL", 0, "Saldo de abertura", ("1.01", 3.1e6, ""), ("1.06", 10e6, "LOG"), ("1.06", 6e6, "VAR"), *[("1.10", v, e) for e, v in inv.items()], ("1.11", 4.2e6, ""),
           ("2.05", -0.1e6, ""), ("3.01", -60e6, ""), ("3.03", -ajuste0, ""), ("3.02", -(3.1e6 + 16e6 + sum(round(v, 2) for v in inv.values()) + 4.2e6 - 0.1e6 - 60e6 - ajuste0), ""))
    estoque_grupo, anterior, resultado = defaultdict(float), defaultdict(float), defaultdict(float)
    estoque = []
    for m in range(1, 13):
        s, media, fecha = SAZONAL[m - 1], *cambio[m]
        r = lambda x, f=0.04: round(x * random.uniform(1 - f, 1 + f), 2)
        inicio = len(L)
        # vendas de Alimentos ao grupo
        xv, xu = r(4.0e6 * s), r(0.30e6 * s)
        xub = round(xu * media, 2)
        lancar("ALI", m, "Venda de mercadorias ao Varejo", ("1.03", xv, "VAR"), ("4.02", -xv, "VAR"))
        lancar("ALI", m, "Exportação para a empresa americana", ("1.03", xub, "USA"), ("4.02", -xub, "USA"))
        lancar("ALI", m, "Custo das mercadorias vendidas ao grupo", ("5.01", (xv + xub) * (1 - MARGEM), ""), ("1.04", -(xv + xub) * (1 - MARGEM), ""))
        lancar("VAR", m, "Compra de mercadorias de Alimentos", ("1.04", xv, "ALI"), ("2.02", -xv, "ALI"))
        lancar("USA", m, "Compra de mercadorias de Alimentos", ("1.04", xu, "ALI"), ("2.02", -xu, "ALI"))
        # fretes da Logística para o grupo
        for emp, base in (("ALI", 0.62e6), ("VAR", 0.21e6)):
            f = r(base * s)
            lancar("LOG", m, "Frete prestado ao grupo", ("1.03", f, emp), ("4.03", -f, emp))
            lancar(emp, m, "Frete contratado da Logística", ("5.02", f, "LOG"), ("2.02", -f, "LOG"))
            anterior[emp, "frete", m] = f
        if m == 12:
            lancar("LOG", 12, "Nota de frete emitida em 30/12", ("1.03", FRETE_ESQUECIDO, "ALI"), ("4.03", -FRETE_ESQUECIDO, "ALI"))
        # pagamento, no mês, das contas do mês anterior entre empresas do grupo
        if m > 1:
            a = anterior
            lancar("VAR", m, "Pagamento a Alimentos", ("2.02", a["xv", m - 1], "ALI"), ("1.01", -a["xv", m - 1], ""))
            lancar("ALI", m, "Recebimento do Varejo", ("1.01", a["xv", m - 1], ""), ("1.03", -a["xv", m - 1], "VAR"))
            u = a["xu", m - 1]
            antes, agora = round(u * cambio[m - 1][1], 2), round(u * media, 2)
            lancar("USA", m, "Pagamento a Alimentos", ("2.02", u, "ALI"), ("1.01", -u, ""))
            lancar("ALI", m, "Recebimento da exportação", ("1.01", agora, ""), ("1.03", -antes, "USA"), ("6.04", antes - agora, ""))
            for emp in ("ALI", "VAR"):
                f = a[emp, "frete", m - 1]
                lancar(emp, m, "Pagamento de frete", ("2.02", f, "LOG"), ("1.01", -f, ""))
                lancar("LOG", m, "Recebimento de frete", ("1.01", f, ""), ("1.03", -f, emp))
        anterior["xv", m], anterior["xu", m] = xv, xu
        atual = round(xu * fecha, 2)
        lancar("ALI", m, "Atualização da exportação pelo câmbio de fechamento", ("1.03", atual - xub, "USA"), ("6.04", xub - atual, ""))
        # operação com terceiros
        op = {"ALI": (18.5e6, 0.12, 0.66, 1.25e6, 0.72e6, 0.36e6, 1.2), "LOG": (3.6e6, 0.08, 0.50, 0.78e6, 0.24e6, 0.30e6, 1.1), "VAR": (9.4e6, 0.11, 0.0, 0.95e6, 0.55e6, 0.12e6, 0.55), "USA": (0.62e6, 0.0, 0.0, 0.07e6, 0.05e6, 0.006e6, 1.0)}
        for emp, (rec, imp, custo, pes, adm, dep, prazo) in op.items():
            v = r(rec * s)
            t = round(v * imp, 2)
            lancar(emp, m, "Vendas a clientes", ("1.02", v, ""), ("4.01", -v, ""))
            if t:
                lancar(emp, m, "Impostos sobre vendas", ("4.04", t, ""), ("2.06", -t, ""))
            novo = round(v * prazo, 2)
            receb = round(saldo[emp, "1.02"] - novo, 2)
            lancar(emp, m, "Recebimento de clientes", ("1.01", receb, ""), ("1.02", -receb, ""))
            if emp in ("ALI", "LOG"):
                c = round(v * custo, 2)
                if emp == "ALI":
                    compra = round(c + (xv + xub) * (1 - MARGEM) + r(14.8e6 * s, 0.02) - saldo[emp, "1.04"] - c, 2)
                    lancar(emp, m, "Compra de matéria-prima", ("1.04", compra + c, ""), ("2.01", -compra - c, ""))
                    lancar(emp, m, "Custo das vendas a clientes", ("5.01", c, ""), ("1.04", -c, ""))
                else:
                    lancar(emp, m, "Combustível e manutenção", ("5.01", c, ""), ("2.01", -c, ""))
            else:
                x = xv if emp == "VAR" else xu
                fim = round(x * (0.55 if emp == "VAR" else 0.9), 2)
                usado = round(estoque_grupo[emp] + x - fim, 2)
                estoque_grupo[emp] = fim
                fora = round(max(v * (0.68 if emp == "VAR" else 0.70) - usado, 0), 2)
                lancar(emp, m, "Compra de outros fornecedores", ("1.04", fora, ""), ("2.01", -fora, ""))
                lancar(emp, m, "Custo das vendas a clientes", ("5.01", usado + fora, ""), ("1.04", -usado - fora, ""))
                estoque.append((emp, m, fim))
            alvo = {"ALI": 9.8e6, "LOG": 1.7e6, "VAR": 2.6e6, "USA": 0.2e6}[emp]
            paga = round(-saldo[emp, "2.01"] - r(alvo * s, 0.02), 2)
            lancar(emp, m, "Pagamento a fornecedores", ("2.01", paga, ""), ("1.01", -paga, ""))
            pes, adm = r(pes, 0.02), r(adm, 0.05)
            lancar(emp, m, "Folha de pagamento", ("5.03", pes, ""), ("1.01", -pes, ""))
            lancar(emp, m, "Despesas administrativas", ("5.04", adm, ""), ("1.01", -adm, ""))
            lancar(emp, m, "Depreciação", ("5.05", dep, ""), ("1.09", -dep, ""))
            if saldo[emp, "2.03"]:
                j = round(-saldo[emp, "2.03"] * 0.0115, 2)
                lancar(emp, m, "Juros bancários", ("6.03", j, ""), ("1.01", -j, ""))
        # empréstimos da holding: juros somados à dívida, pagos no mês seguinte
        for emp, principal in (("LOG", 10e6), ("VAR", 6e6)):
            j = round(principal * 0.0110, 2)
            je = j - JUROS_ERRADO if (emp, m) == ("VAR", 12) else j
            lancar("HOL", m, "Juros do empréstimo ao grupo", ("1.06", j, emp), ("6.01", -j, emp))
            lancar(emp, m, "Juros do empréstimo da holding", ("6.02", je, "HOL"), ("2.04", -je, "HOL"))
            if m > 1:
                lancar(emp, m, "Pagamento de juros à holding", ("2.04", j, "HOL"), ("1.01", -j, ""))
                lancar("HOL", m, "Recebimento de juros", ("1.01", j, ""), ("1.06", -j, emp))
        desp = r(0.21e6)
        lancar("HOL", m, "Despesas da holding", ("5.04", desp, ""), ("1.01", -desp, ""))
        # tributos: paga o saldo anterior e provisiona imposto de renda sobre o lucro do mês
        for emp in EMPRESAS:
            lucro = -sum(v for e, mm, c, g, v, h in L[inicio:] if e == emp and mm == m and c[0] in "4567")
            taxa = 0.21 if emp == "USA" else 0.34
            pago = round(-saldo[emp, "2.06"] * 0.85, 2)
            if pago > 0:
                lancar(emp, m, "Pagamento de tributos", ("2.06", pago, ""), ("1.01", -pago, ""))
            ir = round(max(lucro, 0) * taxa, 2)
            lancar(emp, m, "Provisão de imposto de renda", ("7.01", ir, ""), ("2.06", -ir, ""))
            if emp != "HOL":
                resultado[emp, m] = round(lucro - ir, 2)
        # dividendos declarados em junho e pagos em julho
        if m == 6:
            lancar("ALI", 6, "Dividendos declarados", ("3.02", 5e6, ""), ("2.07", -5e6, "HOL"))
            lancar("HOL", 6, "Dividendos a receber de Alimentos", ("1.07", 5e6, "ALI"), ("1.10", -5e6, "ALI"))
            lancar("VAR", 6, "Dividendos declarados", ("3.02", 1e6, ""), ("2.07", -0.6e6, "HOL"), ("2.08", -0.4e6, ""))
            lancar("HOL", 6, "Dividendos a receber do Varejo", ("1.07", 0.6e6, "VAR"), ("1.10", -0.6e6, "VAR"))
        if m == 7:
            for emp, v in (("ALI", 5e6), ("VAR", 0.6e6)):
                lancar(emp, 7, "Pagamento de dividendos", ("2.07", v, "HOL"), ("1.01", -v, ""))
                lancar("HOL", 7, "Recebimento de dividendos", ("1.01", v, ""), ("1.07", -v, emp))
            lancar("VAR", 7, "Pagamento de dividendos a minoritários", ("2.08", 0.4e6, ""), ("1.01", -0.4e6, ""))
        # equivalência patrimonial na holding
        for emp, (_, parte, moeda) in EMPRESAS.items():
            if emp == "HOL":
                continue
            if moeda == "BRL":
                e = round(resultado[emp, m] * parte, 2)
                lancar("HOL", m, "Equivalência patrimonial", ("1.10", e, emp), ("6.05", -e, emp))
            else:
                e = round(resultado[emp, m] * media, 2)
                pl_fim = round((pl(emp) + sum(resultado[emp, k] for k in range(1, m + 1))) * fecha, 2)
                inv_antes = sum(v for ee, mm, c, g, v, h in L if ee == "HOL" and c == "1.10" and g == emp)
                lancar("HOL", m, "Equivalência patrimonial", ("1.10", e, emp), ("6.05", -e, emp))
                aj = round(pl_fim - inv_antes - e, 2)
                lancar("HOL", m, "Ajuste de conversão da empresa americana", ("1.10", aj, emp), ("3.03", -aj, emp))
    return L, estoque, (HIST_CAP, HIST_RES)


def gravar():
    L, estoque, _ = gerar()
    with open(AQUI / "dados" / "lancamentos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["empresa", "mes", "conta", "contraparte", "valor", "historico"])
        w.writerows((e, m, c, g, f"{v:.2f}", h) for e, m, c, g, v, h in L)
    with open(AQUI / "dados" / "estoquedogrupo.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["empresa", "mes", "estoque comprado de Alimentos"])
        w.writerows((e, m, f"{v:.2f}") for e, m, v in estoque)
    return L


if __name__ == "__main__":
    L = gravar()
    print(len(L), "lançamentos")
