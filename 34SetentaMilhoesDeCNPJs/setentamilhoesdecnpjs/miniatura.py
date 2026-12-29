"""Cria uma versão pequena e inventada dos arquivos da Receita, no mesmo formato, com defeitos plantados."""
import random, sys, zipfile, os

P = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
def dv(b):
    v = [ord(c) - 48 for c in b]
    def d(v, p): r = sum(x * y for x, y in zip(v, p)) % 11; return 0 if r < 2 else 11 - r
    a = d(v, P); return f"{a}{d(v + [a], [6] + P)}"

def criar(pasta, n=3000, semente=1):
    r = random.Random(semente); os.makedirs(pasta, exist_ok=True); est, emp, sim, plantado = [], [], [], {}
    def linha(b, o="0001", d=None, sit="02", dsit="20200110", ab="20200110", mun="1761", cnae="4771701", fantasia="LOJA; \"\"A\"\" \\"):
        return ";".join(f'"{x}"' for x in [b, o, d or dv(b + o), "1" if o == "0001" else "2", fantasia, sit, dsit, "00" if sit == "02" else "01", "", "", ab, cnae, "", "RUA", "INVENTADA", "1", "", "CENTRO", "59000000", "RN", mun, "", "", "", "", "", "", "", "", ""])
    for i in range(n):
        b = f"{90000000 + i:08d}" if i else "AB12CD34"; fechou = r.random() < 0.4
        est.append(linha(b, sit="08" if fechou else "02", dsit="20230505" if fechou else "20200110", cnae=r.choice(["4771701", "9602501", "4520001", "0111301"])))
        if i % 10 == 0: est.append(linha(b, "0002"))
        emp.append(f'"{b}";"EMPRESA INVENTADA {i}";"{"2135" if i % 2 else "2062"}";"50";"1000,00";"01";""'); 
        if i % 2: sim.append(f'"{b}";"S";"20200110";"00000000";"S";"20200110";"00000000"')
    def ruim(motivo, *linhas): plantado[motivo] = len(linhas); est.extend(linhas)
    ruim("dígito do CNPJ não confere", *[linha("90000001", f"{j:04d}", d="00" if dv("90000001" + f"{j:04d}") != "00" else "11") for j in range(3, 10)])
    ruim("situação fora da lista", linha("90000002", "0005", sit="77")); ruim("data de abertura inválida", linha("90000002", "0006", ab="20201340"), linha("90000002", "0007", ab="0"))
    ruim("situação mudou antes de abrir", linha("90000003", "0004", dsit="20100101")); ruim("município não existe", linha("90000003", "0005", mun="0000")); ruim("linha quebrada", '"90000004";"0009";"11"')
    def z(nome, linhas):
        with zipfile.ZipFile(f"{pasta}/{nome}.zip", "w", zipfile.ZIP_DEFLATED) as a: a.writestr(nome + "CSV", ("\n".join(linhas) + "\n").encode("latin-1"))
    emp.append('"90000010";"";"0000";"00";"0,00";"";""')  # empresa repetida, com o segundo registro vazio
    m = len(est) // 2; z("Estabelecimentos0", est[:m]); z("Estabelecimentos1", est[m:]); z("Empresas0", emp); z("Simples", sim); z("Municipios", ['"1761";"NATAL"', '"1759";"MOSSORO"'])
    return len(est), plantado

if __name__ == "__main__": print(criar(sys.argv[1]))
