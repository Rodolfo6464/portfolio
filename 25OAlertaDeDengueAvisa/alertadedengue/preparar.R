# Junta as respostas da API do InfoDengue (dados/bruto) em uma tabela por município e semana.
suppressMessages({library(data.table); library(jsonlite)})
arqs <- list.files("dados/bruto", "^24.*csv$", full.names = TRUE)
nomes <- fromJSON("dados/bruto/municipios.json")
ler <- function(a) {
  d <- fread(a, colClasses = "character")[, .(inicio = data_iniSE, semana = SE, casos, pop, nivel, receptivo, transmissao, versao = substr(versao_modelo, 1, 10))]
  d[, ibge := sub("\\.csv$", "", basename(a))]
}
d <- rbindlist(lapply(arqs, ler))
for (k in c("casos", "pop", "nivel", "receptivo", "transmissao")) d[, (k) := as.integer(as.numeric(get(k)))]
d <- unique(d, by = c("ibge", "inicio"))
d[, municipio := nomes$nome[match(as.integer(ibge), nomes$id)]]
setorder(d, ibge, inicio)
setcolorder(d, c("ibge", "municipio", "inicio", "semana"))
fwrite(d, "dados/alerta.csv.gz", sep = ";")
cat(nrow(d), "linhas,", uniqueN(d$ibge), "municípios, de", min(d$inicio), "a", max(d$inicio), "\n")
