---
description: Registra uma publicação (URL, DOI ou PDF anexado) no registro de referências do projeto pelo curador-fontes.
argument-hint: "<URL, DOI ou nome do PDF> [valores a conferir]"
---

Registre a publicação $ARGUMENTS.

1. Leia o `.claude/time/PROJETO.md` §2 (linha Registro de referências) e a seção do curador-fontes no §4. Sem registro de referências no projeto, diga isso ao usuário e pare.
2. Monte o pedido ao `curador-fontes` com a referência e os valores a conferir e confira com `python3 .claude/time/conferir_time.py pedido <arquivo> --raiz .`.
3. Salve `git status --porcelain --untracked-files=all`, chame o agente e confira o relatório com `python3 .claude/time/conferir_time.py relatorio <arquivo> --raiz . --antes <status salvo>`.
4. Rode as verificações do `PROJETO.md` §5.
5. Abra um PR curto com o relatório no corpo, espere o CI e faça o merge.
