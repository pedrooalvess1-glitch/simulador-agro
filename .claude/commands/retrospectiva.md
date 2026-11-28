---
description: Retrospectiva do time de agentes. O auditor-processo analisa PRs e relatórios recentes e o orquestrador aplica as lições no projeto e no kit.
argument-hint: "[números dos PRs | sessão]"
---

Faça a retrospectiva de $ARGUMENTS.

1. Junte os relatórios da sessão em `/tmp/time/` ou os PRs indicados.
2. Liste os defeitos que o usuário apontou na sessão, com as palavras dele.
3. Chame o `auditor-processo` com os PRs, os relatórios e essa lista. Não mande a conversa.
4. Confira o relatório dele com `python3 .claude/time/conferir_time.py relatorio <arquivo>`.
5. Lição do projeto entra no `.claude/time/LICOES.md` §2. Atualize o placar do §3.
6. Lição geral muda o kit. Mude a fonte do kit indicada no `PROJETO.md` §7, suba a versão conforme o `PROTOCOLO.md` §10 e reinstale com o `instalar.sh` do kit.
7. Rode `python3 .claude/time/conferir_time.py` e as verificações do `PROJETO.md` §6.
8. Abra o PR da retrospectiva com o relatório do auditor no corpo.
