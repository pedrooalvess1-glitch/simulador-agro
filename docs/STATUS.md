# Estado do projeto

> Só o estado atual. O histórico fica no Git. Fases e próximos passos estão no `docs/MAPA_DO_PROJETO.md` e as regras no `CLAUDE.md`.

## 1. Fase atual

**Fase 0, Etapas V e C.** Quatro rodadas de pesquisa estão no `BASE_MODELOS`, com os valores da fase 1 conferidos na publicação original, salvo os de Amirouche 2020 e a base de radiação de Tei 1996, que ficaram sem acesso (`BASE_MODELOS` §10, linhas 19 e 20). As pendências estão na `BASE_MODELOS` §10. A arquitetura de simulação está no `ARQUITETURA_SIMULACAO` e já tem núcleo C++ testado em `engine/native/`, com astronomia, ET0 e balanço hídrico de uma camada conferidos contra os exemplos do FAO-56 e do NRCS. Clima e solo passaram a ser a base do simulador, validada sem cultura na Etapa V. Os cinco cenários de referência estão no catálogo `tools/validacao/cenarios.json`. O fluxo de ingestão de cultura (documento 19) e a interface (documento 13) estão em rascunho. O registro de fontes tem 84<!-- contagem:fontes --> publicações registradas, todas com licença conferida, e 14<!-- contagem:fila --> na fila de verificação, cada uma com a etapa que a usa. As especificações da planta, das daninhas e do relatório de safra da fase 1 foram corrigidas (decisões 60 a 63). Nada é produzido no Godot nesta fase.

**Próximo passo.** V1 e V2 concluídos. As tabelas de Silva, Dalmago, Oliveira Junior e a Tabela 5 de Quaglia estão transcritas dos PDFs. Segue uma sessão `extra` que abre com o T2 (`alto`, kit 1.2.0 com as lições pendentes) como pré-requisito (decisão 85) e depois faz o V3 (documento 22). O V3 também decide as escolhas da `BASE_MODELOS` §10, linhas 23 e 24. Depois vêm V4 e V5 numa sessão `alto`, que dependem dos limites de aceite do V3 (decisão 78), do esquema 2 do catálogo e da série das células (decisão 82).

**Espera o usuário (U3).** A série das células da BR-DWGD e os CSV do km 77 do ORNL pedem o notebook ligado com o app Claude Desktop aberto, antes do V4. O PDF de Espinoza (Cerrado) não abriu em 10/12/2026 porque o site da PAB não respondeu.

## 2. O que existe

| Item | Estado |
|---|---|
| Repositório `pedrooalvess1-glitch/simulador-agro` | Público, MIT. Todo trabalho entra por *branch* + PR. |
| CI (`.github/workflows/ci.yml`) | Links internos; registro de fontes e citações; núcleo C++ no Linux (g++ -O0/-O2, clang++, g++ -march=haswell, erro em ulp) e no Windows (MinGW-w64); Godot fixado. |
| Núcleo C++ (`engine/native/`) | detmath, agenda de eventos, relógio, ledger, alocação por maior resto, RNG de eventos, hash de estado, astronomia e ET0 do FAO-56 (diária e horária) e balanço hídrico de uma camada e o executável `run_scenario` de cenário sem cultura. 97 testes, incluindo os do executável de cenário contra o Exemplo 35 do FAO-56, 1x = 8x = dormir = pular até o evento = save/load os exemplos 8 a 13, 17 a 19 e 37 do FAO-56, os exemplos 10-1 e 10-2 do NEH-630 e o fechamento do ledger sob ações aleatórias. Hash dos vetores do detmath `41cbfb563eb7b91d` igual em todas as configurações Linux e no Windows (MinGW g++ 14.2.0, job do CI). |
| Documentos | `00_INDICE`, `MAPA_DO_PROJETO`, `ARQUITETURA_SIMULACAO`, `BASE_MODELOS`, `DECISOES`, `CONVENCOES`, `GLOSSARIO_DO_PROJETO`, `_MODELO_DOCUMENTO`, `13_INTERFACE` (rascunho, com wireframes em `docs/interface/`), `19_INGESTAO_DE_CULTURA` (rascunho), este arquivo. Os demais documentos 01 a 21 ainda não existem. |
| Registro de fontes | 84<!-- contagem:fontes --> fontes registradas, todas com licença, e 14<!-- contagem:fila --> publicações na fila de verificação (`docs/referencias/fontes.json`), cada uma com a etapa que a usa; da fase 1 só Parton e Logan, de acesso fechado (D8). |
| Time de agentes | Kit `time-de-agentes` (versão no `.claude/time/KIT_MANIFEST`), revisado pelo arquiteto e pelo QA. Fonte selada em `kit/time-de-agentes/`, cópia em `.claude/` com onze agentes e os comandos `/continuar`, `/revisar`, `/registrar-fonte` e `/retrospectiva`. Vínculo com regras de ID em `.claude/time/PROJETO.md` e lições e placar em `.claude/time/LICOES.md`. O CI confere a cópia contra o manifesto e exige versão nova quando a fonte muda. |
| Projeto Godot | Ainda não existe. `packs/` e `art/` só têm a estrutura de pastas. |
| Regra da `main` | *Ruleset* "Proteção da main" ativo. PR, os cinco jobs do CI, histórico linear e só *squash*; sem *push* forçado nem exclusão. *Branch* apagada no *merge*. |

## 3. Ambiente
Mesmo ambiente do `simulador-normas`. O notebook Windows 10 com Radeon R5 integrada e 7,5 GB de RAM é o alvo de desempenho. As ferramentas são instaladas na nuvem a cada sessão por `tools/ambiente/`, com versão e soma conferidas. O núcleo C++ compila com g++, clang++ e MinGW-w64 na nuvem. O Wine não roda na sessão da nuvem, então o teste no Windows é o job do CI. A pasta de testes no notebook será `C:\projetos\simulador-agro-testes`, criada com o primeiro `.exe`.
