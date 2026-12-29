# Refaz a margem de erro com os 200 pesos replicados do IBGE e a regressão com o pacote fixest.
# Precisa de dados/bruto/replicas.rds, feito por preparar.R.
source("analise.R")
suppressMessages(library(fixest)); setFixest_notes(FALSE)
W <- readRDS("dados/bruto/replicas.rds")
d <- carregar(); a <- amostra(d)
cv <- function(x, w0, W) { t0 <- sum(x * w0) / sum(w0); 100 * sqrt(mean((colSums(x * W) / colSums(W) - t0)^2)) / t0 }
medias <- rbindlist(lapply(list(Total = d$linha, Homens = d[sexo == 1, linha], Mulheres = d[sexo == 2, linha]), function(i) data.table(cv = cv(d$renda[i], d$peso[i], W[i, ]))), idcol = "quem")
Wa <- W[a$linha, ]; rm(W); invisible(gc())
um <- function(g, completa) {
  iguais <- if (completa) c(unlist(BLOCOS), setdiff(c("mulher", "negro"), g))
  f <- if (completa) as.formula(sprintf("y ~ %s + idade + idade2 + %s | instrucao + lugar + posicao + atividade + ocupacao", g, setdiff(c("mulher", "negro"), g))) else as.formula(paste("y ~", g))
  reg <- function(p) { set(a, j = "pesorodada", value = p); coef(feols(f, a[pesorodada > 0], weights = ~pesorodada))[[g]] }
  b <- ajustar(a, g, iguais); b0 <- reg(a$peso); r <- vapply(1:200, function(k) reg(Wa[, k]), 0)
  data.table(grupo = g, conta = if (completa) "ajustada" else "sem ajuste", coef = b$coef, "coef no fixest" = b0, "erro da amostra" = b$ep, "erro das replicas" = sqrt(mean((r - b0)^2)))
}
r <- rbindlist(list(um("mulher", FALSE), um("mulher", TRUE), um("negro", FALSE), um("negro", TRUE)))
fwrite(medias[, cv := round(cv, 3)], "saida/cvmedias.csv", sep = ";"); for (k in names(r)[3:6]) r[, (k) := round(get(k), 5)]; fwrite(r, "saida/replicas.csv", sep = ";")
print(medias); print(r)
