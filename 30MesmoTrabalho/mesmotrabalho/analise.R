# Quanto da diferença de renda por hora some ao comparar pessoas parecidas. Usa o peso e o desenho da amostra do IBGE.
suppressMessages(library(data.table))

ESTUDO <- c("Sem instrução", "Fundamental incompleto", "Fundamental completo", "Médio incompleto", "Médio completo", "Superior incompleto", "Superior completo")
UFS <- c("11" = "RO", "12" = "AC", "13" = "AM", "14" = "RR", "15" = "PA", "16" = "AP", "17" = "TO", "21" = "MA", "22" = "PI", "23" = "CE", "24" = "RN", "25" = "PB", "26" = "PE", "27" = "AL", "28" = "SE", "29" = "BA", "31" = "MG", "32" = "ES", "33" = "RJ", "35" = "SP", "41" = "PR", "42" = "SC", "43" = "RS", "50" = "MS", "51" = "MT", "52" = "GO", "53" = "DF")

carregar <- function() {
  d <- fread(text = readLines(gzfile("dados/trabalhadores.csv.gz")), sep = ";", colClasses = c(ocupacao = "character"))
  d[, linha := .I]
  d[, `:=`(mulher = as.integer(sexo == 2), negro = fifelse(cor %in% c(2, 4), 1L, fifelse(cor == 1, 0L, NA_integer_)))]
  d[, hora := renda / (horas * 365.25 / 12 / 7)]
  d[]
}

# Adultos de 18 a 64 anos, brancos, pretos ou pardos, com horas informadas
amostra <- function(d) {
  a <- d[idade %between% c(18, 64) & !is.na(negro) & horas > 0]
  a[, y := log(hora)][, idade2 := idade^2]
  for (k in c("instrucao", "posicao", "atividade")) a[, (k) := factor(get(k))]
  a[, lugar := factor(paste(uf, situacao))][]
}

# Blocos entram na ordem da vida: quem é, onde mora, que vínculo tem, em que setor e em que ocupação
BLOCOS <- list("idade e estudo" = c("idade", "idade2", "instrucao"), "lugar" = "lugar", "tipo de vínculo" = "posicao", "setor" = "atividade", "ocupação" = "ocupacao")

# Variância por conjuntos de domicílios (UPA) dentro de estrato, com a função de influência do coeficiente
erro <- function(z, estrato, upa) {
  t <- data.table(z, estrato, upa)[, .(z = sum(z)), by = .(estrato, upa)]
  sqrt(t[, if (.N > 1) .(v = .N / (.N - 1) * sum((z - mean(z))^2)) else .(v = 0), by = estrato][, sum(v)])
}

centrar <- function(X, w, g) {  # tira a média ponderada de cada ocupação
  s <- rowsum(w, g); as.matrix(X) - (rowsum(as.matrix(X) * w, g) / as.vector(s))[match(g, rownames(s)), , drop = FALSE]
}

# Regressão ponderada de y no grupo, mantendo iguais as variáveis de "iguais". A ocupação (4 dígitos) entra como efeito fixo.
ajustar <- function(a, grupo, iguais = NULL, w = a$peso) {
  v <- setdiff(iguais, "ocupacao")
  X <- if (length(v)) model.matrix(reformulate(v), a)[, -1, drop = FALSE] else matrix(0, nrow(a), 0)
  tudo <- cbind(grupo = a[[grupo]], X)
  if ("ocupacao" %in% iguais) { m <- centrar(cbind(y = a$y, tudo), w, a$ocupacao); y <- m[, 1]; M <- m[, -1, drop = FALSE] } else { y <- a$y; M <- cbind(tudo, `(c)` = 1) }
  q <- qr(M * sqrt(w)); b <- qr.coef(q, y * sqrt(w)); b[is.na(b)] <- 0
  e <- as.vector(y - M %*% b)
  resto <- M[, -1, drop = FALSE]
  gx <- if (ncol(resto)) { p <- qr.coef(qr(resto * sqrt(w)), M[, 1] * sqrt(w)); p[is.na(p)] <- 0; as.vector(M[, 1] - resto %*% p) } else M[, 1]
  z <- w * gx * e / sum(w * gx^2)
  list(coef = b[["grupo"]], ep = erro(z, a$estrato, a$upa), b = b, n = nrow(a))
}

pct <- function(x) 100 * (exp(x) - 1)

linha <- function(m) data.table(diferenca = pct(m$coef), baixo = pct(m$coef - 1.96 * m$ep), alto = pct(m$coef + 1.96 * m$ep), n = m$n)

# Decomposição de Gelbach: bruta = ajustada + soma do que cada bloco explica, sem depender da ordem
decompor <- function(a, grupo, outro) {
  bruta <- ajustar(a, grupo); cheia <- ajustar(a, grupo, c(unlist(BLOCOS), outro))
  w <- a$peso; g <- a[[grupo]]; dif <- function(x) sum(w * g * x) / sum(w * g) - sum(w * (1 - g) * x) / sum(w * (1 - g))
  fit <- function(v) { X <- model.matrix(reformulate(v), a)[, -1, drop = FALSE]; as.vector(X %*% cheia$b[colnames(X)]) }
  partes <- lapply(BLOCOS[-5], fit); fo <- fit(outro)
  r <- a$y - cheia$coef * g - Reduce(`+`, partes) - fo
  m <- rowsum(w * r, a$ocupacao) / rowsum(w, a$ocupacao)
  partes[["ocupação"]] <- m[match(a$ocupacao, rownames(m)), 1]
  partes[[if (outro == "negro") "cor" else "sexo"]] <- fo
  rbind(data.table(parte = "diferença bruta", log = bruta$coef), data.table(parte = names(partes), log = sapply(partes, dif)), data.table(parte = "não explicado", log = cheia$coef))
}

principal <- function() {
  d <- carregar(); a <- amostra(d)
  passos <- decomp <- estudo <- estado <- NULL
  for (g in c("mulher", "negro")) {
    outro <- setdiff(c("mulher", "negro"), g)
    passos <- rbind(passos, data.table(grupo = g, passo = "sem ajuste", linha(ajustar(a, g, NULL))))
    for (k in seq_along(BLOCOS)) passos <- rbind(passos, data.table(grupo = g, passo = paste0("mais ", names(BLOCOS)[k]), linha(ajustar(a, g, c(unlist(BLOCOS[1:k]), outro)))))
    decomp <- rbind(decomp, cbind(grupo = g, decompor(a, g, outro)))
    for (i in levels(a$instrucao)) {
      x <- droplevels(a[instrucao == i])
      for (t in c("sem ajuste", "ajustada")) estudo <- rbind(estudo, data.table(grupo = g, instrucao = ESTUDO[as.integer(i)], tipo = t, linha(ajustar(x, g, if (t == "ajustada") c("idade", "idade2", "lugar", "posicao", "atividade", "ocupacao", outro)))))
    }
    for (u in sort(unique(a$uf))) {
      x <- droplevels(a[uf == u])
      estado <- rbind(estado, data.table(grupo = g, uf = UFS[as.character(u)], sem = linha(ajustar(x, g)), ajustada = linha(ajustar(x, g, c("idade", "idade2", "instrucao", "situacao", "posicao", "atividade", "ocupacao", outro)))))
    }
  }
  quatro <- rbindlist(lapply(list(c("mulher branca", 1, 0), c("homem negro", 0, 1), c("mulher negra", 1, 1)), function(q) {
    x <- droplevels(a[(mulher == 0 & negro == 0) | (mulher == as.integer(q[2]) & negro == as.integer(q[3]))]); x[, alvo := as.integer(mulher == as.integer(q[2]) & negro == as.integer(q[3]))]
    data.table(quem = q[1], bruta = linha(ajustar(x, "alvo")), ajustada = linha(ajustar(x, "alvo", unlist(BLOCOS)))) }))
  media <- rbindlist(lapply(list(Total = d, Homens = d[sexo == 1], Mulheres = d[sexo == 2]), function(x) data.table(renda = sum(x$renda * x$peso) / sum(x$peso), pessoas = sum(x$peso))), idcol = "quem")
  perfil <- a[, .(superior = 100 * sum(peso * (instrucao == 7)) / sum(peso), horas = sum(peso * horas) / sum(peso), hora = exp(sum(peso * y) / sum(peso)), horamedia = sum(peso * renda) / sum(peso * horas * 365.25 / 84), pessoas = sum(peso) / 1e6), by = .(mulher, negro)][order(mulher, negro)]
  sempeso <- rbindlist(lapply(c("mulher", "negro"), function(g) data.table(grupo = g, "com peso" = pct(ajustar(a, g)$coef), "sem peso" = pct(ajustar(a, g, w = rep(1, nrow(a)))$coef))))
  list(passos = passos, decomposicao = decomp, estudo = estudo, estado = estado, quatro = quatro, media = media, perfil = perfil, sempeso = sempeso)
}

if (sys.nframe() == 0) {
  r <- principal()
  dir.create("saida", showWarnings = FALSE)
  for (k in names(r)) { x <- copy(r[[k]]); for (c in names(x)) if (is.double(x[[c]])) set(x, j = c, value = round(x[[c]], 4)); fwrite(x, file.path("saida", paste0(k, ".csv")), sep = ";") }
  print(r[c("passos", "decomposicao", "quatro", "media", "perfil", "sempeso")]); print(r$estudo[grupo == "mulher"]); print(r$estado[uf %in% c("RN", "SP", "AP")])
}
