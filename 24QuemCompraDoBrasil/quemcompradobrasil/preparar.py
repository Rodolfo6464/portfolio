"""Transforma as respostas da API nas tabelas do painel, em estrela."""
import json
from pathlib import Path

import polars as pl

DADOS = Path(__file__).parent / "dados"
REGIAO = {"Norte": "AC AP AM PA RO RR TO", "Nordeste": "AL BA CE MA PB PE PI RN SE", "Centro-Oeste": "DF GO MT MS", "Sudeste": "ES MG RJ SP", "Sul": "PR RS SC"}
SIGLA = dict(zip("Acre;Alagoas;Amapá;Amazonas;Bahia;Ceará;Distrito Federal;Espírito Santo;Goiás;Maranhão;Mato Grosso;Mato Grosso do Sul;Minas Gerais;Pará;Paraíba;Paraná;Pernambuco;Piauí;Rio de Janeiro;Rio Grande do Norte;Rio Grande do Sul;Rondônia;Roraima;Santa Catarina;São Paulo;Sergipe;Tocantins;Não Declarada".split(";"),
                 "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO ND".split()))
CURTO = {"02": "Carnes", "03": "Peixes", "08": "Frutas", "09": "Café e especiarias", "10": "Milho e cereais", "12": "Soja e sementes", "15": "Óleos e gorduras", "17": "Açúcar", "20": "Sucos e conservas", "23": "Farelos e ração", "24": "Tabaco", "25": "Sal, pedras e cimento",
         "26": "Minérios", "27": "Petróleo e combustíveis", "28": "Químicos inorgânicos", "29": "Químicos orgânicos", "39": "Plásticos", "40": "Borracha e pneus", "41": "Couros", "44": "Madeira", "47": "Celulose", "48": "Papel", "52": "Algodão", "64": "Calçados",
         "68": "Obras de pedra", "71": "Ouro e pedras preciosas", "72": "Ferro e aço", "73": "Obras de ferro e aço", "74": "Cobre", "76": "Alumínio", "84": "Máquinas", "85": "Material elétrico", "87": "Veículos e peças", "88": "Aviões", "89": "Navios e plataformas", "94": "Móveis"}


def ler(prefixo):
    partes = [pl.DataFrame(json.loads(a.read_text(encoding="utf-8"))) for a in sorted((DADOS / "bruto").glob(f"{prefixo}20*.json")) if a.stem[-4:] >= "2019"]
    return pl.concat(partes).with_columns(pl.col("metricFOB", "metricKG").cast(pl.Int64), pl.col("year").cast(pl.Int32))


def preparar():
    ano, mes = ler("ano"), ler("mes").with_columns(pl.col("monthNumber").cast(pl.Int8))
    sig = pl.col("state").replace_strict(SIGLA).alias("UF")
    reg = {u: r for r, us in REGIAO.items() for u in us.split()} | {"ND": "Não declarada"}
    paises = pl.concat([ano["country"], mes["country"]]).unique().sort()
    pais = pl.DataFrame({"Pais": paises}).with_row_index("IdPais", offset=1)
    uf = pl.DataFrame({"UF": list(SIGLA.values()), "Estado": list(SIGLA)}).with_columns(Regiao=pl.col("UF").replace_strict(reg)).sort("UF")
    cap = ano.group_by(IdCapitulo=pl.col("chapterCode")).agg(Descricao=pl.col("chapter").first()).sort("IdCapitulo")
    cap = cap.with_columns(Produto=pl.coalesce(pl.col("IdCapitulo").replace_strict(CURTO, default=None), pl.col("Descricao").str.split(";").list.first().str.split(",").list.first().str.slice(0, 45)))
    repetido = cap.filter(pl.col("Produto").is_duplicated())["IdCapitulo"].to_list()
    cap = cap.with_columns(Produto=pl.when(pl.col("IdCapitulo").is_in(repetido)).then(pl.col("Produto") + " (" + pl.col("IdCapitulo") + ")").otherwise(pl.col("Produto"))).select("IdCapitulo", "Produto", "Descricao")
    fm = (mes.select(Data=pl.date(pl.col("year"), pl.col("monthNumber"), 1), UF=sig, Pais="country", FOB="metricFOB", KG="metricKG").join(pais, on="Pais").select("Data", "UF", "IdPais", "FOB", "KG").sort("Data", "UF", "IdPais"))
    fp = (ano.select(Data=pl.date(pl.col("year"), 1, 1), UF=sig, Pais="country", IdCapitulo="chapterCode", FOB="metricFOB").filter(pl.col("FOB") > 0).join(pais, on="Pais").select("Data", "UF", "IdPais", "IdCapitulo", "FOB").sort("Data", "UF", "IdPais", "IdCapitulo"))
    return {"dUF": uf, "dPais": pais, "dProduto": cap, "fMensal": fm, "fProduto": fp, "total": ler("tot").select(Data=pl.date(pl.col("year"), pl.col("monthNumber").cast(pl.Int8), 1), FOB="metricFOB").sort("Data")}


if __name__ == "__main__":
    for nome, t in preparar().items():
        t.write_csv(DADOS / f"{nome}.csv", separator=";")
        print(nome, t.shape)
