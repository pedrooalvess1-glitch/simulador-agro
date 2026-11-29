# Projeto do time — simulador-agro

> Vínculo do kit `time-de-agentes` com o `simulador-agro`. Os agentes leem este arquivo antes de agir. O que vale para qualquer projeto está no `PROTOCOLO.md`.

## 1. Domínio
1. O projeto é um simulador 3D de manejo de propriedade rural. Clima, solo, água, planta e fitossanidade são calculados por modelos com passo fixo num núcleo C++ determinístico. O Godot só desenha.
2. O domínio técnico é agronomia e modelagem solo-planta-atmosfera. O especialista-dominio atua como engenheiro agrônomo modelador.
3. Todo número agronômico tem fonte registrada com página ou tabela. A Embrapa é a fonte primária. INMET, MAPA/Agrofit e outros órgãos brasileiros cobrem lacunas. Parâmetro estrangeiro entra como [PROVISÓRIO] (`docs/00_INDICE.md` §1.4).
4. Os rótulos de dado e de decisão estão no `CLAUDE.md` §3.7.

## 2. Documentos do projeto

| Papel do documento | Arquivo |
|---|---|
| Regras permanentes | `CLAUDE.md` |
| Estado atual | `docs/STATUS.md` |
| Plano e passos | `docs/MAPA_DO_PROJETO.md` (passos com ID como B5, esforço `médio`, `alto` ou `extra` e caixa de estado) |
| Decisões | `docs/DECISOES.md` |
| Registro de referências | `docs/referencias/fontes.json`, conferido por `python3 tools/conferir_fontes.py` |
| Arquitetura de simulação | `docs/ARQUITETURA_SIMULACAO.md` |
| Modelos e dados | `docs/BASE_MODELOS.md` |

## 3. Papéis instalados

| Agente | Origem | Modelo | Dono de |
|---|---|---|---|
| orquestrador | sessão | o da sessão | `CLAUDE.md`, `docs/STATUS.md`, `docs/MAPA_DO_PROJETO.md`, `docs/DECISOES.md`, `docs/00_INDICE.md`, `docs/GLOSSARIO_DO_PROJETO.md`, `.claude/time/PROJETO.md`, `.claude/time/LICOES.md`, `kit/time-de-agentes/` |
| `arquiteto` | kit | padrão | nenhum (só leitura) |
| `especialista-dominio` | kit | padrão | `docs/BASE_MODELOS.md`, `docs/05_*.md`, `docs/10_*.md`, `docs/14_*.md` |
| `curador-fontes` | kit | padrão | `docs/referencias/`, `packs/`, `docs/19_INGESTAO_DE_CULTURA.md` |
| `revisor-dominio` | kit | padrão | nenhum (só leitura) |
| `dev` | kit | padrão | por área (§4) |
| `qa` | kit | padrão | `tools/conferir_fontes.py`, `tools/checar_links.py`, `tools/test_*.py`, `tools/testar_nucleo.sh`, `engine/native/tests/`, `kit/time-de-agentes/tools/test_*.py`, `docs/16_*.md` |
| `validador` | kit | padrão | `tools/validacao/`, `docs/22_*.md` |
| `devops` | kit | padrão | `.github/`, `tools/ambiente/`, `docs/03_*.md` |
| `designer-ux` | kit | padrão | `docs/01_*.md`, `docs/11_*.md`, `docs/12_*.md`, `docs/13_INTERFACE.md`, `docs/interface/` |
| `artista-3d` | kit | padrão | `art/`, `docs/17_*.md` |
| `auditor-processo` | kit | padrão | nenhum (só leitura) |

O arquiteto propõe o texto de `docs/ARQUITETURA_SIMULACAO.md` e dos documentos 02, 04 e 15 no relatório. O orquestrador grava.

## 4. Notas por papel

### arquiteto
1. `ARQ-1` Confere em todo diff as regras do `CLAUDE.md` §3.11. Estado do mundo só no `agro_core`. Compilação com `-ffp-contract=off` e sem `-ffast-math`. Funções elementares só de `agro::detmath`. Estoque conservado só por `Ledger::transfer`. Sorteio só em `agro::rng`. Nada depende do tempo do quadro.
2. `ARQ-2` A ponte com o Godot tem cinco chamadas (`step_to`, `act`, `read`, `save`, `load`). Chamada nova é mudança de contrato.
3. `ARQ-3` Módulos falam só com donos de recurso por demanda e alocação (`ARQUITETURA_SIMULACAO` §4.3). A ordem causal do passo diário (§4.2) é contrato.
4. `ARQ-4` Em revisão de ferramenta ou de processo (por exemplo o kit), confere contrato de arquivo, compatibilidade de versão e acoplamento entre a ferramenta e os documentos que ela lê.

### especialista-dominio
1. `ESP-1` Cada relógio térmico guarda Tb, Tu e método de cálculo. Soma térmica nunca é usada com Tb, Tu ou método de outra fonte (decisão 61).
2. `ESP-2` RUE e coeficiente de extinção ficam na mesma base de radiação da equação (decisão 63).
3. `ESP-3` Parâmetro em dias de calendário é convertido para graus-dia e rotulado [PROVISÓRIO] (decisão 62).
4. `ESP-4` Unidade por hectare nunca se mistura com unidade por célula do ledger (`ARQUITETURA_SIMULACAO` §6).
5. `ESP-5` Perda ou explicação no relatório de safra só com função de estresse definida (decisão 60).
6. `ESP-6` Fonte primária vence citação secundária, salvo valor usado num cálculo da própria fonte secundária (decisão 58).
7. `ESP-7` Lacunas ficam na `BASE_MODELOS` §10.
8. `ESP-8` A daninha tem dois modelos separados. O crescimento emerge do banco de sementes e segue solo e clima com parâmetros próprios, sem regra que cite a cultura. A competição tira luz, água e nutrientes da cultura só pelos árbitros dos recursos da célula. A perda da cultura nunca vem de bônus fixo nem de curva de outra cultura (`BASE_MODELOS` §7.6).

### curador-fontes
1. `CUR-1` Formato do registro em `docs/referencias/FONTES.md`. Item da fila de verificação não pode ser citado.
2. `CUR-2` Ordem de busca BDPA, Infoteca-e e Alice da Embrapa, depois as fontes complementares do `00_INDICE` §1.4.
3. `CUR-3` PDF baixado fica em `docs/referencias/pdf/`, fora do Git.
4. `CUR-4` Ingestão de cultura segue o fluxo e a ficha do documento 19.

### revisor-dominio
1. `REV-1` Confere a condição do experimento de cada valor (cultivar, região, solo, época, densidade).
2. `REV-2` Confere se pares de parâmetros vêm da mesma calibração (Tb com soma térmica, RUE com k, CGC com o relógio do dossel).

### dev

| Área | Modelo | Dono de |
|---|---|---|
| `nucleo` | opus | `engine/native/` |
| `godot` | padrão | `engine/godot/`, `docs/06_*.md`, `docs/08_*.md`, `docs/18_*.md` |

1. `DEV-1` Nenhum número agronômico no código. Tudo vem do pacote.

#### nucleo
1. `DEV-NUCLEO-1` Leia `engine/native/README.md` e `ARQUITETURA_SIMULACAO` §6, §7 e §9 antes de mudar o núcleo.
2. `DEV-NUCLEO-2` Regras do `CLAUDE.md` §3.11. Estado em estrutura de arrays de `double`.
3. `DEV-NUCLEO-3` Mudou o detmath de propósito, atualize `engine/native/golden/` e explique por quê.
4. `DEV-NUCLEO-4` Verificação `tools/testar_nucleo.sh` completo.

#### godot
1. `DEV-GODOT-1` Só depois da Etapa C do `MAPA_DO_PROJETO`, salvo pedido do usuário (`CLAUDE.md` §3.3).
2. `DEV-GODOT-2` Renderizador Compatibility, sem texturas e sem sombras em tempo real. Orçamento do `00_INDICE` §3.3.
3. `DEV-GODOT-3` GDScript só orquestra e desenha. Nenhum estado agronômico em GDScript. Física do protagonista fora do mundo calculado.
4. `DEV-GODOT-4` Testes gdUnit4 headless conforme o `CLAUDE.md` §5.

### qa
1. `QA-1` Invariantes do núcleo. Fechamento exato do ledger, mesmo hash em 1x, 8x, dormir, pular até o evento e save/load, mesmo hash em gcc, clang e MinGW.
2. `QA-2` Testes de modelo contra o valor publicado da especificação, com tolerância declarada.
3. `QA-3` Da fase 1 em diante, mede FPS e custo por célula no notebook (passos D1b e D9).
4. `QA-4` Em revisão de ferramenta ou de processo, cada regra numerada que a ferramenta implementa tem caso de teste e cada leitor de arquivo passa por entradas hostis (vazio, só espaço, duplicado, rótulo ou marcador em outra caixa, BOM, CRLF, fora de UTF-8, `..`, caminho absoluto, nome com espaço e acento, ref inexistente, código de saída).

### validador
1. `VAL-1` Etapa V do `MAPA_DO_PROJETO`. Cenários sem cultura nas cinco regiões com a série BR-DWGD.
2. `VAL-2` Métricas do Documentos 381 da Embrapa Cerrados (viés médio, RQME, eficiência, índice d e índice c).
3. `VAL-3` Limites de aceite no documento 22. Job de validação do CI no passo V7, junto com o devops.

### devops
1. `OPS-1` Os nomes dos jobs do CI são checks obrigatórios da regra da `main`. Renomear um job exige mudar a regra pelo navegador.
2. `OPS-2` Versões fixadas em `tools/ambiente/versoes.env`. CI fixado pela decisão 13.

### designer-ux
1. `UX-1` Texto ao jogador em português do Brasil. Recomendação ao jogador cita a fonte.
2. `UX-2` Só valores medidos na tela. Sem fome nem energia do personagem (decisão 47). Fatores de perda da fase 1 pela decisão 60.
3. `UX-3` Wireframes em SVG em `docs/interface/`.

### artista-3d
1. `ART-1` Pipeline do `CLAUDE.md` §6. Low-poly, cores chapadas, sem textura, escala em metros, origem no chão.
2. `ART-2` Plantas com um modelo por estádio BBCH. Modelos do Meshy até 3300 polígonos.
3. `ART-3` Fotos do usuário em `art/fotos/`, fora do Git.

### auditor-processo
1. `AUD-1` PRs em `pedrooalvess1-glitch/simulador-agro`. Decisões em `docs/DECISOES.md`.
2. `AUD-2` Confere se cada lição do `LICOES.md` aponta onde foi incorporada e se a incorporação existe.

## 5. Verificações
```bash
python3 .claude/time/conferir_time.py
python3 kit/time-de-agentes/tools/test_conferir_time.py
python3 tools/conferir_fontes.py
python3 tools/checar_links.py
tools/testar_nucleo.sh            # quando o núcleo muda
```

## 6. Ambiente
1. As sessões rodam no Claude Code da nuvem do claude.ai, com o repositório anexado. O notebook do usuário é alcançado pela ponte do app Claude Desktop (`CLAUDE.md` §2).
2. A sessão já recusou merge pela API sem autorização explícita, push forçado e `isolation: worktree`. Merge recusado sai pelo Chrome do notebook operado pela sessão, e o usuário só entra para login e acesso. Os outros procedimentos estão no `PROTOCOLO.md` §7.3 e §9.

## 7. Fonte do kit
A fonte do kit fica em `kit/time-de-agentes/` deste repositório. Mude a fonte, suba a `VERSION`, rode `python3 kit/time-de-agentes/tools/conferir_time.py selar --base origin/main` e `bash kit/time-de-agentes/instalar.sh .` na raiz. A cópia em `.claude/` nunca é editada à mão.
