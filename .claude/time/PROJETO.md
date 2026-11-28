# Projeto do time — simulador-agro

> Vínculo do kit `time-de-agentes` com o `simulador-agro`. Os agentes leem este arquivo antes de agir. O que vale para qualquer projeto está no `PROTOCOLO.md`.

## 1. Domínio
1. O projeto é um simulador 3D de manejo de propriedade rural. Clima, solo, água, planta e fitossanidade são calculados por modelos com passo fixo num núcleo C++ determinístico. O Godot só desenha.
2. O domínio técnico é agronomia e modelagem solo-planta-atmosfera. O especialista-dominio atua como engenheiro agrônomo modelador.
3. Todo número agronômico tem fonte registrada com página ou tabela. A Embrapa é a fonte primária. INMET, MAPA/Agrofit e outros órgãos brasileiros cobrem lacunas. Parâmetro estrangeiro entra como [PROVISÓRIO] (`docs/00_INDICE.md` §1.4).
4. O usuário prioriza robustez sobre velocidade. A cadeia do esforço nunca é encurtada por pressa (decisão 67).

## 2. Documentos do projeto

| Papel do documento | Arquivo |
|---|---|
| Regras permanentes | `CLAUDE.md` |
| Estado atual | `docs/STATUS.md` |
| Plano e passos | `docs/MAPA_DO_PROJETO.md` |
| Decisões | `docs/DECISOES.md` |
| Arquitetura de simulação | `docs/ARQUITETURA_SIMULACAO.md` |
| Modelos e dados | `docs/BASE_MODELOS.md` |

## 3. Donos de arquivo

| Agente | Origem | Dono de |
|---|---|---|
| orquestrador | sessão | `CLAUDE.md`, `docs/STATUS.md`, `docs/MAPA_DO_PROJETO.md`, `docs/DECISOES.md`, `docs/00_INDICE.md`, `.claude/time/PROJETO.md`, `.claude/time/LICOES.md`, `kit/time-de-agentes/` |
| `arquiteto` | kit | nenhum (só leitura). Propõe o texto de `docs/ARQUITETURA_SIMULACAO.md` e dos documentos 02, 04 e 15 |
| `especialista-dominio` | kit | `docs/BASE_MODELOS.md`, documentos 05, 10 e 14 |
| `curador-fontes` | kit | `docs/referencias/`, `packs/`, documento 19 |
| `revisor-dominio` | kit | nenhum (só leitura) |
| `dev` | kit | área `nucleo` em `engine/native/`; área `godot` no projeto Godot e nos documentos 06, 08 e 18 |
| `qa` | kit | testes novos e documento 16 |
| `validador` | kit | `tools/validacao/` e documento 22 |
| `devops` | kit | `.github/`, `tools/ambiente/`, documento 03 |
| `designer-ux` | kit | documentos 01, 11, 12 e 13 e `docs/interface/` |
| `artista-3d` | kit | `art/` e documento 17 |
| `auditor-processo` | kit | nenhum (só leitura) |

## 4. Notas por papel

### arquiteto
1. Confere em todo diff as regras do `CLAUDE.md` §3.11. Estado do mundo só no `agro_core`. Compilação com `-ffp-contract=off` e sem `-ffast-math`. Funções elementares só de `agro::detmath`. Estoque conservado só por `Ledger::transfer`. Sorteio só em `agro::rng`. Nada depende do tempo do quadro.
2. A ponte com o Godot tem cinco chamadas (`step_to`, `act`, `read`, `save`, `load`). Chamada nova é mudança de contrato.
3. Módulos falam só com donos de recurso por demanda e alocação (`ARQUITETURA_SIMULACAO` §4.3). A ordem causal do passo diário (§4.2) é contrato.

### especialista-dominio
1. Rótulos do projeto no `CLAUDE.md` §3.7. Lacunas na `BASE_MODELOS` §10.
2. Erros típicos que a especificação precisa evitar.
   - Soma térmica usada com Tb, Tu ou método de cálculo de outra fonte. Cada relógio térmico guarda Tb, Tu e método (decisão 61).
   - RUE e coeficiente de extinção em base de radiação diferente da equação (decisão 63).
   - Parâmetro em dias de calendário usado como se fosse em graus-dia (decisão 62).
   - Unidade por hectare misturada com unidade por célula do ledger (`ARQUITETURA_SIMULACAO` §6).
   - Perda ou explicação no relatório de safra sem função de estresse definida (decisão 60).
3. Fonte primária vence citação secundária, salvo valor usado num cálculo da própria fonte secundária (decisão 58).

### curador-fontes
1. Registro em `docs/referencias/fontes.json`, formato em `docs/referencias/FONTES.md`. Item da fila não pode ser citado.
2. Ordem de busca BDPA, Infoteca-e e Alice da Embrapa, depois as fontes complementares do `00_INDICE` §1.4.
3. PDF baixado fica em `docs/referencias/pdf/`, fora do Git.
4. Ingestão de cultura segue o fluxo e a ficha do documento 19.
5. Verificação `python3 tools/conferir_fontes.py`.

### revisor-dominio
1. Confere a condição do experimento de cada valor (cultivar, região, solo, época, densidade).
2. Confere se o par de parâmetros vem da mesma calibração (Tb com soma térmica, RUE com k, CGC com o relógio do dossel).

### dev
Área `nucleo`.
1. Caminho `engine/native/`. Leia `engine/native/README.md` e `ARQUITETURA_SIMULACAO` §6, §7 e §9.
2. Regras do `CLAUDE.md` §3.11. Estado em estrutura de arrays de `double`. Nenhum número agronômico no código.
3. Mudou o detmath de propósito, atualize `engine/native/golden/` e explique por quê.
4. Verificação `tools/testar_nucleo.sh` completo.

Área `godot`.
1. Só depois da Etapa C do `MAPA_DO_PROJETO`, salvo pedido do usuário (`CLAUDE.md` §3.3).
2. Renderizador Compatibility, sem texturas e sem sombras em tempo real. Orçamento do `00_INDICE` §3.3.
3. GDScript só orquestra e desenha. Nenhum estado agronômico em GDScript. Física do protagonista fora do mundo calculado.
4. Testes gdUnit4 headless conforme o `CLAUDE.md` §5.

### qa
1. Invariantes. Fechamento exato do ledger, mesmo hash em 1x, 8x, dormir, pular até o evento e save/load, mesmo hash em gcc, clang e MinGW.
2. Testes de modelo contra o valor publicado da especificação, com tolerância declarada.
3. Na fase 1 em diante mede FPS e custo por célula no notebook (passos D1b e D9).

### validador
1. Etapa V do `MAPA_DO_PROJETO`. Cenários sem cultura nas cinco regiões com a série BR-DWGD.
2. Métricas do Documentos 381 da Embrapa Cerrados (viés médio, RQME, eficiência, índice d e índice c).
3. Limites de aceite no documento 22. Job de validação do CI no passo V7, junto com o devops.

### devops
1. Os nomes dos jobs do CI são checks obrigatórios da regra da `main`. Renomear um job exige mudar a regra pelo navegador.
2. Versões fixadas em `tools/ambiente/versoes.env`. CI fixado pela decisão 13.

### designer-ux
1. Texto ao jogador em português do Brasil. Recomendação ao jogador cita a fonte.
2. Só valores medidos na tela. Sem fome nem energia do personagem (decisão 47). Fatores de perda da fase 1 pela decisão 60.
3. Wireframes em SVG em `docs/interface/`.

### artista-3d
1. Pipeline do `CLAUDE.md` §6. Low-poly, cores chapadas, sem textura, escala em metros, origem no chão.
2. Plantas com um modelo por estádio BBCH. Modelos do Meshy até 3300 polígonos.
3. Fotos do usuário em `art/fotos/`, fora do Git.

### auditor-processo
1. PRs em `pedrooalvess1-glitch/simulador-agro`. Decisões em `docs/DECISOES.md`.
2. Defeitos achados por revisão já registrados estão no `LICOES.md`.

## 5. Modelos

| Agente ou área | Modelo | Motivo |
|---|---|---|
| `dev` (área nucleo) | opus | O núcleo determinístico e o ledger exigem raciocínio longo e erro custa caro |

## 6. Verificações
```bash
python3 .claude/time/conferir_time.py
python3 kit/time-de-agentes/tools/test_conferir_time.py
python3 tools/conferir_fontes.py
python3 tools/checar_links.py
tools/testar_nucleo.sh            # quando o núcleo muda
```

## 7. Fonte do kit
A fonte do kit fica em `kit/time-de-agentes/` deste repositório. Mude a fonte e rode `bash kit/time-de-agentes/instalar.sh .` na raiz. A cópia em `.claude/` nunca é editada à mão.
