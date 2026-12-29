# Trechos de 10 km: risco estimado por bayes empírico, teste em 2026 e o que torna um acidente mortal.
suppressPackageStartupMessages({library(data.table); library(MASS)})

TREINO <- 2023:2025   # anos usados para estimar o risco
TESTE <- 2026         # janeiro a novembro, nunca visto pelo modelo

carregar <- function() {
  a <- readRDS("dados/acidentes.rds")
  a[, `:=`(trecho = paste(uf, br, floor(km / 10)), noite = fase %in% c("Plena Noite", "Plena noite"))]
  a[]
}

# Uma linha por trecho com algum acidente entre 2017 e a véspera do teste, inclusive os que não tiveram mortes no treino.
trechos <- function(a, treino = TREINO, teste = TESTE) {
  base <- a[ano < min(teste), .(uf = uf[1], br = br[1], inicio = floor(km[1] / 10) * 10, municipio = names(sort(-table(municipio)))[1],
                latitude = median(latitude, na.rm = TRUE), longitude = median(longitude, na.rm = TRUE)), by = trecho]
  passado <- a[ano %in% treino, .(acidentes = .N, mortos = sum(mortos), graves = sum(graves), simples = mean(pista == "Simples"),
                                  urbano = mean(urbano), noite = mean(noite), frontal = sum(tipo == "Colisão frontal", na.rm = TRUE)), by = trecho]
  futuro <- a[ano %in% teste, .(mortosteste = sum(mortos), acidentesteste = .N), by = trecho]
  t <- merge(merge(base, passado, by = "trecho", all.x = TRUE), futuro, by = "trecho", all.x = TRUE)
  for (v in c("acidentes", "mortos", "graves", "frontal", "mortosteste", "acidentesteste")) t[is.na(get(v)), (v) := 0]
  for (v in c("simples", "urbano", "noite")) t[is.na(get(v)), (v) := mean(t[[v]], na.rm = TRUE)]
  setorder(t, uf, br, inicio)
  t[]
}

# Binomial negativa dá a média esperada de um trecho parecido; a estimativa final pondera essa média e o que foi observado.
bayes <- function(t) {
  m <- glm.nb(mortos ~ log1p(acidentes) + log1p(graves) + log1p(frontal) + simples + urbano, data = t, control = glm.control(maxit = 100))
  mu <- fitted(m)
  t[, `:=`(esperado = mu, peso = m$theta / (m$theta + mu), risco = (mortos + m$theta) / (1 + m$theta / mu))]
  list(tabela = t[], modelo = m)
}

# Quantas mortes de 2026 estão nos n trechos apontados por cada critério?
captura <- function(t, total, tamanhos = c(50, 100, 200, 300, 500)) {
  crit <- list("Mais acidentes" = t$acidentes, "Mais mortes" = t$mortos + t$graves / 1e6, "Bayes empírico" = t$risco)
  rbindlist(lapply(names(crit), \(n) {
    o <- order(-crit[[n]], t$trecho)
    data.table(criterio = n, trechos = tamanhos, mortos = sapply(tamanhos, \(k) sum(t$mortosteste[o[1:k]])))
  }))[, parte := 100 * mortos / total][]
}

# O mesmo teste em vários anos: treina com os três anteriores e confere o seguinte.
varios <- function(a, anos = 2020:2026) {
  rbindlist(lapply(anos, \(ano_teste) {
    t <- bayes(trechos(a, (ano_teste - 3):(ano_teste - 1), ano_teste))$tabela
    meses <- a[ano == ano_teste, uniqueN(month(dia))]
    k <- meses / 36
    total <- a[ano == ano_teste, sum(mortos)]
    x <- captura(t, total, 100)
    o <- order(-t$mortos, -t$graves, t$trecho)[1:100]; b <- order(-t$risco, t$trecho)[1:100]
    data.table(ano = ano_teste, "mais acidentes" = x$mortos[1], "mais mortes" = x$mortos[2], bayes = x$mortos[3], total = total,
               "variacao dos 100 piores" = 100 * (sum(t$mortosteste[o]) / (sum(t$mortos[o]) * k) - 1),
               "variacao prevista por bayes" = 100 * (sum(t$mortosteste[b]) / (sum(t$risco[b]) * k) - 1),
               "variacao do pais" = 100 * (total / (a[ano %in% (ano_teste - 3):(ano_teste - 1), sum(mortos)] * k) - 1),
               "erro contagem" = mean((t$mortos * k - t$mortosteste)^2), "erro bayes" = mean((t$risco * k - t$mortosteste)^2))
  }))
}

# O erro de prever 2026: contagem simples contra bayes, na escala de 11 meses
erro <- function(t, meses = 11, anos = 3) {
  k <- meses / (12 * anos)
  data.table(criterio = c("Contagem simples", "Bayes empírico"),
             "erro quadratico" = c(mean((t$mortos * k - t$mortosteste)^2), mean((t$risco * k - t$mortosteste)^2)),
             "erro nos 100 piores (previsto menos real)" = c({o <- order(-t$mortos, -t$graves, t$trecho)[1:100]; sum(t$mortos[o] * k - t$mortosteste[o])},
                                                             {o <- order(-t$risco, t$trecho)[1:100]; sum(t$risco[o] * k - t$mortosteste[o])}))
}

# Logística: chance de um acidente ter morte. Erro padrão agrupado por rodovia e estado, porque acidentes vizinhos se parecem.
gravidade <- function(a) {
  d <- a[ano %in% 2019:2025 & !is.na(tipo) & !is.na(fase) & !is.na(pista)]
  d[, tipo2 := fcase(tipo == "Colisão frontal", "Colisão frontal", tipo == "Atropelamento de Pedestre", "Atropelamento de pedestre",
                     grepl("transversal", tipo), "Colisão transversal", grepl("traseira", tipo), "Colisão traseira",
                     grepl("Saída de leito", tipo), "Saída da pista", default = "Outros")]
  d[, `:=`(tipo2 = relevel(factor(tipo2), "Colisão traseira"), simples = pista == "Simples", madrugada = hora %in% 0:5,
           fim = as.POSIXlt(dia)$wday %in% c(0, 6), chuva = clima %in% c("Chuva", "Garoa/Chuvisco"), rural = !urbano, morte = as.integer(mortos > 0),
           grupo = paste(uf, br))]
  m <- glm(morte ~ simples + noite + madrugada + rural + fim + chuva + tipo2 + factor(ano), data = d, family = binomial)
  X <- model.matrix(m); u <- X * (d$morte - fitted(m))
  meio <- crossprod(rowsum(u, d$grupo)); pao <- vcov(m)
  g <- uniqueN(d$grupo)
  ep <- sqrt(diag(pao %*% meio %*% pao) * g / (g - 1))
  r <- data.table(fator = names(coef(m)), chance = exp(coef(m)), baixo = exp(coef(m) - 1.96 * ep), alto = exp(coef(m) + 1.96 * ep))
  # diferença média de probabilidade, mais fácil de ler que razão de chances
  ligado <- \(v, x) { e <- copy(d); e[, (v) := x]; mean(predict(m, e, type = "response")) }
  efeito <- data.table(fator = c("simples", "noite", "rural"))
  efeito[, `:=`(sem = sapply(fator, ligado, FALSE), com = sapply(fator, ligado, TRUE))]
  list(tabela = r[!grepl("Intercept|ano", fator)], efeito = efeito, n = nrow(d), mortes = sum(d$morte))
}

executar <- function() {
  a <- carregar()
  b <- bayes(trechos(a)); t <- b$tabela
  s <- fread("dados/serie.csv")
  anos <- s[, .(acidentes = sum(acidentes), mortos = sum(mortos), graves = sum(graves), meses = .N), by = ano]
  tipos <- a[ano %in% 2023:2026 & !is.na(tipo), .(acidentes = .N, mortos = sum(mortos)), by = tipo][, letalidade := 100 * mortos / acidentes][order(-mortos)]
  g <- gravidade(a)
  list(anos = anos, trechos = t[order(-risco, trecho)], captura = captura(t, a[ano %in% TESTE, sum(mortos)]), varios = varios(a), erro = erro(t), tipos = tipos, gravidade = g$tabela, efeito = g$efeito,
       resumo = data.table(item = c("trechos", "mortes no treino", "mortes em 2026", "theta", "acidentes na logistica", "acidentes com morte na logistica"),
                           valor = c(nrow(t), sum(t$mortos), a[ano %in% TESTE, sum(mortos)], b$modelo$theta, g$n, g$mortes)))
}

if (!interactive() && sys.nframe() == 0) {
  r <- executar()
  dir.create("saida", showWarnings = FALSE)
  for (n in names(r)) fwrite(r[[n]], sprintf("saida/%s.csv", n), sep = ";", encoding = "UTF-8")
  for (n in setdiff(names(r), "trechos")) { cat("\n", n, "\n"); print(r[[n]]) }
  print(head(r$trechos[, .(uf, br, inicio, municipio, acidentes, mortos, esperado, risco, mortosteste)], 15))
  print(head(r$trechos[uf == "RN", .(br, inicio, municipio, acidentes, mortos, risco, mortosteste)], 12))
}
