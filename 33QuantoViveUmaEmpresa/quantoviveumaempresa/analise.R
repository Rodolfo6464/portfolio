# Quanto tempo vive uma empresa do RN. Quem ainda está aberta entra como tempo incompleto, e não é jogada fora.
suppressMessages({library(data.table); library(survival)})
FIM <- as.IDate("2026-11-30")

carregar <- function() {
  d <- fread(text = readLines(gzfile("dados/empresas.csv.gz")), sep = ";", colClasses = c(situacao = "character", motivo = "character", divisao = "character", porte = "character", classe = "character"))
  setnames(d, c("data da situacao", "mei hoje"), c("quando", "meihoje"))
  d[, `:=`(abertura = as.IDate(abertura), quando = as.IDate(quando))]
  n <- as.integer(d$divisao)
  d[, setor := fcase(n %in% 45:47, "Comércio", n %in% 55:56, "Alimentação e hospedagem", n %in% 41:43, "Construção", n %in% 5:39, "Indústria", n %in% 49:53, "Transporte e entregas", n %in% c(95, 96), "Beleza e serviços pessoais", n %in% 85:88, "Educação e saúde", n %in% 58:82, "Serviços a empresas", default = "Outros")]
  d[, tipo := fcase(mei == 1, "MEI", porte == "01", "Microempresa", porte == "03", "Pequeno porte", default = "Demais")]
  # só empresas: natureza jurídica que começa com 2
  d[natureza %/% 1000 == 2]
}

# regra "baixa": fecha quando o CNPJ é baixado. Regra "ampla": conta também a inapta, na data em que virou inapta.
tempo <- function(d, regra = "baixa", ate = FIM) {
  d <- d[abertura <= ate]
  fechou <- d$situacao == "08" | (regra == "ampla" & d$situacao == "04")
  fechou <- fechou & d$quando <= ate
  d[, `:=`(fechou = fechou, meses = as.numeric(fifelse(fechou, quando, ate) - abertura) / 30.4375)]
  d[meses > 0]
}

km <- function(d, por = NULL, em = 12 * 1:10) {
  f <- if (is.null(por)) survfit(Surv(meses, fechou) ~ 1, d) else survfit(as.formula(paste("Surv(meses, fechou) ~", por)), d)
  s <- summary(f, times = em, extend = FALSE)
  data.table(grupo = if (is.null(por)) "todas" else sub(".*=", "", as.character(s$strata)), mes = s$time, viva = 100 * s$surv, baixo = 100 * s$lower, alto = 100 * s$upper)
}

mediana <- function(d, por) { t <- summary(survfit(as.formula(paste("Surv(meses, fechou) ~", por)), d))$table; data.table(grupo = sub(".*=", "", rownames(t)), empresas = t[, "records"], fechadas = t[, "events"], mediana = t[, "median"]) }

principal <- function() {
  d <- carregar(); a <- tempo(copy(d)); b <- tempo(copy(d), "ampla")
  curva <- rbind(km(a, "tipo", 0:120)[, regra := "baixa"], km(b, "tipo", 0:120)[, regra := "ampla"])
  med <- rbind(mediana(a, "tipo")[, regra := "baixa"], mediana(b, "tipo")[, regra := "ampla"])
  setor <- rbind(km(b[tipo == "MEI"], "setor", 12 * 1:5)[, tipo := "MEI"], km(b[tipo != "MEI"], "setor", 12 * 1:5)[, tipo := "Demais empresas"])
  b[, ano := year(abertura)]
  safra <- rbindlist(lapply(2015:2025, function(y) rbind(km(b[ano == y & tipo == "MEI"], NULL, 12)[, tipo := "MEI"], km(b[ano == y & tipo != "MEI"], NULL, 12)[, tipo := "Demais empresas"])[, ano := y]))
  b[, lugar := fifelse(municipio == 1761, "Natal", fifelse(municipio == 1759, "Mossoró", "Outras cidades"))]
  for (k in c("setor", "lugar", "tipo")) b[, (k) := relevel(factor(get(k)), c(setor = "Comércio", lugar = "Natal", tipo = "MEI")[[k]])]
  b[, fase := relevel(factor(fcase(abertura < "2020-03-01", "antes da pandemia", abertura < "2022-01-01", "na pandemia", default = "depois")), "antes da pandemia")]
  m <- coxph(Surv(meses, fechou) ~ tipo + setor + lugar + fase, b)
  ct <- summary(m); cox <- data.table(termo = rownames(ct$conf.int), razao = ct$conf.int[, 1], baixo = ct$conf.int[, 3], alto = ct$conf.int[, 4])
  # o erro comum: olhar só quem já fechou
  erro <- b[, .("idade média das que fecharam (meses)" = mean(meses[fechou]), "parte que fechou (%)" = 100 * mean(fechou)), by = .(tipo = fifelse(tipo == "MEI", "MEI", "Demais empresas"))]
  # mesmo recorte do Sebrae: abertas de 2021 a 2025, situação em 31/12/2025, porte de hoje, sem as inaptas
  fim <- as.IDate("2025-12-31"); x <- copy(d)[abertura >= "2021-01-01" & abertura <= fim & !divisao %in% c("84", "94", "99")]
  viva5 <- function(z, regra) { s <- tempo(copy(z), regra, fim); data.table(empresas = nrow(z), viva = 100 * summary(survfit(Surv(meses, fechou) ~ 1, s), times = 59.9)$surv) }
  semInapta <- x$situacao %in% c("02", "08") | (x$situacao == "04" & x$quando > fim)
  sebrae <- rbind(
    cbind(conta = "Só a baixa conta como fechamento", viva5(x[mei == 1], "baixa")),
    cbind(conta = "Tirando as inaptas da conta", viva5(x[mei == 1 & semInapta], "baixa")),
    cbind(conta = "Recorte do Sebrae refeito aqui", viva5(x[meihoje == 1 & semInapta], "baixa")),
    data.table(conta = "Sebrae, publicado", empresas = 152330, viva = 43.6),
    cbind(conta = "Inapta também conta como fechada", viva5(x[mei == 1], "ampla")))
  # baixa em massa de 2018 (motivo 67): quanto ela pesa no resultado de 10 anos
  massa <- rbind(cbind(caso = "com a baixa em massa", km(b[tipo == "MEI"], NULL, c(60, 120))), cbind(caso = "sem as empresas da baixa em massa", km(b[tipo == "MEI" & !(motivo == "67")], NULL, c(60, 120))))
  situ <- d[, .(empresas = .N), by = .(tipo, situacao)][order(tipo, situacao)]
  list(curva = curva, mediana = med, setor = setor, safra = safra, cox = cox, erro = erro, sebrae = sebrae, massa = massa, situacao = situ)
}

if (sys.nframe() == 0) {
  r <- principal()
  dir.create("saida", showWarnings = FALSE)
  for (k in names(r)) { x <- copy(r[[k]]); for (c in names(x)) if (is.double(x[[c]])) set(x, j = c, value = round(x[[c]], 4)); fwrite(x, file.path("saida", paste0(k, ".csv")), sep = ";") }
  print(r[-1]); print(r$curva[mes %in% c(12, 24, 36, 60, 120)])
}
