# Catálogo dos cenários de referência

## O que é
O arquivo `cenarios.json` lista os cinco cenários sem cultura da Etapa V (semiárido, Cerrado, Sudeste, Sul e Amazônia). Cada cenário traz o local, o período da medida, a classe de solo, a regra da série climática, as variáveis observadas e os parâmetros de solo. Todo número fica num objeto com `fonte` (ID do registro) e `local` (página, tabela, figura ou seção), ou com `lacuna`. O objeto pode ser o próprio do número ou um ancestral dele (por exemplo, as janelas bare herdam a fonte do objeto do período). Valor derivado leva também `metodo` e o rótulo [MODELO] ou [INFERÊNCIA]. Valor que a fonte não dá entra como `lacuna` com `onde_procurar`.

## Série climática
A decisão 80 manda usar a série da célula de 0,1° da grade BR-DWGD que contém o ponto da medida. A média do município não entra na validação. Os índices da célula saem da latitude e da longitude do ponto sobre o NetCDF da BR-DWGD.

## Ligação com os outros passos
1. **V2.** O executável do núcleo lê um arquivo de cenário com as chaves `name`, `latitude_deg`, `altitude_m`, `area_m2`, `depth_m`, `theta_fc`, `theta_wp`, `theta_dry`, `theta_initial`, `curve_number`, `kc_max`, `rew_mm` e `weather`. O bloco `parametros_solo` de cada cenário traz essas chaves com o valor e a fonte. A série diária tem as colunas `date`, `pr`, `Tmax`, `Tmin`, `Rs`, `RH`, `u2` e `ETo`.
2. **V3.** O documento 22 usa este catálogo para escolher as variáveis comparadas e fixar os limites de aceite.
3. **V4 e V5.** A validação da ET0 usa a série da célula. A validação do balanço hídrico compara a água do solo, ou a evaporação, com a variável observada de cada cenário.
4. **V7.** O job de CI roda os cenários com situação `recomendado` e série pronta.

## Situação de cada cenário
| Cenário | Situação | Variável observada | Risco |
|---|---|---|---|
| `semiarido-pesqueira-pe` | recomendado | umidade por TDR a 20 cm, em figura | médio |
| `cerrado-planaltina-df` | recomendado | potencial matricial, em figura | alto |
| `sudeste-piracicaba-sp` | recomendado | evaporação mais drenagem, em figura | alto |
| `sul-eldorado-do-sul-rs` | recomendado | evaporação acumulada por período, em tabela | médio |
| `amazonia-km77-pa` | a_validar_usuario | umidade a 0,29 m, em CSV | alto |

A Amazônia espera a resposta à pergunta P1 (km 77 só nos períodos sem cultura).

## O que falta para cada cenário rodar
1. **Todos.** Extrair a série diária da célula da BR-DWGD. O shell da sessão não alcança a base. A série municipal do Zenodo (v3.2.3) não serve à validação.
2. **Semiárido.** Digitalizar as Figs. 6, 7B e 9B. Ler no artigo completo os parâmetros hidráulicos do solo e a altitude. Confirmar zona UTM e datum.
3. **Cerrado.** Abrir as Figs. 6 e 7 e registrar eixos, unidades e passo de tempo. Achar as coordenadas do ponto. Converter o potencial em umidade pela curva das Figs. 3 e 4.
4. **Sudeste.** Digitalizar as Figs. 16 e 17. Transcrever a Tabela 5. Confirmar páginas e a data de fim da lona (dia 293 ou 294).
5. **Sul.** Transcrever as Tabelas 1, 2 e 3. Resolver a divergência entre o texto e a Tabela 1 sobre a irrigação.
6. **Amazônia.** Baixar os CSV de 2001 e 2002 do ORNL. Conferir a coluna de cobertura e a profundidade de Fsoil. Obter a resposta do usuário à P1.

## Conferência
`python3 -m json.tool tools/validacao/cenarios.json` valida a sintaxe. Cada `fonte` existe em `docs/referencias/fontes.json` e não é item da fila. Nenhum número fica fora de um objeto com fonte ou lacuna, no próprio objeto ou num ancestral.
