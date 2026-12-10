# Catálogo dos cenários de referência

## O que é
O arquivo `cenarios.json` lista os cinco cenários sem cultura da Etapa V (semiárido, Cerrado, Sudeste, Sul e Amazônia). Cada cenário traz o local, o período da medida, a classe de solo, a regra da série climática, as variáveis observadas e os parâmetros de solo. Todo número fica num objeto com `fonte` (ID do registro) e `local` (página, tabela, figura ou seção), ou com `lacuna`. O objeto pode ser o próprio do número ou um ancestral dele (por exemplo, as janelas bare herdam a fonte do objeto do período). Valor derivado leva também `metodo` e o rótulo [MODELO] ou [INFERÊNCIA]. Valor que a fonte não dá entra como `lacuna` com `onde_procurar`.

## Série climática
A decisão 80 manda usar a série da célula de 0,1° da grade BR-DWGD que contém o ponto da medida. A média do município não entra na validação. Os índices da célula saem da latitude e da longitude do ponto sobre o NetCDF da BR-DWGD.

## Ligação com os outros passos
1. **V2.** O executável do núcleo lê um arquivo de cenário no formato 1 (PR #24), com 17 chaves. A tabela oficial das chaves fica em `engine/native/README.md` e um teste a confere contra o código. O esquema 2 do catálogo gera essas chaves. O bloco `parametros_solo` de cada cenário traz as chaves de solo com o valor e a fonte, ou com a lacuna. `weather` corresponde ao bloco `serie_climatica`. O bloco traz também `capacidade_de_agua_disponivel` no Sudeste, que não está na tabela do V2. O catálogo ainda não declara quais chaves são obrigatórias. A série diária tem as colunas `date`, `pr`, `Tmax`, `Tmin`, `Rs`, `RH`, `u2` e `ETo`.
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
| `amazonia-km77-pa` | a_validar_usuario | umidade a 0,29 m, em CSV | alto |

A Amazônia espera a resposta à pergunta P1 (km 77 só nos períodos sem cultura).

## O que falta para cada cenário rodar
1. **Todos.** Extrair a série diária da célula da BR-DWGD. O shell da sessão não alcança a base. A série municipal do Zenodo não serve à validação, porque a média do município mistura células de clima diferente (decisão 80).
2. **Semiárido.** Digitalizar as Figs. 6, 7B e 9B. Transcrever da p. 300 os parâmetros de van Genuchten, que são calibrados e não medidos. Ler a altitude no artigo completo. Confirmar zona UTM e datum.
3. **Cerrado.** Abrir as Figs. 6 e 7 e registrar eixos, unidades e passo de tempo. Achar as coordenadas do ponto. Converter o potencial em umidade pela curva das Figs. 3 e 4.
4. **Sudeste.** Digitalizar as Figs. 16 e 17. Transcrever a Tabela 5. Confirmar páginas e a retirada da lona na Tabela 4 (20/10/03 com dia 294, e o calendário dá 293). A CAD de 75 mm vale para 0,5 m de solo, e não para o tanque de 0,8 m.
5. **Sul.** Transcrever as Tabelas 1, 2 e 3. Usar o texto e a Tabela 2 (p. 784) para a irrigação, porque a Tabela 1 os contradiz (2001/2002 tem sete períodos sem irrigação e dois com; 2002/2003 tem três e dois). O verão de 2004/2005 não tem dado sem plantas. O viés de 11% do microlisímetro vale sob milho e não se transfere sem ressalva ao solo sem plantas.
6. **Amazônia.** Baixar os CSV de 2001 e 2002 do ORNL. Conferir a coluna de cobertura e a profundidade de Fsoil. Obter a resposta do usuário à P1.

## Conferência
`python3 -m json.tool tools/validacao/cenarios.json` valida a sintaxe. Cada `fonte` existe em `docs/referencias/fontes.json` e não é item da fila. Nenhum número fica fora de um objeto com fonte ou lacuna, no próprio objeto ou num ancestral.
