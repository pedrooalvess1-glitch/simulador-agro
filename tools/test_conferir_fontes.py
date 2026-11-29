#!/usr/bin/env python3
"""Testes do tools/conferir_fontes.py: registro, citações em .md e dados com fonte em .json.

Uso: python3 tools/test_conferir_fontes.py  (sai com código 1 se algum caso falhar)
"""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("conferir_fontes", AQUI / "conferir_fontes.py")
cf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cf)

BOA = {
    "id": "EMB-TESTE-2020-ALFACE", "titulo": "Título", "autoria": "Embrapa Teste",
    "tipo": "Circular Técnica", "ano": 2020, "url": "https://www.embrapa.br/x",
    "acesso": "2026-11-22", "licenca": "a conferir",
}


FILA = {"id_proposto": "EMB-FILA-2020-X", "referencia": "Autor. Título.", "falta": "ano"}


def rodar(fontes, arquivos, fila=None):
    """Monta um repositório temporário e devolve a lista de erros."""
    with tempfile.TemporaryDirectory() as d:
        raiz = Path(d)
        (raiz / "docs/referencias").mkdir(parents=True)
        registro = {"dominios_permitidos": ["embrapa.br"], "fontes": fontes}
        if fila is not None:
            registro["fila_de_verificacao"] = fila
        (raiz / "docs/referencias/fontes.json").write_text(json.dumps(registro), encoding="utf-8")
        for nome, conteudo in arquivos.items():
            p = raiz / nome
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(conteudo if isinstance(conteudo, str) else json.dumps(conteudo), encoding="utf-8")
        cf.RAIZ = raiz
        return cf.checar()[0]


CASOS = [  # (nome, fontes, arquivos, trechos esperados nos erros[, fila]; vazio = nenhum erro)
    ("registro e citações válidos", [BOA], {
        "docs/a.md": "Dado [FONTE:EMB-TESTE-2020-ALFACE]. Legenda `[FONTE]` em código.\n```\n[FONTE:X-Y]\n```\n",
        "packs/p/crops/lettuce.json": {"spacing": {"value": 25, "unit": "cm", "fonte": "EMB-TESTE-2020-ALFACE", "local": "p. 7"},
                                       "name": "Alface", "bed_count": 3},
    }, []),
    ("registro vazio é válido", [], {}, []),
    ("citação a ID inexistente", [BOA], {"docs/a.md": "[FONTE:EMB-X-2020-Y]"}, ["EMB-X-2020-Y"]),
    ("rótulo [FONTE] sem ID", [BOA], {"packs/p/README.md": "isto é [FONTE] solto"}, ["sem ID"]),
    ("ID repetido", [BOA, BOA], {}, ["ID repetido"]),
    ("ID fora do formato", [dict(BOA, id="emb-teste")], {}, ["fora do formato"]),
    ("campo ausente", [{k: v for k, v in BOA.items() if k != "licenca"}], {}, ["licenca"]),
    ("domínio não permitido", [dict(BOA, url="https://exemplo.com/x")], {}, ["exemplo.com"]),
    ("URL sem https", [dict(BOA, url="http://www.embrapa.br/x")], {}, ["https"]),
    ("data de acesso inválida", [dict(BOA, acesso="22/11/2026")], {}, ["AAAA-MM-DD"]),
    ("ano inválido", [dict(BOA, ano="2020")], {}, ["'ano'"]),
    ("json com fonte inexistente e sem local", [BOA], {
        "packs/p/x.json": [{"value": 1, "unit": "t/ha", "fonte": "EMB-NAO-2020-EXISTE"}]}, ["não existe", "'local'"]),
    ("dado agronômico sem fonte", [BOA], {"packs/p/x.json": {"kc": {"value": 1.0, "unit": "-"}}}, ["sem 'fonte'"]),
    ("json inválido", [BOA], {"packs/p/x.json": "{nao json"}, ["JSON inválido"]),
    ("pendências como lista de textos", [dict(BOA, pendencias=["confirmar páginas"])], {}, []),
    ("pendências inválidas", [dict(BOA, pendencias="texto")], {}, ["'pendencias'"]),
    ("fila válida", [BOA], {}, [], [FILA]),
    ("item da fila incompleto", [BOA], {}, ["falta"], [{"id_proposto": "X-1", "referencia": "R"}]),
    ("item da fila não pode ser citado", [BOA], {"docs/a.md": "[FONTE:EMB-FILA-2020-X]"}, ["EMB-FILA-2020-X"], [FILA]),
    ("mesmo ID no registro e na fila", [BOA], {}, ["ao mesmo tempo"], [dict(FILA, id_proposto=BOA["id"])]),
    ("contagens marcadas certas", [BOA], {"docs/s.md": "1<!-- contagem:fontes --> fontes registradas e 1<!-- contagem:fila --> na fila."}, [], [FILA]),
    ("contagem marcada de fontes errada", [BOA], {"docs/s.md": "O registro tem 59<!-- contagem:fontes --> publicações registradas."}, ["contagem 'fontes' = 59 difere"]),
    ("contagem marcada da fila errada", [BOA], {"docs/m.md": "| 🔄 1<!-- contagem:fontes --> registradas, 13<!-- contagem:fila --> na fila |"}, ["contagem 'fila' = 13 difere"], [FILA]),
    ("contagem marcada dentro de bloco de código é ignorada", [BOA], {"docs/c.md": "```\n9<!-- contagem:fontes -->\n```\n"}, []),
]

# Casos do QA (T1). A busca por frase virou aviso (decisão 68): só a contagem marcada barra o PR.
# Por isso os casos de falso positivo esperam nenhum erro e os de falso negativo esperam aviso.
CASOS.extend([
    ("QA - contagem maiúscula e singular certas", [BOA], {"docs/q.md": "1 fonte registrada.\n1 publicação na fila."}, [], [FILA]),
    ("QA - contagem com negrito e número certo", [BOA], {"docs/q.md": "**1** fontes registradas"}, []),
    ("QA - contagem errada em docs/ aninhado", [BOA], {"docs/sub/q.md": "7<!-- contagem:fontes --> fontes registradas"}, ["difere"]),
    ("QA - duas contagens erradas na mesma linha", [BOA], {"docs/q.md": "5<!-- contagem:fontes --> registradas, 9<!-- contagem:fila --> na fila"}, ["contagem 'fontes' = 5", "contagem 'fila' = 9"], [FILA]),
    ("QA - contagem sem fila no registro", [BOA], {"docs/q.md": "0<!-- contagem:fila --> itens na fila"}, []),
    ("QA - contagem errada com CRLF", [BOA], {"docs/q.md": "texto\r\n7<!-- contagem:fontes --> fontes registradas\r\n"}, ["difere"]),
    ("QA - 'N fontes registradas' em frase sobre outra coisa", [BOA], {"docs/q.md": "Cada dossiê de cultura traz 3 fontes registradas por tema."}, []),
    ("QA - 'N itens na fila' de outro assunto", [BOA], {"docs/q.md": "O runner do CI tem 7 itens na fila de espera."}, []),
])

AVISOS = [  # (nome, arquivos, trecho esperado nos avisos; None = nenhum aviso)
    ("QA - milhar na contagem", {"docs/q.md": "1.200 fontes registradas"}, "'1.200 fontes registradas'"),
    ("QA - singular errado", {"docs/q.md": "99 fonte registrada"}, "sem marcador"),
    ("QA - negrito errado", {"docs/q.md": "**99** fontes registradas"}, "sem marcador"),
    ("QA - frase quebrada em duas linhas", {"docs/q.md": "O registro tem 99 fontes\nregistradas."}, "sem marcador"),
    ("QA - 'N fontes no registro'", {"docs/q.md": "Há 99 fontes no registro."}, "sem marcador"),
    ("QA - contagem em tabela", {"docs/q.md": "| Fontes registradas | 99 |"}, "sem marcador"),
    ("QA - espaço não separável", {"docs/q.md": "99\u00a0fontes registradas"}, "sem marcador"),
    ("contagem marcada não gera aviso", {"docs/q.md": "1<!-- contagem:fontes --> fontes registradas"}, None),
    ("fila de verificação sem marcador", {"docs/q.md": "24 na fila de verificação"}, "sem marcador"),
]

falhas = []
for caso in CASOS:
    nome, fontes, arquivos, esperado = caso[:4]
    erros = rodar(fontes, arquivos, caso[4] if len(caso) > 4 else None)
    if not esperado and erros:
        falhas.append(f"{nome}: esperava nenhum erro, veio {erros}")
    for trecho in esperado:
        if not any(trecho in e for e in erros):
            falhas.append(f"{nome}: esperava erro com {trecho!r}, veio {erros}")

for nome, arquivos, trecho in AVISOS:
    with tempfile.TemporaryDirectory() as d:
        raiz = Path(d)
        (raiz / "docs/referencias").mkdir(parents=True)
        (raiz / "docs/referencias/fontes.json").write_text(json.dumps({"dominios_permitidos": ["embrapa.br"], "fontes": [BOA]}), encoding="utf-8")
        for n, c in arquivos.items():
            (raiz / n).parent.mkdir(parents=True, exist_ok=True)
            (raiz / n).write_text(c, encoding="utf-8")
        cf.RAIZ = raiz
        erros, _, _, avisos = cf.checar()
        if erros:
            falhas.append(f"{nome}: aviso não pode virar erro, veio {erros}")
        if trecho is None and avisos:
            falhas.append(f"{nome}: esperava nenhum aviso, veio {avisos}")
        if trecho is not None and not any(trecho in a for a in avisos):
            falhas.append(f"{nome}: esperava aviso com {trecho!r}, veio {avisos}")

for f in falhas:
    print("FALHOU:", f)
total = len(CASOS) + len(AVISOS)
print(f"{len(falhas)} falha(s) em {total} casos" if falhas else f"{total}/{total} casos OK")
sys.exit(1 if falhas else 0)
