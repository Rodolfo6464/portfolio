setwd(if (file.exists("analise.R")) "." else "..")
source("analise.R")
d <- carregar(); s <- surtos(d)

test_that("todos os municípios têm todas as semanas, sem repetição", {
  expect_equal(uniqueN(d$ibge), 167L)
  expect_true(all(d[, .N, by = ibge]$N == uniqueN(d$inicio)))
  expect_true(all(d[, all(diff(as.integer(inicio)) == 7L), by = ibge]$V1))
})

test_that("surto passa do limite e respeita 26 semanas de intervalo", {
  x <- d[s, on = .(ibge, inicio)]
  expect_true(all(x$inc >= LIMITE & x$c4 >= 10))
  expect_true(all(s[, if (.N > 1) min(diff(as.integer(inicio))) else 999L, by = ibge]$V1 > 26 * 7))
})

test_that("um alerta perfeito tira nota máxima e um apagado tira zero", {
  ideal <- rep(FALSE, nrow(d)); chave <- paste(d$ibge, d$inicio); ideal[chave %in% paste(s$ibge, s$inicio - 21L)] <- TRUE
  r <- avaliar(d, ideal, s, 2012, 2026)
  expect_equal(r$avisados, r$surtos); expect_equal(r$certos, r$episodios); expect_equal(r$antecedencia, 3)
  expect_equal(avaliar(d, rep(FALSE, nrow(d)), s, 2019, 2026)$avisados, 0L)
})

test_that("aviso no dia do surto ou depois não conta", {
  chave <- paste(d$ibge, d$inicio)
  expect_equal(avaliar(d, chave %in% paste(s$ibge, s$inicio), s, 2019, 2026)$avisados, 0L)
})

test_that("a calibração não enxerga dados depois de 2018", {
  b <- copy(d)[ano >= CORTE, `:=`(c4 = c4 * 9L, nivel = 4L)]
  expect_equal(calibrar(b), calibrar(d))
})

test_that("o histórico público é recalculado depois", {
  v <- d[ano <= 2025, as.numeric(min(as.Date(versao) - inicio)), by = ano]
  expect_true(all(v$V1 >= 350))
})
