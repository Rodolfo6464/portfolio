"""Da camada ouro às respostas: o funil do cadastro, aberturas e fechamentos, e que comércio falta em cada cidade."""
import sys, unicodedata
import numpy as np, pandas as pd

REGIAO = {**dict.fromkeys(["AC", "AM", "AP", "PA", "RO", "RR", "TO"], "Norte"), **dict.fromkeys(["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"], "Nordeste"),
          **dict.fromkeys(["ES", "MG", "RJ", "SP"], "Sudeste"), **dict.fromkeys(["PR", "RS", "SC"], "Sul"), **dict.fromkeys(["DF", "GO", "MS", "MT"], "Centro-Oeste")}
VIZINHAS = 40

def chave(s): return "".join(c for c in unicodedata.normalize("NFD", s.upper()) if c.isalpha())

# nomes antigos ou com outra grafia no cadastro da Receita: chave da Receita -> chave do IBGE
GRAFIA = {"BAMUQUEMDESAOFRANCISCO": "BAMUQUEMDOSAOFRANCISCO", "BASANTATERESINHA": "BASANTATEREZINHA", "MAGOVERNADOREDISONLOBAO": "MARIBEIRAOZINHODOMARANHAO", "MGAMPARODASERRA": "MGAMPARODOSERRA", "MGBRASOPOLIS": "MGBRAZOPOLIS",
          "MTSANTOANTONIODOLEVERGER": "MTSANTOANTONIODELEVERGER", "PAELDORADODOSCARAJAS": "PAELDORADODOCARAJAS", "PASANTAISABELDOPARA": "PASANTAIZABELDOPARA", "RJPARATI": "RJPARATY", "RNARES": "RNAREZ",
          "RNBOASAUDE": "RNJANUARIOCICCO", "RRSAOLUIZ": "RRSAOLUIZDOANAUA", "SCBALNEARIODEPICARRAS": "SCBALNEARIOPICARRAS", "SEAMPARODESAOFRANCISCO": "SEAMPARODOSAOFRANCISCO", "TOFORTALEZADOTABOCAO": "TOTABOCAO",
          "TOCOUTODEMAGALHAES": "TOCOUTOMAGALHAES", "TOSAOVALERIODANATIVIDADE": "TOSAOVALERIO"}

def cidades():
    o = pd.read_csv("saida/cidade.csv", sep=";", dtype={"municipio": str}); m = pd.read_csv("dados/municipios.csv", sep=";", dtype=str)
    p = pd.read_csv("dados/populacao.csv", sep=";"); p["k"] = p.uf + p.cidade.map(chave)
    o = o.merge(m, left_on="municipio", right_on="codigo", how="left"); o["k"] = o.uf + o.nome.map(chave); o["k"] = o.k.replace(GRAFIA)
    fora = o[~o.k.isin(p.k)]; o = o.drop(columns=["uf", "nome", "codigo", "municipio"]).groupby("k", as_index=False).sum()
    return p.merge(o, on="k", how="left").drop(columns="k").fillna(0), fora

def esperado(c, tipos, n=VIZINHAS):
    """Para cada cidade: quantos haveria se ela tivesse a mesma taxa das n cidades da região com população mais próxima."""
    linhas = []
    for reg, g in c.assign(regiao=c.uf.map(REGIAO)).groupby("regiao"):
        g = g.sort_values("populacao").reset_index(drop=True); lp = np.log(g.populacao.to_numpy(float)); q = g[tipos].to_numpy(float); pop = g.populacao.to_numpy(float)
        for i in range(len(g)):
            d = np.abs(lp - lp[i]); d[i] = np.inf; v = np.argsort(d, kind="stable")[:n]
            e = q[v].sum(0) / pop[v].sum() * pop[i]
            menos = (q[v] / pop[v, None] < q[i] / pop[i]).sum(0)  # quantas das vizinhas têm menos por morador
            linhas += [(g.ibge[i], g.cidade[i], g.uf[i], int(pop[i]), t, int(q[i, j]), e[j], int(menos[j])) for j, t in enumerate(tipos)]
    r = pd.DataFrame(linhas, columns=["ibge", "cidade", "uf", "populacao", "tipo", "existem", "esperado", "abaixo dela"])
    r["falta"] = r.esperado - r.existem
    return r

if __name__ == "__main__":
    c, fora = cidades(); tipos = list(c.columns[6:]); print("cidades da Receita sem par no IBGE:", fora[["uf", "nome", "ativos"]].values.tolist())
    r = esperado(c, tipos); r.round(4).to_csv("saida/comercio.csv.gz", sep=";", index=False, compression={"method": "gzip", "mtime": 0})
    # só cidades entre as 5 últimas do próprio grupo e com pelo menos 5 estabelecimentos a menos
    f = r[(r.uf == "RN") & (r["abaixo dela"] <= 4) & (r.falta >= 5)].sort_values("falta", ascending=False); f.round(4).to_csv("saida/faltarn.csv", sep=";", index=False); print(len(f), "casos no RN")
