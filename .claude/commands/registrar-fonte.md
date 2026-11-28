---
description: Registra uma publicação (URL, DOI ou PDF anexado) no registro de fontes do projeto pelo curador-fontes.
argument-hint: "<URL, DOI ou nome do PDF> [valores a conferir]"
---

Registre a publicação $ARGUMENTS.

1. Leia a seção do curador-fontes no `.claude/time/PROJETO.md` §4 para achar o registro e a política de fontes.
2. Chame o `curador-fontes` com a referência e os valores a conferir.
3. Confira o relatório com `python3 .claude/time/conferir_time.py relatorio <arquivo>`.
4. Rode a verificação do registro do `PROJETO.md` §6.
5. Abra um PR curto, espere o CI e faça o merge.
