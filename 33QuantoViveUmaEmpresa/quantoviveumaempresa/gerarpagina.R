# Monta a página AbraAqui.html com os números de saida/.
suppressPackageStartupMessages({library(data.table); library(jsonlite)})
VINHO <- "#7A1F2B"; ROSA <- "#C98A93"; CINZA <- "#B8C2CC"; u <- unbox
br <- function(x, c = 1) formatC(x, format = "f", digits = c, big.mark = ".", decimal.mark = ",")
ler <- function(n) fread(sprintf("saida/%s.csv", n), sep = ";", encoding = "UTF-8")


dados <- function() {
  cu <- ler("curva"); md <- ler("mediana"); st <- ler("setor"); sf <- ler("safra"); er <- ler("erro"); sb <- ler("sebrae"); ms <- ler("massa"); si <- ler("situacao")
  p <- function(t, m, r = "ampla") cu[grupo == t & mes == m & regra == r, viva]
  meses <- seq(0, 120, 6); rot <- ifelse(meses == 12, "1 ano", ifelse(meses == 0, "abertura", paste(sub("\\.", ",", meses / 12), "anos"))); rot[2] <- "6 meses"
  medM <- md[grupo == "MEI" & regra == "ampla", mediana]; medE <- md[grupo == "Microempresa" & regra == "ampla", mediana]
  a5 <- st[tipo == "MEI" & mes == 60 & grupo != "Outros"][order(-viva)]; f <- function(t, y) 100 - sf[tipo == t & ano == y, viva]
  erM <- er[tipo == "MEI", 2][[1]]; total <- si[, sum(empresas)]
  graf <- list(
    list(tipo = u("linhas"), titulo = u(sprintf("Metade dos MEIs do RN fecha em cerca de %s anos; nas microempresas, leva o dobro: %s", br(medM / 12), br(medE / 12))), sub = u("Parte das empresas ainda aberta conforme o tempo desde a abertura. Conta como fechada a baixada e a declarada inapta."),
      legenda = list(c("MEI", VINHO), c("microempresa", ROSA), c("pequeno porte", CINZA)), rotulos = rot, ymin = u(0), ymax = u(100), passo = u(25), fmt = list(c = u(0), suf = u("%")),
      series = lapply(list(c("MEI", VINHO), c("Microempresa", ROSA), c("Pequeno porte", CINZA)), \(k) list(cor = u(k[2]), v = cu[grupo == k[1] & regra == "ampla" & mes %in% meses][order(mes), viva])),
      dicas = sapply(meses, \(m) sprintf("<b>%s</b>MEI: %s%%<br>microempresa: %s%%<br>pequeno porte: %s%%", rot[m / 6 + 1], br(p("MEI", m)), br(p("Microempresa", m)), br(p("Pequeno porte", m))))),
    list(tipo = u("barras"), titulo = u(sprintf("Com os mesmos dados, a sobrevivência do MEI em 5 anos vai de %s%% a %s%%, conforme o que se chama de fechar", br(max(sb$viva), 0), br(min(sb$viva), 0))), sub = u("MEIs do RN abertos de 2021 a 2025, vistos em 31/12/2025: parte ainda aberta aos 5 anos."),
      linhas = lapply(seq_len(nrow(sb)), \(i) list(rotulo = u(sb$conta[i]), valor = u(paste0(br(sb$viva[i]), "%")), v = u(sb$viva[i]), cor = u(if (sb$conta[i] == "Sebrae, publicado") ROSA else if (i == 5) VINHO else CINZA), dica = u(sprintf("<b>%s</b>%s%% aos 5 anos<br>%s empresas", sb$conta[i], br(sb$viva[i]), br(sb$empresas[i], 0)))))),
    list(tipo = u("linhas"), titulo = u(sprintf("O fechamento no primeiro ano quase dobrou: de %s%% dos MEIs abertos em 2019 para %s%% dos abertos em 2025", br(f("MEI", 2019), 0), br(f("MEI", 2025), 0))), sub = u("Parte que fecha antes de completar um ano, por ano de abertura."), legenda = list(c("MEI", VINHO), c("demais empresas", ROSA)),
      rotulos = as.character(2015:2025), ymin = u(0), ymax = u(30), passo = u(10), fmt = list(c = u(0), suf = u("%")),
      series = lapply(list(c("MEI", VINHO), c("Demais empresas", ROSA)), \(k) list(cor = u(k[2]), v = 100 - sf[tipo == k[1]][order(ano), viva])),
      dicas = sapply(2015:2025, \(y) sprintf("<b>Abertas em %d</b>MEI: %s%%<br>demais empresas: %s%%", y, br(f("MEI", y)), br(f("Demais empresas", y))))),
    list(tipo = u("barras"), titulo = u(sprintf("%s é o setor em que o MEI mais dura; %s, o que menos dura", a5$grupo[1], tolower(a5$grupo[nrow(a5)]))), sub = u("Parte dos MEIs ainda aberta aos 5 anos, por setor."),
      linhas = lapply(seq_len(nrow(a5)), \(i) list(rotulo = u(a5$grupo[i]), valor = u(paste0(br(a5$viva[i], 0), "%")), v = u(a5$viva[i]), cor = u(if (i %in% c(1, nrow(a5))) VINHO else CINZA), dica = u(sprintf("<b>%s</b>%s%% aos 5 anos<br>margem: de %s%% a %s%%<br>demais empresas do setor: %s%%", a5$grupo[i], br(a5$viva[i]), br(a5$baixo[i]), br(a5$alto[i]), br(st[tipo != "MEI" & mes == 60 & grupo == a5$grupo[i], viva])))))))
  list(titulo = u("Quanto tempo vive uma empresa"),
    resumo = u("Quanto tempo as empresas abertas no Rio Grande do Norte desde 2015 continuam de pé, contando também as que ainda estão abertas. Usa o cadastro de CNPJ da Receita Federal."),
    kpis = list(c(paste0(br(medM / 12), " anos"), "é o tempo em que metade dos MEIs já fechou"), c(paste0(br(p("MEI", 60), 0), "%"), "dos MEIs seguem abertos aos 5 anos"), c(paste0(br(p("Microempresa", 60), 0), "%"), "das microempresas seguem abertas aos 5 anos"), c(paste(br(total / 1000, 0), "mil"), "empresas do RN abertas desde 2015")),
    graficos = graf,
    perguntas = list(
      c("Por que não tirar a média de quem fechou?", sprintf("Porque ela só olha quem já morreu. Os MEIs que fecharam duraram em média %s anos, mas %s%% ainda estão abertos e ficariam de fora. A análise de sobrevivência usa também o tempo de quem está aberto.", br(erM / 12), br(100 - er[tipo == "MEI", 3][[1]], 0))),
      c("O que é inapta?", "É a empresa que passou anos sem entregar declaração e a Receita marcou. Muitas pararam de funcionar sem dar baixa. A data é a da marcação, então a parada real foi antes, e a queda da curva depois do segundo ano aparece com atraso."),
      c("Por que a conta não é igual à do Sebrae?", "O estudo do Sebrae usa só empresas ativas ou baixadas e o porte de hoje. Refeito assim, o resultado fica a menos de um ponto do publicado, 44,5% contra 43,6%. Aqui entram as inaptas, e o MEI é quem nasceu MEI, mesmo que depois tenha crescido."),
      c("Por que mais gente fecha no primeiro ano?", "O cadastro não diz. Pode ser negócio que não deu certo, emprego com carteira que apareceu ou MEI aberto só para um contrato. O dado mostra a mudança, não a causa."),
      c("Fechar é fracassar?", "Não necessariamente. Quem fecha pode ter arrumado emprego, mudado de ramo ou aberto outro CNPJ."),
      c("E a baixa em massa de 2018?", sprintf("A Receita baixou milhares de MEIs de uma vez. Sem eles, a sobrevivência em 5 anos passa de %s%% para %s%%: não muda a conclusão.", br(ms$viva[1]), br(ms$viva[3]))),
      c("Quais são os limites?", "Vale para o CNPJ, não para a loja: há empresa aberta no papel que não funciona. O porte é o de hoje, menos o do MEI. O cadastro é uma foto de dezembro de 2026, com o estado atual de cada empresa.")),
    passos = list(c("Separar o RN", "501 mil matrizes abertas desde 2015, tiradas de 75 milhões de estabelecimentos. Ficam 466 mil sem associações, igrejas, condomínios e órgãos públicos."), c("Tirar a identificação", "Sem nome e sem CNPJ; só um número de ordem."), c("Definir o fechamento", "Duas regras: só a baixa, ou a baixa e a inapta."), c("Estimar a curva", "Kaplan-Meier, que aproveita o tempo de quem ainda está aberto."), c("Comparar com o publicado", "O recorte do Sebrae refeito com os mesmos dados.")),
    conferencia = list(
      c("Contra o Sebrae", sprintf("%s%% contra %s%% publicados, com %s contra %s empresas", br(sb$viva[3]), br(sb$viva[4]), br(sb$empresas[3], 0), br(sb$empresas[4], 0))),
      c("Curvas refeitas em Python, sem pacote", "960 pontos, todos iguais até a terceira casa"), c("Vida plantada em dados simulados", "mediana de 60 meses recuperada com mais de 60% ainda abertas"), c("Conta feita no papel", "quatro empresas, mesmo resultado")),
    arquivos = list(c("analise.R", "Curvas, medianas e comparações", "R"), c("conferir.py", "Refaz as curvas em outra linguagem", "Python"), c("preparar.py", "Recorta o cadastro da Receita", "Python"), c("dados/empresas.csv.gz", "501 mil empresas, sem identificação", "R"), c("saida/", "Resultados", "Excel"), c("tests/", "Testes", "testthat")),
    rodar = u("Na pasta quantoviveumaempresa, no R: <code>install.packages(c(\"data.table\", \"jsonlite\", \"testthat\", \"survival\"))</code>. Depois <code>Rscript analise.R</code> (15 segundos) e <code>Rscript gerarpagina.R</code>. <code>Rscript tests/rodar.R</code> roda os testes."),
    fonte = u('Fonte: Receita Federal, <a href="https://arquivos.receitafederal.gov.br/">cadastro de CNPJ</a>, dezembro de 2026. Comparação: <a href="https://datasebrae.com.br/wp-content/uploads/2026/03/Relatorio-tecnico-Sobrevivencia-das-empresas-mercantis-brasileiras-2021-2025.pdf">Sebrae, Sobrevivência das empresas mercantis brasileiras 2021 a 2025</a>.'))
}

montar <- function(s) {
  html <- paste(readLines("pagina.html", encoding = "UTF-8", warn = FALSE), collapse = "\n")
  for (x in list(c("{{TITULO}}", s$titulo), c("{{RESUMO}}", s$resumo), c("{{DADOS}}", toJSON(s, digits = 6)))) html <- paste(strsplit(html, x[1], fixed = TRUE)[[1]], collapse = x[2])
  enc2utf8(html)
}

if (!interactive() && sys.nframe() == 0) writeLines(montar(dados()), "../AbraAqui.html", useBytes = TRUE)
