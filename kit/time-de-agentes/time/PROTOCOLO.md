# Protocolo do time de agentes

> Parte genérica do kit `time-de-agentes`. Ela vale em qualquer projeto e é copiada sem mudança. O que é próprio do projeto fica em `PROJETO.md`. As lições em vigor ficam em `LICOES.md`. A versão instalada e o hash de cada cópia ficam em `KIT_MANIFEST`.

## 1. Papéis

| Agente | Função | Edita arquivos | Dá veredito | Modelo padrão |
|---|---|---|---|---|
| orquestrador | Sessão principal. Escolhe o passo, monta os pedidos, junta o trabalho, roda as verificações, faz commit, PR e merge e fala com o usuário | sim | não | o da sessão |
| `arquiteto` | Desenha e revisa contratos, interfaces, estruturas de dados e formatos de arquivo | não | sim | opus |
| `especialista-dominio` | Transforma fontes do domínio em especificação com unidade, método, domínio de validade e teste | sim | não | opus |
| `curador-fontes` | Registra fontes, confere página e licença e mantém a fila de verificação | sim | não | sonnet |
| `revisor-dominio` | Confere o conteúdo técnico contra as fontes sem ver o raciocínio do autor | não | sim | opus |
| `dev` | Implementa código numa área definida no `PROJETO.md` | sim | não | sonnet |
| `qa` | Escreve os testes que o autor não escreveu e roda todas as suítes | sim | sim | sonnet |
| `validador` | Compara a saída do sistema com dados de referência e mantém os limites de aceite | sim | não | sonnet |
| `devops` | CI, versões fixadas, build e releases | sim | não | sonnet |
| `designer-ux` | Interface, fluxos e textos ao usuário final | sim | não | sonnet |
| `artista-3d` | Modelos 3D e pipeline de arte | sim | não | sonnet |
| `auditor-processo` | Retrospectiva. Acha falhas do processo e propõe mudanças nas lições e no kit | não | não | opus |

O `PROJETO.md` §3 diz quais papéis o projeto instala, o modelo de cada um e de quais arquivos cada um é dono.

## 2. Cadeia por esforço

| Esforço | Cadeia |
|---|---|
| `médio` | Orquestrador sozinho ou um autor. QA entra quando há código |
| `alto` | Autor, depois QA, depois revisor-dominio se há conteúdo técnico, depois arquiteto se há contrato |
| `extra` | especialista-dominio, curador-fontes, arquiteto, autor, QA, revisor-dominio com arquiteto e por fim auditor-processo |

1. Papel que o projeto não instalou sai da cadeia.
2. Reprovação volta ao autor junto com o relatório de quem reprovou. Depois da correção, quem reprovou revisa de novo. Três reprovações seguidas no mesmo passo são ponto P4.
3. Mudança depois de uma aprovação volta para quem aprovou, que confere só o delta. Ressalva de gravidade baixa achada nessa conferência é corrigida com teste, citada no corpo do PR e verificada pelo auditor-processo na retrospectiva, sem nova rodada. Ressalva média ou alta abre nova rodada.
4. O auditor-processo roda no fim de todo passo `extra` e no fim de toda sessão.
5. Pressa não encurta a cadeia. Um passo só desce de esforço por decisão registrada no projeto.
6. Integrar trabalho que ficou fora da base (PR antigo, branch com conflito) é um passo. Ele tem o esforço do passo de maior esforço que traz. Conflito resolvido em conteúdo técnico vai ao revisor-dominio e conflito em código vai ao QA. Agente não carregado na sessão segue o §9.6 e não tira a revisão da cadeia.

## 3. Pedido do orquestrador
Todo pedido a um agente traz este bloco. O orquestrador grava o pedido num arquivo e o confere com `python3 .claude/time/conferir_time.py pedido <arquivo> --raiz .` antes de chamar o agente.

```pedido
agente: <nome do agente>
passo: <ID do passo no plano>
esforco: médio | alto | extra
area: <área do PROJETO.md §4; só para dev>
branch: <branch de trabalho>
base: <ref da base do diff>
retrato: <pasta do retrato do commit; só para quem só lê>
entradas:
- <arquivo ou comando>
entregar:
- <o que volta>
criterio_de_pronto:
- <condição verificável>
fontes:
- <ID de fonte>
```

1. `area` é obrigatório no pedido ao dev e não existe nos outros.
2. `fontes` é opcional. Projeto sem registro de referências não usa o campo.
3. `retrato` é obrigatório no pedido a papel só de leitura quando outro agente pode editar a pasta do projeto (§7.4).
4. O pedido ao revisor-dominio leva só `agente`, `passo`, `esforco`, `branch`, `base`, `retrato` e `fontes` (§6).

## 4. Relatório do agente
Todo agente termina a resposta com este bloco. O orquestrador grava a resposta inteira num arquivo e confere o bloco com `python3 .claude/time/conferir_time.py relatorio <arquivo> --raiz <pasta do agente> --antes <status salvo nessa pasta>` antes de usar o conteúdo (item 9).

```relatorio
agente: <nome do agente>
passo: <ID do passo>
commit: <SHA do HEAD lido>
area: <área do PROJETO.md §4; só para dev>
status: concluido | bloqueado | precisa_decisao
veredito: aprovado | aprovado_com_ressalvas | reprovado | nao_se_aplica
alterados:
- <caminho alterado>
lidos:
- <caminho lido>
verificacoes:
- <comando> -> <resultado>
evidencias:
- <URL, caminho:linha ou ID da fonte com página>
regras:
- <ID da regra do PROJETO.md §4> ok | violada | nao_se_aplica
nao_conferido:
- <o que ficou sem verificação e por quê>
perguntas_p1:
- <pergunta ao usuário com a opção recomendada>
licoes:
- <o que faltou ou estava ambíguo nas instruções do agente>
```

1. Lista vazia leva uma linha `- nenhum`. Item vazio é erro.
2. `commit` é a saída de `git rev-parse HEAD` no momento da leitura. A aprovação vale só até esse commit.
3. `area` é obrigatório no relatório do dev.
4. `alterados` só tem caminhos do papel (`PROJETO.md` §3, ou a área do dev no §4). Papel só de leitura escreve `- nenhum`. Um caminho por item. Comentário vai depois de ` (`, como em `- docs/a.md (novo)`.
5. `regras` responde uma vez cada regra com ID da seção do papel no `PROJETO.md` §4. Regra violada impede o veredito `aprovado` em qualquer status. Com `aprovado_com_ressalvas`, cada regra violada aparece como ressalva no resumo e o orquestrador decide se ela bloqueia o merge. Autor que conclui com regra violada não usa `nao_se_aplica`.
6. `bloqueado` e `precisa_decisao` exigem o motivo em `nao_conferido` ou em `perguntas_p1`.
7. Quem dá veredito (§1) não usa `nao_se_aplica` quando conclui. Cada evidência dele traz um localizador (URL, `caminho:linha`, página, tabela ou §).
8. Aprovação do revisor-dominio exige ao menos uma evidência.
9. Com `--antes`, o verificador compara `git status --porcelain --untracked-files=all` de agora com o salvo antes do agente. Todo arquivo que mudou precisa estar em `alterados`. O `--raiz` e o status salvo são da pasta onde o agente trabalhou. Para o papel só de leitura é o retrato, para o agente isolado é a worktree dele e para os outros é a pasta do projeto. Cada worktree tem índice próprio, e a pasta errada acusa o agente errado. O `--antes` compara só caminhos. Arquivo que já estava mudado antes do agente não é acusado de novo, por isso o orquestrador faz commit antes de chamar agentes (§7.2).
10. O orquestrador cola os relatórios no corpo do PR e guarda a resposta inteira para a revisão seguinte. O histórico do time fica nos PRs.

## 5. Regras comuns
1. Leia `PROTOCOLO.md`, `PROJETO.md` e `LICOES.md` antes de agir.
2. Só o orquestrador faz commit, push, PR e merge e fala com o usuário.
3. Edite só os arquivos do seu papel. Se outro arquivo precisa mudar, descreva a mudança no relatório.
4. Nenhum fato técnico vem de memória. Fato sem fonte aberta vai para `nao_conferido`.
5. Fonte lida só no resumo não sustenta afirmação sobre método, unidade ou base de medida.
6. Parâmetro empírico vale só junto com o método e as condições que o geraram.
7. Todo resultado ou explicação entregue ao usuário final nasce de um cálculo, de um dado ou de uma fonte rastreável.
8. Pedido ambíguo leva a `precisa_decisao`. Não preencha a lacuna com suposição.
9. Teste que falha e limite de aceite não são afrouxados para passar. Mudança de especificação que muda um teste é registrada como decisão. Asserção que não pode passar nunca é corrigida pelo autor com comentário e volta para quem a escreveu.
10. Número que descreve o próprio repositório (contagens, versões) é conferido por script.

## 6. Independência da revisão
1. O revisor-dominio recebe só a branch, a base, o retrato e os IDs das fontes. O verificador de pedido barra os outros campos.
2. O arquiteto recebe a branch, a base e o contrato em jogo, sem a justificativa do autor.
3. O auditor-processo recebe relatórios e PRs, não a conversa com o usuário.
4. Um agente nunca revisa o próprio trabalho. O trabalho do orquestrador também passa pela revisão.

## 7. Paralelismo, donos de arquivo e papéis só de leitura
1. Agentes sem dependência entre si rodam ao mesmo tempo.
2. Agente que edita roda com `isolation: worktree` quando outro também edita. A worktree nasce do último commit, então o orquestrador faz commit local antes.
3. Se a sessão recusar a worktree, os agentes que editam rodam um depois do outro na pasta do projeto.
4. Agente só de leitura revisa um retrato do commit e não a pasta viva. O orquestrador cria o retrato com `git worktree add --detach <pasta> <commit>`, põe a pasta no campo `retrato` do pedido e remove o retrato depois com `git worktree remove`. Assim a revisão não vê trabalho em andamento de outro agente.
5. Dois agentes nunca editam o mesmo arquivo no mesmo passo.
6. Papel só de leitura tem Bash para git e testes. O `--antes` do §4.9, rodado com `--raiz` no retrato, denuncia qualquer arquivo que ele mudou. Diferença é defeito e entra no placar.

## 8. Pontos de parada

| # | Situação | O que o orquestrador faz |
|---|---|---|
| P1 | Decisão que só o usuário pode tomar | Pergunta em uma frase com a opção recomendada e segue com o que não depende da resposta |
| P2 | Ação que não dá para desfazer | Prepara tudo, descreve a ação e espera o sim |
| P3 | Precisa do usuário fisicamente (aprovação, login, arquivo, foto) | Pede só isso e segue com outro item. Ação que a sessão consegue fazer por um canal do `PROJETO.md` §6 não é P3 |
| P4 | CI vermelho depois de três tentativas, três reprovações seguidas ou dado que não bate com a fonte | Para o item, explica a causa e passa ao seguinte |

## 9. Restrições conhecidas do ambiente
1. Cada agente começa sem a conversa e relê os arquivos. Uma revisão custa dezenas de milhares de tokens. Por isso a cadeia completa fica nos passos caros e o placar registra o custo.
2. A sessão pode recusar o merge pela API. O PR fica com CI verde e o orquestrador tenta os outros canais do ambiente listados no `PROJETO.md` §6, por exemplo o navegador do usuário operado pela sessão. O usuário só entra pelo P3, para o que exige a presença dele (login ou aprovação de acesso). Ele não faz a ação no lugar do orquestrador.
3. A sessão pode recusar push forçado. Não use PR empilhado. Se uma branch precisa da base, faça merge da base nela.
4. WebFetch e WebSearch de um agente podem pedir aprovação do usuário. Avise o usuário antes de lançar agentes que leem a web. Com o usuário ausente, deixe esses agentes para depois.
5. A sessão pode recusar `isolation: worktree`. Siga o §7.3 e o §7.4.
6. Os tipos de agente carregam no início da sessão. Depois de reinstalar o kit, os agentes da mesma sessão ainda rodam com as instruções antigas. Recarregue a sessão antes de chamar agentes. Se não der, chame o agente genérico com o pedido de ler e seguir o arquivo do papel em `.claude/agents/` e registre isso no relatório.

## 10. Evolução e versão do kit
1. Todo relatório traz `licoes`. O auditor-processo classifica cada lição como geral ou do projeto.
2. Lição do projeto entra no `LICOES.md` do projeto.
3. Lição geral muda a fonte do kit (este protocolo, um agente, um comando ou o verificador). A cópia instalada nunca é editada à mão. O manifesto denuncia a edição.
4. Toda mudança na fonte sobe a `VERSION`. Patch para texto. Minor para regra, campo opcional ou papel novo. Major para campo obrigatório novo no pedido, no relatório, no `PROJETO.md` ou no `LICOES.md`.
5. Depois de subir a versão, `conferir_time.py selar --base <ref da base>` grava o selo de conteúdo. O selo recusa conteúdo novo com uma versão já publicada na base. Versão ainda não publicada pode ser selada de novo. No CI, `conferir_time.py comparar-base <base>` exige versão maior sempre que a fonte mudou.
6. A instalação grava `KIT_MANIFEST` com a versão, o selo e o hash de cada cópia, com fim de linha normalizado. Sem a fonte, o verificador confere as cópias contra o manifesto. Com a fonte presente, confere cada cópia e cada hash do manifesto contra a fonte. Nunca regrave o manifesto à mão.
7. Quem troca um mecanismo de verificação mantém um teste do caso que o mecanismo antigo cobria.
8. Falha que escapou para um PR seguinte ou para o usuário vira verificação automática quando der. Senão vira item de checklist do papel.
9. O placar do `LICOES.md` mostra a confiabilidade de cada agente.
