# Projeto do time

> Vínculo do kit `time-de-agentes` com este projeto. Os agentes leem este arquivo antes de agir. Troque cada `<preencher>` e apague as linhas e seções dos papéis que o projeto não instalou. O verificador barra o arquivo enquanto houver `<preencher>`.

## 1. Domínio
<preencher: o que o projeto produz, o domínio técnico, quem é o especialista de domínio e o que conta como fonte>

## 2. Documentos do projeto

| Papel do documento | Arquivo |
|---|---|
| Regras permanentes | <preencher> |
| Estado atual | <preencher> |
| Plano e passos | <preencher: arquivo e formato dos passos, com ID, esforço e estado> |
| Decisões | <preencher> |
| Registro de referências | <preencher: arquivo e verificador, ou nenhum> |

## 3. Papéis instalados

| Agente | Origem | Modelo | Dono de |
|---|---|---|---|
| orquestrador | sessão | o da sessão | <preencher> |
| `arquiteto` | kit | padrão | nenhum (só leitura) |
| `especialista-dominio` | kit | padrão | <preencher: caminhos entre crases> |
| `curador-fontes` | kit | padrão | <preencher: caminhos entre crases> |
| `revisor-dominio` | kit | padrão | nenhum (só leitura) |
| `dev` | kit | padrão | por área (§4) |
| `qa` | kit | padrão | <preencher: caminhos dos testes entre crases> |
| `validador` | kit | padrão | <preencher: caminhos entre crases> |
| `devops` | kit | padrão | <preencher: caminhos entre crases> |
| `designer-ux` | kit | padrão | <preencher: caminhos entre crases> |
| `artista-3d` | kit | padrão | <preencher: caminhos entre crases> |
| `auditor-processo` | kit | padrão | nenhum (só leitura) |

Caminho que termina em `/` vale para a pasta inteira. Os outros aceitam `*`.

## 4. Notas por papel
Cada item numerado é uma regra e começa com um ID entre crases no formato `LETRAS-N`. Item numerado sem ID é erro. O relatório do papel responde cada ID no campo `regras`.

### arquiteto
1. `ARQ-1` <preencher: regra de arquitetura que toda revisão confere>

### especialista-dominio
1. `ESP-1` <preencher>

### curador-fontes
1. `CUR-1` <preencher>

### revisor-dominio
1. `REV-1` <preencher>

### dev

| Área | Modelo | Dono de |
|---|---|---|
| `<preencher: nome da área>` | padrão | <preencher: caminhos entre crases> |

1. `DEV-1` <preencher: regra que vale para todas as áreas>

#### <preencher: nome da área>
1. `DEV-<AREA>-1` <preencher: regra da área>

### qa
1. `QA-1` <preencher>

### validador
1. `VAL-1` <preencher>

### devops
1. `OPS-1` <preencher>

### designer-ux
1. `UX-1` <preencher>

### artista-3d
1. `ART-1` <preencher>

### auditor-processo
1. `AUD-1` <preencher>

## 5. Verificações
```bash
python3 .claude/time/conferir_time.py
<preencher: demais verificações do projeto>
```

## 6. Ambiente
<preencher: onde as sessões rodam e as restrições do ambiente que o PROTOCOLO.md §9 não cobre>

## 7. Fonte do kit
<preencher: onde fica a fonte do kit e como reinstalar; a versão instalada está no KIT_MANIFEST>
