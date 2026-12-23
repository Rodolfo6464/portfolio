"""Modelos de texto: TF-IDF com regressão logística, média de embeddings (estilo fastText) e BiGRU com atenção,
em PyTorch. Também o classificador de motivos treinado com os rótulos das regras."""
import re, unicodedata
from collections import Counter
import numpy as np
import torch
from torch import nn
from torch.nn.utils.rnn import pack_padded_sequence, pad_packed_sequence
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, roc_auc_score

SEMENTE = 42
MAX_TOKENS = 60


def tokens(t):
    """Minúsculas, sem acento, palavras e números; '!' e '?' viram tokens porque dizem algo do tom."""
    t = "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9]+|[!?]", t)[:MAX_TOKENS]


def com_bigramas(t):
    tk = tokens(t)
    return tk + [a + " " + b for a, b in zip(tk, tk[1:])]


def metricas(y, p, limite=0.5):
    return {"roc auc": roc_auc_score(y, p), "pr auc": average_precision_score(y, p),
            "f1": f1_score(y, p >= limite), "acuracia": float(np.mean((p >= limite) == y))}


def melhor_limite(y, p):
    """Limite que maximiza o F1 (escolhido na validação)."""
    grade = np.round(np.arange(0.05, 0.96, 0.01), 2)
    return float(grade[int(np.argmax([f1_score(y, p >= g) for g in grade]))])


class Logistica:
    """Referência clássica: TF-IDF de palavras e pares de palavras, regressão logística."""

    def fit(self, textos, y):
        self.tv = TfidfVectorizer(tokenizer=com_bigramas, lowercase=False, token_pattern=None, min_df=2, sublinear_tf=True)
        self.lr = LogisticRegression(max_iter=3000, C=4.0).fit(self.tv.fit_transform(textos), y)
        return self

    def prever(self, textos):
        return self.lr.predict_proba(self.tv.transform(textos))[:, 1]


class Vocab:
    def __init__(self, textos, minimo=3, maximo=8000, fn=tokens):
        c = Counter(w for t in textos for w in fn(t))
        self.palavras = ["<pad>", "<desc>"] + [w for w, n in c.most_common(maximo - 2) if n >= minimo]
        self.idx = {w: i for i, w in enumerate(self.palavras)}
        self.fn = fn

    def codificar(self, t):
        ids = [self.idx.get(w, 1) for w in self.fn(t)]
        return ids or [1]


class Media(nn.Module):
    """Estilo fastText: média dos embeddings de palavras e pares de palavras, e uma camada linear."""

    def __init__(self, n, dim=48):
        super().__init__()
        self.emb = nn.EmbeddingBag(n, dim, mode="mean", padding_idx=0)
        self.saida = nn.Linear(dim, 1)

    def forward(self, ids, tam):
        offs = torch.cat([torch.zeros(1, dtype=torch.long), tam.cumsum(0)[:-1]])
        planos = torch.cat([ids[i, :tam[i]] for i in range(len(tam))])
        return self.saida(self.emb(planos, offs)).squeeze(-1)


class BiGRU(nn.Module):
    """Embeddings, GRU nos dois sentidos e atenção: o peso de cada palavra na decisão fica visível."""

    def __init__(self, n, dim=64, oculto=48):
        super().__init__()
        self.emb = nn.Embedding(n, dim, padding_idx=0)
        self.gru = nn.GRU(dim, oculto, batch_first=True, bidirectional=True)
        self.att = nn.Linear(2 * oculto, oculto)
        self.v = nn.Linear(oculto, 1, bias=False)
        self.saida = nn.Linear(2 * oculto, 1)
        self.drop = nn.Dropout(0.3)

    def forward(self, ids, tam, pesos=False):
        e = self.drop(self.emb(ids))
        pk = pack_padded_sequence(e, tam, batch_first=True, enforce_sorted=False)
        h, _ = self.gru(pk)
        h, _ = pad_packed_sequence(h, batch_first=True, total_length=ids.shape[1])
        s = self.v(torch.tanh(self.att(h))).squeeze(-1)
        mascara = torch.arange(ids.shape[1])[None, :] < tam[:, None]
        a = torch.softmax(s.masked_fill(~mascara, -1e9), dim=1)
        c = (a.unsqueeze(-1) * h).sum(1)
        z = self.saida(self.drop(c)).squeeze(-1)
        return (z, a) if pesos else z


def lotes(cod, y, tamanho, rng=None):
    ordem = np.arange(len(cod)) if rng is None else rng.permutation(len(cod))
    for i in range(0, len(ordem), tamanho):
        b = ordem[i:i + tamanho]
        tam = torch.tensor([len(cod[j]) for j in b])
        ids = torch.zeros(len(b), int(tam.max()), dtype=torch.long)
        for k, j in enumerate(b):
            ids[k, :len(cod[j])] = torch.tensor(cod[j])
        yield ids, tam, (None if y is None else torch.tensor(y[b], dtype=torch.float32))


class Rede:
    """Treina uma rede com parada antecipada pela perda na validação; guarda a melhor época."""

    def __init__(self, tipo, epocas=12, lr=2e-3, lote=64, paciencia=2):
        self.tipo, self.epocas, self.lr, self.lote, self.paciencia = tipo, epocas, lr, lote, paciencia

    def fit(self, textos, y, textos_val, y_val):
        torch.manual_seed(SEMENTE); np.random.seed(SEMENTE)
        torch.use_deterministic_algorithms(True)
        fn = com_bigramas if self.tipo == "media" else tokens
        self.vocab = Vocab(textos, maximo=20000 if self.tipo == "media" else 8000, fn=fn)
        self.net = Media(len(self.vocab.palavras)) if self.tipo == "media" else BiGRU(len(self.vocab.palavras))
        cod = [self.vocab.codificar(t) for t in textos]
        cod_v = [self.vocab.codificar(t) for t in textos_val]
        y, y_val = np.asarray(y), np.asarray(y_val)
        opt = torch.optim.Adam(self.net.parameters(), lr=self.lr)
        perda = nn.BCEWithLogitsLoss()
        rng = np.random.default_rng(SEMENTE)
        melhor, sem_melhora, self.historico = np.inf, 0, []
        for ep in range(self.epocas):
            self.net.train()
            for ids, tam, yb in lotes(cod, y, self.lote, rng):
                opt.zero_grad()
                l = perda(self.net(ids, tam), yb)
                l.backward()
                nn.utils.clip_grad_norm_(self.net.parameters(), 5.0)
                opt.step()
            pv = self._prever(cod_v)
            lv = float(perda(torch.logit(torch.tensor(pv).clamp(1e-6, 1 - 1e-6)), torch.tensor(y_val, dtype=torch.float32)))
            self.historico.append({"epoca": ep + 1, "perda validacao": lv, "roc auc validacao": roc_auc_score(y_val, pv)})
            if lv < melhor - 1e-4:
                melhor, sem_melhora = lv, 0
                self.estado = {k: v.clone() for k, v in self.net.state_dict().items()}
            else:
                sem_melhora += 1
                if sem_melhora >= self.paciencia:
                    break
        self.net.load_state_dict(self.estado)
        self.net.eval()
        return self

    def _prever(self, cod):
        self.net.eval()
        out = []
        with torch.no_grad():
            for ids, tam, _ in lotes(cod, None, 512):
                out.append(torch.sigmoid(self.net(ids, tam)).numpy())
        return np.concatenate(out)

    def prever(self, textos):
        return self._prever([self.vocab.codificar(t) for t in textos])

    def atencao(self, texto):
        """Probabilidade e peso de atenção de cada palavra (só para a BiGRU)."""
        ids = torch.tensor([self.vocab.codificar(texto)])
        with torch.no_grad():
            z, a = self.net(ids, torch.tensor([ids.shape[1]]), pesos=True)
        return float(torch.sigmoid(z)[0]), tokens(texto) or ["<desc>"], a[0].numpy()


class Motivos:
    """Um classificador por motivo, com presença de palavras e pares, treinado com os rótulos das regras."""

    def fit(self, textos, rotulos, motivos):
        self.motivos = motivos
        self.cv = CountVectorizer(tokenizer=com_bigramas, lowercase=False, token_pattern=None, min_df=3, binary=True)
        X = self.cv.fit_transform(textos)
        self.lr = {m: LogisticRegression(max_iter=3000, C=1.0).fit(X, rotulos[m]) for m in motivos}
        return self

    def prever(self, textos):
        X = self.cv.transform(textos)
        return np.column_stack([self.lr[m].predict_proba(X)[:, 1] for m in self.motivos])
