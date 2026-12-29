# Lê o arquivo de largura fixa do IBGE e guarda só quem trabalha e tem renda. Os pesos replicados ficam em dados/bruto.
suppressMessages({library(DBI); library(duckdb); library(data.table)})
campo <- c(uf = "6,2", upa = "12,9", estrato = "21,7", situacao = "33,1", peso = "50,15", sexo = "95,1", idade = "104,3", cor = "107,1", instrucao = "405,1", ocupacao = "152,4", atividade = "419,2", posicao = "417,2", renda = "427,8", horas = "241,3")
con <- dbConnect(duckdb())
sel <- paste(sprintf("trim(substr(l, %s)) as %s", campo, names(campo)), collapse = ", ")
lin <- "read_csv('dados/bruto/PNADC_032026.txt', columns = {'l': 'VARCHAR'}, header = false, delim = '\\x01', quote = '', escape = '', auto_detect = false)"
dbExecute(con, sprintf("create table p as select row_number() over () as linha, %s, substr(l, 479, 3000) as replicas from %s where trim(substr(l, 427, 8)) <> '' and cast(trim(substr(l, 427, 8)) as int) > 0", sel, lin))
d <- as.data.table(dbGetQuery(con, sprintf("select %s from p order by linha", paste(names(campo), collapse = ", "))))
for (k in setdiff(names(d), c("ocupacao"))) d[, (k) := as.numeric(get(k))]
con2 <- gzfile("dados/trabalhadores.csv.gz", "w"); write.table(d, con2, sep = ";", row.names = FALSE, quote = FALSE); close(con2)
r <- dbGetQuery(con, "select replicas from p order by linha")$replicas
W <- vapply(0:199, function(k) as.numeric(substr(r, 15 * k + 1, 15 * k + 15)), numeric(length(r)))
saveRDS(W, "dados/bruto/replicas.rds")
dbDisconnect(con, shutdown = TRUE)
cat(nrow(d), "pessoas com renda do trabalho; replicas:", dim(W), "\n")
