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
| 2 | Entrada inválida. A mensagem traz o arquivo, a linha e o motivo |
| 3 | O balanço hídrico recusou um dia. A mensagem traz a linha e a data do dia |

O arquivo de saída só é criado depois que todos os dias rodam. No Windows a saída padrão vai em modo binário. Assim os bytes do CSV são os mesmos do Linux.

**Arquivo de cenário.** Texto com uma `chave = valor` por linha. O `#` começa um comentário na linha inteira ou depois do valor. Linha em branco, BOM do UTF-8 e CRLF são aceitos. Toda chave é obrigatória e aparece uma vez só. Chave desconhecida, repetida ou ausente é erro.

| Chave | Unidade | Uso |
|---|---|---|
| `name` | texto | Nome do cenário, repetido no fim do CSV |
| `latitude_deg` | grau, sul negativo | Astronomia do FAO-56 |
| `altitude_m` | m | Pressão atmosférica e Rso do FAO-56 |
| `area_m2` | m² | Área da célula |
| `depth_m` | m | Espessura da camada |
| `theta_fc`, `theta_wp`, `theta_dry` | m³/m³ | Capacidade de campo, ponto de murcha e seco ao ar |
| `theta_initial` | m³/m³ | Umidade no início do primeiro dia, entre `theta_dry` e `theta_fc` |
| `curve_number` | adimensional | CN do NRCS do solo nu |
| `kc_max` | adimensional | Kc max da Eq. 72 do FAO-56 |
| `rew_mm` | mm | Água prontamente evaporável. Precisa ser menor que o TEW |
| `weather` | caminho | Série diária, relativa à pasta do cenário. Caminho absoluto é erro |

**Série diária.** CSV com cabeçalho e os nomes de variável da grade BR-DWGD `date` (AAAA-MM-DD), `pr`, `Tmax`, `Tmin`, `Rs`, `RH`, `u2` e a coluna opcional `ETo`, em qualquer ordem. Linha que começa com `#` e linha em branco são puladas. Coluna desconhecida ou repetida é erro. As datas são consecutivas, sem falha. Valor vazio ou não numérico é erro. Também é erro `pr`, `Rs` ou `u2` negativo, `RH` fora de 0 a 100 e `Tmax` menor que `Tmin`.

**Ligação dos modelos.** O executável não acrescenta modelo nem número agronômico.
1. ea vem da RH média pela Eq. 19 do FAO-56.
2. ET0 vem da cadeia diária `fao56::et0_day` com G = 0.
3. A evaporação potencial é `kc_max` × ET0. É a Eq. 71 a 73 do FAO-56 com Kcb = 0 e few = 1.
4. O dreno de evaporação usa p = REW/TEW, com TEW = (`theta_fc` − `theta_dry`) × `depth_m` × 1000 mm. A camada inteira faz o papel da camada evaporante [MODELO] (decisão 73; `BASE_MODELOS` §10, linha 21).
5. A chuva é o `pr` da série, dividida pelo CN do núcleo.
6. ET0 negativa para o run com código 3. O balanço de uma camada não tem condensação.

**CSV de saída.** Cabeçalho, uma linha por dia e fim de linha LF. Os números saem com `std::to_chars` em notação fixa com 6 casas (`kDecimals`), sem locale. As colunas em mL são os inteiros do ledger da célula.

`date, doy, pr_mm, tmax_c, tmin_c, rs_mj, rh_pct, u2_ms, ea_kpa, ra_mj, rso_mj, rn_mj, et0_mm, eto_grade_mm, e_pot_mm, kr, evaporation_mm, runoff_mm, drainage_mm, storage_mm, theta, rain_ml, runoff_ml, evaporation_ml, drainage_ml, storage_ml`

A radiação está em MJ m⁻² dia⁻¹ e as lâminas em mm por dia. `storage_mm` e `theta` são a água no fim do dia. `eto_grade_mm` fica vazia quando a série não tem `ETo`. As duas últimas linhas são `# scenario = <name>` e `# ledger_fnv1a64 = <hash>`, com o hash FNV-1a do ledger de água depois do último dia.
