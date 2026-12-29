raiz <- if (file.exists("analise.R")) "." else ".."
setwd(raiz)
source("analise.R")
a <- carregar()

test_that("as duas bases da PRF contam as mesmas mortes", {
  c <- fread("dados/conferencia.csv")
  expect_equal(nrow(c), 10)
  expect_equal(c$mortosacidente, c$mortospessoa)
})

test_that("nenhum acidente repetido e datas dentro do ano", {
  expect_equal(uniqueN(a$id), nrow(a))
  expect_true(all(year(a$dia) == a$ano))
})

test_that("os trechos guardam todas as mortes do treino", {
  t <- trechos(a)
  expect_equal(sum(t$mortos), a[ano %in% TREINO, sum(mortos)])
  expect_equal(anyDuplicated(t$trecho), 0L)
})

test_that("bayes fica entre o observado e o esperado, e conserva o total", {
  t <- bayes(trechos(a))$tabela
  expect_true(all(t$risco >= pmin(t$mortos, t$esperado) - 1e-9 & t$risco <= pmax(t$mortos, t$esperado) + 1e-9))
  expect_equal(t$risco, t$peso * t$esperado + (1 - t$peso) * t$mortos, tolerance = 1e-9)
  expect_lt(abs(sum(t$risco) / sum(t$mortos) - 1), 0.03)
})

test_that("o risco não enxerga o ano de teste", {
  antes <- bayes(trechos(a))$tabela[, .(trecho, risco)]
  b <- copy(a)[ano == 2026, `:=`(mortos = mortos * 7L + 3L, graves = 0L)]
  expect_equal(bayes(trechos(b))$tabela[, .(trecho, risco)], antes)
})
