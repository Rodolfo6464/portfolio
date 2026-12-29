# Mede se o nível de alerta do InfoDengue chega antes do surto e compara com regras simples.
suppressMessages(library(data.table))

ANTES <- 8L        # semanas de antecedência aceitas
CORTE <- 2019L     # regras ajustadas até 2018, medidas de 2019 em diante
LIMITE <- 300      # casos por 100 mil em 4 semanas (definição do projeto)
GRANDE <- 30000L   # habitantes

carregar <- function() {
  d <- fread(text = readLines(gzfile("dados/alerta.csv.gz"), encoding = "UTF-8"), sep = ";")
  d[, inicio := as.Date(inicio)]
  setorder(d, ibge, inicio)
  d[, c4 := frollsum(casos, 4, fill = 0), by = ibge]
  d[, inc := 1e5 * c4 / pop]
  d[, c4antes := shift(c4, 4, fill = 0), by = ibge]
  d[, ano := year(inicio)]
  d[]
}

# Surto: 4 semanas somam o limite por 100 mil habitantes e pelo menos 10 casos, depois de 26 semanas sem isso.
surtos <- function(d, limite = LIMITE) {
  x <- d[, .(ibge, inicio, i = seq_len(.N), alto = inc >= limite & c4 >= 10), by = .(g = ibge)]
  x[, recente := shift(frollsum(as.integer(alto), 26, fill = 0), 1, fill = 0), by = ibge]
  x[alto & recente == 0 & i > 26, .(ibge, inicio)]
}

# Episódio: a regra acende depois de 8 semanas apagada.
episodios <- function(d, acesa) {
  x <- d[, .(ibge, inicio, i = seq_len(.N)), by = .(g = ibge)][, a := as.integer(acesa)]
  x[, recente := shift(frollsum(a, ANTES, fill = 0), 1, fill = 0), by = ibge]
  x[a == 1L & recente == 0 & i > 26, .(ibge, inicio)]
}

avaliar <- function(d, acesa, s, de, ate, limite = LIMITE) {
  a <- d[acesa & TRUE, .(ibge, alerta = inicio)]
  s <- s[year(inicio) >= de & year(inicio) <= ate]
  # só conta aviso dado de 1 a 8 semanas antes
  j <- a[s, on = .(ibge), allow.cartesian = TRUE, nomatch = NULL][alerta < inicio & alerta >= inicio - 7L * ANTES]
  prim <- if (nrow(j)) j[, .(semanas = as.numeric(max(inicio - alerta)) / 7), by = .(ibge, inicio)] else data.table(semanas = numeric())
  e <- episodios(d, acesa)[year(inicio) >= de & year(inicio) <= ate]
  # episódio que já nasce dentro de um surto não é alarme falso nem aviso
  ativo <- d[, .(ibge, inicio, alto = inc >= limite & c4 >= 10)]
  e <- ativo[e, on = .(ibge, inicio)][alto == FALSE]
  k <- s[, .(ibge, surto = inicio)][e, on = .(ibge), allow.cartesian = TRUE][, .(certo = any(!is.na(surto) & surto > inicio & surto <= inicio + 7L * ANTES)), by = .(ibge, inicio)]
  x <- d[ano >= de & ano <= ate]
  list(surtos = nrow(s), avisados = nrow(prim), antecedencia = if (nrow(prim)) median(prim$semanas) else NA_real_, episodios = nrow(k), certos = sum(k$certo),
       semanas_acesas = 100 * mean(acesa[d$ano >= de & d$ano <= ate]))
}

regras <- function(d) list(
  "Amarelo ou mais" = d$nivel >= 2, "Laranja ou mais" = d$nivel >= 3, "Vermelho" = d$nivel >= 4,
  "Clima receptivo" = d$receptivo == 1, "Transmissão sustentada" = d$transmissao == 1)

# Regra simples: pelo menos n casos em 4 semanas e o dobro das 4 anteriores.
simples <- function(d, n) d$c4 >= n & d$c4 >= 2 * d$c4antes

linha <- function(grupo, nome, periodo, r) data.table(grupo = grupo, regra = nome, periodo = periodo, surtos = r$surtos, "avisados (%)" = 100 * r$avisados / r$surtos, "antecedencia (semanas)" = r$antecedencia,
  alarmes = r$episodios, "alarmes certos (%)" = 100 * r$certos / r$episodios, "semanas acesas (%)" = r$semanas_acesas)

# n que deixa a regra simples acesa, até 2018, na parte das semanas mais próxima do alerta amarelo
calibrar <- function(d) {
  v <- d$ano < CORTE; alvo <- mean(d$nivel[v] >= 2)
  which.min(abs(sapply(1:80, function(n) mean(simples(d, n)[v])) - alvo))
}

acertos <- function(d, acesa, s) {
  a <- d[acesa & TRUE, .(ibge, alerta = inicio)]; x <- s[year(inicio) >= CORTE]
  x[, ok := mapply(function(i, t) any(a$ibge == i & a$alerta < t & a$alerta >= t - 7L * ANTES), ibge, inicio)]
  x[, .(n = .N, ok = sum(ok)), by = ibge]
}

principal <- function() {
  tudo <- carregar(); fim <- max(tudo$ano); tam <- tudo[, .(p = max(pop)), by = ibge]
  grupos <- list("Até 30 mil habitantes" = tam[p < GRANDE]$ibge, "Mais de 30 mil habitantes" = tam[p >= GRANDE]$ibge)
  placar <- sens <- faixa <- calibre <- NULL
  set.seed(7)
  for (g in names(grupos)) {
    d <- tudo[ibge %in% grupos[[g]]]; s <- surtos(d); n <- calibrar(d)
    R <- c(regras(d), list("Regra simples" = simples(d, n)))
    calibre <- rbind(calibre, data.table(grupo = g, municipios = length(grupos[[g]]), casos = n))
    for (k in names(R)) placar <- rbind(placar, linha(g, k, "2011 a 2018", avaliar(d, R[[k]], s, 2011, CORTE - 1L)), linha(g, k, "2019 a 2026", avaliar(d, R[[k]], s, CORTE, fim)))
    for (L in c(100, 200, 300, 400, 500)) { sl <- surtos(d, L); for (k in c("Amarelo ou mais", "Regra simples")) sens <- rbind(sens, cbind(limite = L, linha(g, k, "2019 a 2026", avaliar(d, R[[k]], sl, CORTE, fim, L)))) }
    # incerteza: reamostra municípios inteiros
    pa <- acertos(d, R[["Amarelo ou mais"]], s); ps <- acertos(d, R[["Regra simples"]], s)
    q <- function(p, x) { z <- p[x, on = "ibge", nomatch = NULL, allow.cartesian = TRUE]; 100 * sum(z$ok) / sum(z$n) }
    b <- replicate(2000, { x <- data.table(ibge = sample(grupos[[g]], replace = TRUE)); c(q(pa, x), q(ps, x)) })
    faixa <- rbind(faixa, data.table(grupo = g, medida = c("Amarelo ou mais", "Regra simples", "Diferença"), baixo = c(quantile(b[1, ], .025), quantile(b[2, ], .025), quantile(b[2, ] - b[1, ], .025)), alto = c(quantile(b[1, ], .975), quantile(b[2, ], .975), quantile(b[2, ] - b[1, ], .975))))
  }
  porte <- rbindlist(lapply(c(20000L, 50000L, 100000L), function(p) rbindlist(lapply(c(TRUE, FALSE), function(maior) {
    d <- tudo[ibge %in% tam$ibge[(tam$p >= p) == maior]]; s <- surtos(d); R <- regras(d)
    rbindlist(lapply(c("Amarelo ou mais", "Transmissão sustentada"), function(k) linha(paste(if (maior) "Mais de" else "Até", p / 1000, "mil"), k, "2019 a 2026", avaliar(d, R[[k]], s, CORTE, fim)))) }))))
  verde <- tudo[transmissao == 1 & ano >= CORTE, .(semanas = .N, "verdes (%)" = 100 * mean(nivel == 1)), by = .(grupo = ifelse(ibge %in% grupos[[2]], names(grupos)[2], names(grupos)[1]))]
  s <- surtos(tudo)
  perfil <- rbindlist(lapply(names(grupos), function(g) rbindlist(lapply(-6:8, function(k) {
    z <- tudo[s[year(inicio) >= CORTE & ibge %in% grupos[[g]], .(ibge, inicio = inicio - 7L * k)], on = .(ibge, inicio), nomatch = NULL]
    data.table(grupo = g, "semanas antes" = k, "aceso (%)" = 100 * mean(z$nivel >= 2), "vermelho (%)" = 100 * mean(z$nivel == 4), surtos = nrow(z)) }))))
  anual <- tudo[, .(casos = sum(casos), pop = sum(pop[!duplicated(ibge)])), by = ano]
  anual[, surtos := sapply(ano, function(a) sum(year(s$inicio) == a))][, incidencia := 1e5 * casos / pop]
  versao <- tudo[, .("atraso mediano (dias)" = as.numeric(median(as.Date(versao) - inicio)), "menor atraso (dias)" = as.numeric(min(as.Date(versao) - inicio)), rodadas = uniqueN(versao)), by = ano]
  s <- tudo[, .(ibge, inicio, municipio, "casos em 4 semanas" = c4, "por 100 mil" = inc, "nivel na semana" = nivel)][s, on = .(ibge, inicio)]
  list(placar = placar, sensibilidade = sens, faixa = faixa, calibre = calibre, porte = porte, verde = verde, perfil = perfil, anual = anual, versao = versao, surtos = s, natal = tudo[ibge == 2408102 & ano >= 2019, .(inicio, casos, nivel)])
}

if (sys.nframe() == 0) {
  r <- principal()
  dir.create("saida", showWarnings = FALSE)
  for (k in names(r)) { x <- copy(r[[k]]); for (c in names(x)) if (is.double(x[[c]]) && !inherits(x[[c]], "Date")) set(x, j = c, value = round(x[[c]], 2)); fwrite(x, file.path("saida", paste0(k, ".csv")), sep = ";") }
  print(r$placar[periodo != "2011 a 2018"]); print(r$faixa); print(r$calibre)
}
