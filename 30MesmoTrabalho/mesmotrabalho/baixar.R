# Baixa do IBGE os microdados da PNAD Contínua do 3º trimestre de 2026 (240 MB) e os números publicados para conferir.
options(timeout = 3600)
dir.create("dados/bruto", recursive = TRUE, showWarnings = FALSE)
base <- "https://ftp.ibge.gov.br/Trabalho_e_Rendimento/Pesquisa_Nacional_por_Amostra_de_Domicilios_continua/Trimestral/Microdados/2026/PNADC_032026.zip"
download.file(base, "dados/bruto/p.zip", mode = "wb")
unzip("dados/bruto/p.zip", exdir = "dados/bruto")
download.file("https://servicodados.ibge.gov.br/api/v3/agregados/5436/periodos/202603/variaveis/5932%7C5940?localidades=N1%5Ball%5D&classificacao=2%5B6794,4,5%5D", "dados/publicado.json", mode = "wb")
