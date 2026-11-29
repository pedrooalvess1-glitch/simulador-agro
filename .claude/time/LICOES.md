# Lições do time

> Lições em vigor neste projeto. O auditor-processo propõe e o orquestrador grava. Lição geral também muda a fonte do kit (`PROTOCOLO.md` §10).

## 1. Gerais

| # | Lição | Origem | Onde foi incorporada |
|---|---|---|---|
| G1 | Parâmetro empírico vale só junto com o método e as condições que o geraram | Tb e soma térmica, RUE e base de radiação (PRs #13 e #16) | `PROTOCOLO.md` §5.6; `especialista-dominio` item 2 |
| G2 | Fonte lida só no resumo não sustenta afirmação sobre método, unidade ou base de medida | Base do RUE de Tei 1996 afirmada sem o texto (PR #16) | `PROTOCOLO.md` §5.5; `revisor-dominio` item 7 |
| G3 | Resultado ou explicação entregue ao usuário nasce de cálculo, dado ou fonte | Barras de N, V% e temperatura sem função de estresse (PRs #13 e #16) | `PROTOCOLO.md` §5.7; `revisor-dominio` item 6; `designer-ux` item 2 |
| G4 | Número que descreve o repositório diverge quando é escrito à mão em vários lugares | Contagens do registro diferentes no MAPA e no STATUS (PR #13) | `PROTOCOLO.md` §5.10; marcadores de contagem conferidos pelo `conferir_fontes.py` |
| G5 | A revisão independente pega erros do próprio orquestrador | PR #13 corrigido pelo revisor (PR #16); kit 1.0.0 corrigido pelo arquiteto e pelo QA (T1) | `PROTOCOLO.md` §6.4 |
| G6 | PR empilhado exige rebase com push forçado, que a sessão recusa | PR #14 | `PROTOCOLO.md` §9.3 |
| G7 | Agente que lê a web para à espera de aprovação do usuário | Revisão do PR #13 | `PROTOCOLO.md` §9.4; `continuar.md` §1.8 |
| G8 | O merge pela API pode ser recusado até o usuário autorizar | PR #13 | `PROTOCOLO.md` §9.2 (texto novo na G27) |
| G9 | Agente escrito para um projeto não se reaproveita em outro | Primeira versão do time (PR #14) | Kit genérico com vínculo no `PROJETO.md` (decisão 66) |
| G10 | A sessão pode recusar `isolation: worktree` | QA do passo T1 | `PROTOCOLO.md` §7.3 e §9.5 |
| G11 | Depois de reinstalar o kit, os agentes da mesma sessão rodam com as instruções antigas | Arquiteto e QA do passo T1 rodaram com os arquivos da versão anterior | `PROTOCOLO.md` §9.6; `retrospectiva.md` item 9 |
| G12 | Lista com item vazio não é lista preenchida | QA do passo T1 | `conferir_time.py` (item vazio é erro) |
| G13 | Regra escrita no protocolo e regra no código divergem quando ficam em dois lugares | Veredito "sempre" no protocolo e só ao concluir no código (QA do T1); reincidente na rodada 3 e no delta | Teste do kit compara o código com a tabela do `PROTOCOLO.md` §1 e com os marcadores do §3 e §4; pendente K7 (T2) |
| G14 | Busca de contagem por frase pega frase de outro assunto e perde redação diferente | QA do passo T1 | Marcadores de contagem no `STATUS` (decisão 68) |
| G15 | Cópia instalada só é confiável se o próprio projeto puder conferir os hashes | Arquiteto do passo T1 (A2) | `KIT_MANIFEST` e `PROTOCOLO.md` §10.6 |
| G16 | Contrato de relatório sem commit, sem arquivos alterados e sem resposta às regras não é auditável | Arquiteto do passo T1 (M1, M2 e item 3) | `PROTOCOLO.md` §4 |
| G17 | Trocar um mecanismo de verificação sem testar o caso que o antigo cobria abre regressão | Arquiteto, segunda rodada do T1 (N1) | `PROTOCOLO.md` §10.7; teste "cópia editada com hash regravado" |
| G18 | Revisor só de leitura na pasta viva vê trabalho em andamento de outro agente | Arquiteto, segunda rodada do T1 | `PROTOCOLO.md` §7.4 e campo `retrato` do pedido |
| G19 | A segunda revisão precisa da resposta literal da primeira, não de paráfrase | Arquiteto, segunda rodada do T1; reincidente na rodada 3 e na retrospectiva | `PROTOCOLO.md` §4.10; `continuar.md` §2.8; pendente K5 (T2) |
| G20 | Arquivo declarado em `alterados` só é confiável conferido contra o git | Arquiteto, segunda rodada do T1 (N7) | `conferir_time.py relatorio --antes` |
| G21 | O selo sem a versão da base trava toda correção de uma versão ainda não publicada | Arquiteto, segunda rodada do T1 (N4) | `conferir_time.py selar --base` |
| G22 | Hash de bytes crus acusa CRLF de um clone no Windows como edição | Arquiteto, segunda rodada do T1 (N3) | Hash com fim de linha normalizado |
| G23 | O teste do QA também pode estar errado; o autor corrige a asserção, comenta e devolve ao QA | Caso "arquivo novo não rastreado" da segunda rodada do T1 | `PROTOCOLO.md` §5.9 |
| G24 | O `--antes` vale só na pasta onde o agente trabalhou; cada worktree tem índice próprio | Arquiteto, terceira rodada do T1 (R1), confirmado pelo orquestrador | `PROTOCOLO.md` §4.9 e §7.6; `continuar.md` §2.4 e §2.6; `revisar.md` §7 e §8; teste com `git worktree add --detach` |
| G25 | Defeito conhecido que não bloqueia precisa de lugar próprio no teste, separado da falha | QA, terceira rodada do T1 | Helper `limite()` nos testes do kit e do `conferir_fontes.py` |
| G26 | Sessão que parte do documento de estado da base sem listar os PRs abertos refaz trabalho pronto e duplica IDs sequenciais | Pilha #8 a #12 aberta de 23/11 a 29/11; B1 refeito nos PRs #13 e #16; decisões 60 a 63 em dobro (integração #18) | `continuar.md` §1.3 e §3.2; `retrospectiva.md` item 2 |
| G27 | Ação recusada pela API sai por outro canal do ambiente antes de virar tarefa do usuário | Merge do PR #18 | `PROTOCOLO.md` §8 (P3) e §9.2; `PROJETO.md` §6.2 |
| G28 | Integração de trabalho antigo também passa pela cadeia | PR #18 sem revisor | `PROTOCOLO.md` §2.6 |
| G29 | Lição só conta como incorporada quando o caso que a originou está num teste que falha sem a correção | Lição REV18 dada como fechada no PR #21 sem pegar a menção pelo nome (retrospectiva do PR #21, A1) | Pendente no T2 (`PROTOCOLO.md` §10.8) |
| G30 | Reaplicar commits com `git am` ou rebase muda o SHA e a aprovação deixa de apontar para o HEAD; o conteúdo se confere pela árvore (`git rev-parse <commit>^{tree}`) | Aprovação do qa no PR #21 com SHA fora do histórico e árvore igual (A2) | Pendente no T2 (subcomando `conferir_time.py aprovacoes`; `continuar.md` §2.10) |
| G31 | Na cadeia `médio` o orquestrador sozinho edita só os arquivos dele; arquivo de outro papel tem o dono como autor ou revisor do delta | PR #21 (A3) | Pendente no T2 (`PROTOCOLO.md` §2 e subcomando `donos`) |
| G32 | O documento de estado diz os IDs e o esforço do próximo passo; pedido com passo fora do plano ou de esforço maior que o da sessão é avisado | Sessão `médio` com trabalho rotulado V1 (A4) | `tools/conferir_fontes.py` confere o "Próximo passo" do `STATUS`; pendente no T2 (`continuar.md` §2.12 e `conferir_time.py pedido`) |
| G33 | Corpo de PR sem o bloco `relatorio` de cada agente perde as ressalvas para a retrospectiva | R1 a R6 do PR #20 sem texto publicado (A7); reincide a G19 | Pendente no T2 (subcomando `conferir_time.py corpo-pr`) |
| G34 | Sem a API, `git ls-remote --heads origin` mostra branches, não PRs; toda branch além da base conta como PR possivelmente aberto até a API voltar | Início da sessão do PR #21 (A8) | Pendente no T2 (`continuar.md` §1.3) |
| G35 | Ressalva de um veredito `aprovado_com_ressalvas` de rodada completa volta a quem aprovou como delta; só ressalva baixa achada na conferência de delta fica para o auditor, com o texto literal no PR | R1 a R6 do PR #20 aplicadas fora do escopo da decisão 71 (B1) | Pendente no T2 (`PROTOCOLO.md` §2.3) |
| G36 | A retrospectiva junta as respostas guardadas das sessões que terminaram sem retrospectiva, ou registra que se perderam; o auditor confere com `git cat-file` cada commit de aprovação | Lições do auditor-processo na retrospectiva do PR #21 | Pendente no T2 (`retrospectiva.md` item 1; `auditor-processo.md`) |

## 2. Do projeto

| Agente | Lição | Origem | Onde foi incorporada |
|---|---|---|---|
| `especialista-dominio` | Cada relógio térmico guarda Tb, Tu e método de cálculo | PR #16 | `PROJETO.md` `ESP-1` |
| `revisor-dominio` | Conferir se pares de parâmetros vêm da mesma calibração | PR #16 | `PROJETO.md` `REV-2` |
| `curador-fontes` | Tei 1996 tem acesso fechado e Amirouche 2020 não abriu pelo IntechOpen nem pelo DOI | Revisão do PR #13 | `BASE_MODELOS` §10, linhas 19 (Tei) e 20 (Amirouche) |
| `arquiteto` | Revisão de ferramenta ou de processo também tem regra de arquitetura a conferir | Arquiteto do passo T1 | `PROJETO.md` `ARQ-4` |
| `qa` | O verificador de fontes do projeto tinha falsos negativos antigos (citação malformada, campo numérico, fonte em lista, marcador malformado, arquivo fora de UTF-8) | QA, segunda e terceira rodadas do T1 | `tools/conferir_fontes.py` e os casos de `tools/test_conferir_fontes.py` |
| `revisor-dominio` | Corrigir o rótulo de uma fonte pendente exige varrer todas as menções dela, inclusive as que citam a fonte pelo nome | REV18 (Amirouche nas linhas 169 a 188) | `tools/conferir_fontes.py` (item 5) só para citações com `[FONTE:ID]`; `referencias/FONTES.md` §3, regra 7. A menção só pelo nome (autor ou editora) e os `.json` de `packs/` ficam como limite em `tools/test_conferir_fontes.py` |
| `qa` | Relatório com caminho absoluto em `alterados` e lista vazia sem `- nenhum` é barrado pelo verificador | REV18 | Pedido ao agente lembra caminho relativo e `- nenhum` |
| `qa` | Número de decisão repetido e `etapa` da fila inexistente no MAPA não eram conferidos | Defeitos 3 e 6 da integração (retrospectiva INT1) | `tools/conferir_fontes.py` e os casos de `tools/test_conferir_fontes.py`; `PROJETO.md` §3 (dono) |
| `qa` | QA-1 a QA-3 não cobriam revisão de ferramenta; as quatro chamadas do T1 responderam nao_se_aplica | Auditor-processo, retrospectiva do T1 | `PROJETO.md` `QA-4` |
| `qa` | Ressalva baixa leva o caso negativo no teste; regra de comportamento nova vira decisão | Rótulo na mesma linha e caixa do rótulo no PR #21 (A5) | `tools/test_conferir_fontes.py`; decisão 79 |
| `qa` | A lista de entradas hostis não citava rótulo ou marcador em outra caixa | Defeito de caixa no código do orquestrador no PR #21 (A6) | `PROJETO.md` `QA-4` |
| `revisor-dominio` | Ressalvas aplicadas depois da aprovação sem voltar ao revisor deixaram dois pontos sem revisão: a frase de A1 na p. 1302 antes de Giancotti aparecer (`BASE_MODELOS` §4, item da curva de convivência) e a §10, linha 17, que dá Giancotti como conferida com pendência no registro | Retrospectiva do PR #21 (B2 e B3) | Pendente. O revisor-dominio confere no próximo passo que mexer na `BASE_MODELOS` |

## 3. Placar

Defeito escapado é achado de um revisor sobre o trabalho entregue pelo agente. Limite registrado no teste conta à parte, como achado do QA.

| Agente | Chamadas | Aprovado de primeira | Defeitos pegos | Defeitos escapados | Tokens |
|---|---|---|---|---|---|
| `orquestrador` | – | 0 de 8 (PR #13; kit T1 rodadas 1, 2 e 3 e delta; integração #18; REV18 no PR #20; qa no PR #21) | – | 124 (5 no PR #13; 35, 27, 21, 3 e 12 no kit T1; 5 na integração #18; 8 e 6 na REV18; 2 no PR #21) | não medido |
| `revisor-dominio` | 3 | – | 25 (11 no PR #13; 8 e 6 na REV18) | 0 | 65 mil (REV18 sem medida) |
| `arquiteto` | 4 | – | 30 (14, 9, 4 e 3 no kit T1) | 2 (N3 só visto no delta; contradição §2 × §7.1) | 448 mil |
| `qa` | 6 | – | 67 (22, 18, 17 limites e 0 no kit T1; 9 no QA do #18; 1 no PR #21) | 3 (asserção impossível; N1 aprovado no delta; caso de origem da lição REV18 sem teste no PR #21) | 456 mil (QA do #18 sem medida) |
| `auditor-processo` | 3 | – | 24 (12 na retrospectiva do T1; 3 na da integração; 9 na do PR #21) | 0 | 392 mil (162 mil, 79 mil e 151 mil) |
| `especialista-dominio` | 0 | – | 0 | 0 | 0 |
| `curador-fontes` | 0 | – | 0 | 0 | 0 |
| `dev` | 0 | – | 0 | 0 | 0 |
| `validador` | 0 | – | 0 | 0 | 0 |
| `devops` | 0 | – | 0 | 0 | 0 |
| `designer-ux` | 0 | – | 0 | 0 | 0 |
| `artista-3d` | 0 | – | 0 | 0 | 0 |
