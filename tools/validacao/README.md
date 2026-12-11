# Catálogo dos cenários de referência

## O que é
O arquivo `cenarios.json` lista os cinco cenários sem cultura da Etapa V (semiárido, Cerrado, Sudeste, Sul e Amazônia). Cada cenário traz o local, o período da medida, a classe de solo, a regra da série climática, as variáveis observadas e os parâmetros de solo. Todo número tem origem pela regra do item 3b do `tools/conferir_fontes.py` (decisão 81). Valor derivado leva também `metodo` e o rótulo [MODELO] ou [INFERÊNCIA]. Valor que a fonte não dá entra como `lacuna` com `onde_procurar`, só em texto. As tabelas e os parâmetros que o V1 transcreveu das publicações ficam em blocos próprios (`tabela_5`, `tabela_2_transcrita`, `tabela_3_transcrita`, `caracterizacao_km77_do_artigo`, `tabela_1_perfil_do_solo`, `van_genuchten_*`), com valores como impressos e sem conversão.

## Série climática
A decisão 80 manda usar a série da célula de 0,1° da grade BR-DWGD que contém o ponto da medida. A média do município não entra na validação. Os índices da célula saem da latitude e da longitude do ponto sobre o NetCDF da BR-DWGD.

## Ligação com os outros passos
1. **V2.** O executável do núcleo lê um arquivo de cenário no formato 1 (PR #24), com 17 chaves. A tabela oficial das chaves fica em `engine/native/README.md` e um teste a confere contra o código. O esquema 2 do catálogo gera essas chaves. O bloco `parametros_solo` de cada cenário traz as chaves de solo com o valor e a fonte, ou com a lacuna. `weather` corresponde ao bloco `serie_climatica`. O bloco traz também `capacidade_de_agua_disponivel` no Sudeste, que não está na tabela do V2. Os blocos de transcrição acima também não geram chave. O catálogo ainda não declara quais chaves são obrigatórias. A série diária tem as colunas `date`, `pr`, `Tmax`, `Tmin`, `Rs`, `RH`, `u2` e `ETo`.
2. **V3.** O documento 22 usa este catálogo para escolher as variáveis comparadas e fixar os limites de aceite.
3. **V4 e V5.** A validação da ET0 usa a série da célula. A validação do balanço hídrico compara a água do solo, ou a evaporação, com a variável observada de cada cenário.
4. **V7.** O job de CI roda os cenários com situação `recomendado`. O catálogo v1 é legível por gente e ainda não é contrato de máquina. "Série pronta" não é campo calculável.

## Esquema 2
O esquema 2 entra antes do V4, pela decisão 82. Ele acrescenta as rodadas, o papel de cada variável, a coluna simulada, o arquivo da série com sha256 e a célula escolhida com método e versão da grade. Sem ele o V7 não confere se a série extraída é da célula e da versão certas.

## Situação de cada cenário
| Cenário | Situação | Variável observada | Risco |
|---|---|---|---|
| `semiarido-pesqueira-pe` | recomendado | umidade por TDR a 20 cm, em figura | médio |
| `cerrado-planaltina-df` | recomendado | potencial matricial, em figura | alto |
| `sudeste-piracicaba-sp` | recomendado | evaporação mais drenagem, em figura | alto |
| `sul-eldorado-do-sul-rs` | recomendado | evaporação acumulada por período, em tabela | médio |
| `amazonia-km77-pa` | recomendado | umidade a 0,29 m, em CSV | alto |

O usuário aprovou em 10/12/2026 a recomendação para a Amazônia (km 77 só nos períodos sem cultura, com a primeira janela bare como padrão). A resposta está em `resposta_p1`. O risco alto continua declarado.

## O que falta para cada cenário rodar
A tarefa de cada cenário fica só em `pendencias` dentro do cenário. O fato descritivo de cada fonte (falha de registro, títulos trocados, erros de dia do ano, figura repetida) vale por inteiro como lugar único das notas do registro `docs/referencias/fontes.json` no esquema 2 (decisão 82). Até lá, as remissões abaixo apontam para o lugar de cada fato.

1. **Todos.** Extrair a série diária da célula da BR-DWGD. A série municipal do Zenodo não serve à validação (decisão 80). A digitalização das figuras entra no esquema 2 antes do V4 (decisão 82).
2. **`semiarido-pesqueira-pe`.** Ver `pendencias`. A série medida da parcela descoberta em 2012 está na Fig. 6; a Fig. 7B não entra (nota de AGRARIA-2015-SILVA).
3. **`cerrado-planaltina-df`.** Ver `pendencias`.
4. **`sudeste-piracicaba-sp`.** Ver `pendencias`. Sobre os erros de dia do ano da Tabela 4 de Quaglia, ver a nota de USP-2005-QUAGLIA e `efeito_dos_erros_de_dia` no cenário. Sobre a base da CAD, ver `capacidade_de_agua_disponivel` no cenário.
5. **`sul-eldorado-do-sul-rs`.** Ver `pendencias`. Sobre o viés do microlisímetro, ver os motivos do `risco` no cenário e a nota de PAB-2010-DALMAGO.
6. **`amazonia-km77-pa`.** Ver `pendencias`. A janela padrão vale depois de conferida a coluna de cobertura do CSV (decisão 84).

## Conferência
`python3 -m json.tool tools/validacao/cenarios.json` valida a sintaxe. Cada `fonte` existe em `docs/referencias/fontes.json` e não é item da fila. A cobertura de `fonte` sobre cada número segue o item 3b do `tools/conferir_fontes.py`.
