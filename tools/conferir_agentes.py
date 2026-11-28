#!/usr/bin/env python3
"""Confere os agentes do time em .claude/agents/ contra o documento 23.

Regras conferidas:
  1. Cada arquivo tem frontmatter com name, description, tools e model.
  2. name é igual ao nome do arquivo e model é opus, sonnet, haiku ou inherit.
  3. tools só usa ferramentas conhecidas; agentes só de leitura não têm Edit nem Write.
  4. O corpo tem as seções "Leia antes de agir" e "Resposta ao orquestrador" e proíbe commit, push, PR e merge.
  5. A tabela de papéis do documento 23 cita todos os arquivos, e todo arquivo citado existe.

Uso: python3 tools/conferir_agentes.py  (sai com código 1 se houver erro)
"""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MODELOS = {"opus", "sonnet", "haiku", "inherit"}
FERRAMENTAS = {"Read", "Grep", "Glob", "Bash", "Edit", "Write", "WebSearch", "WebFetch", "NotebookEdit"}
SO_LEITURA = {"arquiteto-simulacao", "revisor-agronomico"}
ESCRITA = {"Edit", "Write", "NotebookEdit"}
SECOES = ("## Leia antes de agir", "## Resposta ao orquestrador")
PROIBICAO = "commit, push, PR nem merge"


def ler_frontmatter(texto):
    """Devolve (campos, corpo). Aceita só linhas chave: valor entre dois '---'."""
    if not texto.startswith("---\n"):
        return None, texto
    fim = texto.find("\n---\n", 4)
    if fim < 0:
        return None, texto
    campos = {}
    for linha in texto[4:fim].splitlines():
        if ":" in linha:
            chave, valor = linha.split(":", 1)
            campos[chave.strip()] = valor.strip()
    return campos, texto[fim + 5:]


def checar(raiz=None):
    raiz = Path(raiz or RAIZ)
    pasta = raiz / ".claude" / "agents"
    erros = []
    arquivos = sorted(pasta.glob("*.md")) if pasta.is_dir() else []
    if not arquivos:
        erros.append(f"{pasta}: nenhum agente encontrado")
    for arq in arquivos:
        onde = arq.relative_to(raiz)
        campos, corpo = ler_frontmatter(arq.read_text(encoding="utf-8"))
        if campos is None:
            erros.append(f"{onde}: frontmatter ausente ou mal fechado")
            continue
        for c in ("name", "description", "tools", "model"):
            if not campos.get(c):
                erros.append(f"{onde}: campo '{c}' ausente")
        if campos.get("name") and campos["name"] != arq.stem:
            erros.append(f"{onde}: name '{campos['name']}' difere do nome do arquivo")
        if campos.get("model") and campos["model"] not in MODELOS:
            erros.append(f"{onde}: model '{campos['model']}' inválido")
        tools = {t.strip() for t in campos.get("tools", "").split(",") if t.strip()}
        for t in sorted(tools - FERRAMENTAS):
            erros.append(f"{onde}: ferramenta desconhecida '{t}'")
        if arq.stem in SO_LEITURA and tools & ESCRITA:
            erros.append(f"{onde}: agente só de leitura com {sorted(tools & ESCRITA)}")
        for s in SECOES:
            if s not in corpo:
                erros.append(f"{onde}: seção '{s}' ausente")
        if PROIBICAO not in corpo:
            erros.append(f"{onde}: falta a regra '{PROIBICAO}'")
    doc = raiz / "docs" / "23_TIME_DE_AGENTES.md"
    if not doc.is_file():
        erros.append(f"{doc.relative_to(raiz)}: documento ausente")
        return erros
    citados = set(re.findall(r"`([a-z0-9-]+)\.md`", doc.read_text(encoding="utf-8")))
    nomes = {a.stem for a in arquivos}
    for n in sorted(nomes - citados):
        erros.append(f"docs/23_TIME_DE_AGENTES.md: agente '{n}' não aparece na tabela de papéis")
    for n in sorted(citados - nomes):
        if not (raiz / "docs" / f"{n}.md").exists() and not (raiz / f"{n}.md").exists():
            erros.append(f"docs/23_TIME_DE_AGENTES.md: cita '{n}.md', que não existe em .claude/agents/")
    return erros


if __name__ == "__main__":
    erros = checar()
    for e in erros:
        print(e)
    if erros:
        sys.exit(1)
    print(f"Agentes OK: {len(list((RAIZ / '.claude' / 'agents').glob('*.md')))} agente(s) coerentes com o documento 23.")
