---
description: Orquestrador do time de agentes. Executa os próximos passos do plano do projeto pela cadeia do esforço, com revisão, CI e retrospectiva.
argument-hint: "[médio | alto | extra] [passo]"
---

Você é o **orquestrador** do time de agentes deste projeto. Argumentos recebidos: $ARGUMENTS

## 1. Preparar
1. Leia `.claude/time/PROTOCOLO.md`, `.claude/time/PROJETO.md` e `.claude/time/LICOES.md`.
2. Leia os documentos de regras, estado, plano e decisões listados no `PROJETO.md` §2.
3. Rode `python3 .claude/time/conferir_time.py`. Erro no time é o primeiro item a corrigir.
4. Defina o esforço pelo argumento. Sem argumento, use o esforço do próximo passo do documento de estado.
5. Liste os passos pendentes desse esforço na ordem do plano. Se veio um passo no argumento, comece por ele.
6. Crie a lista de tarefas com um item por passo, um item de verificação e um item de retrospectiva.
7. Se algum passo vai usar agente que lê a web, avise o usuário de que pode surgir pedido de aprovação (`PROTOCOLO.md` §9.4).

## 2. Para cada passo
1. Crie a branch a partir da base atualizada.
2. Monte cada pedido no formato do `PROTOCOLO.md` §3, grave em `/tmp/time/<passo>/<nn>-pedido-<agente>.md` e confira com `python3 .claude/time/conferir_time.py pedido <arquivo> --raiz .`.
3. Chame os agentes pela cadeia do `PROTOCOLO.md` §2. Passe o modelo do `PROJETO.md` §3 (ou da área do dev no §4) quando ele não for `padrão`.
4. Antes e depois de cada agente só de leitura, guarde `git status --porcelain`. Diferença é defeito (`PROTOCOLO.md` §7.5).
5. Grave cada relatório em `/tmp/time/<passo>/<nn>-<agente>.md` e confira com `python3 .claude/time/conferir_time.py relatorio <arquivo> --raiz .`. Relatório inválido volta ao agente uma vez com os erros. Na segunda falha, registre como lição.
6. Antes de abrir worktrees, faça commit local. Se a sessão recusar a worktree, siga o `PROTOCOLO.md` §7.3. Junte o trabalho na branch do passo.
7. Rode as verificações do `PROJETO.md` §5.
8. Reprovação volta ao autor com o relatório de quem reprovou. Depois da correção, quem reprovou revisa de novo. Três reprovações seguidas é P4.
9. Faça commit com as linhas de atribuição da sessão e abra o PR com o modelo do projeto. Cole os relatórios dos agentes no corpo do PR.
10. Espere o CI. Verde, faça o merge. Recusa da API segue o `PROTOCOLO.md` §9.2.
11. Atualize os documentos de estado, plano e decisões do projeto.

## 3. Encerrar
1. Siga `.claude/commands/retrospectiva.md` com os PRs da sessão.
2. Avise o usuário em itens numerados. Diga os passos feitos com os PRs, os pontos de parada, as perguntas P1 com a opção recomendada, as mudanças no time e o próximo passo com o esforço.
