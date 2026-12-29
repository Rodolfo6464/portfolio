# Junta os arquivos anuais da PRF, corrige os formatos que mudam de ano para ano e grava tabelas enxutas em dados/.
library(data.table)

numero <- function(x) as.numeric(gsub(",", ".", x, fixed = TRUE))

ler <- function(nome, ano) {
  zip <- sprintf("dados/bruto/%s%d.zip", nome, ano)
  pasta <- tempfile(); dir.create(pasta); on.exit(unlink(pasta, recursive = TRUE))
  t <- fread(unzip(zip, exdir = pasta)[1], encoding = "Latin-1", colClasses = "character", na.strings = c("", "NA", "(null)"))
  for (v in names(t)) set(t, j = v, value = enc2utf8(t[[v]]))
  t[, ano := as.integer(ano)]
  t
}

# a data vem como 11/06/2007, 2012-01-01 ou 10/06/16, conforme o ano
data_prf <- function(x) {
  fcase(grepl("^\\d{4}-", x), as.IDate(x, "%Y-%m-%d"),
        grepl("/\\d{4}$", x), as.IDate(x, "%d/%m/%Y"),
        grepl("/\\d{2}$", x), as.IDate(x, "%d/%m/%y"))
}

if (!interactive() && sys.nframe() == 0) {
  a <- rbindlist(lapply(2007:2026, \(ano) ler("acidentes", ano)), fill = TRUE)
  a <- unique(a)                       # algumas linhas de 2007 a 2016 vêm repetidas
  a[, `:=`(dia = data_prf(data_inversa), km = numero(km), br = as.integer(numero(br)), hora = as.integer(substr(horario, 1, 2)),
           latitude = numero(latitude), longitude = numero(longitude))]
  for (v in c("mortos", "feridos_graves", "feridos_leves")) set(a, j = v, value = as.integer(a[[v]]))
  serie <- a[, .(acidentes = .N, mortos = sum(mortos), graves = sum(feridos_graves)), by = .(ano, mes = month(dia))][order(ano, mes)]
  fwrite(serie, "dados/serie.csv", sep = ";", encoding = "UTF-8")

  b <- a[ano >= 2017 & !is.na(km) & !is.na(br) & br > 0,
         .(id, dia, ano, hora, uf, br, km, municipio, tipo = tipo_acidente, fase = fase_dia, pista = tipo_pista, urbano = uso_solo == "Sim",
           clima = condicao_metereologica, mortos, graves = feridos_graves, latitude, longitude)]
  saveRDS(b, "dados/acidentes.rds", compress = "xz")

  # segunda fonte: a base por pessoa, para conferir as mortes
  p <- rbindlist(lapply(2017:2026, \(ano) {
    t <- ler("pessoas", ano)
    unique(t[, .(id, pesid, id_veiculo, mortos = as.integer(mortos))])[, .(ano, pessoas = .N, mortos = sum(mortos, na.rm = TRUE))]
  }))
  c <- merge(a[ano >= 2017, .(acidentes = .N, mortos = sum(mortos)), by = ano], p, by = "ano", suffixes = c("acidente", "pessoa"))
  fwrite(c, "dados/conferencia.csv", sep = ";", encoding = "UTF-8")
  print(c)
}
