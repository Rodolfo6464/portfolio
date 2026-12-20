"""Corpus: relatórios dos auditores independentes enviados à CVM nas DFP de 2021 a 2025, em trechos com metadados."""
import glob, os, re, unicodedata, zipfile
import pandas as pd

PASTAS_DADOS = ["dados", os.path.join("..", "..", "07RaioXNatura", "dados", "cvm")]
ANOS = [2021, 2022, 2023, 2024, 2025]
RELATORIO = "Relatório do Auditor Independente"

# seções do relatório, na ordem em que costumam aparecer; as de texto padrão ficam fora dos trechos
SECOES = [
    ("opiniao", r"(Opini[aã]o (com ressalva|adversa|sem ressalva)?|Abstenç[aã]o de opini[aã]o|Negativa de opini[aã]o)(?=\s*[A-Z])"),
    ("base", r"Base para (a )?(opini[aã]o|abstenç[aã]o)( com ressalva| adversa)?"),
    ("continuidade", r"Incerteza (relevante|significativa) (relacionada|quanto) (com|à|a) (a )?continuidade operacional"),
    ("enfase", r"Ênfases?(?= ?[A-Z])"),
    ("paa", r"Principais [Aa]ssuntos de [Aa]uditoria"),
    ("outros", r"Outros [Aa]ssuntos"),
    ("padrao", r"Outras informações que acompanham|Responsabilidades? da (administração|Administração|diretoria)"),
]
GUARDADAS = ["opiniao", "base", "continuidade", "enfase", "paa", "outros"]
NOME_SECAO = {"opiniao": "Opinião", "base": "Base para opinião", "continuidade": "Continuidade operacional",
              "enfase": "Ênfase", "paa": "Principais assuntos de auditoria", "outros": "Outros assuntos"}

AUDITORES = [  # nome curto e padrão no texto, pela assinatura do relatório (sem diferenciar maiúsculas)
    ("PwC", r"Pricewaterhouse ?Coopers"), ("KPMG", r"KPMG"), ("EY", r"Ernst ?(&|amp|e) ?Young"),
    ("Deloitte", r"Deloitte"), ("BDO", r"BDO ?RCS|BDO Auditores|\bBDO\b"), ("Grant Thornton", r"Grant Thornton"),
    ("Baker Tilly", r"Baker Tilly"), ("Forvis Mazars", r"Mazars"), ("RSM", r"RSM (Brasil|ACAL)"), ("Crowe", r"Crowe"),
    ("UHY", r"UHY"), ("Russell Bedford", r"Russell Bedford"), ("Moore", r"Moore (Stephens|Prisma|Auditores)"),
    ("Nexia", r"Nexia"), ("Macso", r"Macso"), ("Audisa", r"Audisa"), ("BLB", r"BLB Auditores"),
]
SUFIXOS = r"\b(S\.?A\.?|S/A|CIA\.?|COMPANHIA|LTDA\.?|PARTICIPAÇÕES|PARTICIPACOES|PART\.?|HOLDING|EM RECUPERAÇÃO JUDICIAL|EM RECUPERACAO JUDICIAL|DE|DO|DA|E)\b"


def achar_pasta(pastas=PASTAS_DADOS):
    for p in pastas:
        if glob.glob(os.path.join(p, "dfp*cia*aberta*2021*.zip")):
            return p
    raise FileNotFoundError("zips da DFP não encontrados; veja dados/LEIAME.md")


def sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def limpar(t):
    """Repõe os espaços que somem entre títulos e parágrafos no arquivo da CVM."""
    t = re.sub(r"\s+", " ", str(t))
    t = re.sub(r"([a-zà-ú]{2}[.;:]|[)\"”])([A-ZÁÉÍÓÚÂÊÔÃÕÇ])", r"\1 \2", t)
    t = re.sub(r"([a-zà-ú])([A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-zà-ú])", r"\1 \2", t)
    return t.strip()


def ler_ano(pasta, ano):
    arq = glob.glob(os.path.join(pasta, f"dfp*cia*aberta*{ano}.zip"))[0]
    with zipfile.ZipFile(arq) as z:
        nome = next(n for n in z.namelist() if "parecer" in n)
        with z.open(nome) as f:
            p = pd.read_csv(f, sep=";", encoding="latin-1", dtype=str)
    p = p[(p.TP_PARECER_DECL == RELATORIO) & p.DT_REFER.str.endswith("12-31")].copy()
    p["VERSAO"] = p.VERSAO.astype(int)
    p["item"] = p.NUM_ITEM_PARECER_DECL.astype(int)
    p = p[p.VERSAO == p.groupby("CNPJ_CIA").VERSAO.transform("max")]
    rel = (p.sort_values(["CNPJ_CIA", "item"]).groupby("CNPJ_CIA")
           .agg(empresa=("DENOM_CIA", "first"), tipo=("TP_RELAT_AUD", "first"), texto=("TXT_PARECER_DECL", lambda s: " ".join(s.fillna("")))))
    rel["ano"] = ano
    return rel.reset_index().rename(columns={"CNPJ_CIA": "cnpj"})


def auditor(texto):
    """Auditor pela última menção a uma firma conhecida (a assinatura fica no fim do relatório);
    sem firma conhecida, o nome que vem antes de 'Auditores Independentes' no fim do texto."""
    melhor, pos = None, -1
    for nome, padrao in AUDITORES:
        for m in re.finditer(padrao, texto, flags=re.I):
            if m.start() > pos:
                melhor, pos = nome, m.start()
    if melhor:
        return melhor
    m = re.findall(r"([A-Z][\w&.\- ]{2,40}?)\s*Auditores Independentes", texto[-700:])
    return m[-1].strip().split(". ")[-1].title() if m else "não identificado"


def secoes(texto):
    """Divide o relatório nas seções conhecidas; o que vem antes da primeira vira 'cabecalho'."""
    marcas = []
    for nome, padrao in SECOES:
        for m in re.finditer(padrao, texto):
            marcas.append((m.start(), nome))
    marcas.sort()
    partes, ini, atual = [], 0, "cabecalho"
    for pos, nome in marcas:
        if nome == atual or pos - ini < 15:
            continue
        partes.append((atual, texto[ini:pos].strip())); ini, atual = pos, nome
    partes.append((atual, texto[ini:].strip()))
    return [(s, t) for s, t in partes if t]


def trechos(texto, palavras=110, passo=90):
    """Janelas de ~110 palavras com sobreposição, cortadas no fim de frase quando possível."""
    p = texto.split()
    if len(p) <= palavras + 20:
        return [texto]
    out = []
    for i in range(0, len(p), passo):
        out.append(" ".join(p[i:i + palavras]))
        if i + palavras >= len(p):
            break
    return out


def nome_curto(empresa):
    t = re.sub(SUFIXOS, " ", empresa.upper())
    t = re.sub(r"[^\w& ]", " ", t)
    return re.sub(r"\s+", " ", t).strip().title() or empresa.title()


def montar(pasta=None, anos=ANOS):
    """Retorna (relatorios, trechos): um registro por relatório e um por trecho guardado."""
    pasta = pasta or achar_pasta()
    rel = pd.concat([ler_ano(pasta, a) for a in anos], ignore_index=True)
    rel["texto"] = rel.texto.map(limpar)
    rel["auditor"] = rel.texto.map(auditor)
    rel["nome"] = rel.empresa.map(nome_curto)
    linhas = []
    for r in rel.itertuples():
        secs = secoes(r.texto)
        tem = {s for s, _ in secs}
        rel.loc[r.Index, "continuidade"] = int("continuidade" in tem)
        rel.loc[r.Index, "tem paa"] = int("paa" in tem)
        for s, t in secs:
            if s not in GUARDADAS:
                continue
            for k, tr in enumerate(trechos(t)):
                linhas.append({"cnpj": r.cnpj, "empresa": r.empresa, "nome": r.nome, "ano": r.ano, "secao": s,
                               "ordem": k, "texto": tr})
    tr = pd.DataFrame(linhas)
    tr.insert(0, "id", range(len(tr)))
    rel["continuidade"] = rel.continuidade.astype(int)
    rel["tem paa"] = rel["tem paa"].astype(int)
    return rel.reset_index(drop=True), tr
