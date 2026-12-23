"""Regras que dão um rótulo fraco de motivo a cada reclamação. Escritas olhando só reclamações do período de treino."""
import re
import unicodedata

MOTIVOS = ["entrega", "incompleto", "errado", "defeito", "atendimento"]
NOME = {"entrega": "atraso ou não entrega", "incompleto": "pedido incompleto", "errado": "produto errado ou diferente",
        "defeito": "defeito ou baixa qualidade", "atendimento": "atendimento, troca ou reembolso", "outro": "outro"}

REGRAS = {
    "entrega": r"nao (recebi|chegou|chegaram|foi entregue|foram entregue|entreg|recebo|veio ainda)|ainda nao (recebi|chegou|veio)|"
               r"atras|demor|prazo|fora do prazo|nao entreg|aguardando (o |meu )?(produto|pedido|entrega)|esperando (o |meu )?(produto|pedido)|"
               r"cade (o |meu )?(produto|pedido)|correio|transportadora|rastre|extravi|nunca (chegou|recebi)|ate (hoje|agora|o momento) nada",
    "incompleto": r"(recebi|veio|vieram|chegou|chegaram|entregaram|enviaram|mandaram) (apenas|somente|so) |falt(ou|ando|a) |"
                  r"(comprei|pedi) (\d+|dois|duas|tres|quatro|cinco) .{0,60}(recebi|veio|vieram|chegou|chegaram) (\d+|um|uma|apenas|somente|so)|"
                  r"incomplet|nao veio (o|a|os|as) |de (\d+|dois|duas|tres) (produtos|itens|unidades)? ?(somente|so|apenas)",
    "errado": r"errad|diferente|trocad|outro produto|outra cor|nao (e|era) o (que|mesmo)|nao corresponde|nao condiz|"
              r"nao confere|nao (esta|estava|estao) de acordo|veio (uma?|o|a) .{0,30} (ao inves|em vez)|ao inves d|em vez d|"
              r"(pedi|comprei) .{0,50} (e )?(veio|recebi|chegou|mandaram|enviaram) (uma?|o|a|outr)|gato por lebre|tamanho|cor ",
    "defeito": r"defeit|quebrad|danific|nao funcion|parou de funcionar|qualidade|rasgad|amassad|furad|falsific|nao e original|"
               r"nao (eram|era|sao) orig|replica|copia|frag|vazand|estragad|riscad|manchad|fraco|pessimo produto|produto ruim|ruim de",
    "atendimento": r"resposta|retorno|contato|reembols|estorn|dinheiro de volta|devoluc|devolv|troca|cancel|procon|reclame aqui|"
                   r"atendimento|descaso|ninguem (responde|resolve)|nao respond|sem satisfac|nota fiscal|solucao|ressarc",
}
_REGRAS = {k: re.compile(v) for k, v in REGRAS.items()}


def normalizar(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", t)


def rotular(texto):
    """Conjunto de motivos que as regras encontram no texto."""
    t = normalizar(texto)
    return {m for m, r in _REGRAS.items() if r.search(t)}
