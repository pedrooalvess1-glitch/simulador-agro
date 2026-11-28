---
description: Revisão independente de uma branch ou PR do simulador-agro pelo revisor agronômico e pelo arquiteto.
argument-hint: "<branch ou número do PR>"
---

Revise $ARGUMENTS com o time.

1. Descubra a *branch* (se veio um número, `gh api repos/pedrooalvess1-glitch/simulador-agro/pulls/<n> --jq .head.ref`) e liste os arquivos mudados com `git diff --stat main...<branch>`.
2. Liste os IDs de fonte citados ou alterados no diff.
3. Se o diff mexe em número agronômico, equação ou pacote, chame o agente `revisor-agronomico` com só a *branch* e os IDs. Não mande o raciocínio do autor.
4. Se o diff mexe em `engine/native/`, em contrato ou no esquema do pacote, chame o agente `arquiteto-simulacao` em paralelo.
5. Junte os vereditos numa tabela item · gravidade · agente · correção proposta e mostre ao usuário. Não corrija nada sem o pedido do usuário ou da cadeia do `continuar`.
