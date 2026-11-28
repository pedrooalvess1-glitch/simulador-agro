#!/usr/bin/env python3
"""Testes do tools/conferir_agentes.py com um time de brinquedo.

Uso: python3 tools/test_conferir_agentes.py  (sai com código 1 se algum caso falhar)
"""
import importlib.util
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("conferir_agentes", AQUI / "conferir_agentes.py")
ca = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ca)

CORPO = "\n## Leia antes de agir\nx\n## Resposta ao orquestrador\nVocê não faz commit, push, PR nem merge.\n"


def agente(nome, tools, model="sonnet", corpo=CORPO, name=None):
    return f"---\nname: {name or nome}\ndescription: d\ntools: {tools}\nmodel: {model}\n---\n{corpo}"


def rodar(arquivos, doc):
    with tempfile.TemporaryDirectory() as d:
        raiz = Path(d)
        (raiz / ".claude" / "agents").mkdir(parents=True)
        (raiz / "docs").mkdir()
        for nome, texto in arquivos.items():
            (raiz / ".claude" / "agents" / f"{nome}.md").write_text(texto, encoding="utf-8")
        (raiz / "docs" / "23_TIME_DE_AGENTES.md").write_text(doc, encoding="utf-8")
        return ca.checar(raiz)


falhas = []
ok = rodar({"dev-x": agente("dev-x", "Read, Edit"), "revisor-agronomico": agente("revisor-agronomico", "Read, Grep")},
           "| `dev-x.md` |\n| `revisor-agronomico.md` |")
if ok:
    falhas.append(f"time válido deu erro: {ok}")

casos = {
    "name diferente": ({"dev-x": agente("dev-x", "Read", name="outro")}, "`dev-x.md`", "difere"),
    "model inválido": ({"dev-x": agente("dev-x", "Read", model="gpt")}, "`dev-x.md`", "model"),
    "ferramenta desconhecida": ({"dev-x": agente("dev-x", "Read, Voar")}, "`dev-x.md`", "desconhecida"),
    "revisor com Write": ({"revisor-agronomico": agente("revisor-agronomico", "Read, Write")}, "`revisor-agronomico.md`", "só de leitura"),
    "sem seção": ({"dev-x": agente("dev-x", "Read", corpo="\nnada\n")}, "`dev-x.md`", "seção"),
    "fora do documento": ({"dev-x": agente("dev-x", "Read")}, "nada", "não aparece"),
    "citado sem arquivo": ({"dev-x": agente("dev-x", "Read")}, "`dev-x.md` `dev-y.md`", "não existe"),
}
for caso, (arqs, doc, trecho) in casos.items():
    erros = rodar(arqs, doc)
    if not any(trecho in e for e in erros):
        falhas.append(f"{caso}: esperado erro com '{trecho}', veio {erros}")

for f in falhas:
    print(f)
if falhas:
    sys.exit(1)
print(f"Testes do verificador de agentes OK: {1 + len(casos)} caso(s).")
