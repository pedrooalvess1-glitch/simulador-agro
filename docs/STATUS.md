# Estado do projeto

> Só o estado atual. O histórico fica no Git. Fases e próximos passos estão no `docs/MAPA_DO_PROJETO.md` e as regras no `CLAUDE.md`.

## 1. Fase atual

**Fase 0, Etapas B, V e C.** Quatro rodadas de pesquisa estão no `BASE_MODELOS`, com a maior parte dos valores da fase 1 conferida na publicação original. As pendências estão na `BASE_MODELOS` §10. A arquitetura de simulação está no `ARQUITETURA_SIMULACAO` e já tem núcleo C++ testado em `engine/native/`. Clima e solo passaram a ser a base do simulador, validada sem cultura na Etapa V. O fluxo de ingestão de cultura (documento 19) e a interface (documento 13) estão em rascunho. O registro de fontes tem 59<!-- contagem:fontes --> publicações registradas e 24<!-- contagem:fila --> na fila de verificação. As especificações da planta, das daninhas e do relatório de safra da fase 1 foram corrigidas (decisões 60 a 63). Nada é produzido no Godot nesta fase.

**Próximo passo.** B5 e V4 (astronomia e ET0 no núcleo, testadas contra os exemplos do FAO-56, esforço `extra`). Em paralelo, B1 (fila do registro e pendências da `BASE_MODELOS` §10, esforço `alto`) e V1 a V3 (cenários de referência e documento 22).

## 2. O que existe

| Item | Estado |
|---|---|
| Repositório `pedrooalvess1-glitch/simulador-agro` | Público, MIT. Todo trabalho entra por *branch* + PR. |
| CI (`.github/workflows/ci.yml`) | Links internos; registro de fontes e citações; núcleo C++ no Linux (g++ -O0/-O2, clang++, g++ -march=haswell, erro em ulp) e no Windows (MinGW-w64); Godot fixado. |
| Núcleo C++ (`engine/native/`) | detmath, agenda de eventos, relógio, ledger, alocação por maior resto, RNG de eventos e hash de estado. 15 testes, incluindo 1x = 8x = dormir = pular até o evento = save/load. Hash dos vetores do detmath `41cbfb563eb7b91d` igual em todas as configurações Linux e no Windows (MinGW g++ 14.2.0, job do CI). |
| Documentos | `00_INDICE`, `MAPA_DO_PROJETO`, `ARQUITETURA_SIMULACAO`, `BASE_MODELOS`, `DECISOES`, `CONVENCOES`, `GLOSSARIO_DO_PROJETO`, `_MODELO_DOCUMENTO`, `13_INTERFACE` (rascunho, com wireframes em `docs/interface/`), `19_INGESTAO_DE_CULTURA` (rascunho), este arquivo. Os demais documentos 01 a 21 ainda não existem. |
| Registro de fontes | 59<!-- contagem:fontes --> fontes registradas e 24<!-- contagem:fila --> publicações na fila de verificação (`docs/referencias/fontes.json`). |
| Time de agentes | Kit `time-de-agentes` (versão no `.claude/time/KIT_MANIFEST`), revisado pelo arquiteto e pelo QA. Fonte selada em `kit/time-de-agentes/`, cópia em `.claude/` com onze agentes e os comandos `/continuar`, `/revisar`, `/registrar-fonte` e `/retrospectiva`. Vínculo com regras de ID em `.claude/time/PROJETO.md` e lições e placar em `.claude/time/LICOES.md`. O CI confere a cópia contra o manifesto e exige versão nova quando a fonte muda. |
| Projeto Godot | Ainda não existe. `packs/` e `art/` só têm a estrutura de pastas. |
| Regra da `main` | *Ruleset* "Proteção da main" ativo. PR, os cinco jobs do CI, histórico linear e só *squash*; sem *push* forçado nem exclusão. *Branch* apagada no *merge*. |

## 3. Ambiente
Mesmo ambiente do `simulador-normas`. O notebook Windows 10 com Radeon R5 integrada e 7,5 GB de RAM é o alvo de desempenho. As ferramentas são instaladas na nuvem a cada sessão por `tools/ambiente/`, com versão e soma conferidas. O núcleo C++ compila com g++, clang++ e MinGW-w64 na nuvem. O Wine não roda na sessão da nuvem, então o teste no Windows é o job do CI. A pasta de testes no notebook será `C:\projetos\simulador-agro-testes`, criada com o primeiro `.exe`.
