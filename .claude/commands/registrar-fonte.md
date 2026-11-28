---
description: Registra uma publicação (URL, DOI ou PDF anexado) no registro de fontes do simulador-agro pelo curador de fontes.
argument-hint: "<URL, DOI ou nome do PDF> [valores a conferir]"
---

Registre a publicação $ARGUMENTS.

1. Chame o agente `curador-fontes` com a referência e os valores a conferir, se vieram.
2. Peça que ele siga `docs/referencias/FONTES.md`, confira página ou tabela de cada valor e diga se o item estava na fila de verificação.
3. Rode `python3 tools/conferir_fontes.py`.
4. Abra um PR curto com a mudança em `fontes.json`, espere o CI e faça o *merge*.
