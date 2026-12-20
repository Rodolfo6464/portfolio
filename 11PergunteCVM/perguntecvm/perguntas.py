"""Perguntas para treinar e para avaliar. As de avaliação usam outras empresas e outras formas de perguntar."""
import numpy as np
import pandas as pd

TREINO = {
    "auditor": ["Quem auditou a {e} em {a}?", "Qual a firma de auditoria da {e} em {a}?", "auditor independente {e} {a}",
                "Qual empresa fez a auditoria do balanço da {e} de {a}?", "{e} {a} auditoria feita por quem",
                "Quem assinou o relatório de auditoria da {e} em {a}?", "Qual big four audita a {e} em {a}?",
                "Nome da auditoria contratada pela {e} em {a}", "Quem foi o auditor da {e} no ano de {a}?",
                "A {e} é auditada pela KPMG, PwC, EY ou Deloitte em {a}?", "firma que auditou as demonstrações da {e} {a}"],
    "opiniao": ["O auditor deu opinião com ressalva para a {e} em {a}?", "Qual foi a opinião do auditor sobre a {e} em {a}?",
                "A {e} teve ressalva no balanço de {a}?", "opinião da auditoria {e} {a}", "As demonstrações da {e} de {a} foram aprovadas sem ressalva?",
                "O parecer da {e} em {a} foi limpo?", "Teve opinião adversa ou abstenção de opinião na {e} em {a}?",
                "Qual o tipo de relatório do auditor da {e} em {a}?", "O auditor se recusou a dar opinião sobre a {e} em {a}?",
                "parecer do auditor {e} {a} com ou sem ressalva", "A opinião sobre as demonstrações da {e} em {a} foi modificada?"],
    "paa": ["Quais os principais assuntos de auditoria da {e} em {a}?", "PAA da {e} {a}",
            "Quais riscos o auditor destacou na {e} em {a}?", "assuntos mais relevantes da auditoria da {e} em {a}",
            "O que o auditor considerou mais significativo na {e} em {a}?", "Quais áreas tiveram mais atenção do auditor na {e} em {a}?",
            "Principais assuntos examinados na auditoria da {e} em {a}", "Quais julgamentos e estimativas críticas o auditor revisou na {e} em {a}?",
            "Por que o auditor considerou um assunto como PAA na {e} em {a}?", "Como o assunto foi conduzido na auditoria da {e} em {a}?",
            "temas chave de auditoria {e} {a}"],
    "continuidade": ["A {e} tem incerteza sobre continuidade operacional em {a}?", "continuidade operacional {e} {a}",
                     "Existe dúvida sobre a capacidade da {e} continuar operando em {a}?", "A {e} corre risco de não continuar em {a}?",
                     "incerteza relevante {e} {a}", "O auditor viu risco de falência da {e} em {a}?",
                     "A {e} consegue continuar funcionando segundo a auditoria de {a}?", "going concern {e} {a}",
                     "Há dúvida significativa sobre a continuidade da {e} em {a}?", "A {e} tem passivo circulante maior que o ativo e risco de continuidade em {a}?",
                     "incerteza sobre a capacidade de continuidade da {e} {a}"],
    "enfase": ["O relatório da {e} de {a} tem parágrafo de ênfase?", "ênfase auditoria {e} {a}",
               "Qual a ênfase do auditor na {e} em {a}?", "Outros assuntos do relatório da {e} em {a}",
               "O auditor chamou atenção para algum ponto na {e} em {a}?", "Tem ênfase no parecer da {e} em {a}?",
               "Quais assuntos o auditor enfatizou na {e} em {a}?", "parágrafo de outros assuntos {e} {a}",
               "O auditor fez alguma ênfase sobre reapresentação ou recuperação judicial na {e} em {a}?",
               "Que pontos de ênfase constam na auditoria da {e} de {a}?", "chamada de atenção do auditor {e} {a}"],
}
AVALIACAO = {
    "auditor": ["Que auditoria assinou as demonstrações de {a} da {e}?", "Me diga o auditor da {e} no exercício de {a}",
                "Quem é o auditor externo da {e} ({a})?"],
    "opiniao": ["Como foi o parecer do auditor para {e} em {a}?", "O balanço de {a} da {e} recebeu opinião limpa?",
                "Houve ressalva ou opinião adversa na {e} em {a}?"],
    "paa": ["Quais pontos-chave de auditoria aparecem na {e} em {a}?", "Principais temas examinados pelo auditor na {e} em {a}",
            "Quais assuntos de auditoria mais significativos da {e} no ano de {a}?"],
    "continuidade": ["Há incerteza relevante sobre a continuidade da {e} em {a}?", "A {e} pode deixar de operar segundo o auditor em {a}?",
                     "O auditor duvidou da continuidade operacional da {e} em {a}?"],
    "enfase": ["Que ênfases o auditor fez para a {e} em {a}?", "Tem algum parágrafo de ênfase ou outros assuntos na {e} em {a}?",
               "O auditor destacou alguma ênfase na {e} em {a}?"],
}


def apelido(nome, rng, modo):
    p = nome.split()
    if modo == "treino":
        return nome if rng.random() < 0.6 or len(p) < 2 else " ".join(p[:2])
    return nome.lower() if rng.random() < 0.5 else " ".join(p[: max(1, len(p) - 1)])


def dividir_empresas(rel, teste=0.2, semente=42):
    cn = np.array(sorted(rel.cnpj.unique()))
    rng = np.random.default_rng(semente)
    sorteio = rng.random(len(cn))
    return set(cn[sorteio >= teste]), set(cn[sorteio < teste])


def gerar(rel, empresas, modelos, n, semente, modo):
    """n perguntas sobre relatórios das empresas dadas. Sem ano em 20% delas: vale o relatório mais recente."""
    rng = np.random.default_rng(semente)
    r = rel[rel.cnpj.isin(empresas)].reset_index(drop=True)
    com_cont = r[r.continuidade == 1]
    ultimo = r.groupby("cnpj").ano.max()
    linhas = []
    intents = list(modelos)
    for i in range(n):
        intent = intents[i % len(intents)]
        base = com_cont if intent == "continuidade" and rng.random() < 0.5 and len(com_cont) else r
        d = base.iloc[rng.integers(len(base))]
        sem_ano = rng.random() < 0.2
        ano = int(ultimo[d.cnpj]) if sem_ano else int(d.ano)
        modelo = modelos[intent][rng.integers(len(modelos[intent]))]
        q = modelo.replace("{e}", apelido(d.nome, rng, modo))
        q = q.replace(" em {a}", "").replace(" de {a}", "").replace(" ({a})", "").replace(" {a}", "").replace("{a}", "") if sem_ano else q.replace("{a}", str(ano))
        linhas.append({"pergunta": q, "cnpj": d.cnpj, "ano": ano, "intencao": intent, "empresa": d.empresa})
    return pd.DataFrame(linhas)
