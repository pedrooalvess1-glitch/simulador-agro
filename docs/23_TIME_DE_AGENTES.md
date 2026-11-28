# 23 · Time de agentes

**Estado:** pronto · **Esforço:** `alto` (`MAPA_DO_PROJETO` §1.2)

## 1. Objetivo
Definir os agentes que executam o projeto, o que cada um faz, de quais arquivos cada um é dono e como o trabalho passa de um para outro. O orquestrador lê este documento em toda sessão.

## 2. Escopo e limites
Dentro.
1. Papéis, donos de arquivo e modelo de cada agente.
2. Cadeia de trabalho por nível de esforço.
3. Regras comuns a todos os agentes.

Fora.
1. O conteúdo de cada passo. Ele está no `MAPA_DO_PROJETO`.
2. As regras do projeto. Elas estão no `CLAUDE.md`.

## 3. Fontes envolvidas
Nenhuma. O conteúdo agronômico entra pelo pacote (documento 14).

## 4. Dependências
Precisa do `CLAUDE.md`, do `MAPA_DO_PROJETO` e do `ARQUITETURA_SIMULACAO`. Os arquivos de cada agente ficam em `.claude/agents/` e seguem este documento.

## 5. Contratos e esquemas

### 5.1 Papéis

| Agente | Arquivo | Faz | É dono de | Modelo |
|---|---|---|---|---|
| Orquestrador | sessão principal | Lê `STATUS` e `MAPA`, escolhe o passo, chama os agentes, junta o trabalho, faz commit, PR e *merge*, fala com o usuário | `STATUS`, `MAPA_DO_PROJETO`, `DECISOES`, `CLAUDE.md`, este documento | Opus |
| Arquiteto de simulação | `arquiteto-simulacao.md` | Desenha contratos e revisa todo PR que toca contrato ou o núcleo | `ARQUITETURA_SIMULACAO`, documentos 02, 04 e 15 (gravados pelo orquestrador) | Opus, só leitura |
| Modelador agronômico | `modelador-agronomico.md` | Escreve a especificação de cada processo com unidade, fonte e teste de validação | `BASE_MODELOS`, documentos 05, 10 e 14 | Opus |
| Curador de fontes | `curador-fontes.md` | Registro de fontes, fila, licenças e ingestão de cultura | `docs/referencias/`, `packs/`, documento 19 | Sonnet |
| Revisor agronômico | `revisor-agronomico.md` | Confere cada número contra a publicação sem ver o raciocínio do autor | nenhum, só leitura | Opus |
| Dev do núcleo | `dev-nucleo.md` | Implementa modelos no `agro_core` com testes | `engine/native/` | Opus |
| Cientista de validação | `cientista-validacao.md` | Cenários de referência, métricas e limites de aceite da Etapa V | `tools/validacao/`, documento 22 | Sonnet |
| Dev Godot | `dev-godot.md` | Projeto Godot, ponte, protagonista, terreno | projeto Godot, documentos 06, 08 e 18 | Sonnet |
| Designer de UX | `designer-ux.md` | Interface, campanha, avaliação e pedagogia | documentos 01, 11, 12 e 13, `docs/interface/` | Sonnet |
| Artista 3D | `artista-3d.md` | Pipeline Blender e Meshy, plantas por estádio | `art/`, documento 17 | Sonnet |
| QA | `qa-testes.md` | Testes de propriedade, regressão de hash, desempenho | testes novos, documento 16 | Sonnet |
| DevOps | `devops-build.md` | CI, versões fixadas, exportação e Releases | `.github/`, `tools/ambiente/`, documento 03 | Sonnet |

### 5.2 Cadeia de trabalho por esforço

| Esforço | Quem trabalha |
|---|---|
| `médio` | O orquestrador sozinho, ou um agente autor quando o passo cai inteiro na área dele |
| `alto` | Agente autor, depois QA, depois revisor agronômico se o passo mexe em número ou equação, depois arquiteto se o passo mexe em contrato |
| `extra` | Modelador escreve a especificação, curador confere as fontes, arquiteto aprova o contrato, autor implementa, QA testa, revisor agronômico e arquiteto revisam |

```mermaid
flowchart LR
  O["Orquestrador<br/>escolhe o passo"] --> M["Modelador<br/>especificação"]
  M --> C["Curador<br/>fontes e páginas"]
  C --> A1["Arquiteto<br/>contrato"]
  A1 --> D["Autor<br/>núcleo, Godot, UX ou arte"]
  D --> Q["QA<br/>testes"]
  Q --> R["Revisor agronômico<br/>e arquiteto"]
  R -->|reprovado| D
  R -->|aprovado| P["Orquestrador<br/>commit, PR, CI, merge"]
```

1. Cada agente começa sem a conversa e relê o projeto. Por isso o passo `médio` não usa a cadeia. O custo de chamar um agente só compensa quando o erro custa caro.
2. Agentes que editam arquivos rodam em *worktree* isolada quando trabalham ao mesmo tempo. O orquestrador junta as *worktrees* na *branch* do passo.
3. Dois agentes nunca editam o mesmo arquivo no mesmo passo. O dono do arquivo é quem edita.

### 5.3 Pedido do orquestrador a um agente
Todo pedido traz quatro itens.
1. Passo do `MAPA_DO_PROJETO` e critério de pronto.
2. Arquivos de entrada e *branch*.
3. O que entregar.
4. Para o revisor agronômico, só a *branch* e os IDs das fontes. O raciocínio do autor não vai junto, porque um revisor que leu o raciocínio tende a aceitar as mesmas premissas.

### 5.4 Regras comuns
1. Todo agente lê o `CLAUDE.md` antes de agir e segue as regras do §3.
2. Só o orquestrador faz commit, *push*, PR e *merge* e fala com o usuário.
3. Nenhum agente escreve número agronômico de memória.
4. Todo agente responde ao orquestrador no formato do próprio arquivo, com as perguntas P1 separadas.
5. Se a API recusar o *merge* na sessão, o orquestrador deixa o PR com CI verde e pede ao usuário o *merge* pelo navegador (ponto P3).

### 5.5 Comandos do orquestrador
Os comandos ficam em `.claude/commands/` e valem em toda sessão com o repositório anexado.

| Comando | O que faz |
|---|---|
| `/continuar [esforço] [passo]` | Executa os passos pendentes do esforço pela cadeia da §5.2, um PR por passo |
| `/revisar <branch ou PR>` | Chama o revisor agronômico e o arquiteto sobre um diff e mostra os vereditos |
| `/registrar-fonte <URL, DOI ou PDF>` | Chama o curador para registrar uma publicação e abre o PR |

A frase "Claudinho, continue o simulador-agro." tem o mesmo efeito de `/continuar` sem argumento.

### 5.6 Verificação automática
O `tools/conferir_agentes.py` roda no CI dentro do job de links. Ele barra o PR quando um agente perde o frontmatter, muda de nome sem mudar o arquivo, usa modelo ou ferramenta desconhecida, perde a regra de não fazer commit, ganha `Edit` ou `Write` num papel só de leitura ou fica fora da tabela da §5.1.

## 6. Decisões

| Decisão | Mecanismo / motivo | Alternativas descartadas | Origem |
|---|---|---|---|
| Especificação separada da implementação | Erros de especificação não aparecem no código, que faz o que a especificação manda | Dev que lê a fonte e implementa direto | agente, decisão 64 |
| Revisor agronômico sem acesso ao raciocínio do autor | Revisão independente pega premissas que o autor não questionou | Autoavaliação do autor | agente, decisão 64 |
| Donos de arquivo | Evita conflito de *merge* entre agentes em paralelo | Edição livre | agente, decisão 64 |
| Cadeia completa só em passo `alto` e `extra` | Cada agente relê o projeto do zero; no passo `médio` o CI já pega o erro | Cadeia em todo passo | agente, decisão 64 |
| Opus nos papéis de julgamento e Sonnet nos de execução | Especificação, revisão e núcleo determinístico pedem raciocínio longo; testes, CI e arte seguem receita | Mesmo modelo para todos | agente, decisão 64 |

## 7. Exemplos
Passo B5 (astronomia e ET0, esforço `extra`).
1. O orquestrador cria a *branch* `feat/b5-astronomia-et0` e chama o modelador com o passo B5.
2. O modelador escreve a especificação com as equações do FAO-56 e os exemplos 8 a 13 e 17 a 19 como testes.
3. O curador confere página e licença do FAO-56.
4. O arquiteto aprova a interface do módulo de clima.
5. O dev do núcleo implementa com `agro::detmath` e os testes.
6. O QA roda `tools/testar_nucleo.sh` e acrescenta testes de borda (latitude no equador, dia 1 e dia 365).
7. O revisor agronômico confere os valores dos testes contra o FAO-56.
8. O orquestrador abre o PR, espera o CI e atualiza `STATUS`, `MAPA` e `DECISOES`.

## 8. Casos de teste
1. Passo `médio` → nenhum agente é chamado além do orquestrador, salvo se o passo cai inteiro numa área.
2. PR que muda número agronômico → a resposta do revisor agronômico está no corpo do PR.
3. PR que muda `engine/native/` → a resposta do arquiteto está no corpo do PR.

## 9. Perguntas abertas
Nenhuma.

## 10. Critérios de pronto
- [x] Todas as seções preenchidas.
- [x] Arquivos dos agentes em `.claude/agents/` coerentes com a §5.1.
- [x] Links internos válidos.
- [x] `tools/conferir_agentes.py` sem erro.
