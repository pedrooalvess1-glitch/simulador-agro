---
description: Retrospectiva do time de agentes. O auditor-processo analisa PRs e relatórios recentes e o orquestrador aplica as lições no projeto e na fonte do kit.
argument-hint: "[números dos PRs | sessão]"
---

Faça a retrospectiva de $ARGUMENTS.

1. Junte os relatórios da sessão em `/tmp/time/` ou os PRs indicados.
2. Liste os defeitos que o usuário apontou na sessão, com as palavras dele, o custo em tokens de cada chamada de agente e os PRs que estavam abertos no início da sessão.
3. Monte o pedido ao `auditor-processo` com os PRs, os relatórios e essa lista. Não mande a conversa. Crie o retrato do commit e ponha a pasta no campo `retrato` (`PROTOCOLO.md` §7.4).
4. Confira o pedido com `conferir_time.py pedido <arquivo> --raiz .`. Salve o status do retrato, chame o agente e confira o relatório com `conferir_time.py relatorio <arquivo> --raiz <retrato> --antes <status salvo>`.
5. Lição do projeto entra no `.claude/time/LICOES.md` §2. Atualize o placar do §3.
6. Lição geral muda a fonte do kit indicada no `PROJETO.md` §7. Suba a `VERSION` conforme o `PROTOCOLO.md` §10, rode `python3 <fonte do kit>/tools/conferir_time.py selar --base origin/main` e reinstale com `bash <fonte do kit>/instalar.sh .`.
7. Rode `python3 .claude/time/conferir_time.py` e as verificações do `PROJETO.md` §5.
8. Abra o PR da retrospectiva com o relatório do auditor no corpo.
9. Avise o usuário de que os agentes desta sessão continuam com as instruções antigas até a sessão recarregar (`PROTOCOLO.md` §9.6).
