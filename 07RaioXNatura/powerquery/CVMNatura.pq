// Consulta: CVM_Natura
// Lê os zips da DFP (dados\cvm), extrai BPA, BPP, DRE e DFC_MI consolidados,
// filtra Natura &Co Holding (24783) e Natura Cosméticos (19550)
// e mantém, para cada exercício, a apresentação mais recente.
let
    Pasta = Excel.CurrentWorkbook(){[Name = "PastaDados"]}[Content]{0}[Column1],
    Empresas = {24783, 19550},
    Demonstracoes = {"BPA", "BPP", "DRE", "DFC_MI"},

    U16 = BinaryFormat.ByteOrder(BinaryFormat.UnsignedInteger16, ByteOrder.LittleEndian),
    U32 = BinaryFormat.ByteOrder(BinaryFormat.UnsignedInteger32, ByteOrder.LittleEndian),

    LerZip = (Zip as binary, Nomes as list) as table =>
        let
            Buf = Binary.Buffer(Zip),
            Tam = Binary.Length(Buf),
            Eocd = BinaryFormat.Record([Sig = U32, Disco = U16, DiscoCD = U16, NDisco = U16, N = U16, TamCD = U32, OffCD = U32, LenCom = U16])(Binary.Range(Buf, Tam - 22, 22)),
            Cab = BinaryFormat.Record([Sig = U32, VerC = U16, VerN = U16, Flag = U16, Metodo = U16, Hora = U16, Data = U16, Crc = U32, TamC = U32, TamU = U32, LenNome = U16, LenExtra = U16, LenCom = U16, Disco = U16, AttrI = U16, AttrE = U32, Off = U32]),
            Entrada = BinaryFormat.Choice(Cab, (h) => BinaryFormat.Transform(
                BinaryFormat.Record([Nome = BinaryFormat.Text(h[LenNome], TextEncoding.Ascii), Resto = BinaryFormat.Binary(h[LenExtra] + h[LenCom])]),
                (r) => [Nome = r[Nome], TamC = h[TamC], Off = h[Off]])),
            Lista = BinaryFormat.List(Entrada, Eocd[N])(Binary.Range(Buf, Eocd[OffCD], Eocd[TamCD])),
            Tabela = Table.FromRecords(Lista),
            Filtrada = Table.SelectRows(Tabela, each List.Contains(Nomes, [Nome])),
            ComConteudo = Table.AddColumn(Filtrada, "Conteudo", each
                let
                    Local = BinaryFormat.Record([Sig = U32, VerN = U16, Flag = U16, Metodo = U16, Hora = U16, Data = U16, Crc = U32, TamC = U32, TamU = U32, LenNome = U16, LenExtra = U16])(Binary.Range(Buf, [Off], 30)),
                    Inicio = [Off] + 30 + Local[LenNome] + Local[LenExtra]
                in
                    Binary.Decompress(Binary.Range(Buf, Inicio, [TamC]), Compression.Deflate))
        in
            ComConteudo,

    LerCsv = (Conteudo as binary) as table =>
        Table.PromoteHeaders(Csv.Document(Conteudo, [Delimiter = ";", Encoding = 1252, QuoteStyle = QuoteStyle.None]), [PromoteAllScalars = true]),

    Arquivos = Table.SelectRows(Folder.Files(Pasta), each Text.StartsWith([Name], "dfp_cia_aberta_") and [Extension] = ".zip"),
    ComAno = Table.AddColumn(Arquivos, "ARQ_ANO", each Number.From(Text.Middle([Name], 15, 4)), Int64.Type),
    ComCsv = Table.AddColumn(ComAno, "Csv", each
        let
            Ano = Text.From([ARQ_ANO]),
            Nomes = List.Transform(Demonstracoes, (d) => "dfp_cia_aberta_" & d & "_con_" & Ano & ".csv"),
            Itens = LerZip([Content], Nomes),
            Lidos = Table.AddColumn(Itens, "Dados", (r) =>
                let
                    T = LerCsv(r[Conteudo]),
                    F = Table.SelectRows(T, (x) => List.Contains(Empresas, Number.From(x[CD_CVM])))
                in
                    Table.AddColumn(F, "DEMONST", (x) => Text.BetweenDelimiters(r[Nome], "dfp_cia_aberta_", "_con_")))
        in
            Table.Combine(Lidos[Dados])),
    Selecionadas = Table.SelectColumns(ComCsv, {"ARQ_ANO", "Csv"}),
    Expandidas = Table.ExpandTableColumn(Selecionadas, "Csv",
        {"CD_CVM", "DENOM_CIA", "VERSAO", "DEMONST", "DT_FIM_EXERC", "CD_CONTA", "DS_CONTA", "VL_CONTA"}),
    Tipadas = Table.TransformColumns(Expandidas, {
        {"CD_CVM", Number.From, Int64.Type},
        {"VERSAO", Number.From, Int64.Type},
        {"VL_CONTA", each Number.From(_, "en-US"), type number}}),
    ComExercicio = Table.AddColumn(Tipadas, "EXERCICIO", each Number.From(Text.Start([DT_FIM_EXERC], 4)), Int64.Type),
    UltimaApresentacao = Table.Group(ComExercicio, {"CD_CVM", "EXERCICIO"}, {{"ARQ_MAX", each List.Max([ARQ_ANO]), Int64.Type}}),
    Juntas = Table.NestedJoin(ComExercicio, {"CD_CVM", "EXERCICIO"}, UltimaApresentacao, {"CD_CVM", "EXERCICIO"}, "U", JoinKind.Inner),
    ComMax = Table.ExpandTableColumn(Juntas, "U", {"ARQ_MAX"}),
    Recentes = Table.SelectRows(ComMax, each [ARQ_ANO] = [ARQ_MAX]),
    ComChave = Table.AddColumn(Recentes, "CONTA", each "c" & [CD_CONTA], type text),
    Final = Table.SelectColumns(ComChave, {"CD_CVM", "EXERCICIO", "DEMONST", "CONTA", "DS_CONTA", "VL_CONTA", "CD_CONTA", "ARQ_ANO", "VERSAO", "DENOM_CIA"}),
    Ordenada = Table.Sort(Final, {{"CD_CVM", Order.Ascending}, {"EXERCICIO", Order.Ascending}, {"DEMONST", Order.Ascending}, {"CD_CONTA", Order.Ascending}})
in
    Ordenada
