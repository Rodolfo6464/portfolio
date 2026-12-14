"""Funções do projeto: banco SQLite, faixas de atraso, efeito ajustado, recompra, RFM e cenários."""
import glob, os, sqlite3
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import norm

# tabela no banco -> nomes aceitos do arquivo (oficial do Kaggle ou sem "_")
ARQUIVOS = {
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}
FAIXAS = ["adiantado ou no dia", "1 a 3 dias", "4 a 7 dias", "8 a 14 dias", "15 dias ou mais"]
SQL = ["00indices.sql", "01basepedido.sql", "02basecliente.sql", "03coorte.sql", "04rotas.sql"]


def achar(pasta, nome_oficial):
    """Acha o arquivo pelo nome oficial ou pelo mesmo nome sem '_' e '-'."""
    for nome in (nome_oficial, nome_oficial.replace("_", "").replace("-", "")):
        p = os.path.join(pasta, nome)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"{nome_oficial} não encontrado em {pasta}")


def carregar_banco(pasta_dados, caminho_db, pasta_sql="sql"):
    """Cria o banco SQLite do zero com as 8 tabelas e roda as consultas de sql/."""
    if os.path.exists(caminho_db):
        os.remove(caminho_db)
    con = sqlite3.connect(caminho_db)
    for tabela, arquivo in ARQUIVOS.items():
        pd.read_csv(achar(pasta_dados, arquivo), encoding="utf-8-sig").to_sql(tabela, con, index=False)
    for f in SQL:
        con.executescript(open(os.path.join(pasta_sql, f), encoding="utf-8").read())
    con.commit()
    return con


def checar_relacionamentos(con):
    """Chaves únicas e registros órfãos entre as tabelas."""
    q = {
        "pedidos com order_id repetido": "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM orders",
        "clientes com customer_id repetido": "SELECT COUNT(*) - COUNT(DISTINCT customer_id) FROM customers",
        "pedidos sem cliente": "SELECT COUNT(*) FROM orders o LEFT JOIN customers c USING (customer_id) WHERE c.customer_id IS NULL",
        "itens sem pedido": "SELECT COUNT(*) FROM order_items i LEFT JOIN orders o USING (order_id) WHERE o.order_id IS NULL",
        "itens sem produto": "SELECT COUNT(*) FROM order_items i LEFT JOIN products p USING (product_id) WHERE p.product_id IS NULL",
        "itens sem vendedor": "SELECT COUNT(*) FROM order_items i LEFT JOIN sellers s USING (seller_id) WHERE s.seller_id IS NULL",
        "avaliações sem pedido": "SELECT COUNT(*) FROM reviews r LEFT JOIN orders o USING (order_id) WHERE o.order_id IS NULL",
        "pagamentos sem pedido": "SELECT COUNT(*) FROM payments p LEFT JOIN orders o USING (order_id) WHERE o.order_id IS NULL",
        "pedidos com mais de uma avaliação": "SELECT COUNT(*) FROM (SELECT order_id FROM reviews GROUP BY 1 HAVING COUNT(*) > 1)",
        "base_pedido com order_id repetido": "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM base_pedido",
        "clientes únicos (customer_unique_id)": "SELECT COUNT(DISTINCT customer_unique_id) FROM customers",
        "customer_id distintos": "SELECT COUNT(DISTINCT customer_id) FROM customers",
    }
    return pd.Series({k: con.execute(v).fetchone()[0] for k, v in q.items()})


def faixa_atraso(dias):
    """Faixa de atraso a partir dos dias entre entrega real e prometida (positivo = atraso)."""
    return pd.cut(dias, [-np.inf, 0, 3, 7, 14, np.inf], labels=FAIXAS)


def faixa_frete(peso_frete):
    return pd.qcut(peso_frete, 4, labels=["frete baixo", "frete médio baixo", "frete médio alto", "frete alto"], duplicates="drop")


def efeito_estratificado(df, estratos=("uf_cliente", "categoria", "frete_faixa")):
    """Diferença de nota (atrasado - no prazo) dentro de grupos parecidos, média ponderada pelos atrasados do grupo."""
    d = df.dropna(subset=["nota"]).assign(atrasado=lambda x: x.atraso_dias > 0)
    g = d.groupby(list(estratos) + ["atrasado"], observed=True).nota.agg(["mean", "size"]).unstack("atrasado")
    g = g.dropna()
    g = g[(g[("size", True)] >= 5) & (g[("size", False)] >= 5)]
    dif = g[("mean", True)] - g[("mean", False)]
    peso = g[("size", True)]
    return pd.Series({"diferença de nota": np.average(dif, weights=peso), "grupos comparados": len(g),
                      "pedidos atrasados cobertos": int(peso.sum())})


def regressao_nota(df):
    """Nota ~ faixa de atraso + UF + categoria + peso do frete + valor. Coeficientes das faixas contra 'no prazo'."""
    d = df.dropna(subset=["nota", "peso_frete"]).copy()
    d["faixa"] = pd.Categorical(faixa_atraso(d.atraso_dias), categories=FAIXAS)
    top = d.categoria.value_counts().index[:30]
    d["cat"] = np.where(d.categoria.isin(top), d.categoria, "outras")
    m = smf.ols("nota ~ C(faixa, Treatment(reference='adiantado ou no dia')) + C(uf_cliente) + C(cat) + peso_frete + np.log1p(valor_produtos)", d).fit(cov_type="HC1")
    linhas = [i for i in m.params.index if i.startswith("C(faixa")]
    out = pd.DataFrame({"coeficiente": m.params[linhas], "inf 95": m.conf_int().loc[linhas, 0], "sup 95": m.conf_int().loc[linhas, 1]})
    out.index = [i.split("[T.")[1].rstrip("]") for i in linhas]
    return out, m


def taxa_com_intervalo(sucessos, total, z=1.96):
    """Proporção com intervalo de Wilson."""
    p = sucessos / total
    centro = (p + z * z / (2 * total)) / (1 + z * z / total)
    meia = z * np.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return p, centro - meia, centro + meia


def diferenca_proporcoes(s1, n1, s2, n2, z=1.96):
    """Diferença p1 - p2 com intervalo normal e valor-p bilateral."""
    p1, p2 = s1 / n1, s2 / n2
    ep = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    pc = (s1 + s2) / (n1 + n2)
    ep0 = np.sqrt(pc * (1 - pc) * (1 / n1 + 1 / n2))
    pval = 2 * (1 - norm.cdf(abs(p1 - p2) / ep0))
    return p1 - p2, p1 - p2 - z * ep, p1 - p2 + z * ep, pval


def rfm(con, data_ref="2018-09-01"):
    """Recência, frequência e valor por cliente, com segmentos simples."""
    d = pd.read_sql(f"""
        SELECT c.customer_unique_id,
               julianday('{data_ref}') - julianday(MAX(date(o.order_purchase_timestamp))) AS recencia_dias,
               COUNT(DISTINCT o.order_id) AS frequencia,
               SUM(p.payment_value) AS valor
        FROM orders o JOIN customers c USING (customer_id) JOIN payments p USING (order_id)
        WHERE o.order_status NOT IN ('canceled', 'unavailable') AND o.order_purchase_timestamp < '{data_ref}'
        GROUP BY 1""", con)
    d["R"] = pd.qcut(d.recencia_dias, 4, labels=[4, 3, 2, 1]).astype(int)
    d["M"] = pd.qcut(d.valor, 4, labels=[1, 2, 3, 4]).astype(int)
    d["F"] = np.where(d.frequencia > 1, 2, 1)
    d["segmento"] = np.select(
        [(d.F == 2) & (d.R >= 3), d.F == 2, (d.R >= 3) & (d.M >= 3), d.R >= 3, d.M >= 3],
        ["recorrente ativo", "recorrente inativo", "novo de alto valor", "novo", "alto valor em risco"], "inativo")
    return d


def cenarios(n_atrasados_ano, dif_recompra, ticket, pedidos_por_recompra, reducoes=(0.1, 0.25, 0.5)):
    """Receita anual recuperada se o atraso cair X%. dif_recompra = (base, pessimista, otimista)."""
    linhas = []
    for r in reducoes:
        clientes = n_atrasados_ano * r
        linhas.append({"redução do atraso": f"{int(r * 100)}%", "clientes que deixam de atrasar por ano": clientes,
                       **{f"receita {k} (R$)": clientes * max(dif, 0) * ticket * pedidos_por_recompra
                          for k, dif in zip(["pessimista", "base", "otimista"], [dif_recompra[1], dif_recompra[0], dif_recompra[2]])}})
    return pd.DataFrame(linhas)
