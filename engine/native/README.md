# Núcleo C++ `agro_core`

Guarda e muda todo o estado do mundo calculado. Não depende do Godot. Na fase 1 entra no jogo por uma GDExtension fina. Arquitetura em [`docs/ARQUITETURA_SIMULACAO.md`](../../docs/ARQUITETURA_SIMULACAO.md).

| Arquivo | Conteúdo |
|---|---|
| `include/agro/detmath.hpp`, `src/detmath.cpp` | exp, log, pow, sin, cos, tan, atan, atan2, acos feitos só com operações exatas do IEEE 754 |
| `include/agro/fao56.hpp`, `src/fao56.cpp` | Astronomia, radiação e ET0 de Penman–Monteith do FAO-56 (diária e horária), com detmath |
| `include/agro/water.hpp`, `src/water.cpp` | Balanço hídrico diário de uma camada por célula: Curve Number, "aplicada hoje", Ks e Kr, árbitro e drenagem no mesmo dia, em mL no ledger |
| `include/agro/scenario.hpp`, `src/scenario.cpp` | Cenário de referência sem cultura. Lê o arquivo de cenário e a série diária, roda uma célula de solo nu com a ET0 do `fao56` e o `water::SingleLayer` e escreve o CSV diário |
| `include/agro/scheduler.hpp` | Agenda única de eventos com chave (tick, fase, seq) |
| `include/agro/clock.hpp` | Ritmo do relógio (24 para 1, multiplicador, teto por quadro, dormir) |
| `include/agro/ledger.hpp` | Contas inteiras de grandezas conservadas e conferência diária |
| `include/agro/allocate.hpp` | Divisão exata de uma oferta pelo método do maior resto |
| `include/agro/rng.hpp` | Sorteio por contador, só para eventos de jogo |
| `include/agro/hash.hpp` | Hash FNV-1a de estado, independente da plataforma |
| `tests/` | Testes unitários, teste de determinismo do tempo, exemplos numéricos do FAO-56 e do NEH-630, fechamento do balanço hídrico sob ações aleatórias e o cenário sem cultura com o hash do CSV fixado |
| `tests/data/` | Cenário sintético e 30 dias de série sintética de exemplo, sem fonte |
| `tools/detmath_vectors.cpp`, `golden/` | Vetores do detmath e o hash fixado |
| `tools/run_scenario.cpp` | Executável fino que roda um cenário sem cultura e grava o CSV diário |

Compilar e testar. `make test` (g++ -O2), `make CXX=clang++ test`, `make windows` (MinGW-w64), ou tudo com `tools/testar_nucleo.sh` na raiz. Código e comentários em inglês (`CONVENCOES` §3).

## Cenário sem cultura (`run_scenario`)

O executável roda uma célula de solo nu dia a dia e grava as variáveis diárias em CSV. Ele serve aos cenários de referência da Etapa V.

```bash
make scenario                                              # build/g++-O2/run_scenario
build/g++-O2/run_scenario tests/data/sintetico.cenario     # CSV na saída padrão
build/g++-O2/run_scenario tests/data/sintetico.cenario -o saida.csv
```

| Código de saída | Significado |
|---|---|
| 0 | Rodou e gravou o CSV |
| 1 | Uso errado, ou o arquivo de `-o` não pôde ser gravado |
| 2 | Entrada inválida, inclusive `format` diferente de 1 e série que não bate com `weather_sha256`. A mensagem traz o arquivo, a linha e o motivo |
| 3 | O balanço hídrico recusou um dia. A mensagem traz a linha e a data do dia |
| 4 | Erro interno do programa, que não vem da entrada |

O arquivo de saída só é criado depois que todos os dias rodam. No Windows a saída padrão vai em modo binário. Assim os bytes do CSV são os mesmos do Linux.

**Arquivo de cenário, formato 1.** Texto com uma `chave = valor` por linha. O `#` começa um comentário na linha inteira ou depois do valor. Linha em branco, BOM do UTF-8 e CRLF são aceitos. Toda chave é obrigatória e aparece uma vez só. Chave desconhecida, repetida ou ausente é erro. O `format` é conferido antes das outras chaves. Assim um arquivo de outro formato é recusado pelo formato e não pela primeira chave que esta versão não conhece. A ordem da tabela é a de `kScenarioKeys`.

| Chave | Unidade | Faixa | Uso |
|---|---|---|---|
| `format` | inteiro | igual a 1 | Versão do formato do cenário e do CSV |
| `name` | texto | `[a-z0-9][a-z0-9.-]*`, até 64 caracteres | Nome do cenário, repetido no rodapé do CSV |
| `latitude_deg` | grau, sul negativo | −90 a 90 | Astronomia do FAO-56 |
| `altitude_m` | m | número finito | Pressão atmosférica e Rso do FAO-56 |
| `area_m2` | m² | maior que 0 | Área da célula |
| `depth_m` | m | maior que 0 | Espessura da camada |
| `theta_fc`, `theta_wp`, `theta_dry` | m³/m³ | 0 ≤ `theta_dry` ≤ `theta_wp` < `theta_fc` ≤ 1 | Capacidade de campo, ponto de murcha e seco ao ar |
| `theta_initial` | m³/m³ | `theta_dry` a `theta_fc` | Umidade no início de `start_date` |
| `curve_number` | adimensional | maior que 0 e até 100 | CN do NRCS do solo nu |
| `kc_max` | adimensional | ≥ 0 | Kc max da Eq. 72 do FAO-56 |
| `rew_mm` | mm | 0 ≤ `rew_mm` < TEW | Água prontamente evaporável |
| `weather` | caminho | relativo, `..` aceito | Série diária, relativa à pasta do cenário. Caminho absoluto é erro |
| `weather_sha256` | 64 dígitos hex minúsculos | igual ao da série | SHA-256 da série depois de tirar o BOM e trocar CRLF por LF. Série diferente é erro de entrada |
| `start_date` | AAAA-MM-DD | existe na série | Primeiro dia rodado |
| `end_date` | AAAA-MM-DD | existe na série, ≥ `start_date` | Último dia rodado |

O run cobre só os dias de `start_date` a `end_date`. O `weather_sha256` é conferido antes da leitura da série. Assim um arquivo errado é recusado pelo hash e não pelo primeiro erro de sintaxe. A série inteira passa pela conferência de formato e de datas.

**Base do `theta_dry`.** O FAO-56 calcula o TEW da Eq. 73 com 0,5 θWP no lugar do seco ao ar. Para usar o REW da Tabela 19 do FAO-56, o pacote fornece `theta_dry` nessa base de 0,5 θWP. Outra base de `theta_dry` precisa citar a própria fonte.

**Série diária.** CSV com cabeçalho e os nomes de variável da grade BR-DWGD [FONTE:IJOC-2022-XAVIER], em qualquer ordem. Linha que começa com `#` e linha em branco são puladas. Coluna desconhecida ou repetida é erro. As datas são consecutivas, sem falha. Valor vazio ou não numérico é erro.

| Coluna | Unidade | Faixa | Uso |
|---|---|---|---|
| `date` | AAAA-MM-DD | dias consecutivos | Dia do ano da astronomia |
| `pr` | mm/dia | ≥ 0 | Chuva do dia |
| `Tmax` | °C | finita, ≥ `Tmin` (ver item 8 da ligação) | ET0 |
| `Tmin` | °C | finita | ET0 |
| `Rs` | MJ m⁻² dia⁻¹ | ≥ 0 | ET0 |
| `RH` | %, média diária | 0 a 100 | ea pela Eq. 19 do FAO-56. Tratada como a RHmean da Eq. 19 [MODELO], a validar no V4 |
| `u2` | m/s a 2 m | ≥ 0 | ET0 |
| `ETo` | mm/dia, opcional | finita | Só copiada para `eto_grade_mm`, para comparação |

**Ligação dos modelos.** O executável não acrescenta modelo nem número agronômico.
1. ea vem da RH pela Eq. 19 do FAO-56. A Eq. 19 pede a RHmean, média de RHmax e RHmin. A RH da grade é tratada como a RHmean [MODELO], a validar no V4 contra estação do INMET. O IJOC-2022-XAVIER §2.2 (p. 2-3) lê os dados diários das APIs da ANA e do INMET (642 estações manuais e 610 automáticas). O controle de qualidade só tira valores fora de faixa e faz teste visual de homogeneidade. As faixas valem para pr, Rs, u2, Tmax e Tmin; o artigo não lista faixa para a RH. A RH é interpolada por ADW (§3.4, p. 10; Tabela 7, p. 11). O artigo não diz qual média diária é a RH. A v_3.2.4, de 1961-01-01 a 2025-12-31, vem da página do autor e não do artigo. As páginas citadas do artigo vêm dos cabeçalhos da cópia do Scribd e estão pendentes de confirmação no PDF da Wiley, como diz o registro `IJOC-2022-XAVIER` em `docs/referencias/fontes.json`.
2. ET0 vem da cadeia diária `fao56::et0_day` com G = 0 (Eq. 42).
3. A evaporação potencial é `kc_max` × ET0. É o Ke da Eq. 71 com Kcb = 0 e few = 1, aplicado à ET0 como no texto da Eq. 77. O Kc max é o da Eq. 72. Em solo nu a Eq. 72 dá Kc max = 1,20 (FAO-56 cap. 7, Exemplo 31). O Exemplo 35 mostra a Eq. 72 com h = 0,30 m.
4. O dreno de evaporação usa p = REW/TEW, com TEW = (`theta_fc` − `theta_dry`) × `depth_m` × 1000 mm. É a forma do TEW da Eq. 73 com a camada inteira no lugar do Ze. A camada inteira faz o papel da camada evaporante [MODELO] (decisão 73; `BASE_MODELOS` §10, linha 21).
5. O Kr usa a água do início do dia, antes da chuva do dia. É a opção de chuva tarde no dia das notas do Exemplo 35 do FAO-56 [MODELO]. O `water` não muda nesta ligação.
6. A chuva é o `pr` da série, dividida pelo CN do núcleo.
7. ET0 negativa para o run com código 3, porque o balanço de uma camada não tem condensação. O FAO-56 cap. 3 diz que o Rn de 24 h é quase sempre positivo. A frequência no Brasil fica para o V4. A regra definitiva é fixada no V4, depois da contagem da frequência e antes de rodar os cenários.
8. Tmax menor que Tmin é recusado com código 2. O artigo não menciona checagem de Tmax ≥ Tmin nem de coerência entre as duas variáveis, e o controle de qualidade só tira valores fora de faixa e faz teste visual (§2.2) [INFERÊNCIA]. Tmax e Tmin usam o mesmo IDW com ajuste de altitude (§3.3.3 e §3.4.1). Com o mesmo conjunto de estações, a média com pesos positivos preservaria Tmax − Tmin ≥ 0, se cada estação tiver Tmax ≥ Tmin, o que o controle de qualidade não confere [INFERÊNCIA]. A Tabela 1 dá 7.912.498 valores de Tmax e 7.926.479 de Tmin depois da checagem. O conjunto de estações pode então diferir por dia, e a ordem pode quebrar [INFERÊNCIA]. A frequência desses dias nas células dos cinco cenários é medida no V4, fora do `run_scenario`, sobre a série da célula, porque o executável recusa a série inteira. A regra definitiva é fixada no V4, depois da contagem da frequência e antes de rodar os cenários, como a da regra 7.

**CSV de saída, formato 1.** Cabeçalho, uma linha por dia e fim de linha LF. Os números saem com `std::to_chars` em notação fixa com 6 casas (`kDecimals`), sem locale. As colunas em mL são os inteiros do ledger da célula.

`date, doy, pr_mm, tmax_c, tmin_c, rs_mj, rh_pct, u2_ms, ea_kpa, ra_mj, rso_mj, rn_mj, et0_mm, eto_grade_mm, e_pot_mm, kr, evaporation_mm, runoff_mm, drainage_mm, storage_mm, theta, rain_ml, runoff_ml, evaporation_ml, drainage_ml, storage_ml`

A radiação está em MJ m⁻² dia⁻¹ e as lâminas em mm por dia. `storage_mm` e `theta` são a água no fim do dia. `eto_grade_mm` fica vazia quando a série não tem `ETo`.

O rodapé tem uma linha `# chave = valor` para cada item, nesta ordem (`kCsvFooter`).
1. `format` é a versão do formato.
2. `scenario` é o `name` do cenário.
3. `scenario_sha256` é o SHA-256 do arquivo de cenário, sem BOM e com LF.
4. `weather_sha256` é o SHA-256 da série, sem BOM e com LF.
5. `ledger_fnv1a64` fica na última linha. É o hash FNV-1a do ledger de água depois do último dia.

Os dois sha256 do rodapé são obrigatórios. Pela API em C++, um `Scenario` ou um `Weather` montado em código sem o sha256 é recusado por `to_csv` como erro interno. No executável esse caso sai com código 4.
