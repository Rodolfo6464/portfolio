setwd(if (file.exists("analise.R")) "." else "..")
source("analise.R")
d <- carregar(); a <- amostra(d)

test_that("médias iguais às publicadas pelo IBGE", {
  v <- jsonlite::fromJSON("dados/publicado.json", simplifyVector = FALSE)[[1]]$resultados
  pub <- sapply(v, \(r) as.numeric(r$series[[1]]$serie[[1]]))
  m <- \(x) sum(x$renda * x$peso) / sum(x$peso)
  expect_equal(round(c(m(d), m(d[sexo == 1]), m(d[sexo == 2]))), pub)
})

test_that("coeficiente de variação das médias igual ao publicado", {
  v <- jsonlite::fromJSON("dados/publicado.json", simplifyVector = FALSE)[[2]]$resultados
  expect_equal(round(fread("saida/cvmedias.csv")$cv, 1), sapply(v, \(r) as.numeric(r$series[[1]]$serie[[1]])))
})

test_that("a decomposição soma a diferença total", {
  for (g in c("mulher", "negro")) { x <- decompor(a, g, setdiff(c("mulher", "negro"), g)); expect_equal(x$log[1], sum(x$log[-1]), tolerance = 1e-8) }
})

test_that("coeficiente e margem iguais aos do pacote survey", {
  skip_if_not_installed("survey")
  x <- droplevels(a[uf %in% c(24, 25)])
  options(survey.lonely.psu = "certainty")
  des <- survey::svydesign(ids = ~upa, strata = ~estrato, weights = ~peso, data = x, nest = TRUE)
  s <- summary(survey::svyglm(y ~ mulher + idade + idade2 + instrucao + negro, des))$coefficients["mulher", 1:2]
  m <- ajustar(x, "mulher", c("idade", "idade2", "instrucao", "negro"))
  expect_equal(m$coef, s[[1]], tolerance = 1e-8); expect_equal(m$ep, s[[2]], tolerance = 1e-3)
})

test_that("ocupação como efeito fixo é igual a colocar uma variável por ocupação", {
  x <- droplevels(a[uf == 14]); m <- ajustar(x, "mulher", c("idade", "instrucao", "ocupacao"))
  expect_equal(m$coef, unname(coef(lm(y ~ mulher + idade + instrucao + factor(ocupacao), x, weights = peso))["mulher"]), tolerance = 1e-8)
})

test_that("diferença plantada é encontrada", {
  x <- copy(a[uf == 24]); set.seed(1); x[, y := 2 - 0.2 * mulher + 0.02 * idade + rnorm(.N, 0, 0.1)]
  expect_lt(abs(ajustar(x, "mulher", c("idade", "idade2"))$coef + 0.2), 0.01)
})
