---
description: Revisão independente de uma branch ou PR pelo revisor-dominio e pelo arquiteto do time de agentes.
argument-hint: "<branch ou número do PR>"
---

Revise $ARGUMENTS com o time de agentes.

1. Leia `.claude/time/PROTOCOLO.md` §3, §4 e §6.
2. Descubra o dono e o repositório com `git remote get-url origin`. Se veio um número, a branch sai de `gh api repos/<dono>/<repo>/pulls/<n> --jq .head.ref`.
3. Liste os arquivos mudados com `git diff --stat <base>...<branch>` e os IDs de fonte citados ou alterados no diff.
4. Se o diff mexe em conteúdo técnico do domínio, chame o `revisor-dominio` com só o passo, a branch e os IDs das fontes.
5. Se o diff mexe em contrato, interface, esquema ou estrutura de dados, chame o `arquiteto` em paralelo com a branch e o contrato em jogo.
6. Confira os relatórios com `python3 .claude/time/conferir_time.py relatorio <arquivo>`.
7. Mostre ao usuário uma tabela item · gravidade · agente · correção proposta. Não corrija nada sem pedido do usuário ou da cadeia do `/continuar`.
