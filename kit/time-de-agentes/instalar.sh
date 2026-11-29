#!/usr/bin/env bash
# Instala ou atualiza o kit time-de-agentes num projeto.
#
# Uso: instalar.sh <raiz do projeto> [agente ...]
#   Sem lista, instala os agentes com origem kit no PROJETO.md §3 do projeto. Sem PROJETO.md, os do manifesto
#   anterior. Sem nenhum dos dois, todos os agentes do kit.
#   Agentes, comandos, PROTOCOLO.md e conferir_time.py são sobrescritos e registrados no KIT_MANIFEST.
#   Arquivo que saiu do kit é removido se não foi editado à mão.
#   PROJETO.md e LICOES.md só são criados a partir dos modelos quando não existem.
set -euo pipefail
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$KIT/tools/conferir_time.py" instalar "$@"
