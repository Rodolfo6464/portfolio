# Monta a página AbraAqui.html com os números de saida/.
suppressPackageStartupMessages({library(data.table); library(jsonlite)})
VINHO <- "#7A1F2B"; ROSA <- "#C98A93"; CINZA <- "#B8C2CC"
br <- function(x, c = 1) formatC(x, format = "f", digits = c, big.mark = ".", decimal.mark = ",")
ler <- function(n) fread(sprintf("saida/%s.csv", n), sep = ";", encoding = "UTF-8")
titulo <- function(x) { x <- tools::toTitleCase(tolower(x)); gsub(" (De|Do|Da|Dos|Das|E) ", " \\L\\1 ", x, perl = TRUE) }
u <- unbox

dados <- function() {
  anos <- ler("anos"); t <- ler("trechos"); v <- ler("varios"); cap <- ler("captura"); g <- ler("gravidade"); ef <- ler("efeito"); ti <- ler("tipos"); s <- ler("resumo")
  t[, onde := sprintf("BR %03d, km %d a %d, %s", br, inicio, inicio + 10, uf)]
  t[, cidade := titulo(municipio)]
  top <- t[1:100]; to <- t[uf == "RN"][1:10]
  u26 <- v[ano == 2026]; acu <- function(cr, n) cap[criterio == cr & trechos == n]
  onibus <- t[order(-(mortos - esperado) / esperado)][mortos > 30][1]
  razao <- function(f) g[fator == f, chance]
  pf <- ti[tipo == "Colisão frontal"]; tot <- sum(ti$mortos)
  nomes <- c(simplesTRUE = "Pista simples", noiteTRUE = "Noite", madrugadaTRUE = "Entre 0h e 6h", ruralTRUE = "Fora da área urbana", fimTRUE = "Fim de semana", chuvaTRUE = "Chuva ou garoa",
             "tipo2Atropelamento de pedestre" = "Atropelamento de pedestre", "tipo2Colisão frontal" = "Colisão frontal")
  gg <- g[fator %in% names(nomes)][order(-chance)]
  pontos <- t[longitude %between% c(-74, -34) & latitude %between% c(-34, 5.5)]
  dica <- \(x) sprintf("<b>%s</b>%s<br>risco estimado: %s mortes em 3 anos<br>mortes de 2023 a 2025: %d<br>mortes em 2026, até novembro: %d<br>acidentes de 2023 a 2025: %s", x$onde, x$cidade, br(x$risco), x$mortos, x$mortosteste, br(x$acidentes, 0))
  graf <- list(
    list(tipo = u("mapa"), titulo = u(sprintf("Os 100 trechos de maior risco têm %s%% das mortes de 2026 em %s%% da malha com acidentes", br(acu("Bayes empírico", 100)$parte, 0), br(100 * 100 / nrow(t)))),
         sub = u("Cada ponto cinza é um trecho de 10 km com acidentes desde 2017. Em vinho, os 100 de maior risco estimado; o tamanho acompanha o risco."),
         limites = c(-74, -34, -34, 5.5), fundo = unname(as.matrix(pontos[, .(round(longitude, 2), round(latitude, 2))])),
         destaque = top[, .(lon = longitude, lat = latitude, r = round(2 + sqrt(risco), 1), cor = VINHO, dica = dica(top))]),
    list(tipo = u("colunas"), titulo = u("Os 100 piores trechos sempre \"melhoram\" no ano seguinte, mesmo quando o país piora"),
         sub = u("Queda das mortes nos 100 trechos com mais mortes nos três anos anteriores, frente à média deles. Parte do que os colocou na lista era azar."),
         rotulos = v$ano, max = u(35), grade = c(0, 10, 20, 30), fmt = list(suf = u("%")), series = list(list(cor = u(VINHO), v = -v$`variacao dos 100 piores`)),
         dicas = sprintf("<b>%d</b>100 piores: %s%%<br>país: %s%s%%", v$ano, br(v$`variacao dos 100 piores`), ifelse(v$`variacao do pais` > 0, "+", ""), br(v$`variacao do pais`))),
    list(tipo = u("colunas"), titulo = u(sprintf("Corrigir o azar aponta melhor os trechos nos %d anos testados", nrow(v))),
         sub = u("Mortes do ano seguinte nos 100 trechos escolhidos por cada critério, só com dados dos três anos anteriores. 2026 vai até novembro."),
         legenda = list(c("mais mortes no passado", CINZA), c("risco corrigido (bayes)", VINHO)), rotulos = v$ano, max = u(650), grade = c(0, 200, 400, 600), fmt = list(c = u(0)),
         series = list(list(cor = u(CINZA), v = v$`mais mortes`), list(cor = u(VINHO), v = v$bayes)),
         dicas = sprintf("<b>%d</b>pelo total de mortes: %d<br>pelo risco corrigido: %d<br>pelo total de acidentes: %d<br>no país: %s", v$ano, v$`mais mortes`, v$bayes, v$`mais acidentes`, br(v$total, 0))),
    list(tipo = u("barras"), titulo = u("Colisão frontal e atropelamento são, de longe, o que mais mata"),
         sub = u("Quantas vezes a chance de haver morte aumenta em um acidente, mantendo o resto igual. Para colisão frontal e atropelamento, a comparação é com a colisão traseira. A linha é 1, sem efeito."),
         linhas = lapply(seq_len(nrow(gg)), \(i) list(rotulo = u(nomes[[gg$fator[i]]]), valor = u(paste0(br(gg$chance[i]), "x")), v = u(gg$chance[i]), ref = u(1), cor = u(if (gg$chance[i] > 5) VINHO else if (gg$chance[i] > 1) ROSA else CINZA),
           dica = u(sprintf("<b>%s</b>%s vezes a chance<br>intervalo de 95%%: %s a %s", nomes[[gg$fator[i]]], br(gg$chance[i], 2), br(gg$baixo[i], 2), br(gg$alto[i], 2)))))),
    list(tipo = u("tabela"), titulo = u(sprintf("No Rio Grande do Norte, o maior risco está na BR %d, em %s", to$br[1], to$cidade[1])),
         sub = u("Dez trechos de maior risco estimado no estado."), cab = c("Trecho", "Município", "Mortes 2023 a 2025", "Risco estimado", "Mortes 2026"),
         linhas = unname(as.matrix(to[, .(sprintf("BR %03d, km %d a %d", br, inicio, inicio + 10), cidade, mortos, br(risco), mortosteste)]))))
  # o data.table enxerga a coluna br antes da função br; a tabela do RN é remontada fora dele
  graf[[5]]$linhas <- unname(cbind(sprintf("BR %03d, km %d a %d", to$br, to$inicio, to$inicio + 10), to$cidade, to$mortos, br(to$risco), to$mortosteste))
  list(
    titulo = u("Onde a estrada mata"),
    resumo = u(sprintf("Quais trechos de rodovia federal têm mais risco de morte, separando perigo de azar. Usa os acidentes da PRF de 2007 a novembro de 2026, com teste em sete anos seguidos.")),
    kpis = list(c(br(anos[ano == 2025, mortos], 0), "mortes em rodovias federais em 2025"), c(paste0(br(100 * pf$mortos / tot, 0), "%"), sprintf("das mortes desde 2023 são em colisão frontal, só %s%% dos acidentes", br(100 * pf$acidentes / sum(ti$acidentes), 0))),
                c(paste0(br(-mean(v$`variacao dos 100 piores`), 0), "%"), "é quanto os 100 piores trechos caem sozinhos, em média, no ano seguinte"), c(sprintf("%d de %d", sum(v$bayes > v$`mais mortes`), nrow(v)), "anos em que o risco corrigido apontou melhor que contar mortes")),
    graficos = graf,
    perguntas = list(
      c("O que é separar perigo de azar?", sprintf("Um trecho pode liderar a lista por causa de um único desastre. %s, em %s, teve %d mortes em apenas %d acidentes de 2023 a 2025, e %d em 2026. O método puxa cada trecho para a média dos trechos parecidos: quanto menos informação, mais forte o puxão.", onibus$onde, onibus$cidade, onibus$mortos, onibus$acidentes, onibus$mortosteste)),
      c("Por que isso importa?", sprintf("Quem põe um radar nos 100 piores trechos e compara o antes com o depois vê queda de %s%% em média, mesmo que o radar não faça nada. Sem corrigir, o resultado do investimento é exagerado.", br(-mean(v$`variacao dos 100 piores`), 0))),
      c("O ganho é grande?", sprintf("Para escolher trechos, é pequeno e constante: em 2026, %d mortes nos 100 trechos apontados, contra %d pela contagem simples. Para prever quantas mortes haverá, é maior: o erro quadrático cai %s%%.", u26$bayes, u26$`mais mortes`, br(100 * (1 - u26$`erro bayes` / u26$`erro contagem`), 0))),
      c("Pista simples causa mortes?", sprintf("Este projeto mostra associação, não causa. Mantendo tipo de acidente, horário e local iguais, a chance de morte é %s vezes a de outras pistas, o que combina com ultrapassagem em sentido contrário.", br(razao("simplesTRUE"), 2))),
      c("Por que a chuva aparece com menos risco?", "É a chance de morte depois que o acidente aconteceu. Uma explicação possível é a velocidade menor, mas a base não traz a velocidade."),
      c("Quais são os limites?", "Sem o volume de tráfego por trecho, o risco é de mortes no trecho, não por veículo. A PRF conta mortes no local. O total de acidentes caiu depois de 2014 também porque mudou o registro de casos sem vítimas, por isso comparo mortes e não acidentes. Só entram rodovias federais.")),
    passos = list(
      c("Unificar 20 arquivos", "A PRF muda formato de data, separador decimal e colunas ao longo dos anos. Linhas repetidas até 2016 foram retiradas."),
      c("Dividir a malha em trechos de 10 km", sprintf("%s trechos com algum acidente desde 2017, inclusive os que não tiveram mortes.", br(nrow(t), 0))),
      c("Estimar o risco", "Regressão binomial negativa com acidentes, feridos graves, colisões frontais, tipo de pista e área urbana, combinada com as mortes de cada trecho por bayes empírico."),
      c("Testar no ano seguinte", "De 2020 a 2026, o modelo usa três anos e é cobrado no quarto, contra duas regras simples."),
      c("Explicar a gravidade", sprintf("Regressão logística com %s acidentes de 2019 a 2025 e erro padrão agrupado por rodovia e estado.", br(s[item == "acidentes na logistica", valor], 0)))),
    conferencia = list(
      c("Mortes na base por acidente e na base por pessoa", "iguais nos dez anos conferidos, de 2017 a 2026"),
      c("Binomial negativa e bayes refeitos em Python", "mesmo parâmetro de dispersão (4,19) e mesmas mortes capturadas em 2026"),
      c("Logística refeita em Python", "mesmas razões de chance e intervalos até a terceira casa"),
      c("Teste sem ver o futuro", "um teste altera o ano de avaliação e confirma que o risco estimado não muda")),
    arquivos = list(c("relatorio.html", "Relatório com código e resultados", "Navegador"), c("relatorio.Rmd", "Fonte do relatório", "RStudio"), c("preparar.R, analise.R", "Limpeza e modelos", "R"), c("baixar.R", "Baixa os arquivos da PRF (155 MB)", "R"),
                    c("dados/", "Acidentes de 2017 a 2026, já limpos", "R"), c("saida/", "Resultados, com o risco de cada trecho", "Excel"), c("tests/", "Testes", "testthat")),
    rodar = u("Na pasta ondeaestradamata, no R: <code>install.packages(c(\"data.table\", \"MASS\", \"ggplot2\", \"jsonlite\", \"rmarkdown\", \"testthat\"))</code>. Depois <code>Rscript analise.R</code> e <code>Rscript gerarpagina.R</code>; os dados limpos já vêm na pasta. Para refazer do zero: <code>Rscript baixar.R</code> e <code>Rscript preparar.R</code>. <code>Rscript tests/rodar.R</code> roda os testes."),
    fonte = u('Fonte: Polícia Rodoviária Federal, <a href="https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf">dados abertos de acidentes</a>, com dados até 30 de novembro de 2026.'))
}

montar <- function(s) {
  html <- paste(readLines("pagina.html", encoding = "UTF-8", warn = FALSE), collapse = "\n")
  for (x in list(c("{{TITULO}}", s$titulo), c("{{RESUMO}}", s$resumo), c("{{DADOS}}", toJSON(s, digits = 6)))) {
    p <- strsplit(html, x[1], fixed = TRUE)[[1]]
    html <- paste(p, collapse = x[2])
  }
  enc2utf8(html)
}

if (!interactive() && sys.nframe() == 0) writeLines(montar(dados()), "../AbraAqui.html", useBytes = TRUE)
