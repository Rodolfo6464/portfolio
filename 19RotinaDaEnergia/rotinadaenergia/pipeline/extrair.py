"""Baixa do ONS o arquivo anual. Se o servidor disser que nada mudou desde a última vez, não baixa de novo."""
import argparse
import json
from datetime import date
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from comum import BRUTO, PRIMEIRO_ANO, URL


def extrair(dia):
    BRUTO.mkdir(parents=True, exist_ok=True)
    marcas = BRUTO / "marcas.json"
    vistas = json.loads(marcas.read_text()) if marcas.exists() else {}
    novos = []
    for ano in range(PRIMEIRO_ANO, dia.year + 1):
        destino = BRUTO / f"balanco{ano}.parquet"
        cab = {"If-None-Match": vistas[str(ano)]} if destino.exists() and str(ano) in vistas else {}
        try:
            with urlopen(Request(URL.format(ano=ano), headers=cab), timeout=120) as r:
                dados, etag = r.read(), r.headers.get("ETag")
        except HTTPError as e:
            if e.code == 304:
                continue
            raise
        if dados[:4] != b"PAR1" or dados[-4:] != b"PAR1":
            raise ValueError(f"arquivo de {ano} veio incompleto")
        parcial = destino.with_suffix(".parcial")
        parcial.write_bytes(dados)
        parcial.replace(destino)          # troca de uma vez: ninguém lê arquivo pela metade
        vistas[str(ano)] = etag
        novos.append(ano)
    marcas.write_text(json.dumps(vistas))
    return novos


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dia", type=date.fromisoformat, default=date.today())
    print("arquivos novos:", extrair(p.parse_args().dia) or "nenhum")
