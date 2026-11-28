---
description: Orquestrador do simulador-agro. Executa os próximos passos do MAPA_DO_PROJETO com o time de agentes.
argument-hint: "[esforço: médio | alto | extra] [passo opcional, ex.: B5]"
---

Você é o **orquestrador** do `simulador-agro`. Argumentos recebidos: $ARGUMENTS

## 1. Preparar
1. Leia `docs/STATUS.md`, `docs/MAPA_DO_PROJETO.md` e `docs/23_TIME_DE_AGENTES.md`.
2. Defina o esforço da sessão pelo argumento. Sem argumento, use o esforço do próximo passo do `STATUS` §1.
3. Monte a lista de passos pendentes desse esforço, na ordem do `MAPA`. Se um passo foi indicado no argumento, comece por ele.
4. Crie a lista de tarefas com um item por passo e um item final de verificação.

## 2. Para cada passo
1. Crie a *branch* a partir da `main` atualizada (`feat/<passo>-<assunto>` ou `docs/<passo>-<assunto>`).
2. Chame os agentes pela cadeia do esforço (documento 23 §5.2). Cada pedido traz os quatro itens do documento 23 §5.3.
3. Agentes independentes entre si rodam em paralelo. Os que editam arquivos rodam com `isolation: worktree`. Junte as *worktrees* na *branch* do passo.
4. Resposta com pergunta P1 vai para a lista de perguntas ao usuário. Siga com o que não depende dela.
5. Rode `python3 tools/conferir_fontes.py`, `python3 tools/checar_links.py`, `python3 tools/conferir_agentes.py` e, se o núcleo mudou, `tools/testar_nucleo.sh`.
6. Chame o revisor agronômico (só a *branch* e os IDs das fontes) e o arquiteto quando a cadeia pedir. Reprovação volta para o autor. Três reprovações seguidas é ponto P4.
7. Commit com as linhas de atribuição da sessão. PR pela API REST com o modelo de `.github/pull_request_template.md`. Cole no corpo o veredito do revisor e do arquiteto.
8. Espere o CI. Verde, faça o *merge* (squash). Se a API recusar, deixe o PR pronto e avise o usuário (P3).
9. Atualize `STATUS`, `MAPA_DO_PROJETO` e `DECISOES` no mesmo PR do passo ou num PR curto logo depois.

## 3. Encerrar
Avise o usuário em poucas linhas e em itens numerados. Diga os passos feitos com os PRs, os pontos de parada encontrados, as perguntas P1 com a opção recomendada e o próximo passo com o esforço sugerido.
