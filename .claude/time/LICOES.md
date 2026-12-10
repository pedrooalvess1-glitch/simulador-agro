# Lições do time

> Lições em vigor neste projeto. O auditor-processo propõe e o orquestrador grava. Lição geral também muda a fonte do kit (`PROTOCOLO.md` §10).

## 1. Gerais

| # | Lição | Origem | Onde foi incorporada |
|---|---|---|---|
| G1 | Parâmetro empírico vale só junto com o método e as condições que o geraram | Tb e soma térmica, RUE e base de radiação (PRs #13 e #16) | `PROTOCOLO.md` §5.6; `especialista-dominio` item 2 |
| G2 | Fonte lida só no resumo não sustenta afirmação sobre método, unidade ou base de medida | Base do RUE de Tei 1996 afirmada sem o texto (PR #16) | `PROTOCOLO.md` §5.5; `revisor-dominio` item 7 |
| G3 | Resultado ou explicação entregue ao usuário nasce de cálculo, dado ou fonte | Barras de N, V% e temperatura sem função de estresse (PRs #13 e #16) | `PROTOCOLO.md` §5.7; `revisor-dominio` item 6; `designer-ux` item 2 |
| G4 | Número que descreve o repositório diverge quando é escrito à mão em vários lugares | Contagens do registro diferentes no MAPA e no STATUS (PR #13); reincidente no V1 (A8 do catálogo) e no V2 (B2, três cópias da lista de chaves) | `PROTOCOLO.md` §5.10; marcadores de contagem conferidos pelo `conferir_fontes.py` |
| G5 | A revisão independente pega erros do próprio orquestrador | PR #13 corrigido pelo revisor (PR #16); kit 1.0.0 corrigido pelo arquiteto e pelo QA (T1) | `PROTOCOLO.md` §6.4 |
| G6 | PR empilhado exige rebase com push forçado, que a sessão recusa | PR #14 | `PROTOCOLO.md` §9.3 |
| G7 | Agente que lê a web para à espera de aprovação do usuário | Revisão do PR #13 | `PROTOCOLO.md` §9.4; `continuar.md` §1.8 |
| G8 | O merge pela API pode ser recusado até o usuário autorizar | PR #13 | `PROTOCOLO.md` §9.2 (texto novo na G27) |
| G9 | Agente escrito para um projeto não se reaproveita em outro | Primeira versão do time (PR #14) | Kit genérico com vínculo no `PROJETO.md` (decisão 66) |
| G10 | A sessão pode recusar `isolation: worktree` | QA do passo T1 | `PROTOCOLO.md` §7.3 e §9.5 |
| G11 | Depois de reinstalar o kit, os agentes da mesma sessão rodam com as instruções antigas | Arquiteto e QA do passo T1 rodaram com os arquivos da versão anterior | `PROTOCOLO.md` §9.6; `retrospectiva.md` item 9 |
| G12 | Lista com item vazio não é lista preenchida | QA do passo T1 | `conferir_time.py` (item vazio é erro) |
| G13 | Regra escrita no protocolo e regra no código divergem quando ficam em dois lugares | Veredito "sempre" no protocolo e só ao concluir no código (QA do T1); reincidente na rodada 3 e no delta; reincidente na decisão 81 do V1 (A1 do arquiteto) | Teste do kit compara o código com a tabela do `PROTOCOLO.md` §1 e com os marcadores do §3 e §4; pendente K7 (T2) |
| G14 | Busca de contagem por frase pega frase de outro assunto e perde redação diferente | QA do passo T1 | Marcadores de contagem no `STATUS` (decisão 68) |
| G15 | Cópia instalada só é confiável se o próprio projeto puder conferir os hashes | Arquiteto do passo T1 (A2) | `KIT_MANIFEST` e `PROTOCOLO.md` §10.6 |
| G16 | Contrato de relatório sem commit, sem arquivos alterados e sem resposta às regras não é auditável | Arquiteto do passo T1 (M1, M2 e item 3) | `PROTOCOLO.md` §4 |
| G17 | Trocar um mecanismo de verificação sem testar o caso que o antigo cobria abre regressão | Arquiteto, segunda rodada do T1 (N1) | `PROTOCOLO.md` §10.7; teste "cópia editada com hash regravado" |
| G18 | Revisor só de leitura na pasta viva vê trabalho em andamento de outro agente | Arquiteto, segunda rodada do T1 | `PROTOCOLO.md` §7.4 e campo `retrato` do pedido |
| G19 | A segunda revisão precisa da resposta literal da primeira, não de paráfrase | Arquiteto, segunda rodada do T1; reincidente na rodada 3 e na retrospectiva; reincidente na lista de correções do V1 (contagem de Dalmago) | `PROTOCOLO.md` §4.10; `continuar.md` §2.8; pendente K5 (T2) |
| G20 | Arquivo declarado em `alterados` só é confiável conferido contra o git | Arquiteto, segunda rodada do T1 (N7) | `conferir_time.py relatorio --antes` |
| G21 | O selo sem a versão da base trava toda correção de uma versão ainda não publicada | Arquiteto, segunda rodada do T1 (N4) | `conferir_time.py selar --base` |
| G22 | Hash de bytes crus acusa CRLF de um clone no Windows como edição | Arquiteto, segunda rodada do T1 (N3) | Hash com fim de linha normalizado |
| G23 | O teste do QA também pode estar errado; o autor corrige a asserção, comenta e devolve ao QA | Caso "arquivo novo não rastreado" da segunda rodada do T1 | `PROTOCOLO.md` §5.9 |
| G24 | O `--antes` vale só na pasta onde o agente trabalhou; cada worktree tem índice próprio | Arquiteto, terceira rodada do T1 (R1), confirmado pelo orquestrador | `PROTOCOLO.md` §4.9 e §7.6; `continuar.md` §2.4 e §2.6; `revisar.md` §7 e §8; teste com `git worktree add --detach` |
| G25 | Defeito conhecido que não bloqueia precisa de lugar próprio no teste, separado da falha | QA, terceira rodada do T1 | Helper `limite()` nos testes do kit e do `conferir_fontes.py` |
| G26 | Sessão que parte do documento de estado da base sem listar os PRs abertos refaz trabalho pronto e duplica IDs sequenciais | Pilha #8 a #12 aberta de 23/11 a 29/11; B1 refeito nos PRs #13 e #16; decisões 60 a 63 em dobro (integração #18) | `continuar.md` §1.3 e §3.2; `retrospectiva.md` item 2 |
| G27 | Ação recusada pela API sai por outro canal do ambiente antes de virar tarefa do usuário | Merge do PR #18 | `PROTOCOLO.md` §8 (P3) e §9.2; `PROJETO.md` §6.2; limitada pela G43 |
| G28 | Integração de trabalho antigo também passa pela cadeia | PR #18 sem revisor | `PROTOCOLO.md` §2.6 |
| G29 | Lição só conta como incorporada quando o caso que a originou está num teste que falha sem a correção. Quando o caso é conteúdo de documento, conta a conferência do revisor com caminho:linha. Decisão que atribui regra a uma ferramenta cita o caso de teste | Lição REV18 dada como fechada no PR #21 sem pegar a menção pelo nome (retrospectiva do PR #21, A1) | Pendente no T2 (`PROTOCOLO.md` §10.8) |
| G30 | Reaplicar commits com `git am` ou rebase muda o SHA e a aprovação deixa de apontar para o HEAD; o conteúdo se confere pela árvore (`git rev-parse <commit>^{tree}`) | Aprovação do qa no PR #21 com SHA fora do histórico e árvore igual (A2); reincidente no #23 (arquiteto em 28d6d0a e qa em 1d419a5, HEAD 48abf6b) | Pendente no T2 (subcomando `conferir_time.py aprovacoes`; `continuar.md` §2.10) |
| G31 | Na cadeia `médio` o orquestrador sozinho edita só os arquivos dele; arquivo de outro papel tem o dono como autor ou revisor do delta | PR #21 (A3) | Pendente no T2 (`PROTOCOLO.md` §2 e subcomando `donos`) |
| G32 | O documento de estado diz os IDs e o esforço do próximo passo; pedido com passo fora do plano ou de esforço maior que o da sessão é avisado | Sessão `médio` com trabalho rotulado V1 (A4) | `tools/conferir_fontes.py` confere o "Próximo passo" do `STATUS`; pendente no T2 (`continuar.md` §2.12 e `conferir_time.py pedido`) |
| G33 | Corpo de PR sem o bloco `relatorio` de cada agente perde as ressalvas para a retrospectiva | R1 a R6 do PR #20 sem texto publicado (A7); reincide a G19 | Pendente no T2 (subcomando `conferir_time.py corpo-pr`) |
| G34 | Sem a API, `git ls-remote --heads origin` mostra branches, não PRs; toda branch além da base conta como PR possivelmente aberto até a API voltar | Início da sessão do PR #21 (A8) | Pendente no T2 (`continuar.md` §1.3) |
| G35 | Ressalva de um veredito `aprovado_com_ressalvas` de rodada completa volta a quem aprovou como delta; só ressalva baixa achada na conferência de delta fica para o auditor, com o texto literal no PR | R1 a R6 do PR #20 aplicadas fora do escopo da decisão 71 (B1); reincidente no #23 (48abf6b) | Pendente no T2 (`PROTOCOLO.md` §2.3) |
| G36 | A retrospectiva junta as respostas guardadas das sessões que terminaram sem retrospectiva, ou registra que se perderam; o auditor confere com `git cat-file` cada commit de aprovação | Lições do auditor-processo na retrospectiva do PR #21 | Pendente no T2 (`retrospectiva.md` item 1; `auditor-processo.md`) |
| G37 | Passos que dividem um contrato ou um documento de estado não correm em branches paralelas. O segundo nasce do merge do primeiro ou entra na mesma branch. O pedido só cita o que existe na base dele | V1 e V2 em paralelo (#23 e #24). Decisão 80 citada ao dev sem existir na base. Lista de chaves do V2 copiada no README do V1 e envelhecida (B2). R2 sem conferência. Três conflitos em STATUS, MAPA e DECISOES | Pendente no T2 (`PROTOCOLO.md` §7.1 e §7.3; `continuar.md` §1.6 e §2.1; `conferir_time.py pedido` barra decisão citada que não existe na base) |
| G38 | O pedido do revisor-dominio fica numa pasta sem resposta de autor. O pedido do arquiteto não aponta resposta de autor | Revisor do V2 leu o pedido e a resposta do dev na mesma pasta. Arquiteto do V2 recebeu o 01-dev.md inteiro. O verificador aceitou os dois | Pendente no T2 (`conferir_time.py pedido`; `continuar.md` §2.2; `revisor-dominio.md`) |
| G39 | Passo `alto` que cria formato de arquivo ou contrato novo chama o arquiteto para o desenho antes do autor. A revisão no fim continua | M1 a M4 do V2 depois de 27 testes do qa. O formato novo quebrou 20 casos e reescreveu 650 linhas do teste hostil. A4, A9 e A12 do V1 | Pendente no T2 (`PROTOCOLO.md` §2, linha `alto`) |
| G40 | Bloco recusado pelo verificador não entra no PR com observação. O corpo do PR passa pelo verificador bloco a bloco e a contagem de recusas sai do script | Quatro blocos do #24 falham, dois sem observação; a lista do orquestrador dizia um | Pendente no T2 (subcomando `corpo-pr` da G33 roda `relatorio` em cada bloco; `continuar.md` §2.6) |
| G41 | Autor com regra violada usa `bloqueado` e diz em `nao_conferido` o arquivo e o dono da causa | Dev do V2 com DEV-NUCLEO-4 violada pelo teste do qa; o §4.5 e o §1 não deixam combinação válida | Pendente no T2 (`PROTOCOLO.md` §4.5) |
| G42 | O §2.3 vale só no PR da ressalva. Ressalva baixa não corrigida vira, no mesmo PR, linha com ID e texto literal num lugar com passo. Texto sem teste possível é conferido pelo auditor por caminho:linha | N1 do arquiteto do V1 adiado sem registro. B2 do V2, de rodada completa, aplicado no #23 depois da última aprovação (48abf6b) | Pendente no T2 (`PROTOCOLO.md` §2.3, junto com a G35) |
| G43 | Recusa do classificador de permissões não se contorna por outro canal. A ação fica pronta e vira P2 ou P3. Só limite técnico da API sai por outro canal | Merge do #23 e do #24 | Pendente no T2 (`PROTOCOLO.md` §8 e §9.2; `PROJETO.md` §6.2; `CLAUDE.md` §3.10 com o usuário) |
| G44 | Continuação por SendMessage também leva o bloco pedido gravado e conferido. A lista de correções cita o item do revisor pelo número e com o texto literal | 12 de 19 chamadas do V1 e 5 de 9 do V2 sem pedido. Contagem de Dalmago nascida da paráfrase (10-correcoes.md:8) | Pendente no T2 (`continuar.md` §2.2 e §2.8) |
| G45 | O texto do WebFetch é resumo de modelo. Página, número e citação lidos assim levam o canal anotado e são conferidos no texto bruto antes de virar dado | R6, R7, R9, R10 e A10 do V1 | Pendente no T2 (`PROTOCOLO.md` §5.5; `curador-fontes.md`; `revisor-dominio.md`) |
| G46 | Papel só de leitura que compila ou roda usa uma cópia por `git archive` fora do retrato | Revisor e arquiteto do V2 | Pendente no T2 (`revisor-dominio.md`; `arquiteto.md`) |
| G47 | O campo `licoes` guarda só o que falta nas instruções. Fato do ambiente já coberto pelo protocolo vai no resumo | 28 de 28 relatórios repetiram o §9.6 | Pendente no T2 (`PROTOCOLO.md` §4, item novo) |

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
| `revisor-dominio` | Ressalvas aplicadas depois da aprovação sem voltar ao revisor deixaram dois pontos sem revisão: a frase de A1 na p. 1302 antes de Giancotti aparecer (`BASE_MODELOS` §4, item da curva de convivência) e a §10, linha 17, que dá Giancotti como conferida com pendência no registro | Retrospectiva do PR #21 (B2 e B3) | `BASE_MODELOS` §4.8 item 6 e §10 linha 17, PR #23 (5f9b946), conferidos pelo revisor-dominio na conferência do delta (itens 2 e 3) |
| `revisor-dominio` | A REV-1 confere a época de cada bloco do período e cada contagem ano a ano | 2004/2005 de Dalmago visto só no delta; contagem de dois verões numa frase (V1, 16-revisor-delta itens 14 e 15) | Pendente (`PROJETO.md` `REV-1`, texto novo) |
| `curador-fontes` | Data e dia do ano entram como a fonte escreve, conferidos por script; divergência da própria fonte vai para `pendencias` | Quaglia "20/10 (dia 294)" (V1, QA A) | Pendente (`referencias/FONTES.md` §3, regra nova) |
| `curador-fontes` | O registro guarda a URL direta do PDF quando o DOI não abre | doi.org bloqueado no WebFetch (V1) | Pendente (decisão; campo no `FONTES.md` e no `conferir_fontes.py`) |
| `curador-fontes` | PDF de fonte aberta vem pelo notebook (U3) para `docs/referencias/pdf/` e é lido em texto bruto antes de fixar página | G45 neste projeto; shell sem web | Pendente (`PROJETO.md` `CUR-5`) |
| `validador` | Fato descritivo da fonte (condição, períodos, divergências) fica só na nota do registro. Catálogo e `BASE_MODELOS` citam o ID e o local | Dalmago corrigido em quatro arquivos por cinco chamadas (V1) | Pendente (decisão nova com o esquema 2 da decisão 82; desenho do arquiteto) |
| `especialista-dominio` | Pendência de definição numa fonte de números conferidos é escrita em palavras na §10, sem o rótulo [VERIFICAR NA FONTE] (decisão 79) | Giancotti (V1, 03 e 13) | Pendente (`PROJETO.md` `ESP-9`) |
| `qa` | A QA-4 cobre também a regra que uma decisão ou um README atribui à ferramenta. Regra sem caso é violação | Decisão 81 aprovada pelo qa-delta com QA-4 ok (V1, A1) | Pendente (`PROJETO.md` `QA-4`, texto novo) |
| `qa` | Teste hostil monta a entrada a partir das constantes do código. Valor que falta dá falha de teste e não ponteiro nulo | Segfault em 20 casos com o formato 1 (V2) | `engine/native/tests/test_scenario_hostil.cpp` `build()` (64d6d1f) |
| `qa` | Relatório com mais de um hash dá nome e valor de cada um | B7 do arquiteto do V2 | Pendente (`PROJETO.md` `QA-5`) |
| `qa` | A prova da G29 por mutação vira ferramenta do projeto | Mutação à mão em /tmp nos quatro relatórios do qa | Pendente (alvo de mutação para `conferir_fontes.py` e `scenario.cpp`) |
| `orquestrador` | Passo que o STATUS dá como concluído está marcado no MAPA | "V1 e V2 concluídos" com V1 aberto no MAPA (16f6b70) | Pendente (`tools/conferir_fontes.py` item 6, dono qa) |
| `orquestrador` | Pedido cita o `CLAUDE.md` §3.8 para o estilo dos `.md`. Pendência que depende do notebook (U3) entra no STATUS com o pedido ao usuário | 03-especialista lição 2; série BR-DWGD (P3) | Pendente (modelo de pedido; `docs/STATUS.md`) |
| `arquiteto` | A lacuna do catálogo cobre só texto; número sob lacuna exige fonte no próprio objeto | Ressalva N1 do arquiteto no delta do V1 (PR #23), adiada sem registro | Pendente (esquema 2 do catálogo, decisão 82, e `tools/conferir_fontes.py`, dono qa) |

## 3. Placar

Defeito escapado é achado de um revisor sobre o trabalho entregue pelo agente. Limite registrado no teste conta à parte, como achado do QA.

| Agente | Chamadas | Aprovado de primeira | Defeitos pegos | Defeitos escapados | Tokens |
|---|---|---|---|---|---|
| `orquestrador` | – | 0 de 10 (anteriores; V1 no #23; V2 no #24) | – | 142 (124 anteriores; 18 no V1 e V2) | não medido |
| `revisor-dominio` | 8 | – | 47 (25; 13 no V1 e 9 no V2) | 1 (2004/2005 de Dalmago na rodada 1 do V1) | 487 mil (65 mil; 238 mil no V1 e 184 mil no V2; REV18 sem medida) |
| `arquiteto` | 8 | – | 61 (30; 17 no V1 e 14 no V2) | 2 | 834 mil (448 mil; 206 mil no V1 e 180 mil no V2) |
| `qa` | 11 | – | 80 (67; 6 e 7 limites no V1 e V2) | 10 (3; A14, A1, B7, segfault, R8, B5 e comentário :888) | 963 mil (456 mil; 202 mil e 88 mil no V1, 216 mil no V2) |
| `auditor-processo` | 4 | – | 38 (24; 14 nesta) | 0 | 687 mil (392 mil; 295 mil nesta) |
| `especialista-dominio` | 2 | – | 4 | 3 (R1, R8, A11) | 213 mil |
| `curador-fontes` | 4 | – | 0 | 7 (R6, R9, R10, A10, dia 294 sem pendência, acesso de Silva, 2004/2005) | 168 mil (um delta sem medida) |
| `dev` | 3 | – | 2 (decisão 80 fora da base; MinGW pulado em silêncio) | 13 (M2, B1 a B4, B6, R3 a R5; N1 a N3 e N1 do revisor no delta) | 310 mil |
| `validador` | 5 | – | 1 (dia 294) | 18 (R1, R4 a R10; B do delta; E do qa; A2, A3, A5 a A8, A11, A12) | 191 mil |
| `devops` | 0 | – | 0 | 0 | 0 |
| `designer-ux` | 0 | – | 0 | 0 | 0 |
| `artista-3d` | 0 | – | 0 | 0 | 0 |
