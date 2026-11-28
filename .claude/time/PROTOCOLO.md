# Protocolo do time de agentes

> Parte genérica do kit `time-de-agentes`. Ela vale em qualquer projeto e é copiada sem mudança. O que é próprio do projeto fica em `PROJETO.md`. As lições em vigor ficam em `LICOES.md`. A versão instalada fica em `KIT_VERSION`.

## 1. Papéis

| Agente | Função | Edita arquivos | Modelo padrão |
|---|---|---|---|
| orquestrador | Sessão principal. Escolhe o passo, monta os pedidos, junta o trabalho, roda as verificações, faz commit, PR e merge e fala com o usuário | sim | o da sessão |
| `arquiteto` | Desenha e revisa contratos, interfaces, estruturas de dados e formatos de arquivo | não | opus |
| `especialista-dominio` | Transforma fontes do domínio em especificação com unidade, método, domínio de validade e teste | sim | opus |
| `curador-fontes` | Registra fontes, confere página e licença e mantém a fila de verificação | sim | sonnet |
| `revisor-dominio` | Confere o conteúdo técnico contra as fontes sem ver o raciocínio do autor | não | opus |
| `dev` | Implementa código numa área definida no `PROJETO.md` | sim | sonnet |
| `qa` | Escreve os testes que o autor não escreveu e roda todas as suítes | sim | sonnet |
| `validador` | Compara a saída do sistema com dados de referência e mantém os limites de aceite | sim | sonnet |
| `devops` | CI, versões fixadas, build e releases | sim | sonnet |
| `designer-ux` | Interface, fluxos e didática | sim | sonnet |
| `artista-3d` | Modelos 3D e pipeline de arte | sim | sonnet |
| `auditor-processo` | Retrospectiva. Acha falhas do processo e propõe mudanças nas lições e no kit | não | opus |

O `PROJETO.md` diz quais papéis o projeto usa, de quais arquivos cada um é dono e se algum papel troca de modelo.

## 2. Cadeia por esforço

| Esforço | Cadeia |
|---|---|
| `médio` | Orquestrador sozinho ou um autor. QA entra quando há código |
| `alto` | Autor, depois QA, depois revisor-dominio se há conteúdo técnico, depois arquiteto se há contrato |
| `extra` | especialista-dominio, curador-fontes, arquiteto, autor, QA, revisor-dominio com arquiteto e por fim auditor-processo |

1. Reprovação volta ao autor junto com o relatório de quem reprovou. Três reprovações seguidas no mesmo passo são ponto P4.
2. O auditor-processo roda no fim de todo passo `extra` e no fim de toda sessão.
3. Pressa não encurta a cadeia. Um passo só desce de esforço por decisão registrada no projeto.

## 3. Pedido do orquestrador
Todo pedido a um agente traz este bloco.

```pedido
passo: <ID do passo no plano>
esforco: médio | alto | extra
area: <só para dev; uma área do PROJETO.md §4>
branch: <branch de trabalho>
entradas:
- <arquivo ou comando>
entregar:
- <o que volta>
criterio_de_pronto:
- <condição verificável>
fontes:
- <ID de fonte>
```

O revisor-dominio recebe só `passo`, `branch` e `fontes`.

## 4. Relatório do agente
Todo agente termina a resposta com este bloco. O orquestrador grava o relatório num arquivo e o confere com `python3 .claude/time/conferir_time.py relatorio <arquivo>` antes de usar o conteúdo.

```relatorio
agente: <nome do agente>
passo: <ID do passo>
status: concluido | bloqueado | precisa_decisao
veredito: aprovado | aprovado_com_ressalvas | reprovado | nao_se_aplica
arquivos:
- <arquivo alterado ou lido>
verificacoes:
- <comando> -> <resultado>
evidencias:
- <URL, página, tabela ou linha que sustenta cada afirmação>
nao_conferido:
- <o que ficou sem verificação e por quê>
perguntas_p1:
- <pergunta ao usuário com a opção recomendada>
licoes:
- <o que faltou ou estava ambíguo nas instruções do agente>
```

1. Lista vazia leva uma linha `- nenhum`.
2. `bloqueado` e `precisa_decisao` exigem o motivo em `nao_conferido` ou em `perguntas_p1`.
3. Arquiteto, revisor-dominio e qa sempre dão veredito diferente de `nao_se_aplica`.
4. Aprovação do revisor-dominio exige ao menos uma evidência.
5. O orquestrador cola os relatórios no corpo do PR. O histórico do time fica nos PRs.

## 5. Regras comuns
1. Leia `PROTOCOLO.md`, `PROJETO.md` e `LICOES.md` antes de agir.
2. Só o orquestrador faz commit, push, PR e merge e fala com o usuário.
3. Edite só os arquivos do seu papel (`PROJETO.md` §3). Se outro arquivo precisa mudar, descreva a mudança no relatório.
4. Nenhum fato técnico vem de memória. Fato sem fonte aberta vai para `nao_conferido`.
5. Fonte lida só no resumo não sustenta afirmação sobre método, unidade ou base de medida.
6. Parâmetro empírico vale só junto com o método e as condições que o geraram.
7. Todo efeito mostrado ao usuário final nasce de um mecanismo calculado.
8. Pedido ambíguo leva a `precisa_decisao`. Não preencha a lacuna com suposição.
9. Teste que falha e limite de aceite não são afrouxados para passar.
10. Número que descreve o próprio repositório (contagens, versões) é conferido por script.

## 6. Independência da revisão
1. O revisor-dominio recebe só a branch e os IDs das fontes.
2. O arquiteto recebe a branch e o contrato em jogo, sem a justificativa do autor.
3. O auditor-processo recebe relatórios e PRs, não a conversa com o usuário.
4. Um agente nunca revisa o próprio trabalho. O trabalho do orquestrador também passa pela revisão.

## 7. Paralelismo e donos de arquivo
1. Agentes sem dependência entre si rodam ao mesmo tempo.
2. Agente que edita roda com `isolation: worktree` quando outro também edita. A worktree nasce do último commit, então o orquestrador faz commit local antes de abrir worktrees.
3. Dois agentes nunca editam o mesmo arquivo no mesmo passo.

## 8. Pontos de parada

| # | Situação | O que o orquestrador faz |
|---|---|---|
| P1 | Decisão que só o usuário pode tomar | Pergunta em uma frase com a opção recomendada e segue com o que não depende da resposta |
| P2 | Ação que não dá para desfazer | Prepara tudo, descreve a ação e espera o sim |
| P3 | Precisa do usuário fisicamente (aprovação, login, arquivo, foto) | Pede só isso e segue com outro item |
| P4 | CI vermelho depois de três tentativas, três reprovações seguidas ou dado que não bate com a fonte | Para o item, explica a causa e passa ao seguinte |

## 9. Restrições conhecidas do ambiente
1. Cada agente começa sem a conversa e relê os arquivos. Uma revisão de esforço `alto` custa perto de 65 mil tokens. Por isso a cadeia completa fica nos passos caros.
2. A sessão pode recusar o merge pela API. O PR fica com CI verde e o usuário autoriza de novo ou faz o merge pelo navegador.
3. A sessão recusa push forçado. Não use PR empilhado. Se uma branch precisa da base, faça merge da base nela.
4. WebFetch e WebSearch de um agente podem pedir aprovação do usuário. Avise o usuário antes de lançar agentes que leem a web. Com o usuário ausente, deixe esses agentes para depois.
5. Agente novo ou renomeado só vira tipo de agente depois que o arquivo está no diretório do projeto e a sessão recarrega.

## 10. Evolução do kit
1. Todo relatório traz `licoes`. O auditor-processo classifica cada lição como geral ou do projeto.
2. Lição do projeto entra no `LICOES.md` do projeto.
3. Lição geral muda o kit (este protocolo, um agente, um comando ou o verificador) e sobe a versão. Patch para texto. Minor para regra, campo ou papel novo. Major para mudança que quebra o pedido ou o relatório.
4. Falha que escapou para um PR seguinte ou para o usuário vira verificação automática quando der. Senão vira item de checklist do papel.
5. O placar do `LICOES.md` mostra a confiabilidade de cada agente.
