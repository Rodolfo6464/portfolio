# Rscript tests/rodar.R, a partir da pasta mesmotrabalho
library(testthat)
raiz <- getwd()
r <- as.data.frame(local({ local_edition(3); test_file(file.path(raiz, "tests/testrenda.R"), reporter = "summary") }))
quit(status = as.integer(any(r$failed > 0 | r$error)))
