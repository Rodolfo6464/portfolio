"""Etapa opcional com LLM: escreve a resposta a partir dos trechos recuperados, citando [n], e julga respostas.
Precisa de ANTHROPIC_API_KEY. Não foi executada na avaliação do projeto; os testes usam um cliente simulado.
Uso: python llm.py "Quem auditou a Natura em 2024?" """
import json, os, re, sys

MODELO = os.environ.get("MODELO_LLM", "claude-haiku-4-5")
SISTEMA = ("Você responde perguntas sobre relatórios de auditores de empresas brasileiras usando só os trechos numerados. "
           "Cite cada afirmação com [n]. Se os trechos não respondem, diga que não sabe. Responda em português, em até 4 frases.")
JUIZ = ("Você avalia uma resposta a partir dos trechos de origem. Responda só com JSON: "
        '{"fiel": true ou false, "responde": true ou false, "motivo": "uma frase"}. '
        "fiel = toda afirmação tem apoio nos trechos; responde = a resposta atende à pergunta.")


def montar_contexto(trechos):
    return "\n\n".join(f"[{i}] {t['empresa']}, {t['ano']}, {t['secao']}: {t['texto']}" for i, t in enumerate(trechos, 1))


def citacoes(texto, n):
    """Números citados na resposta que existem entre os trechos."""
    return sorted({int(c) for c in re.findall(r"\[(\d+)\]", texto) if 1 <= int(c) <= n})


def cliente_padrao():
    import anthropic  # instalado só para esta etapa
    return anthropic.Anthropic()


def gerar(pergunta, trechos, cliente=None, modelo=MODELO):
    cliente = cliente or cliente_padrao()
    msg = cliente.messages.create(model=modelo, max_tokens=400, system=SISTEMA, messages=[
        {"role": "user", "content": f"Trechos:\n{montar_contexto(trechos)}\n\nPergunta: {pergunta}"}])
    texto = "".join(b.text for b in msg.content if getattr(b, "type", "text") == "text").strip()
    cit = citacoes(texto, len(trechos))
    return {"resposta": texto, "citacoes": cit, "fontes": [trechos[i - 1] for i in cit], "sem citacao": not cit}


def julgar(pergunta, resposta, trechos, cliente=None, modelo=MODELO):
    """LLM como juiz: a resposta é fiel aos trechos e responde à pergunta?"""
    cliente = cliente or cliente_padrao()
    msg = cliente.messages.create(model=modelo, max_tokens=200, system=JUIZ, messages=[
        {"role": "user", "content": f"Trechos:\n{montar_contexto(trechos)}\n\nPergunta: {pergunta}\n\nResposta: {resposta}"}])
    texto = "".join(b.text for b in msg.content if getattr(b, "type", "text") == "text")
    m = re.search(r"\{.*\}", texto, flags=re.S)
    try:
        r = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        r = {}
    return {"fiel": bool(r.get("fiel", False)), "responde": bool(r.get("responde", False)),
            "motivo": str(r.get("motivo", "resposta do juiz fora do formato"))}


if __name__ == "__main__":
    import busca as B, gerarpagina as G
    pergunta = " ".join(sys.argv[1:]) or "Quem auditou a Natura em 2024?"
    bus = G.demo()
    trechos = B.responder(bus, pergunta)["trechos"]
    r = gerar(pergunta, trechos)
    print(r["resposta"])
    print(julgar(pergunta, r["resposta"], trechos))
