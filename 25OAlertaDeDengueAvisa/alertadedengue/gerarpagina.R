# Monta a página AbraAqui.html com os números de saida/.
suppressPackageStartupMessages({library(data.table); library(jsonlite)})
VINHO <- "#7A1F2B"; ROSA <- "#C98A93"; CINZA <- "#B8C2CC"; u <- unbox
br <- function(x, c = 1) formatC(x, format = "f", digits = c, big.mark = ".", decimal.mark = ",")
ler <- function(n) fread(sprintf("saida/%s.csv", n), sep = ";", encoding = "UTF-8")
MESES <- c("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")

dados <- function() {
  p <- ler("placar")[periodo == "2019 a 2026"]; velho <- ler("placar")[periodo == "2011 a 2018"]; an <- ler("anual"); pf <- ler("perfil"); fx <- ler("faixa"); vd <- ler("verde"); cal <- ler("calibre"); na <- ler("natal")[inicio >= "2021-12-26" & inicio <= "2022-12-31"]
  G <- c("Mais de 30 mil habitantes", "Até 30 mil habitantes"); ordem <- c("Transmissão sustentada", "Regra simples", "Amarelo ou mais", "Laranja ou mais", "Vermelho", "Clima receptivo")
  x <- function(g, r, t = p) as.list(t[grupo == g & regra == r])
  barras <- function(g) { t <- p[grupo == g][match(ordem, regra)]
    lapply(seq_len(nrow(t)), \(i) list(rotulo = u(t$regra[i]), valor = u(paste0(br(t$`avisados (%)`[i], 0), "%")), v = u(t$`avisados (%)`[i]), cor = u(if (t$regra[i] == "Amarelo ou mais") VINHO else if (t$regra[i] == "Transmissão sustentada") ROSA else CINZA),
      dica = u(sprintf("<b>%s</b>avisou %s%% de %d surtos<br>antecedência mediana: %s semanas<br>de cada 100 alarmes, %s certos<br>acesa em %s%% das semanas", t$regra[i], br(t$`avisados (%)`[i]), t$surtos[i], br(t$`antecedencia (semanas)`[i]), br(t$`alarmes certos (%)`[i], 0), br(t$`semanas acesas (%)`[i]))))) }
  gA <- x(G[1], "Amarelo ou mais"); pA <- x(G[2], "Amarelo ou mais"); gT <- x(G[1], "Transmissão sustentada"); pT <- x(G[2], "Transmissão sustentada"); gS <- x(G[1], "Regra simples")
  k <- pf[grupo == G[1]][order(-`semanas antes`)]; k2 <- pf[grupo == G[2]][order(-`semanas antes`)]
  rot <- ifelse(k$`semanas antes` > 0, paste0(k$`semanas antes`, " antes"), ifelse(k$`semanas antes` == 0, "surto", paste0(-k$`semanas antes`, " depois")))
  cores <- c("#B8C2CC", "#C98A93", "#A84A57", "#7A1F2B")
  d <- as.Date(na$inicio)
  vt <- sum(vd$semanas * vd$`verdes (%)`) / sum(vd$semanas)
  graf <- list(
    list(tipo = u("barras"), titulo = u(sprintf("Nas cidades maiores, o alerta amarelo chega antes em %s%% dos surtos", br(gA$`avisados (%)`, 0))), sub = u(sprintf("Surtos avisados de 1 a 8 semanas antes, de 2019 a 2026. São %d surtos em %d municípios com mais de 30 mil habitantes.", gA$surtos, cal$municipios[2])), linhas = barras(G[1])),
    list(tipo = u("barras"), titulo = u(sprintf("Nas cidades pequenas, só em %s%%", br(pA$`avisados (%)`, 0))), sub = u(sprintf("Mesma conta para %d surtos em %d municípios com até 30 mil habitantes.", pA$surtos, cal$municipios[1])), linhas = barras(G[2])),
    list(tipo = u("linhas"), titulo = u("Na cidade grande a cor muda perto do surto; na pequena, segue verde na maioria dos surtos"), sub = u("Parte dos surtos com alerta amarelo ou acima, por semana em relação ao começo do surto."), legenda = list(c("mais de 30 mil habitantes", VINHO), c("até 30 mil habitantes", CINZA)),
         rotulos = rot, ymin = u(0), ymax = u(100), passo = u(25), fmt = list(suf = u("%")), series = list(list(cor = u(VINHO), v = k$`aceso (%)`), list(cor = u(CINZA), v = k2$`aceso (%)`)),
         dicas = sprintf("<b>%s</b>maiores: %s%%<br>pequenas: %s%%", ifelse(k$`semanas antes` == 0, "semana do surto", paste(abs(k$`semanas antes`), "semanas", ifelse(k$`semanas antes` > 0, "antes", "depois"))), br(k$`aceso (%)`, 0), br(k2$`aceso (%)`, 0))),
    list(tipo = u("colunas"), titulo = u("Natal em 2022: a cor mudou em março, cinco semanas antes de passar de mil casos por semana"), sub = u("Casos de dengue por semana. A cor é a do nível de alerta."), legenda = list(c("verde", cores[1]), c("amarelo", cores[2]), c("laranja", cores[3]), c("vermelho", cores[4])),
         rotulos = ifelse(seq_along(d) %% 6 == 2, paste0(MESES[month(d)]), ""), max = u(1500), grade = c(0, 500, 1000, 1500), fmt = list(c = u(0)), series = list(list(cor = u(CINZA), cores = cores[na$nivel], v = na$casos)),
         dicas = sprintf("<b>semana de %s</b>casos: %s<br>nível: %s", format(d, "%d/%m/%Y"), br(na$casos, 0), c("verde", "amarelo", "laranja", "vermelho")[na$nivel])),
    list(tipo = u("tabela"), titulo = u("O resultado é parecido nos dois períodos"), sub = u("Surtos avisados e, entre parênteses, quantos de cada 100 alarmes estavam certos."), cab = c("Sinal", "Maiores, 2011 a 2018", "Maiores, 2019 a 2026", "Pequenas, 2011 a 2018", "Pequenas, 2019 a 2026"),
         linhas = unname(t(sapply(ordem[1:4], \(r) c(r, sapply(list(x(G[1], r, velho), x(G[1], r), x(G[2], r, velho), x(G[2], r)), \(z) sprintf("%s%% (%s)", br(z$`avisados (%)`, 0), br(z$`alarmes certos (%)`, 0)))))))))
  dif <- fx[grupo == G[1] & medida == "Diferença"]
  list(titulo = u("O alerta de dengue avisa antes?"),
    resumo = u("Teste do InfoDengue, sistema da Fiocruz e da FGV, nos 167 municípios do Rio Grande do Norte. Quantos surtos ele avisou, com que antecedência e com quantos alarmes falsos."),
    kpis = list(c(paste0(br(gA$`avisados (%)`, 0), "%"), "dos surtos avisados pelo amarelo em cidades com mais de 30 mil habitantes"), c(paste0(br(pA$`avisados (%)`, 0), "%"), "nas cidades menores, onde estão nove em cada dez surtos"),
                c(paste0(br(pT$`avisados (%)`, 0), "%"), "nas menores, usando só o sinal de transmissão, que o sistema já calcula"), c(paste0(br(vt, 0), "%"), "das semanas com esse sinal ligado ficaram verdes")),
    graficos = graf,
    perguntas = list(
      c("O que conta como surto?", "Quando os casos de quatro semanas passam de 300 por 100 mil habitantes, com pelo menos dez casos, depois de seis meses sem isso. É uma definição minha, não oficial. Testei de 100 a 500: o alerta sempre avisa muito mais nas cidades maiores."),
      c("O gestor viu esse mesmo alerta na época?", "Não dá para saber. O histórico público é recalculado por cerca de um ano, com os casos que chegaram depois. Este teste é o melhor cenário para o alerta. Na semana real, com dados incompletos, o aviso tende a ser pior."),
      c("Qual é o achado principal?", sprintf("O InfoDengue calcula um sinal de transmissão sustentada, que olha se os casos estão crescendo. Ele avisa %s%% dos surtos das cidades pequenas, contra %s%% do amarelo, e acerta mais por alarme (%s contra %s em cada 100). Mas a cor final fica verde na maioria dessas semanas.", br(pT$`avisados (%)`, 0), br(pA$`avisados (%)`, 0), br(pT$`alarmes certos (%)`, 0), br(pA$`alarmes certos (%)`, 0))),
      c("Então é só trocar a cor pelo sinal?", sprintf("Nas cidades maiores há um custo: o sinal avisa %s%%, mas só %s em cada 100 alarmes dão certo, contra %s do amarelo. É uma troca entre avisar mais e alarmar menos.", br(gT$`avisados (%)`, 0), br(gT$`alarmes certos (%)`, 0), br(gA$`alarmes certos (%)`, 0))),
      c("Uma regra simples faria melhor?", sprintf("Usei \"pelo menos n casos em quatro semanas e o dobro das quatro anteriores\", com n ajustado só até 2018. Nas maiores ela avisa %s%%, contra %s%%, mas com mais alarmes falsos. São só %d surtos, e a diferença pode ser acaso: vai de %s a %s pontos.", br(gS$`avisados (%)`, 0), br(gA$`avisados (%)`, 0), gA$surtos, br(dif$baixo, 0), br(dif$alto, 0))),
      c("O sistema é ruim?", "Não. Ele cobre o país toda semana, e o amarelo também serve para avisar que o clima favorece o mosquito, não só surtos. O teste mostra onde a cor funciona sozinha e onde vale olhar o sinal de transmissão junto."),
      c("Quais são os limites?", "Casos notificados, não confirmados. Só o Rio Grande do Norte. Em cidade pequena, poucos casos já passam do limite, o que torna qualquer aviso mais difícil.")),
    passos = list(
      c("Baixar o histórico", "148 mil linhas da API: 167 municípios, 885 semanas, de 2010 a dezembro de 2026."), c("Descobrir o que o dado é", "A data da versão mostrou que o passado é recalculado. Isso mudou a pergunta do projeto."),
      c("Definir surto sem usar o alerta", "Só casos e população, para o sistema não ser juiz de si mesmo."), c("Medir dos dois lados", "Quantos surtos foram avisados e quantos alarmes estavam certos."),
      c("Comparar com regras simples", "Ajustadas até 2018 e medidas de 2019 em diante.")),
    conferencia = list(c("Placar refeito em Python", "mesmos surtos, avisos e alarmes"), c("Definição de surto de 100 a 500 casos por 100 mil", "a diferença entre cidades maiores e menores se mantém"), c("Corte de 20, 50 e 100 mil habitantes", "a conclusão é a mesma"), c("Incerteza", "2.000 sorteios de municípios inteiros")),
    arquivos = list(c("analise.R", "Surtos, avisos, regras e incerteza", "R"), c("preparar.R, baixar.R", "Buscam na API e juntam os municípios", "R"), c("dados/alerta.csv.gz", "Histórico por município e semana", "R"), c("saida/", "Placares e lista de surtos", "Excel"), c("tests/", "Testes em R e conferência em Python", "testthat")),
    rodar = u("Na pasta alertadedengue, no R: <code>install.packages(c(\"data.table\", \"jsonlite\", \"testthat\"))</code>. Depois <code>Rscript analise.R</code> e <code>Rscript gerarpagina.R</code>. <code>Rscript tests/rodar.R</code> roda os testes."),
    fonte = u('Fonte: <a href="https://info.dengue.mat.br/services/api">InfoDengue</a>, Fiocruz e FGV, consulta em 29 de dezembro de 2026. Níveis explicados na <a href="https://info.dengue.mat.br/informacoes/">página do sistema</a>.'))
}

montar <- function(s) {
  html <- paste(readLines("pagina.html", encoding = "UTF-8", warn = FALSE), collapse = "\n")
  for (x in list(c("{{TITULO}}", s$titulo), c("{{RESUMO}}", s$resumo), c("{{DADOS}}", toJSON(s, digits = 6)))) html <- paste(strsplit(html, x[1], fixed = TRUE)[[1]], collapse = x[2])
  enc2utf8(html)
}

if (!interactive() && sys.nframe() == 0) writeLines(montar(dados()), "../AbraAqui.html", useBytes = TRUE)
