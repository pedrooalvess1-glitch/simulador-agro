# Catálogo dos cenários de referência

## O que é
O arquivo `cenarios.json` lista os cinco cenários sem cultura da Etapa V (semiárido, Cerrado, Sudeste, Sul e Amazônia). Cada cenário traz o local, o período da medida, a classe de solo, a regra da série climática, as variáveis observadas e os parâmetros de solo. Todo número fica num objeto com `fonte` (ID do registro) e `local` (página, tabela, figura ou seção), ou com `lacuna`. O objeto pode ser o próprio do número ou um ancestral dele (por exemplo, as janelas bare herdam a fonte do objeto do período). Valor derivado leva também `metodo` e o rótulo [MODELO] ou [INFERÊNCIA]. Valor que a fonte não dá entra como `lacuna` com `onde_procurar`. As tabelas e os parâmetros que o V1 transcreveu das publicações ficam em blocos próprios (`tabela_5`, `tabela_2_transcrita`, `tabela_3_transcrita`, `caracterizacao_km77_do_artigo`, `tabela_1_perfil_do_solo`, `van_genuchten_*`), com valores como impressos e sem conversão.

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
1. **Todos.** Extrair a série diária da célula da BR-DWGD. O shell da sessão não alcança a base. A série municipal do Zenodo não serve à validação, porque a média do município mistura células de clima diferente (decisão 80). A digitalização das figuras entra no esquema 2 antes do V4 (decisão 82).
2. **Semiárido.** Digitalizar as Figs. 6, 7B e 9B. A umidade dessas figuras está em g/g e o artigo não declara a conversão para m3 m-3. Há falha de registro de 15/03 a 06/06/2012. Os parâmetros de van Genuchten estão transcritos (Tabela 3 de laboratório e Tabela 4 calibrada com os mesmos dados de TDR). O artigo não dá método nem tensão para theta_fc e theta_wp e não dá a altitude. Confirmar zona UTM e datum, que o artigo não informa.
3. **Cerrado.** Sem mudança. O PDF de Espinoza não abriu nesta sessão. Abrir as Figs. 6 e 7 e registrar eixos, unidades e passo de tempo. Achar as coordenadas do ponto. Converter o potencial em umidade pela curva das Figs. 3 e 4.
4. **Sudeste.** Digitalizar as Figs. 16 e 17, que formam três painéis (o painel do Lis 1 para os dias 192 a 218 não existe no PDF). A Tabela 5 está transcrita. A Tabela 4 imprime a retirada da lona em 20/10/03 com dia 294 e o calendário dá 293; a fonte é inconsistente em um dia e a diferença não afeta as janelas, que terminam no dia 279. A CAD de 75 mm vale para 0,5 m de solo e não para o tanque de 0,8 m. A dissertação não traz theta_fc nem theta_wp.
5. **Sul.** As Tabelas 1, 2 e 3 estão transcritas. A Tabela 1 imprime os títulos de irrigação trocados; valem o texto e as Tabelas 2 e 3. A Fig. 1 mostra a taxa diária de quatro períodos sem irrigação. O tratamento sem plantas com preparo convencional aparece isolado na Tabela 2 em cinco períodos. O viés de 11% do microlisímetro vale sob milho e não se transfere sem ressalva ao solo sem plantas.
6. **Amazônia.** Baixar os CSV de 2001 e 2002 do ORNL. Conferir a coluna de cobertura e a profundidade de Fsoil. A Tabela 1 de Oliveira Junior descreve o km 77 e está transcrita, mas o artigo não prova que o perfil é a parcela do tower.

## Conferência
`python3 -m json.tool tools/validacao/cenarios.json` valida a sintaxe. Cada `fonte` existe em `docs/referencias/fontes.json` e não é item da fila. Nenhum número fica fora de um objeto com fonte ou lacuna, no próprio objeto ou num ancestral.
