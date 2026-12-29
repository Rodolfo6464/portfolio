setwd(if (file.exists("analise.R")) "." else "..")
source("analise.R")
d <- carregar()

test_that("a base não traz nome nem CNPJ e tem uma linha por empresa", {
  expect_setequal(names(d), c("id", "abertura", "situacao", "quando", "motivo", "divisao", "classe", "municipio", "natureza", "porte", "mei", "meihoje", "setor", "tipo"))
  expect_false(anyDuplicated(d$id) > 0); expect_true(all(d$quando >= d$abertura | is.na(d$quando)) || mean(d$quando < d$abertura, na.rm = TRUE) < 0.001)
})

test_that("curva pequena igual à conta feita no papel", {
  # quatro empresas: fecham aos 2 e 6 meses; uma aberta há 4; outra aberta há 8. No papel: 3/4, depois 3/4 x 1/2
  x <- data.table(meses = c(2, 4, 6, 8), fechou = c(TRUE, FALSE, TRUE, FALSE))
  expect_equal(km(x, NULL, c(3, 7))$viva, c(75, 37.5))
})

test_that("vida plantada é encontrada mesmo com a maioria ainda aberta", {
  set.seed(1); n <- 40000; vida <- rexp(n, log(2) / 60); visto <- runif(n, 0, 72)
  x <- data.table(meses = pmin(vida, visto), fechou = vida <= visto, tipo = c("a", "b"))
  expect_gt(mean(!x$fechou), 0.6); expect_equal(mediana(x, "tipo")$mediana, c(60, 60), tolerance = 0.05)
  expect_lt(mean(x[fechou == TRUE]$meses), 35)
})

test_that("contar a inapta só pode baixar a curva", {
  r <- fread("saida/curva.csv"); w <- dcast(r, grupo + mes ~ regra, value.var = "viva"); expect_true(all(w$ampla <= w$baixa + 0.001))
})

test_that("a curva nunca sobe e começa em 100%", {
  r <- fread("saida/curva.csv"); expect_true(all(r[mes == 0]$viva == 100)); expect_true(all(r[, diff(viva), by = .(grupo, regra)]$V1 <= 0))
})

test_that("recorte do Sebrae chega perto do publicado", {
  s <- fread("saida/sebrae.csv"); a <- s[conta == "Recorte do Sebrae refeito aqui"]; b <- s[conta == "Sebrae, publicado"]
  expect_lt(abs(a$viva - b$viva), 1.5); expect_lt(abs(a$empresas / b$empresas - 1), 0.01)
})
