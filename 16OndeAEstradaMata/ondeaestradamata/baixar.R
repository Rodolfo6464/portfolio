# Baixa da PRF as bases por acidente (2007 a 2026) e por pessoa (2017 a 2026) para dados/bruto, cerca de 155 MB.
# Os endereços vêm da página de dados abertos da PRF, que guarda os arquivos no Google Drive.
acidentes <- c(
  "2007" = "1EFpZF5F6cB0DOHd2Uxnj7X948WE69a8e",
  "2008" = "1_OSeHlyKJw8cIhMS_JzSg1RlYX8k6vSG",
  "2009" = "1qkVatg0pC_zosuBs0NCSgEXDJvBbnTYC",
  "2010" = "1_yU6FRh8M7USjiChQwyF20NtY48GTmEX",
  "2011" = "1HHhgLF-kSR6Gde2qOaTXL3T5ieD33hpG",
  "2012" = "18Yz2prqKSLthrMmW-73vrOiDmKTCL6xE",
  "2013" = "1p_7lw9RzkINfscYAZSmc-Z9Ci4ZPJyEr",
  "2014" = "1FpF5wTBsRDkEhLm3z2g8XDiXr9SO9Uk8",
  "2015" = "1DyqR5FFcwGsamSag-fGm13feQt0Y-3Da",
  "2016" = "16qooQl_ySoW61CrtsBbreBVNPYlEkoYm",
  "2017" = "1HPLWt5f_l4RIX3tKjI4tUXyZOev52W0N",
  "2018" = "1cM4IgGMIiR-u4gBIH5IEe3DcvBvUzedi",
  "2019" = "1pN3fn2wY34GH6cY-gKfbxRJJBFE0lb_l",
  "2020" = "1esu6IiH5TVTxFoedv6DBGDd01Gvi8785",
  "2021" = "12xH8LX9aN2gObR766YN3cMcuycwyCJDz",
  "2022" = "1PRQjuV5gOn_nn6UNvaJyVURDIfbSAK4-",
  "2023" = "1-WO3SfNrwwZ5_l7fRTiwBKRw7mi1-HUq",
  "2024" = "14lB0vqMFkaZj8HZ44b0njYgxs9nAN8KO",
  "2025" = "1-G3MdmHBt6CprDwcW99xxC4BZ2DU5ryR",
  "2026" = "1A3IirNm0AzRaSosA1IS94DOVmvKsn0Ol")
pessoas <- c(
  "2017" = "1mw2CerP_ZEZwREy4WYM_Kxd4rjUHQjbk",
  "2018" = "1Ja1dN8R_-Dw7sjQVo63UQHicO3jfyzIS",
  "2019" = "14r_9zudjjndgcnjRddzD5lvn9MX5VvZZ",
  "2020" = "1iQvs2D9a2XO9vIukrjEIIhtjzkNkgD7Z",
  "2021" = "15W_l07-6taOh8Ycn8uk2Er9PnSj0vq3f",
  "2022" = "1sd8YIqIHapYaxQeaa-6yeWMdVLTl6hgD",
  "2023" = "1-Yk6TV00CH3PixTkKmkoUJQsNiUc5xLm",
  "2024" = "14lVfqdoE2gxDliaKZu7K9Mx6847maPtl",
  "2025" = "1-Gp9S-ALO0D1nT8S_OKoC8xlW7BY8F82",
  "2026" = "1B_rvx1kPHuFowP5rs84ZO-57gN8yUs85")

dir.create("dados/bruto", recursive = TRUE, showWarnings = FALSE)
options(timeout = 600)
baixar <- function(ids, nome) {
  for (ano in names(ids)) {
    destino <- sprintf("dados/bruto/%s%s.zip", nome, ano)
    if (!file.exists(destino))
      download.file(paste0("https://drive.usercontent.google.com/download?export=download&confirm=t&id=", ids[[ano]]), destino, mode = "wb")
  }
}
baixar(acidentes, "acidentes")
baixar(pessoas, "pessoas")
