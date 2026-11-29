# Lições do time

> Lições em vigor neste projeto. O auditor-processo propõe e o orquestrador grava. Lição geral também muda a fonte do kit (`PROTOCOLO.md` §10).

## 1. Gerais

| # | Lição | Origem | Onde foi incorporada |
|---|---|---|---|
| G1 | Parâmetro empírico vale só junto com o método e as condições que o geraram | Tb e soma térmica, RUE e base de radiação (PRs #13 e #16) | `PROTOCOLO.md` §5.6; `especialista-dominio` item 2 |
| G2 | Fonte lida só no resumo não sustenta afirmação sobre método, unidade ou base de medida | Base do RUE de Tei 1996 afirmada sem o texto (PR #16) | `PROTOCOLO.md` §5.5; `revisor-dominio` item 6 |
| G3 | Resultado ou explicação entregue ao usuário nasce de cálculo, dado ou fonte | Barras de N, V% e temperatura sem função de estresse (PRs #13 e #16) | `PROTOCOLO.md` §5.7; `revisor-dominio` item 5; `designer-ux` item 2 |
| G4 | Número que descreve o repositório diverge quando é escrito à mão em vários lugares | Contagens do registro diferentes no MAPA e no STATUS (PR #13) | `PROTOCOLO.md` §5.10; marcadores de contagem conferidos pelo `conferir_fontes.py` |
| G5 | A revisão independente pega erros do próprio orquestrador | PR #13 corrigido pelo revisor (PR #16); kit 1.0.0 corrigido pelo arquiteto e pelo QA (T1) | `PROTOCOLO.md` §6.4 |
| G6 | PR empilhado exige rebase com push forçado, que a sessão recusa | PR #14 | `PROTOCOLO.md` §9.3 |
| G7 | Agente que lê a web para à espera de aprovação do usuário | Revisão do PR #13 | `PROTOCOLO.md` §9.4; `continuar.md` §1.7 |
| G8 | O merge pela API pode ser recusado até o usuário autorizar | PR #13 | `PROTOCOLO.md` §9.2 |
| G9 | Agente escrito para um projeto não se reaproveita em outro | Primeira versão do time (PR #14) | Kit genérico com vínculo no `PROJETO.md` (decisão 66) |
| G10 | A sessão pode recusar `isolation: worktree` | QA do passo T1 | `PROTOCOLO.md` §7.3 e §9.5 |
| G11 | Depois de reinstalar o kit, os agentes da mesma sessão rodam com as instruções antigas | Arquiteto e QA do passo T1 rodaram com os arquivos da versão anterior | `PROTOCOLO.md` §9.6; `retrospectiva.md` item 9 |
| G12 | Lista com item vazio não é lista preenchida | QA do passo T1 | `conferir_time.py` (item vazio é erro) |
| G13 | Regra escrita no protocolo e regra no código divergem quando ficam em dois lugares | Veredito "sempre" no protocolo e só ao concluir no código (QA do T1) | Teste do kit compara o código com a tabela do `PROTOCOLO.md` §1 e com os marcadores do §3 e §4 |
| G14 | Busca de contagem por frase pega frase de outro assunto e perde redação diferente | QA do passo T1 | Marcadores de contagem no `STATUS` (decisão 68) |
| G15 | Cópia instalada só é confiável se o próprio projeto puder conferir os hashes | Arquiteto do passo T1 (A2) | `KIT_MANIFEST` e `PROTOCOLO.md` §10.6 |
| G16 | Contrato de relatório sem commit, sem arquivos alterados e sem resposta às regras não é auditável | Arquiteto do passo T1 (M1, M2 e item 3) | `PROTOCOLO.md` §4 |

## 2. Do projeto

| Agente | Lição | Origem | Onde foi incorporada |
|---|---|---|---|
| `especialista-dominio` | Cada relógio térmico guarda Tb, Tu e método de cálculo | PR #16 | `PROJETO.md` `ESP-1` |
| `revisor-dominio` | Conferir se pares de parâmetros vêm da mesma calibração | PR #16 | `PROJETO.md` `REV-2` |
| `curador-fontes` | Tei 1996 tem acesso fechado e Amirouche 2020 não abriu pelo IntechOpen nem pelo DOI | Revisão do PR #13 | `BASE_MODELOS` §10 |
| `arquiteto` | Revisão de ferramenta ou de processo também tem regra de arquitetura a conferir | Arquiteto do passo T1 | `PROJETO.md` `ARQ-4` |

## 3. Placar

| Agente | Chamadas | Aprovado de primeira | Defeitos pegos | Defeitos escapados | Tokens |
|---|---|---|---|---|---|
| `orquestrador` | – | 0 de 2 (PR #13, kit T1) | – | 40 (5 no PR #13, 35 no kit T1) | – |
| `revisor-dominio` | 1 | – | 11 (PR #13) | 0 | 65 mil |
| `arquiteto` | 1 | – | 14 (kit T1) | 0 | 92 mil |
| `qa` | 1 | – | 22 (kit T1) | 0 | 82 mil |
| `especialista-dominio` | 0 | – | 0 | 0 | 0 |
| `curador-fontes` | 0 | – | 0 | 0 | 0 |
| `dev` | 0 | – | 0 | 0 | 0 |
| `validador` | 0 | – | 0 | 0 | 0 |
| `devops` | 0 | – | 0 | 0 | 0 |
| `designer-ux` | 0 | – | 0 | 0 | 0 |
| `artista-3d` | 0 | – | 0 | 0 | 0 |
| `auditor-processo` | 0 | – | 0 | 0 | 0 |
