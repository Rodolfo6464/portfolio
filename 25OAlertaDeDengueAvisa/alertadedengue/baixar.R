# Baixa da API do InfoDengue o histórico dos 167 municípios do RN para dados/bruto.
library(jsonlite)
dir.create("dados/bruto", recursive = TRUE, showWarnings = FALSE)
m <- "dados/bruto/municipios.json"
if (!file.exists(m)) download.file("https://servicodados.ibge.gov.br/api/v1/localidades/estados/24/municipios", m, mode = "wb")
for (i in fromJSON(m)$id) if (i %/% 100000 == 24) {
  a <- sprintf("dados/bruto/%d.csv", i)
  if (!file.exists(a)) { download.file(sprintf("https://info.dengue.mat.br/api/alertcity?geocode=%d&disease=dengue&format=csv&ew_start=1&ew_end=53&ey_start=2010&ey_end=2026", i), a, mode = "wb", quiet = TRUE); Sys.sleep(1) }
}
