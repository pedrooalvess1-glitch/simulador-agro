---
description: Revisão independente de uma branch ou PR pelo revisor-dominio e pelo arquiteto do time de agentes.
argument-hint: "<branch ou número do PR>"
---

Revise $ARGUMENTS com o time de agentes.

1. Leia `.claude/time/PROTOCOLO.md` §3, §4, §6, §7.4 e §7.6.
2. Descubra o dono e o repositório com `git remote get-url origin`. Se veio um número, a branch sai de `gh api repos/<dono>/<repo>/pulls/<n> --jq .head.ref` e a base de `--jq .base.ref`.
3. Liste os arquivos mudados com `git diff --stat <base>...<branch>` e os IDs de fonte citados ou alterados no diff.
4. Se o diff mexe em conteúdo técnico do domínio e o projeto instalou o `revisor-dominio`, monte o pedido só com `agente`, `passo`, `esforco`, `branch`, `base`, `retrato` e `fontes`.
5. Se o diff mexe em contrato, interface, esquema ou estrutura de dados, monte o pedido ao `arquiteto` com a branch, a base e o contrato em jogo.
6. Crie o retrato da branch com `git worktree add --detach /tmp/time/revisao/retrato <branch>` e ponha a pasta no campo `retrato` dos dois pedidos (`PROTOCOLO.md` §7.4).
7. Confira cada pedido com `python3 .claude/time/conferir_time.py pedido <arquivo> --raiz .`, salve `git status --porcelain --untracked-files=all` do retrato e chame os agentes em paralelo.
8. Confira os relatórios com `python3 .claude/time/conferir_time.py relatorio <arquivo> --raiz <retrato> --antes <status salvo do retrato>` e remova o retrato.
9. Mostre ao usuário uma tabela item · gravidade · agente · correção proposta. Não corrija nada sem pedido do usuário ou da cadeia do `/continuar`.
