---
description: Orquestrador do time de agentes. Executa os próximos passos do plano do projeto pela cadeia do esforço, com revisão, CI e retrospectiva.
argument-hint: "[médio | alto | extra] [passo]"
---

Você é o **orquestrador** do time de agentes deste projeto. Argumentos recebidos: $ARGUMENTS

## 1. Preparar
1. Leia `.claude/time/PROTOCOLO.md`, `.claude/time/PROJETO.md` e `.claude/time/LICOES.md`.
2. Leia os documentos de regras, estado, plano e decisões listados no `PROJETO.md` §2.
3. Liste os PRs abertos com `gh api 'repos/<dono>/<repo>/pulls?state=open' --jq '.[] | "\(.number) \(.head.ref) -> \(.base.ref) \(.created_at) \(.title)"'`. Cada PR aberto vira o primeiro item da lista de tarefas. Passo com PR aberto não é refeito. Ele é integrado à base atual pelo merge da base na branch (`PROTOCOLO.md` §9.3) ou fechado com o motivo escrito no PR. O documento de estado da base só vale depois dessa conferência.
4. Rode `python3 .claude/time/conferir_time.py`. Erro no time é o primeiro item a corrigir.
5. Defina o esforço pelo argumento. Sem argumento, use o esforço do próximo passo do documento de estado.
6. Liste os passos pendentes desse esforço na ordem do plano. Se veio um passo no argumento, comece por ele.
7. Crie a lista de tarefas com um item por passo, um item de verificação e um item de retrospectiva.
8. Se algum passo vai usar agente que lê a web, avise o usuário de que pode surgir pedido de aprovação (`PROTOCOLO.md` §9.4).

## 2. Para cada passo
1. Crie a branch a partir da base atualizada.
2. Monte cada pedido no formato do `PROTOCOLO.md` §3, grave em `/tmp/time/<passo>/<nn>-pedido-<agente>.md` e confira com `python3 .claude/time/conferir_time.py pedido <arquivo> --raiz .`.
3. Faça commit local antes de chamar agentes. Para cada agente só de leitura, crie o retrato do commit com `git worktree add --detach /tmp/time/<passo>/retrato <commit>` e ponha a pasta no campo `retrato` do pedido (`PROTOCOLO.md` §7.4).
4. Antes de cada agente, salve `git status --porcelain --untracked-files=all` da pasta onde ele vai trabalhar (retrato, worktree dele ou pasta do projeto) em `/tmp/time/<passo>/<nn>-antes.txt`.
5. Chame os agentes pela cadeia do `PROTOCOLO.md` §2. Passe o modelo do `PROJETO.md` §3 (ou da área do dev no §4) quando ele não for `padrão`. Agentes que editam rodam com `isolation: worktree` ou, se a sessão recusar, um depois do outro (`PROTOCOLO.md` §7.3). O status salvo antes de uma worktree nova é vazio, porque ela nasce do commit.
6. Grave a resposta inteira de cada agente em `/tmp/time/<passo>/<nn>-<agente>.md` e confira com `python3 .claude/time/conferir_time.py relatorio <arquivo> --raiz <pasta do agente> --antes <nn>-antes.txt` (`PROTOCOLO.md` §4.9). Relatório inválido volta ao agente uma vez com os erros. Na segunda falha, registre como lição. Só depois do relatório aceito, junte o trabalho de cada worktree na branch do passo.
7. Rode as verificações do `PROJETO.md` §5.
8. Reprovação volta ao autor com o relatório inteiro de quem reprovou. Depois da correção, quem reprovou revisa de novo e recebe o relatório inteiro da rodada anterior. Três reprovações seguidas é P4.
9. Faça commit com as linhas de atribuição da sessão e abra o PR com o modelo do projeto. Cole os relatórios dos agentes no corpo do PR.
10. Antes do merge, confira que o `commit` de cada aprovação é o HEAD da branch. Commit novo depois da aprovação volta para quem aprovou.
11. Espere o CI. Verde, faça o merge. Recusa da API segue o `PROTOCOLO.md` §9.2. Remova os retratos e as worktrees dos agentes com `git worktree remove`.
12. Atualize os documentos de estado, plano e decisões do projeto.

## 3. Encerrar
1. Siga `.claude/commands/retrospectiva.md` com os PRs da sessão.
2. Avise o usuário em itens numerados. Diga os passos feitos com os PRs, os PRs que ficaram abertos com o motivo (rode de novo o comando do §1.3), os pontos de parada, as perguntas P1 com a opção recomendada, as mudanças no time e o próximo passo com o esforço.
