# Lições do time

> Lições em vigor neste projeto. O auditor-processo propõe e o orquestrador grava. Lição geral também muda o kit (`PROTOCOLO.md` §10).

## 1. Gerais

| # | Lição | Origem | Onde foi incorporada |
|---|---|---|---|
| G1 | Parâmetro empírico vale só junto com o método e as condições que o geraram | Tb e soma térmica, RUE e base de radiação (PRs #13 e #16) | `PROTOCOLO.md` §5.6; `especialista-dominio` item 2 |
| G2 | Fonte lida só no resumo não sustenta afirmação sobre método, unidade ou base de medida | Base do RUE de Tei 1996 afirmada sem o texto (PR #16) | `PROTOCOLO.md` §5.5; `revisor-dominio` item 6 |
| G3 | Todo efeito mostrado ao usuário final nasce de um mecanismo calculado | Barras de N, V% e temperatura sem função de estresse (PRs #13 e #16) | `PROTOCOLO.md` §5.7; `revisor-dominio` item 5; `designer-ux` item 2 |
| G4 | Número que descreve o repositório diverge quando é escrito à mão em vários lugares | Contagens do registro diferentes no MAPA e no STATUS (PR #13) | `PROTOCOLO.md` §5.10; conferência automática das contagens no `conferir_fontes.py` |
| G5 | A revisão independente pega erros do próprio orquestrador | Três afirmações do PR #13 corrigidas pelo revisor (PR #16) | `PROTOCOLO.md` §6.4 |
| G6 | PR empilhado exige rebase com push forçado, que a sessão recusa | PR #14 | `PROTOCOLO.md` §9.3 |
| G7 | Agente que lê a web para à espera de aprovação do usuário | Revisão do PR #13 | `PROTOCOLO.md` §9.4; `continuar.md` §1.7 |
| G8 | O merge pela API pode ser recusado até o usuário autorizar | PR #13 | `PROTOCOLO.md` §9.2 |
| G9 | Agente escrito para um projeto não se reaproveita em outro | Primeira versão do time (PR #14) | Kit genérico com vínculo no `PROJETO.md` (decisão 66) |

## 2. Do projeto

| Agente | Lição | Origem |
|---|---|---|
| `especialista-dominio` | Cada relógio térmico guarda Tb, Tu e método de cálculo. A fenologia e o dossel da alface usam relógios diferentes | PR #16 |
| `revisor-dominio` | Conferir se pares de parâmetros vêm da mesma calibração (Tb com soma térmica, RUE com k, CGC com o relógio do dossel) | PR #16 |
| `curador-fontes` | Tei 1996 tem acesso fechado e Amirouche 2020 não abriu pelo IntechOpen nem pelo DOI. Os dois continuam pendentes | Revisão do PR #13 |

## 3. Placar

| Agente | Chamadas | Aprovado de primeira | Defeitos pegos | Defeitos escapados |
|---|---|---|---|---|
| orquestrador | – | 0 de 1 (PR #13) | – | 5 (PR #13) |
| `revisor-dominio` | 1 | – | 11 (PR #13) | 0 |
| `arquiteto` | 0 | – | 0 | 0 |
| `especialista-dominio` | 0 | – | 0 | 0 |
| `curador-fontes` | 0 | – | 0 | 0 |
| `dev` | 0 | – | 0 | 0 |
| `qa` | 0 | – | 0 | 0 |
| `validador` | 0 | – | 0 | 0 |
| `devops` | 0 | – | 0 | 0 |
| `designer-ux` | 0 | – | 0 | 0 |
| `artista-3d` | 0 | – | 0 | 0 |
| `auditor-processo` | 0 | – | 0 | 0 |
