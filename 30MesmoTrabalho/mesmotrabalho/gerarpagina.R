# Monta a página AbraAqui.html com os números de saida/.
suppressPackageStartupMessages({library(data.table); library(jsonlite)})
VINHO <- "#7A1F2B"; ROSA <- "#C98A93"; CINZA <- "#B8C2CC"; u <- unbox
br <- function(x, c = 1) formatC(x, format = "f", digits = c, big.mark = ".", decimal.mark = ",")
ler <- function(n) fread(sprintf("saida/%s.csv", n), sep = ";", encoding = "UTF-8")

dados <- function() {
  ps <- ler("passos"); de <- ler("decomposicao"); es <- ler("estudo"); uf <- ler("estado"); q <- ler("quatro"); me <- ler("media"); pf <- ler("perfil"); cv <- ler("cvmedias"); sp <- ler("sempeso")
  v <- function(g, p) ps[grupo == g & passo == p, diferenca]
  pct <- function(x) 100 * (exp(x) - 1)
  P <- function(g) ps[grupo == g]
  nomes <- c("sem ajuste", "idade, estudo e cor", "estado e zona", "tipo de vínculo", "setor", "ocupação"); nn <- nomes; nn[2] <- "idade, estudo e sexo"
  serie <- function(g, rot) lapply(1:6, \(i) list(rotulo = u(if (i == 1) "Sem ajuste" else paste("e mais", rot[i])), valor = u(paste0(br(-P(g)$diferenca[i], 0), "%")), v = u(-P(g)$diferenca[i]), cor = u(if (i == 6) VINHO else CINZA), dica = u(sprintf("<b>%s</b>%s%% a menos por hora<br>margem: de %s%% a %s%%", if (i == 1) "Sem ajuste" else paste("Mantendo iguais também:", rot[i]), br(-P(g)$diferenca[i]), br(-P(g)$alto[i]), br(-P(g)$baixo[i])))))
  E <- es[grupo == "mulher" & instrucao != "Sem instrução"]; eb <- E[tipo == "sem ajuste"]; ea <- E[tipo == "ajustada"]
  U <- uf[grupo == "mulher"][order(ajustada.diferenca)]; Us <- rbind(U[1:4], U[uf == "RN"], U[24:27])[!duplicated(uf)]; brq <- function(x) br(-x, 0)
  mes <- 100 * (1 - me[quem == "Mulheres", renda] / me[quem == "Homens", renda])
  mf <- pf[mulher == 1]; hm <- pf[mulher == 0]; sup <- function(x) sum(x$superior * x$pessoas) / sum(x$pessoas); hs <- function(x) sum(x$horas * x$pessoas) / sum(x$pessoas)
  graf <- list(
    list(tipo = u("barras"), titulo = u(sprintf("Entre pessoas parecidas, a mulher ganha %s%% menos por hora; a conta simples mostra só %s%%", br(-v("mulher", "mais ocupação"), 0), br(-v("mulher", "sem ajuste"), 0))), sub = u("Quanto a mulher ganha a menos que o homem por hora, mantendo iguais cada vez mais características."), linhas = serie("mulher", nomes)),
    list(tipo = u("barras"), titulo = u(sprintf("Entre negros e brancos, a diferença cai de %s%% para %s%% ao comparar pessoas parecidas", br(-v("negro", "sem ajuste"), 0), br(-v("negro", "mais ocupação"), 0))), sub = u("Quanto pretos e pardos ganham a menos que brancos por hora, com os mesmos passos."), linhas = serie("negro", nn)),
    list(tipo = u("barras"), titulo = u("Sem ajuste, a diferença parece maior quanto maior o estudo; entre pessoas parecidas, fica entre 13% e 16% em todos os níveis"), sub = u("Quanto a mulher ganha a menos por hora que o homem com o mesmo estudo. Sem instrução ficou fora do gráfico: são poucos casos e a margem é larga."), legenda = list(c("só o mesmo estudo", CINZA), c("tudo igual", VINHO)),
         linhas = lapply(seq_len(nrow(eb)), \(i) list(rotulo = u(eb$instrucao[i]), valor = u(sprintf("%s%% e %s%%", brq(eb$diferenca[i]), brq(ea$diferenca[i]))), barras = list(list(v = u(-eb$diferenca[i]), cor = u(CINZA)), list(v = u(-ea$diferenca[i]), cor = u(VINHO))), dica = u(sprintf("<b>%s</b>só o mesmo estudo: %s%%<br>tudo igual: %s%% (de %s%% a %s%%)", eb$instrucao[i], br(-eb$diferenca[i]), br(-ea$diferenca[i]), br(-ea$alto[i]), br(-ea$baixo[i])))))),
    list(tipo = u("tabela"), titulo = u(sprintf("A mulher negra ganha %s%% menos por hora que o homem branco, e %s%% menos entre pessoas parecidas", br(-q[quem == "mulher negra", bruta.diferenca], 0), br(-q[quem == "mulher negra", ajustada.diferenca], 0))), sub = u("Diferença para o homem branco. Entre parênteses, a margem de erro de 95%."), cab = c("Grupo", "Sem ajuste", "Pessoas parecidas"),
         linhas = unname(t(sapply(seq_len(nrow(q)), \(i) c(paste0(toupper(substr(q$quem[i], 1, 1)), substring(q$quem[i], 2)), sprintf("%s%% (%s a %s)", br(-q$bruta.diferenca[i]), br(-q$bruta.alto[i]), br(-q$bruta.baixo[i])), sprintf("%s%% (%s a %s)", br(-q$ajustada.diferenca[i]), br(-q$ajustada.alto[i]), br(-q$ajustada.baixo[i]))))))),
    list(tipo = u("barras"), titulo = u(sprintf("No Rio Grande do Norte, a mulher ganha %s%% menos entre pessoas parecidas", brq(U[uf == "RN", ajustada.diferenca]))), sub = u("Diferença por hora entre pessoas parecidas, por estado: quatro maiores, RN e quatro menores. Com poucas entrevistas por estado, a margem é larga; veja ao passar o mouse."),
         linhas = lapply(seq_len(nrow(Us)), \(i) list(rotulo = u(Us$uf[i]), valor = u(paste0(brq(Us$ajustada.diferenca[i]), "%")), v = u(max(0, -Us$ajustada.diferenca[i])), cor = u(if (Us$uf[i] == "RN") VINHO else CINZA), dica = u(sprintf("<b>%s</b>pessoas parecidas: %s%%<br>margem: de %s%% a %s%%<br>sem ajuste: %s%%", Us$uf[i], br(-Us$ajustada.diferenca[i]), br(-Us$ajustada.alto[i]), br(-Us$ajustada.baixo[i]), br(-Us$sem.diferenca[i]))))))
  )
  rp <- ler("replicas")
  list(titulo = u("Quem ganha menos pelo mesmo trabalho"),
    resumo = u("Quanto da diferença de renda entre homens e mulheres, e entre brancos e negros, some ao comparar pessoas parecidas. Usa os microdados da PNAD Contínua do terceiro trimestre de 2026."),
    kpis = list(c(paste0(br(-v("mulher", "mais ocupação"), 0), "%"), "é o que a mulher ganha a menos por hora entre pessoas parecidas"), c(paste0(br(-v("negro", "mais ocupação"), 0), "%"), "é a mesma conta para pretos e pardos contra brancos"), c(paste0(br(mes, 0), "%"), "é a diferença na renda do mês entre homens e mulheres, que também inclui horas"), c("221 mil", "trabalhadores de 18 a 64 anos na amostra")),
    graficos = graf,
    perguntas = list(
      c("Por que comparar pessoas parecidas aumentou a diferença das mulheres?", sprintf("Porque elas estudam mais: %s%% têm superior completo, contra %s%% dos homens. Só pelo estudo, deveriam ganhar mais. A conta simples esconde isso.", br(sup(mf), 0), br(sup(hm), 0))),
      c("O que é \"parecidas\"?", "Mesma idade, estudo, cor, estado, zona, tipo de vínculo, setor e ocupação, entre mais de 400 ocupações do IBGE."),
      c("O que sobra é discriminação?", "Não dá para afirmar. O que sobra pode ser discriminação, mas também coisas que a pesquisa não mede, como anos na empresa ou interrupção de carreira. Por outro lado, chegar menos a uma ocupação que paga bem também pode ser efeito de discriminação, e aqui isso conta como explicado."),
      c("O que explica a diferença entre negros e brancos?", sprintf("Principalmente ocupação, estudo e o lugar onde moram. Cada um responde por %s%%, %s%% e %s%% da diferença. O que nada disso explica é %s%%.", br(100 * de[grupo == "negro" & parte == "ocupação", log] / de[grupo == "negro" & parte == "diferença bruta", log], 0), br(100 * de[grupo == "negro" & parte == "idade e estudo", log] / de[grupo == "negro" & parte == "diferença bruta", log], 0), br(100 * de[grupo == "negro" & parte == "lugar", log] / de[grupo == "negro" & parte == "diferença bruta", log], 0), br(100 * de[grupo == "negro" & parte == "não explicado", log] / de[grupo == "negro" & parte == "diferença bruta", log], 0))),
      c("Que erro comum o projeto evita?", sprintf("Ignorar o peso da amostra. O IBGE entrevista mais gente em estados pequenos. Sem o peso, a diferença das mulheres apareceria como %s%%, e não %s%%.", br(-sp[grupo == "mulher", `sem peso`]), br(-sp[grupo == "mulher", `com peso`]))),
      c("Por que por hora?", sprintf("As mulheres trabalham em média %s horas pagas por semana, e os homens, %s. No mês, a diferença é de %s%%, e parte dela é tempo.", br(hs(mf), 0), br(hs(hm), 0), br(mes, 0))),
      c("Quais são os limites?", "A renda é a que a pessoa declara. Quem não tem renda do trabalho fica fora. Amarelos e indígenas ficaram fora por serem poucos na amostra. As médias são geométricas, que pesam menos os salários muito altos.")),
    passos = list(
      c("Ler os microdados", "533 mil pessoas em arquivo de largura fixa; 238 mil com renda do trabalho."), c("Conferir com o IBGE", "Antes de qualquer modelo, a média tem de bater com a publicada."), c("Comparar em seis passos", "Regressão ponderada do logaritmo da renda por hora, com uma característica a mais por vez."),
      c("Separar as causas", "Decomposição de Gelbach, prima da Oaxaca-Blinder, que não muda com a ordem dos passos."), c("Medir a margem de erro", "Respeita o sorteio por conjuntos de domicílios, e não trata cada pessoa como independente.")),
    conferencia = list(
      c("Renda média contra o publicado", sprintf("R$ %s, R$ %s dos homens e R$ %s das mulheres, iguais à tabela 5436", br(me$renda[1], 0), br(me$renda[2], 0), br(me$renda[3], 0))),
      c("Margem de erro da média", sprintf("coeficiente de variação de %s%%, %s%% e %s%%, igual ao publicado", br(cv$cv[1]), br(cv$cv[2]), br(cv$cv[3]))),
      c("Margem do modelo com os pesos replicados do IBGE", sprintf("%s pontos contra %s para as mulheres, no modelo completo", br(100 * rp[grupo == "mulher" & conta == "ajustada", `erro das replicas`], 2), br(100 * rp[grupo == "mulher" & conta == "ajustada", `erro da amostra`], 2))),
      c("Regressão refeita com outros dois pacotes", "survey, em dois estados: mesmo coeficiente e margem; fixest, na base toda: mesmo coeficiente"), c("Decomposição", "as partes somam a diferença total")),
    arquivos = list(c("analise.R", "Modelos, decomposição e margens", "R"), c("preparar.R, baixar.R", "Buscam e leem os microdados", "R"), c("conferir.R", "Margem com os 200 pesos replicados", "R"), c("dados/trabalhadores.csv.gz", "238 mil trabalhadores, sem identificação", "R"), c("saida/", "Resultados", "Excel"), c("tests/", "Testes", "testthat")),
    rodar = u("Na pasta mesmotrabalho, no R: <code>install.packages(c(\"data.table\", \"jsonlite\", \"testthat\", \"survey\", \"fixest\"))</code>. Depois <code>Rscript analise.R</code> (um minuto) e <code>Rscript gerarpagina.R</code>. <code>Rscript tests/rodar.R</code> roda os testes."),
    fonte = u('Fonte: IBGE, <a href="https://ftp.ibge.gov.br/Trabalho_e_Rendimento/Pesquisa_Nacional_por_Amostra_de_Domicilios_continua/Trimestral/Microdados/">microdados da PNAD Contínua</a>, 3º trimestre de 2026, e <a href="https://sidra.ibge.gov.br/tabela/5436">tabela 5436</a>.'))
}

montar <- function(s) {
  html <- paste(readLines("pagina.html", encoding = "UTF-8", warn = FALSE), collapse = "\n")
  for (x in list(c("{{TITULO}}", s$titulo), c("{{RESUMO}}", s$resumo), c("{{DADOS}}", toJSON(s, digits = 6)))) html <- paste(strsplit(html, x[1], fixed = TRUE)[[1]], collapse = x[2])
  enc2utf8(html)
}

if (!interactive() && sys.nframe() == 0) writeLines(montar(dados()), "../AbraAqui.html", useBytes = TRUE)
