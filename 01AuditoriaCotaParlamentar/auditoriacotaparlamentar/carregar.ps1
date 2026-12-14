# Sobe tudo do zero no Windows (PowerShell + Docker Desktop + Python).
# Uso: abra o PowerShell nesta pasta e rode:  powershell -ExecutionPolicy Bypass -File .\carregar.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Get-ChildItem dados\*.zip | ForEach-Object { Expand-Archive $_.FullName -DestinationPath dados -Force }

docker compose up -d
do { Start-Sleep 1; docker compose exec -T db pg_isready -U postgres *> $null } until ($LASTEXITCODE -eq 0)

function Run([string[]]$a) {
  docker compose exec -T -w / db psql -U postgres -d cota -v ON_ERROR_STOP=1 -q @a
  if ($LASTEXITCODE -ne 0) { throw "Falha no psql: $a" }
}

Run @("-f", "/sql/01bruto.sql")
Run @("-c", "CREATE TABLE IF NOT EXISTS public.total_oficial (ano int PRIMARY KEY, linhas bigint, vlr_liquido numeric(16,2)); TRUNCATE public.total_oficial;")

$arquivos = Get-ChildItem dados\Ano*.csv
python totaloficial.py ($arquivos | ForEach-Object { $_.FullName }) | Set-Content -Encoding ascii dados\totaloficial.txt
foreach ($f in $arquivos) {
  $ano = [regex]::Match($f.Name, '\d{4}').Value
  Write-Host "carregando $ano"
  Run @("-v", "arq=/dados/$($f.Name)", "-v", "ano=$ano", "-f", "/sql/00cargaarquivo.sql")
}
Run @("-c", "COPY public.total_oficial FROM '/dados/totaloficial.txt' WITH (DELIMITER ';');")

foreach ($s in "02tratado", "03modelo", "04regras", "05fila", "06testes") {
  Write-Host $s
  Run @("-f", "/sql/$s.sql")
}
Run @("-f", "/sql/09exportar.sql")
Run @("-c", "SELECT * FROM teste.resultado;")
