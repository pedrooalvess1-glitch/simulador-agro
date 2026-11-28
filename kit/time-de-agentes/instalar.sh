#!/usr/bin/env bash
# Instala ou atualiza o kit time-de-agentes num projeto.
#
# Uso: instalar.sh <raiz do projeto> [agente ...]
#   Sem lista, instala todos os agentes do kit. Com lista, instala só os indicados.
#   Agentes, comandos, PROTOCOLO.md, conferir_time.py e KIT_VERSION são sobrescritos.
#   PROJETO.md e LICOES.md só são criados a partir dos modelos quando não existem.
#   Depois de instalar, preencha o PROJETO.md e rode python3 .claude/time/conferir_time.py.
set -euo pipefail

KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${1:?informe a raiz do projeto}"
shift
[ -d "$DEST" ] || { echo "pasta inexistente: $DEST" >&2; exit 1; }

AGENTES=()
if [ "$#" -gt 0 ]; then
  AGENTES=("$@")
else
  for f in "$KIT"/agents/*.md; do AGENTES+=("$(basename "$f" .md)"); done
fi
for a in "${AGENTES[@]}"; do
  [ -f "$KIT/agents/$a.md" ] || { echo "agente desconhecido no kit: $a" >&2; exit 1; }
done

mkdir -p "$DEST/.claude/agents" "$DEST/.claude/commands" "$DEST/.claude/time"
for a in "${AGENTES[@]}"; do cp "$KIT/agents/$a.md" "$DEST/.claude/agents/$a.md"; done
cp "$KIT"/commands/*.md "$DEST/.claude/commands/"
cp "$KIT/time/PROTOCOLO.md" "$DEST/.claude/time/PROTOCOLO.md"
cp "$KIT/tools/conferir_time.py" "$DEST/.claude/time/conferir_time.py"
cp "$KIT/VERSION" "$DEST/.claude/time/KIT_VERSION"
criados=""
if [ ! -f "$DEST/.claude/time/PROJETO.md" ]; then cp "$KIT/time/PROJETO.modelo.md" "$DEST/.claude/time/PROJETO.md"; criados+=" PROJETO.md"; fi
if [ ! -f "$DEST/.claude/time/LICOES.md" ]; then cp "$KIT/time/LICOES.modelo.md" "$DEST/.claude/time/LICOES.md"; criados+=" LICOES.md"; fi

echo "Kit $(cat "$KIT/VERSION") instalado em $DEST com ${#AGENTES[@]} agente(s).${criados:+ Criados a partir dos modelos:$criados.}"
