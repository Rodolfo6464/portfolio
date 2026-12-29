"""Contas sobre a rede de fundos: camadas, dupla contagem, queda em cadeia e teste contra a realidade."""
from pathlib import Path

import networkx as nx
import numpy as np
import polars as pl
from scipy.sparse import csr_matrix

AQUI = Path(__file__).parent
DADOS, SAIDA = AQUI / "dados", AQUI / "saida"
MINIMO = 1e6  # fundos com menos de R$ 1 milhão ficam fora dos resultados


class Rede:
    def __init__(self):
        self.nos = pl.read_parquet(DADOS / "nos.parquet")
        self.lig = pl.read_parquet(DADOS / "ligacoes.parquet")
        self.n = self.nos.height
        self.pl = self.nos["pl"].fill_null(np.nan).to_numpy()
        indice = dict(zip(self.nos["fundo"], self.nos["no"]))
        self.o = np.array([indice[x] for x in self.lig["origem"]])
        self.d = np.array([indice[x] for x in self.lig["destino"]])
        self.v = self.lig["valor"].to_numpy()
        ok = self.pl[self.o] > 0
        # peso: parte do patrimônio do investidor que está no fundo investido
        self.W = csr_matrix((self.v[ok] / self.pl[self.o[ok]], (self.o[ok], self.d[ok])), shape=(self.n, self.n))
        self.C = self.W.tocsc()

    def queda(self, choque, voltas=60):
        """choque: {nó: perda}. Cada investidor perde peso x perda do investido, camada por camada, até no máximo 100%."""
        base = np.zeros(self.n)
        for no, p in choque.items():
            base[no] = p
        x = base.copy()
        for _ in range(voltas):
            novo = np.clip(np.maximum(base, self.W @ x), 0, 1)
            if np.abs(novo - x).max() < 1e-12:
                return novo
            x = novo
        raise RuntimeError("não convergiu")

    def camadas(self):
        """Quantos fundos há empilhados abaixo de cada um (0 = não investe em outros)."""
        g = nx.DiGraph(zip(self.o.tolist(), self.d.tolist()))
        c = nx.condensation(g)
        altura = {}
        for k in reversed(list(nx.topological_sort(c))):
            altura[k] = max((altura[s] + 1 for s in c.successors(k)), default=0)
        r = np.zeros(self.n, dtype=int)
        for no, k in c.graph["mapping"].items():
            r[no] = altura[k]
        return r, g

    def dupla_contagem(self):
        dentro = np.isfinite(self.pl[self.d])
        return {"patrimonio somado": np.nansum(self.pl), "investido em outros fundos": self.v.sum(), "investido em fundos da base": self.v[dentro].sum(),
                "patrimonio sem repetir": np.nansum(self.pl) - self.v[dentro].sum()}

    def sistemicos(self, quantos=400, perda=1.0):
        """Se o fundo for a zero, quantos outros perdem mais de 10%, e quanto dinheiro de fora da rede se perde?"""
        recebido = np.bincount(self.d, self.v, self.n)
        ligado = np.bincount(self.d, minlength=self.n)
        cand = np.unique(np.concatenate([np.argsort(-recebido)[:quantos], np.argsort(-ligado)[:quantos]]))
        grande = self.pl >= MINIMO
        linhas = []
        for no in cand:
            x = self.queda({int(no): perda})
            diretos = self.C[:, no].toarray().ravel()
            linhas.append((int(no), int(((diretos >= 0.1) & grande).sum()), int(((x >= 0.1) & grande).sum()) - int(grande[no]), recebido[no] / 1e9))
        t = pl.DataFrame(linhas, schema=["no", "atingidos direto", "atingidos na cadeia", "R$ bi recebidos"], orient="row")
        return (t.join(self.nos.with_columns(pl.col("no").cast(pl.Int64)), on="no").with_columns(escondidos=pl.col("atingidos na cadeia") - pl.col("atingidos direto"))
                .sort(["atingidos na cadeia", "no"], descending=[True, False]))

    def previsto(self, de, ate, voltas=40):
        """Retorno previsto de cada fundo só pelos fundos em que investia em junho, usando o retorno real apenas dos fundos de baixo que não investem em outros."""
        cotas = self.nos.select("fundo").join(pl.read_parquet(DADOS / "cotas.parquet"), on="fundo", how="left", maintain_order="left")
        real = (cotas[ate] / cotas[de] - 1).fill_null(np.nan).to_numpy()
        soma = np.asarray(self.W.sum(1)).ravel()
        base = soma < 0.05                      # quase nada em outros fundos: é a ponta da cadeia
        x = np.where(base & np.isfinite(real), real, 0.0)
        conhecido = np.where(base & np.isfinite(real), 1.0, 0.0)
        for _ in range(voltas):
            x = np.where(base, x, self.W @ x)
            conhecido = np.where(base, conhecido, self.W @ conhecido)
        ok = ~base & np.isfinite(real) & (self.pl >= MINIMO) & (soma > 0.95) & (soma < 1.05) & (conhecido > 0.95)
        return pl.DataFrame({"no": np.arange(self.n)[ok], "previsto": 100 * x[ok], "real": 100 * real[ok]})


def resumo_previsao(t):
    e = (t["previsto"] - t["real"]).abs()
    return {"fundos": t.height, "correlacao": np.corrcoef(t["previsto"], t["real"])[0, 1], "erro mediano (pontos)": e.median(), "ate 0,5 ponto (%)": 100 * (e <= 0.5).mean(), "ate 1 ponto (%)": 100 * (e <= 1).mean(),
            "retorno medio real": t["real"].mean(), "retorno medio previsto": t["previsto"].mean()}


def fechamento():
    """Soma dos itens da carteira contra o patrimônio informado."""
    c = pl.read_parquet(DADOS / "carteira.parquet").group_by("fundo").agg(pl.col("valor").sum())
    t = c.join(pl.read_parquet(DADOS / "nos.parquet"), on="fundo").filter(pl.col("pl") >= MINIMO)
    r = (t["valor"] / t["pl"] - 1).abs()
    return {"fundos": t.height, "ate 1% (%)": 100 * (r <= 0.01).mean(), "ate 5% (%)": 100 * (r <= 0.05).mean(), "soma dos itens / patrimonio": t["valor"].sum() / t["pl"].sum()}


if __name__ == "__main__":
    SAIDA.mkdir(exist_ok=True)
    r = Rede()
    alt, g = r.camadas()
    grande = r.pl >= MINIMO
    cam = pl.DataFrame({"camadas": alt[grande], "pl": r.pl[grande]}).group_by("camadas").agg(fundos=pl.len(), trilhoes=pl.col("pl").sum() / 1e12).sort("camadas")
    s = r.sistemicos()
    jul, out = r.previsto("junho", "julho"), r.previsto("antes", "depois")
    prev = pl.DataFrame([{"periodo": "julho de 2026", **resumo_previsao(jul)}, {"periodo": "26/10/2026", **resumo_previsao(out)}])
    for nome, t in (("camadas", cam), ("sistemicos", s.drop("no")), ("previsao", prev), ("quedaoutubro", out.join(r.nos.with_columns(pl.col("no").cast(pl.Int64)), on="no").drop("no").sort("real", "fundo"))):
        t.write_csv(SAIDA / f"{nome}.csv", separator=";", float_precision=4)
    geral = {**{k: x / 1e12 for k, x in r.dupla_contagem().items()}, "fundos": r.nos["pl"].count(), "ligacoes": r.lig.height, "nos": r.n, "maior pilha": int(alt.max()), "ciclos": sum(len(c) > 1 for c in nx.strongly_connected_components(g)), **{"fecha " + k: x for k, x in fechamento().items()}}
    pl.DataFrame({"item": list(geral), "valor": [float(x) for x in geral.values()]}).write_csv(SAIDA / "geral.csv", separator=";", float_precision=4)
    print(geral, cam, prev, s.select("nome", "pl", "cotistas", "atingidos direto", "atingidos na cadeia", "R$ bi recebidos").head(15), sep="\n")
