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
    "acesso": "2026-11-22", "licenca": "Embrapa, acesso aberto",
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
            if nome.endswith("q.md") and conteudo == "é":
                p.write_bytes("é".encode("latin-1"))
                continue
            if isinstance(conteudo, bytes):
                p.write_bytes(conteudo)
                continue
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
    ("etapa da fila vazia", [BOA], {}, ["etapa"], [dict(FILA, etapa=" ")]),
    ("licença ainda a conferir", [dict(BOA, licenca="acesso aberto; licença a conferir")], {}, ["a conferir"]),
    ("etapa da fila preenchida", [BOA], {}, [], [dict(FILA, etapa="V1")]),
    ("etapa existe no MAPA", [BOA], {"docs/MAPA_DO_PROJETO.md": "- [ ] **B1.** a\n- [ ] **B10.** b\n- [ ] **B0.1.** c\n- [ ] **D1a.** d\n"}, [], [dict(FILA, etapa="B10")]),
    ("etapa com espaços nas pontas existe no MAPA", [BOA], {"docs/MAPA_DO_PROJETO.md": "- [ ] **B1.** a\n- [ ] **B10.** b\n- [ ] **B0.1.** c\n- [ ] **D1a.** d\n"}, [], [dict(FILA, etapa=" B1 ")]),
    ("etapa de ponto e letra existe no MAPA", [BOA], {"docs/MAPA_DO_PROJETO.md": "- [ ] **B1.** a\n- [ ] **B10.** b\n- [ ] **B0.1.** c\n- [ ] **D1a.** d\n"}, [], [dict(FILA, etapa="D1a")]),
    ("etapa inexistente no MAPA", [BOA], {"docs/MAPA_DO_PROJETO.md": "- [ ] **B1.** a\n- [ ] **B10.** b\n- [ ] **B0.1.** c\n- [ ] **D1a.** d\n"}, ["etapa 'V1' não existe"], [dict(FILA, etapa="V1")]),
    ("etapa parecida não vale (B1 contra B11)", [BOA], {"docs/MAPA_DO_PROJETO.md": "- [ ] **B1.** a\n- [ ] **B10.** b\n- [ ] **B0.1.** c\n- [ ] **D1a.** d\n"}, ["etapa 'B11' não existe"], [dict(FILA, etapa="B11")]),
    ("etapa numérica na fila", [BOA], {"docs/MAPA_DO_PROJETO.md": "- [ ] **B1.** a\n- [ ] **B10.** b\n- [ ] **B0.1.** c\n- [ ] **D1a.** d\n"}, ["etapa"], [dict(FILA, etapa=5)]),
    ("sem MAPA a etapa não é conferida", [BOA], {}, [], [dict(FILA, etapa="Z9")]),
    ("decisões consecutivas", [BOA], {"docs/DECISOES.md": "| # | Data |\n|---|---|\n| 1 | a |\n| 2 | b |\n| 3 | c |\n"}, []),
    ("decisões com datas fora de ordem são aceitas", [BOA], {"docs/DECISOES.md": "| 1 | 29/11/2026 |\n| 2 | 23/11/2026 |\n"}, []),
    ("decisão repetida", [BOA], {"docs/DECISOES.md": "| 1 | a |\n| 2 | b |\n| 2 | c |\n"}, ["decisão 2 repetida"]),
    ("lacuna na numeração das decisões é aceita (decisão retirada)", [BOA], {"docs/DECISOES.md": "| 1 | a |\n| 3 | c |\n"}, []),
    ("decisões fora de UTF-8", [BOA], {"docs/DECISOES.md": b"| 1 | \xe9 |\n"}, ["UTF-8"]),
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

# Segunda rodada do QA (T1). Casos "BUG:" revelam defeito do verificador e ficam sem afrouxar.
CASOS.extend([
    # BUG: CITACAO exige ID sem espaço colado ao ':' e FONTE_SEM_ID só pega "[FONTE]". "[FONTE: ID]" escapa das duas (falso negativo).
    ("QA2 BUG: citação com espaço depois dos dois-pontos", [BOA], {"docs/q.md": "Dado [FONTE: EMB-X-2020-Y]."}, ["EMB-X-2020-Y"]),
    ("QA2 BUG: citação com ID vazio", [BOA], {"docs/q.md": "Dado [FONTE:]."}, ["FONTE"]),
    ("QA2 BUG: citação com dois IDs separados por vírgula", [BOA], {"docs/q.md": "Dado [FONTE:EMB-TESTE-2020-ALFACE, EMB-X-2020-Y]."}, ["EMB-X-2020-Y"]),
    ("QA2: citação com dois IDs em colchetes separados", [BOA], {"docs/q.md": "[FONTE:EMB-TESTE-2020-ALFACE][FONTE:EMB-X-2020-Y]"}, ["EMB-X-2020-Y"]),
    ("QA2: citação em código inline é ignorada", [BOA], {"docs/q.md": "Use `[FONTE:EMB-X-2020-Y]` assim."}, []),
    ("QA2: citação em packs/.md é conferida", [BOA], {"packs/p/README.md": "[FONTE:EMB-X-2020-Y]"}, ["EMB-X-2020-Y"]),
    ("QA2: citação em pasta pdf é ignorada", [BOA], {"docs/referencias/pdf/n.md": "[FONTE:EMB-X-2020-Y]"}, []),
    # BUG: acesso, url e id só são validados quando são texto. Número no lugar passa em silêncio.
    ("QA2 BUG: acesso numérico", [dict(BOA, acesso=20261122)], {}, ["acesso"]),
    ("QA2 BUG: url numérica", [dict(BOA, url=123)], {}, ["url"]),
    ("QA2 BUG: id numérico", [dict(BOA, id=123)], {}, ["id"]),
    ("QA2: ano booleano", [dict(BOA, ano=True)], {}, ["'ano'"]),
    ("QA2: ano no futuro", [dict(BOA, ano=2999)], {}, ["'ano'"]),
    ("QA2: acesso no futuro", [dict(BOA, acesso="2999-01-01")], {}, ["futuro"]),
    ("QA2: domínio parecido não vale", [dict(BOA, url="https://evilembrapa.br/x")], {}, ["fora de"]),
    ("QA2: usuário na URL não engana o domínio", [dict(BOA, url="https://www.embrapa.br@evil.com/x")], {}, ["evil.com"]),
    ("QA2: subdomínio vale", [dict(BOA, url="https://ainfo.cnptia.embrapa.br/x")], {}, []),
    ("QA2 BUG: campo obrigatório só com espaços", [dict(BOA, titulo="   ")], {}, ["titulo"]),
    # BUG: fonte que não é texto (lista) quebra com TypeError em vez de listar o erro.
    ("QA2 BUG: json com fonte em lista", [BOA], {"packs/p/x.json": {"a": {"fonte": ["EMB-TESTE-2020-ALFACE"], "local": "p. 1"}}}, ["fonte"]),
    ("QA2: json com fonte vazia", [BOA], {"packs/p/x.json": {"a": {"fonte": "", "local": "p. 1"}}}, ["não existe"]),
    ("QA2: json com local só espaços", [BOA], {"packs/p/x.json": {"a": {"fonte": BOA["id"], "local": "  "}}}, ["'local'"]),
    ("QA2: dado aninhado em lista sem fonte", [BOA], {"packs/p/x.json": {"l": [{"value": 2, "unit": "m"}]}}, ["sem 'fonte'"]),
    ("QA2: dado com value booleano não é dado agronômico", [BOA], {"packs/p/x.json": {"a": {"value": True, "unit": "x"}}}, []),
    # BUG: arquivo .md fora de UTF-8 derruba o verificador com traceback.
    # Orquestrador: o caso esperava nenhum erro, mas o próprio relatório do QA pede que o verificador liste o problema
    # em vez de quebrar. A expectativa ficou mais estrita (erro listado, sem exceção).
    ("QA2 BUG: md fora de UTF-8", [BOA], {"docs/q.md": "é"}, ["UTF-8"]),
    # contagens marcadas
    ("QA2: marcador com espaços internos", [BOA], {"docs/q.md": "7 <!--  contagem:fontes  -->"}, ["difere"]),
    # BUG: marcador sem número ou com nome errado é ignorado em silêncio, e a contagem fica sem conferência.
    ("QA2 BUG: marcador sem número", [BOA], {"docs/q.md": "fontes registradas <!-- contagem:fontes -->"}, ["contagem"]),
    ("QA2 BUG: marcador com nome errado", [BOA], {"docs/q.md": "7<!-- contagem:fonte -->"}, ["contagem"]),
    # BUG: a contagem não tira o código inline; o exemplo de sintaxe com número em crases é cobrado como contagem real,
    # enquanto as citações em código inline são ignoradas (inconsistência, falso positivo).
    ("QA2 BUG: exemplo de marcador em código inline", [BOA], {"docs/q.md": "Escreva `7<!-- contagem:fontes -->` no texto."}, []),
    ("QA2: marcador fora de docs/ não é conferido", [BOA], {"packs/p/README.md": "7<!-- contagem:fontes -->"}, []),
    ("QA2: marcador em docs/ de pasta ignorada pdf", [BOA], {"docs/referencias/pdf/q.md": "7<!-- contagem:fontes -->"}, []),
    ("QA2: contagem da fila com fila ausente igual a zero", [BOA], {"docs/q.md": "0<!-- contagem:fila -->"}, []),
    ("QA2: contagem da fila errada sem fila", [BOA], {"docs/q.md": "3<!-- contagem:fila -->"}, ["difere"]),
    ("QA2: dois marcadores na mesma linha, um certo e um errado", [BOA], {"docs/q.md": "1<!-- contagem:fontes --> e 4<!-- contagem:fila -->"}, ["contagem 'fila' = 4"], [FILA]),
    ("QA2: contagem de fontes ignora ID repetido", [BOA, BOA], {"docs/q.md": "2<!-- contagem:fontes -->"}, ["ID repetido", "difere"]),
])

# Terceira rodada do QA (T1). Casos passam hoje e protegem contra regressão.
CASOS.extend([
    ("QA3: id da fonte em lista", [dict(BOA, id=["X-Y"])], {}, ["'id' precisa ser texto"]),
    ("QA3: json fora de UTF-8 lista o arquivo", [BOA], {"packs/p/x.json": b"\xe9"}, ["UTF-8"]),
    ("QA3: json com BOM é listado como inválido", [BOA], {"packs/p/x.json": "\ufeff{}"}, ["JSON inválido"]),
    ("QA3: fonte null no json", [BOA], {"packs/p/x.json": {"a": {"fonte": None, "local": "p. 1"}}}, ["texto"]),
    ("QA3: ano decimal", [dict(BOA, ano=2020.0)], {}, ["'ano'"]),
    ("QA3: acesso com dia inexistente", [dict(BOA, acesso="2026-02-30")], {}, ["AAAA-MM-DD"]),
    ("QA3: URL sem host", [dict(BOA, url="https://")], {}, ["fora de"]),
    ("QA3: pendência só com espaços", [dict(BOA, pendencias=["  "])], {}, ["'pendencias'"]),
    ("QA3: item da fila que não é objeto", [BOA], {}, ["objeto"], ["x"]),
    ("QA3: fonte maiúscula em citação com dois pontos no fim", [BOA], {"docs/q.md": "Veja [FONTE:EMB-TESTE-2020-ALFACE]: p. 3."}, []),
    ("QA3: citação em bloco de código não fechado é cobrada", [BOA], {"docs/q.md": "```\n[FONTE:EMB-X-2020-Y]\n"}, ["EMB-X-2020-Y"]),
    ("QA3: marcador dentro de comentário HTML aberto é cobrado", [BOA], {"docs/q.md": "<!-- 7<!-- contagem:fontes -->"}, ["difere"]),
])

# Quarta rodada do QA (REV18): licença, campo etapa da fila, passos do MAPA e número único das decisões.
# Todos os casos passam hoje e protegem contra regressão. Os defeitos achados estão em LIMITES.
MAPA_T = "- [ ] **B1.** a\n- [ ] **B10.** b\n- [ ] **B0.1.** c\n- [ ] **D1a.** d\n"
CASOS.extend([
    ("QA4: licença a conferir em maiúsculas", [dict(BOA, licenca="A CONFERIR")], {}, ["a conferir"]),
    ("QA4: licença a conferir com espaço no fim", [dict(BOA, licenca="a conferir ")], {}, ["a conferir"]),
    ("QA4: licença a conferir no meio da frase", [dict(BOA, licenca="Embrapa; licença a conferir depois")], {}, ["a conferir"]),
    ("QA4: licença numa segunda fonte aponta o ID dela", [BOA, dict(BOA, id="EMB-OUTRA-2020-X", licenca="a conferir")], {}, ["EMB-OUTRA-2020-X: 'licenca' ainda"]),
    ("QA4: licença em lista vira erro de tipo", [dict(BOA, licenca=["a conferir"])], {}, ["'licenca' precisa ser texto"]),
    ("QA4: licença nula vira campo ausente", [dict(BOA, licenca=None)], {}, ["licenca"]),
    ("QA4: licença com palavra parecida é aceita", [dict(BOA, licenca="Domínio público (conferida em 2026-11-22)")], {}, []),
    ("QA4: etapa nula", [BOA], {}, ["'etapa' precisa ser"], [dict(FILA, etapa=None)]),
    ("QA4: etapa booleana", [BOA], {}, ["'etapa' precisa ser"], [dict(FILA, etapa=True)]),
    ("QA4: etapa em lista", [BOA], {}, ["'etapa' precisa ser"], [dict(FILA, etapa=["B1"])]),
    ("QA4: etapa string vazia", [BOA], {}, ["'etapa' precisa ser"], [dict(FILA, etapa="")]),
    ("QA4: etapa de tabulação e quebra de linha", [BOA], {}, ["'etapa' precisa ser"], [dict(FILA, etapa="\t\n")]),
    ("QA4: etapa com espaço não separável nas pontas é aceita", [BOA], {"docs/MAPA_DO_PROJETO.md": MAPA_T}, [], [dict(FILA, etapa="B1\u00a0")]),
    ("QA4: etapa em minúscula não vale", [BOA], {"docs/MAPA_DO_PROJETO.md": MAPA_T}, ["etapa 'b1' não existe"], [dict(FILA, etapa="b1")]),
    ("QA4: etapa com ponto final não vale", [BOA], {"docs/MAPA_DO_PROJETO.md": MAPA_T}, ["etapa 'B1.' não existe"], [dict(FILA, etapa="B1.")]),
    ("QA4: etapa escrita com negrito não vale", [BOA], {"docs/MAPA_DO_PROJETO.md": MAPA_T}, ["não existe"], [dict(FILA, etapa="**B1.**")]),
    ("QA4: pai B0 não vale quando só existe B0.1", [BOA], {"docs/MAPA_DO_PROJETO.md": MAPA_T}, ["etapa 'B0' não existe"], [dict(FILA, etapa="B0")]),
    ("QA4: filho B0.1 vale", [BOA], {"docs/MAPA_DO_PROJETO.md": MAPA_T}, [], [dict(FILA, etapa="B0.1")]),
    ("QA4: passo com letra e ponto B1a.2", [BOA], {"docs/MAPA_DO_PROJETO.md": "- **B1a.2.** x\n"}, [], [dict(FILA, etapa="B1a.2")]),
    ("QA4: passo com três níveis não é lido", [BOA], {"docs/MAPA_DO_PROJETO.md": "- **B1.2.3.** x\n"}, ["etapa 'B1.2.3' não existe"], [dict(FILA, etapa="B1.2.3")]),
    ("QA4: passo de duas letras não é lido", [BOA], {"docs/MAPA_DO_PROJETO.md": "- **AB1.** x\n"}, ["etapa 'AB1' não existe"], [dict(FILA, etapa="AB1")]),
    ("QA4: passo sem ponto no negrito não conta", [BOA], {"docs/MAPA_DO_PROJETO.md": "- **B1** x\n"}, ["etapa 'B1' não existe"], [dict(FILA, etapa="B1")]),
    ("QA4: MAPA vazio faz toda etapa ser inexistente", [BOA], {"docs/MAPA_DO_PROJETO.md": ""}, ["etapa 'B1' não existe"], [dict(FILA, etapa="B1")]),
    ("QA4: MAPA vazio sem etapa na fila é válido", [BOA], {"docs/MAPA_DO_PROJETO.md": ""}, [], [FILA]),
    ("QA4: MAPA com BOM e CRLF", [BOA], {"docs/MAPA_DO_PROJETO.md": "\ufeff- **B1.** a\r\n- **B2.** b\r\n"}, [], [dict(FILA, etapa="B2")]),
    ("QA4: MAPA fora de UTF-8 é listado", [BOA], {"docs/MAPA_DO_PROJETO.md": b"**B1.** \xe9"}, ["UTF-8"], [dict(FILA, etapa="B1")]),
    ("QA4: erro de etapa aponta o índice do item", [BOA], {"docs/MAPA_DO_PROJETO.md": MAPA_T},
     ["fila_de_verificacao[1]: etapa 'Z9'"], [dict(FILA, etapa="B1"), dict(FILA, id_proposto="EMB-FILA-2020-Y", etapa="Z9")]),
    ("QA4: item incompleto ainda tem a etapa conferida", [BOA], {"docs/MAPA_DO_PROJETO.md": MAPA_T},
     ["referencia, falta", "etapa 'Z1' não existe"], [{"id_proposto": "A-B", "etapa": "Z1"}]),
    ("QA4: etapa não exige MAPA quando o arquivo falta mesmo com ID de passo", [BOA], {}, [], [dict(FILA, etapa="B1")]),
    ("QA4: item da fila sem etapa é válido com MAPA presente", [BOA], {"docs/MAPA_DO_PROJETO.md": MAPA_T}, [], [FILA]),
    ("QA4: decisões com CRLF e número repetido", [BOA], {"docs/DECISOES.md": "| 1 | a |\r\n| 1 | b |\r\n"}, ["decisão 1 repetida"]),
    ("QA4: decisões com zero à esquerda contam como o mesmo número", [BOA], {"docs/DECISOES.md": "| 02 | a |\n| 2 | b |\n"}, ["decisão 2 repetida"]),
    ("QA4: decisões com tabulação nas células", [BOA], {"docs/DECISOES.md": "|\t1\t| a |\n|\t1\t| b |\n"}, ["decisão 1 repetida"]),
    ("QA4: decisões repetidas em duas tabelas separadas", [BOA], {"docs/DECISOES.md": "| 1 | a |\n\ntexto\n\n| 1 | b |\n"}, ["decisão 1 repetida"]),
    ("QA4: três ocorrências geram um só erro por número", [BOA], {"docs/DECISOES.md": "| 2 | a |\n| 2 | b |\n| 2 | c |\n"}, ["decisão 2 repetida"]),
    ("QA4: dois números repetidos geram dois erros", [BOA], {"docs/DECISOES.md": "| 2 | a |\n| 2 | b |\n| 3 | a |\n| 3 | b |\n"}, ["decisão 2 repetida", "decisão 3 repetida"]),
    ("QA4: DECISOES vazio", [BOA], {"docs/DECISOES.md": ""}, []),
    ("QA4: cabeçalho de texto não conta", [BOA], {"docs/DECISOES.md": "| # | Data |\n| # | Data |\n|---|---|\n| 1 | a |\n"}, []),
    ("QA4: células de texto com número no meio não contam", [BOA], {"docs/DECISOES.md": "| ver 1 | a |\n| ver 1 | b |\n"}, []),
    ("QA4: DECISOES só em docs/ (fora dela é ignorado)", [BOA], {"packs/DECISOES.md": "| 1 | a |\n| 1 | b |\n"}, []),
])

# Fonte pendente na BASE_MODELOS §10 exige [VERIFICAR NA FONTE] em toda linha que a cita (lição do revisor-dominio, REV18).
ID_B = "EMB-TESTE-2020-ALFACE"
SEC10 = ("# Base\n## 9. Antes\n| 1 | valor [FONTE:" + ID_B + "] [VERIFICAR NA FONTE] fora da §10 |\n"
         "## 10. Lacunas abertas e riscos\n| # | Lacuna | Situação | Próximo passo |\n|---|---|---|---|\n"
         "| 20 | Tabela 1 | O texto [FONTE:" + ID_B + "] não abriu [VERIFICAR NA FONTE] | Outro acesso |\n")
SEC10_SEM_ROTULO = SEC10.replace("não abriu [VERIFICAR NA FONTE]", "não abriu")
CASOS.extend([
    ("fonte pendente citada sem o rótulo", [BOA], {"docs/BASE_MODELOS.md": SEC10, "docs/a.md": "Kc 0,85 [FONTE:" + ID_B + "].\n"},
     ["docs/a.md:1", "pendente na BASE_MODELOS §10"]),
    ("fonte pendente citada com o rótulo", [BOA], {"docs/BASE_MODELOS.md": SEC10,
     "packs/p/README.md": "Kc 0,85 [FONTE:" + ID_B + "] [VERIFICAR NA FONTE].\n"}, []),
    ("linha da §10 sem o rótulo não deixa a fonte pendente", [BOA], {"docs/BASE_MODELOS.md": SEC10_SEM_ROTULO,
     "docs/a.md": "[FONTE:" + ID_B + "]\n"}, []),
    ("rótulo fora da §10 não deixa a fonte pendente", [BOA], {"docs/BASE_MODELOS.md": SEC10_SEM_ROTULO.replace("## 10.", "## 11."),
     "docs/a.md": "[FONTE:" + ID_B + "]\n"}, []),
    ("citação de fonte pendente em bloco de código é ignorada", [BOA], {"docs/BASE_MODELOS.md": SEC10,
     "docs/a.md": "```\n[FONTE:" + ID_B + "]\n```\n"}, []),
    ("número da linha conta as linhas do bloco de código", [BOA], {"docs/BASE_MODELOS.md": SEC10,
     "docs/a.md": "```\nx\n```\nKc [FONTE:" + ID_B + "]\n"}, ["docs/a.md:4"]),
    ("BASE_MODELOS sem §10 não deixa fonte pendente", [BOA], {"docs/BASE_MODELOS.md": "# Base\n", "docs/a.md": "[FONTE:" + ID_B + "]\n"}, []),
])

# Entradas hostis da fonte pendente (QA-4): caixa do rótulo, BOM, CRLF, tabela em bloco de código, duas fontes na linha.
ID_C = "EMB-TESTE-2021-TOMATE"
LINHA_ROTULO = "| 20 | Tabela 1 | O texto [FONTE:" + ID_B + "] não abriu [VERIFICAR NA FONTE] | Outro acesso |\n"
CASOS.extend([
    ("pendente: rótulo em minúsculas na §10 também marca a fonte", [BOA],
     {"docs/BASE_MODELOS.md": SEC10.replace("[VERIFICAR NA FONTE] | Outro", "[verificar na fonte] | Outro"),
      "docs/a.md": "Kc [FONTE:" + ID_B + "].\n"}, ["docs/a.md:1"]),
    ("pendente: rótulo em minúsculas na citação não vale como rótulo", [BOA],
     {"docs/BASE_MODELOS.md": SEC10, "docs/a.md": "Kc [FONTE:" + ID_B + "] [verificar na fonte].\n"}, ["docs/a.md:1"]),
    ("pendente: §10 com BOM", [BOA],
     {"docs/BASE_MODELOS.md": ("\ufeff" + SEC10).encode("utf-8"), "docs/a.md": "Kc [FONTE:" + ID_B + "].\n"}, ["docs/a.md:1"]),
    ("pendente: §10 com BOM e §10 na primeira linha", [BOA],
     {"docs/BASE_MODELOS.md": ("\ufeff## 10. Lacunas\n" + LINHA_ROTULO).encode("utf-8"), "docs/a.md": "Kc [FONTE:" + ID_B + "].\n"}, ["docs/a.md:1"]),
    ("pendente: .md citante com BOM e rótulo", [BOA],
     {"docs/BASE_MODELOS.md": SEC10, "docs/a.md": ("\ufeffKc [FONTE:" + ID_B + "] [VERIFICAR NA FONTE]\n").encode("utf-8")}, []),
    ("pendente: §10 e citação com CRLF", [BOA],
     {"docs/BASE_MODELOS.md": SEC10.replace("\n", "\r\n").encode("utf-8"),
      "docs/a.md": ("x\r\nKc [FONTE:" + ID_B + "]\r\n").encode("utf-8")}, ["docs/a.md:2"]),
    ("pendente: tabela da §10 dentro de bloco de código não deixa a fonte pendente", [BOA],
     {"docs/BASE_MODELOS.md": "# Base\n## 10. Lacunas\n```\n" + LINHA_ROTULO + "```\n", "docs/a.md": "[FONTE:" + ID_B + "]\n"}, []),
    ("pendente: linha da §10 depois de um bloco de código com '## 11.' continua na §10", [BOA],
     {"docs/BASE_MODELOS.md": "# Base\n## 10. Lacunas\n```\n## 11. falso\n```\n" + LINHA_ROTULO, "docs/a.md": "[FONTE:" + ID_B + "]\n"}, ["docs/a.md:1"]),
    ("pendente: duas fontes na mesma linha da §10 ficam pendentes", [BOA, dict(BOA, id=ID_C)],
     {"docs/BASE_MODELOS.md": "## 10. L\n| 1 | [FONTE:" + ID_B + "] e [FONTE:" + ID_C + "] [VERIFICAR NA FONTE] | x |\n",
      "docs/a.md": "[FONTE:" + ID_B + "]\n", "docs/b.md": "[FONTE:" + ID_C + "]\n"}, ["docs/a.md:1", "docs/b.md:1"]),
    ("pendente: linha com duas fontes pendentes sem rótulo gera um erro por fonte", [BOA, dict(BOA, id=ID_C)],
     {"docs/BASE_MODELOS.md": "## 10. L\n| 1 | [FONTE:" + ID_B + "] e [FONTE:" + ID_C + "] [VERIFICAR NA FONTE] | x |\n",
      "docs/a.md": "Par [FONTE:" + ID_B + "] com [FONTE:" + ID_C + "].\n"}, ["[FONTE:" + ID_B + "]", "[FONTE:" + ID_C + "]"]),
    ("pendente: pendente citada só na própria §10 não gera erro", [BOA],
     {"docs/BASE_MODELOS.md": SEC10}, []),
    ("pendente: outra linha da §10 sem rótulo que cita a fonte pendente gera erro", [BOA],
     {"docs/BASE_MODELOS.md": SEC10 + "| 21 | Outro | Usa [FONTE:" + ID_B + "] | x |\n"}, ["docs/BASE_MODELOS.md:", "pendente na BASE_MODELOS §10"]),
    ("pendente: só a fonte da linha com rótulo fica pendente", [BOA, dict(BOA, id=ID_C)],
     {"docs/BASE_MODELOS.md": SEC10 + "| 21 | Ok | [FONTE:" + ID_C + "] | x |\n", "docs/a.md": "[FONTE:" + ID_C + "]\n"}, []),
    ("pendente: o rótulo vale por linha e a mesma fonte com rótulo passa", [BOA],
     {"docs/BASE_MODELOS.md": SEC10, "docs/a.md": "[FONTE:" + ID_B + "] [VERIFICAR NA FONTE]\n"}, []),
])

# Decisão 79: o rótulo da citação é exato e fica na mesma linha; a linha seguinte não vale.
CASOS.append(("pendente: rótulo na linha seguinte à citação dá erro", [BOA],
              {"docs/BASE_MODELOS.md": SEC10, "docs/a.md": "Kc 0,85 [FONTE:" + ID_B + "]\n[VERIFICAR NA FONTE]\n"},
              ["docs/a.md:1", "pendente na BASE_MODELOS §10"]))

# G32: o "Próximo passo" do STATUS cita IDs que existem no MAPA e os esforços deles, e só esses.
MAPA_T = "- [ ] **V1.** 🤖 `alto` a\n- [ ] **V3.** 🤖 `extra` b\n- [ ] **M1.** 🤖 `médio` c\n- [ ] **E2.** 🤖 sem esforço\n- [ ] **T2b.** 🤖 `médio` d\n"
OK_PP = "**Próximo passo.** V1 numa sessão `alto` e V3 numa sessão `extra`.\n"
def pp(status, mapa=MAPA_T):
    return {"docs/STATUS.md": status, "docs/MAPA_DO_PROJETO.md": mapa}
CASOS.extend([
    ("G32: parágrafo correto", [BOA], pp("# S\n\n" + OK_PP), []),
    ("G32: sem parágrafo Próximo passo", [BOA], pp("# S\n\nOutro texto V1 `alto`.\n"), ["não há parágrafo"]),
    ("G32: nenhum ID citado", [BOA], pp("**Próximo passo.** Seguir em `alto`.\n"), ["não cita nenhum ID"]),
    ("G32: ID que não existe no MAPA", [BOA], pp("**Próximo passo.** V1 e V9 em `alto`.\n"), ["'V9'", "não existe"]),
    ("G32: esforço do MAPA ausente no parágrafo", [BOA], pp("**Próximo passo.** V1 e V3 em `alto`.\n"), ["não cita o esforço `extra`"]),
    ("G32: esforço citado que nenhum ID tem", [BOA], pp("**Próximo passo.** V1 em `alto` e `médio`.\n"), ["cita o esforço `médio`"]),
    ("G32: esforço sem crases também conta", [BOA], pp("**Próximo passo.** V1 em alto.\n"), []),
    ("G32: passo sem esforço no MAPA fica de fora", [BOA], pp("**Próximo passo.** V1 e E2 em `alto`.\n"), []),
    ("G32: só passo sem esforço e nenhum esforço citado", [BOA], pp("**Próximo passo.** E2 depois.\n"), []),
    ("G32: só passo sem esforço e esforço citado", [BOA], pp("**Próximo passo.** E2 em `alto`.\n"), ["cita o esforço `alto`"]),
    ("G32: ID com sufixo T2b", [BOA], pp("**Próximo passo.** T2b em `médio`.\n"), []),
    ("G32: ID no fim da frase com ponto", [BOA], pp("**Próximo passo.** Em `alto` segue o V1.\n"), []),
    ("G32: sem STATUS não roda", [BOA], {"docs/MAPA_DO_PROJETO.md": MAPA_T}, []),
    ("G32: sem MAPA não roda", [BOA], {"docs/STATUS.md": "**Próximo passo.** V9 em `alto`.\n"}, []),
    ("G32: parágrafo em várias linhas", [BOA], pp("**Próximo passo.** V1 numa sessão\n`alto`, V3 numa sessão\n`extra`.\n"), []),
    ("G32: esforço em outro parágrafo não conta", [BOA], pp("**Próximo passo.** V1 e V3 em `alto`.\n\nOutro `extra`.\n"), ["não cita o esforço `extra`"]),
    ("G32: esforço em outro parágrafo antes não conta", [BOA], pp("Antes `extra`.\n\n**Próximo passo.** V1 em `alto`.\n"), []),
    ("G32: dois parágrafos, o segundo errado", [BOA], pp(OK_PP + "\n**Próximo passo.** V9 em `alto`.\n"), ["'V9'"]),
    ("G32: STATUS com BOM e CRLF", [BOA], pp(("\ufeff# S\r\n\r\n" + OK_PP.replace("\n", "\r\n")).encode("utf-8"), MAPA_T.replace("\n", "\r\n").encode("utf-8")), []),
    ("G32: Próximo decomposto (NFD)", [BOA], pp(__import__("unicodedata").normalize("NFD", OK_PP)), []),
    ("G32: MAPA em NFD com esforço médio", [BOA], pp("**Próximo passo.** M1 em `médio`.\n", __import__("unicodedata").normalize("NFD", MAPA_T)), []),
    ("G32: parágrafo em bloco de código é ignorado", [BOA], pp("```\n**Próximo passo.** V9\n```\n"), ["não há parágrafo"]),
    ("G32: passo só em bloco de código do MAPA não existe", [BOA], pp("**Próximo passo.** Z9 em `alto`.\n", "- **V1.** `alto`\n```\n- **Z9.** `alto`\n```\n"), ["'Z9'"]),
    ("G32: esforço de outra linha do MAPA não vaza para o passo", [BOA], pp("**Próximo passo.** E2 depois.\n", "- **E2.** sem\n- **V1.** `alto`\n"), []),
    ("G32: palavra que contém esforço não conta", [BOA], pp("**Próximo passo.** V1 em `alto`, extraordinário e altos.\n"), []),
    ("G32: esforço em maiúsculas não conta", [BOA], pp("**Próximo passo.** V1 em `alto`, nível EXTRA.\n"), []),
    ("G32: sigla com número dentro de palavra não é ID", [BOA], pp("**Próximo passo.** V1 com ET0 e ABC12 em `alto`.\n"), []),
    ("G32: STATUS fora de UTF-8 lista o erro", [BOA], pp(b"**Pr\xf3ximo passo.** V1\n"), ["UTF-8"]),
    ("G32: STATUS vazio", [BOA], pp(""), ["não há parágrafo"]),
    ("G32: MAPA vazio", [BOA], pp(OK_PP, ""), ["'V1'"]),
    ("G32: Próximo passo sem negrito não é o parágrafo", [BOA], pp("Próximo passo. V9 em `alto`.\n"), ["não há parágrafo"]),
])


# V1: o verificador passa a cobrir tools/validacao/ (catálogo dos cenários de referência). Cada regra tem o caso
# negativo que falha sem ela (G29) e as entradas hostis do QA-4 que valem para esses arquivos.
CAT = "tools/validacao/cenarios.json"
def obj(**kw):
    """Objeto de catálogo válido (fonte, local, valor) com campos trocados ou removidos (valor None remove a chave)."""
    base = {"fonte": ID_B, "local": "p. 3", "valor": 5, "unidade": "mm"}
    base.update(kw)
    return {k: v for k, v in base.items() if v is not None}
def cat(*objetos):
    return {"cenarios": [{"id": "x", "dado": o} for o in objetos]}
DERIV = dict(derivado=True, metodo="conversão UTM para WGS-84", rotulo="[INFERÊNCIA]")
CASOS.extend([
    ("V1: catálogo válido (fonte, local, valor e derivado completos)", [BOA], {CAT: cat(obj(), obj(**DERIV), obj(valor=None, lacuna="x"))}, []),
    ("V1: catálogo com derivado [MODELO]", [BOA], {CAT: cat(obj(**dict(DERIV, rotulo="[MODELO]")))}, []),
    ("V1: derivado falso não exige método nem rótulo", [BOA], {CAT: cat(obj(derivado=False))}, []),
    # fonte e local
    ("V1: catálogo com fonte inexistente", [BOA], {CAT: cat(obj(fonte="EMB-X-2020-Y"))}, ["cenarios.json /cenarios/0/dado", "'EMB-X-2020-Y' não existe"]),
    ("V1: catálogo com fonte em outra caixa", [BOA], {CAT: cat(obj(fonte=ID_B.lower()))}, ["não existe"]),
    ("V1: catálogo com fonte da fila", [BOA], {CAT: cat(obj(fonte=FILA["id_proposto"]))}, ["não existe no registro"], [FILA]),
    ("V1: catálogo com fonte vazia", [BOA], {CAT: cat(obj(fonte=""))}, ["não existe"]),
    ("V1: catálogo com fonte em lista", [BOA], {CAT: cat(obj(fonte=[ID_B]))}, ["'fonte' precisa ser um ID em texto"]),
    ("V1: catálogo com fonte numérica", [BOA], {CAT: cat(obj(fonte=7))}, ["'fonte' precisa ser um ID em texto"]),
    ("V1: catálogo sem local", [BOA], {CAT: cat(obj(local=None))}, ["'local'"]),
    ("V1: catálogo com local vazio", [BOA], {CAT: cat(obj(local=""))}, ["'local'"]),
    ("V1: catálogo com local só espaço", [BOA], {CAT: cat(obj(local="  \t"))}, ["'local'"]),
    ("V1: catálogo com local que não é texto", [BOA], {CAT: cat(obj(local=3))}, ["'local'"]),
    ("V1: fonte e local conferidos em objeto aninhado em lista", [BOA], {CAT: {"a": [[{"b": obj(fonte="EMB-X-2020-Y")}]]}}, ["/a/0/0/b", "não existe"]),
    # valor numérico exige fonte
    ("V1: valor inteiro sem fonte", [BOA], {CAT: cat(obj(fonte=None, local=None))}, ["'valor' numérico sem 'fonte'"]),
    ("V1: valor decimal sem fonte", [BOA], {CAT: cat({"valor": 0.1})}, ["'valor' numérico sem 'fonte'"]),
    ("V1: valor zero sem fonte", [BOA], {CAT: cat({"valor": 0})}, ["'valor' numérico sem 'fonte'"]),
    ("V1: valor negativo sem fonte", [BOA], {CAT: cat({"valor": -8.4})}, ["'valor' numérico sem 'fonte'"]),
    ("V1: valor em lista de números sem fonte", [BOA], {CAT: cat({"valor": [5, 10]})}, ["'valor' numérico sem 'fonte'"]),
    ("V1: valor em lista de listas sem fonte", [BOA], {CAT: cat({"valor": [[0, 15], [15, 30]]})}, ["'valor' numérico sem 'fonte'"]),
    ("V1: valor em lista mista sem fonte", [BOA], {CAT: cat({"valor": ["a", 3]})}, ["'valor' numérico sem 'fonte'"]),
    ("V1: valor em lista de números com fonte", [BOA], {CAT: cat(obj(valor=[5, 10]))}, []),
    ("V1: valor booleano sem fonte não conta", [BOA], {CAT: cat({"valor": True})}, []),
    ("V1: valor texto sem fonte não conta", [BOA], {CAT: cat({"valor": "2001-11-15 a 2002-02-23"})}, []),
    ("V1: valor texto parecido com número não conta", [BOA], {CAT: cat({"valor": "1.5"})}, []),
    ("V1: valor nulo, lista vazia e lista de textos não contam", [BOA], {CAT: cat({"valor": None}, {"valor": []}, {"valor": ["a"]}, {"valor": [True]})}, []),
    ("V1: número fora de 'valor' em objeto sem fonte nem ancestral com fonte", [BOA], {CAT: cat({"dia_do_ano_inicio": 192})}, ["número em 'dia_do_ano_inicio' sem 'fonte' nem 'lacuna'"]),
    ("V1: número fora de 'valor' com fonte no ancestral", [BOA], {CAT: {"p": obj(valor=None, janelas=[{"dia_do_ano_inicio": 192, "dia_do_ano_fim": 218}])}}, []),
    ("V1: número fora de 'valor' com fonte no próprio objeto", [BOA], {CAT: cat(obj(valor=None, dia=3))}, []),
    ("V1: número fora de 'valor' com fonte só em objeto irmão não vale", [BOA], {CAT: {"a": obj(valor=None), "b": {"dia": 3}}}, ["/b", "número em 'dia'"]),
    ("V1: número fora de 'valor' com fonte só em objeto filho não vale", [BOA], {CAT: {"a": {"dia": 3, "f": obj(valor=None)}}}, ["número em 'dia'"]),
    # N1: o objeto mais próximo com "fonte" ou "lacuna" decide; lacuna cobre só texto
    ("V1: número sob lacuna no ancestral é erro", [BOA], {CAT: {"a": {"lacuna": "x", "onde_procurar": "y", "ref": {"n": 4}}}}, ["/a/ref", "número em 'n' sob 'lacuna'", "lacuna cobre só texto"]),
    ("V1: número sob lacuna no próprio objeto é erro", [BOA], {CAT: cat({"lacuna": "x", "n": 4})}, ["número em 'n' sob 'lacuna'", "lacuna cobre só texto"]),
    ("V1: número sob lacuna com fonte mais acima é erro (a lacuna é a mais próxima)", [BOA], {CAT: {"a": obj(valor=None, filho={"lacuna": "x", "neto": {"n": 4}})}}, ["/a/filho/neto", "número em 'n' sob 'lacuna'"]),
    ("V1: número com fonte no próprio objeto e lacuna no ancestral é ok", [BOA], {CAT: {"a": {"lacuna": "x", "f": obj(valor=None, n=4)}}}, []),
    ("V1: número com fonte e lacuna no mesmo objeto é ok", [BOA], {CAT: {"a": obj(valor=None, lacuna="x", n=4)}}, []),
    ("V1: número num descendente de objeto com fonte e lacuna é ok", [BOA], {CAT: {"a": obj(valor=None, lacuna="x", filho={"n": 4})}}, []),
    ("V1: número sob lacuna mais perto que a fonte do irmão é erro", [BOA], {CAT: {"a": obj(valor=None), "b": {"lacuna": "x", "n": 4}}}, ["/b", "sob 'lacuna'"]),
    ("V1: lista com número sob lacuna é erro", [BOA], {CAT: {"a": {"lacuna": "x", "faixa": [5, 10]}}}, ["/a/faixa", "lista com número sob 'lacuna'", "lacuna cobre só texto"]),
    ("V1: lista de listas com número sob lacuna é erro", [BOA], {CAT: {"a": {"lacuna": "x", "c": [[0, 15]]}}}, ["lista com número sob 'lacuna'"]),
    ("V1: lista com número sob lacuna com fonte mais acima é erro", [BOA], {CAT: {"a": obj(valor=None, f={"lacuna": "x", "faixa": [5, 10]})}}, ["lista com número sob 'lacuna'"]),
    ("V1: lista com número, fonte no objeto e lacuna no ancestral é ok", [BOA], {CAT: {"a": {"lacuna": "x", "f": obj(valor=None, faixa=[5, 10])}}}, []),
    ("V1: booleano sob lacuna é ok", [BOA], {CAT: cat({"lacuna": "x", "b": True, "l": [True, False]})}, []),
    ("V1: texto sob lacuna é ok", [BOA], {CAT: cat({"lacuna": "x", "t": "3", "onde_procurar": "y", "n": None})}, []),
    ("V1: valor texto sob lacuna é ok", [BOA], {CAT: cat({"lacuna": "x", "valor": "sem dado"})}, []),
    ("V1: valor numérico sob lacuna sem fonte dá só o erro do 'valor'", [BOA], {CAT: cat({"lacuna": "x", "valor": 3})}, ["'valor' numérico sem 'fonte'"]),
    ("V1: lista de números fora de 'valor' sem fonte", [BOA], {CAT: cat({"profundidade_cm": [5, 10]})}, ["lista com número sem 'fonte'"]),
    ("V1: lista de números fora de 'valor' com fonte no ancestral", [BOA], {CAT: cat(obj(valor=None, profundidade_cm=[5, 10]))}, []),
    ("V1: lista de listas com número fora de 'valor' sem fonte", [BOA], {CAT: cat({"camadas": [[0, 15], [15, 30]]})}, ["lista com número sem 'fonte'"]),
    ("V1: lista na raiz com número sem fonte", [BOA], {CAT: "[1, 2]"}, ["lista com número sem 'fonte'"]),
    ("V1: número fora de 'valor' em lista de objetos sem fonte", [BOA], {CAT: {"j": [{"ano": 2001}]}}, ["número em 'ano'"]),
    ("V1: número decimal e negativo fora de 'valor' sem fonte", [BOA], {CAT: cat({"x": -0.5})}, ["número em 'x'"]),
    ("V1: booleano, texto e nulo fora de 'valor' não são número", [BOA], {CAT: cat({"a": True, "b": "3", "c": None, "d": [True, "x", None]})}, []),
    ("V1: o número de um 'valor' sem fonte dá só o erro do 'valor'", [BOA], {CAT: cat({"valor": [5, 10]})}, ["'valor' numérico sem 'fonte'"]),
    ("V1: número fora de 'valor' não é conferido em packs/", [BOA], {"packs/p/x.json": {"n": 5}}, []),
    # A14: "valor" que é objeto com número dentro também exige fonte.
    ("V1: valor objeto com número sem fonte", [BOA], {CAT: cat({"valor": {"min": 1, "max": 2}})}, ["'valor' numérico sem 'fonte'"]),
    ("V1: valor objeto aninhado com número sem fonte", [BOA], {CAT: cat({"valor": {"a": {"b": [3]}}})}, ["'valor' numérico sem 'fonte'"]),
    ("V1: valor objeto com número e fonte", [BOA], {CAT: cat(obj(valor={"min": 1, "max": 2}))}, []),
    ("V1: valor objeto só com texto e booleano sem fonte não conta", [BOA], {CAT: cat({"valor": {"a": "x", "b": True}})}, []),
    ("V1: a regra do 'valor' é só do catálogo (packs/ não a aplica)", [BOA], {"packs/p/x.json": {"valor": 5}}, []),
    ("V1: a regra do 'valor' vale em subpasta do catálogo", [BOA], {"tools/validacao/sub/c.json": {"valor": 5}}, ["sub/c.json", "'valor' numérico"]),
    ("V1: json fora de tools/validacao não é conferido", [BOA], {"tools/outra/x.json": {"valor": 5}}, []),
    # derivado exige método e rótulo
    ("V1: derivado sem método", [BOA], {CAT: cat(obj(derivado=True, rotulo="[MODELO]"))}, ["sem 'metodo'"]),
    ("V1: derivado com método vazio", [BOA], {CAT: cat(obj(**dict(DERIV, metodo="")))}, ["sem 'metodo'"]),
    ("V1: derivado com método só espaço", [BOA], {CAT: cat(obj(**dict(DERIV, metodo=" \n ")))}, ["sem 'metodo'"]),
    ("V1: derivado com método que não é texto", [BOA], {CAT: cat(obj(**dict(DERIV, metodo=["x"])))}, ["sem 'metodo'"]),
    ("V1: derivado sem rótulo", [BOA], {CAT: cat(obj(derivado=True, metodo="m"))}, ["'rotulo'"]),
    ("V1: derivado com rótulo em minúsculas", [BOA], {CAT: cat(obj(**dict(DERIV, rotulo="[modelo]")))}, ["'rotulo'"]),
    ("V1: derivado com rótulo sem colchetes", [BOA], {CAT: cat(obj(**dict(DERIV, rotulo="MODELO")))}, ["'rotulo'"]),
    ("V1: derivado com rótulo [INFERENCIA] sem acento", [BOA], {CAT: cat(obj(**dict(DERIV, rotulo="[INFERENCIA]")))}, ["'rotulo'"]),
    ("V1: derivado com rótulo de outro tipo", [BOA], {CAT: cat(obj(**dict(DERIV, rotulo="[PROVISÓRIO]")))}, ["'rotulo'"]),
    ("V1: derivado sem método e sem rótulo dá os dois erros", [BOA], {CAT: cat(obj(derivado=True))}, ["sem 'metodo'", "'rotulo'"]),
    ("V1: derivado como texto é erro", [BOA], {CAT: cat(obj(derivado="true", **{"metodo": "m", "rotulo": "[MODELO]"}))}, ["'derivado' precisa ser verdadeiro ou falso"]),
    ("V1: derivado numérico é erro", [BOA], {CAT: cat(obj(derivado=1, metodo="m", rotulo="[MODELO]"))}, ["'derivado' precisa ser verdadeiro ou falso"]),
    ("V1: derivado nulo é erro", [BOA], {CAT: cat(obj(derivado=None, metodo="m", rotulo="[MODELO]") | {"derivado": None})}, ["'derivado' precisa ser verdadeiro ou falso"]),
    ("V1: derivado sem valor também exige método e rótulo", [BOA], {CAT: cat({"derivado": True})}, ["sem 'metodo'", "'rotulo'"]),
    # entradas hostis do arquivo (QA-4)
    ("V1: catálogo vazio é JSON inválido", [BOA], {CAT: ""}, ["JSON inválido"]),
    ("V1: catálogo só com espaço é JSON inválido", [BOA], {CAT: " \n\t "}, ["JSON inválido"]),
    ("V1: catálogo com JSON inválido", [BOA], {CAT: "{nao json"}, ["cenarios.json: JSON inválido"]),
    ("V1: catálogo com BOM é listado como inválido", [BOA], {CAT: "\ufeff{}"}, ["JSON inválido"]),
    ("V1: catálogo fora de UTF-8", [BOA], {CAT: b'{"a": "\xe9"}'}, ["cenarios.json: arquivo fora de UTF-8"]),
    ("V1: catálogo com CRLF e dado válido", [BOA], {CAT: json.dumps(cat(obj()), indent=1).replace("\n", "\r\n")}, []),
    ("V1: catálogo com CRLF e dado sem fonte", [BOA], {CAT: json.dumps(cat({"valor": 3}), indent=1).replace("\n", "\r\n")}, ["'valor' numérico"]),
    ("V1: catálogo com raiz lista, nula ou número", [BOA], {CAT: "[]", "tools/validacao/b.json": "null", "tools/validacao/c.json": "7"}, []),
    ("V1: catálogo com nome com espaço e acento", [BOA], {"tools/validacao/cenário um.json": cat({"valor": 3})}, ["cenário um.json", "'valor' numérico"]),
    ("V1: chave 'Valor' em outra caixa não é 'valor' e cai na regra do número solto", [BOA], {CAT: cat({"Valor": 3, "Fonte": "X"})}, ["número em 'Valor' sem 'fonte'"]),
    # .md de tools/validacao: as citações valem como nos docs/
    ("V1: README do catálogo com citação válida", [BOA], {"tools/validacao/README.md": "Dado [FONTE:" + ID_B + "].\n"}, []),
    ("V1: README do catálogo com citação a ID inexistente", [BOA], {"tools/validacao/README.md": "Dado [FONTE:EMB-X-2020-Y].\n"}, ["tools/validacao/README.md", "EMB-X-2020-Y"]),
    ("V1: README do catálogo com citação de item da fila", [BOA], {"tools/validacao/README.md": "[FONTE:" + FILA["id_proposto"] + "]\n"}, ["EMB-FILA-2020-X"], [FILA]),
    ("V1: README do catálogo com [FONTE] sem ID", [BOA], {"tools/validacao/README.md": "isto [FONTE] solto\n"}, ["sem ID"]),
    ("V1: README do catálogo com rótulo em minúsculas", [BOA], {"tools/validacao/README.md": "[fonte:" + ID_B + "]\n"}, ["malformado"]),
    ("V1: README do catálogo com citação sem o colchete final", [BOA], {"tools/validacao/README.md": "[FONTE:" + ID_B + " e mais\n"}, ["malformado"]),
    ("V1: README do catálogo vazio", [BOA], {"tools/validacao/README.md": ""}, []),
    ("V1: README do catálogo com BOM e CRLF", [BOA], {"tools/validacao/README.md": ("\ufeffDado [FONTE:" + ID_B + "].\r\n").encode("utf-8")}, []),
    ("V1: README do catálogo com CRLF e ID inexistente", [BOA], {"tools/validacao/README.md": "a\r\nDado [FONTE:EMB-X-2020-Y].\r\n"}, ["EMB-X-2020-Y"]),
    ("V1: README do catálogo fora de UTF-8", [BOA], {"tools/validacao/README.md": b"\xe9"}, ["tools/validacao/README.md: arquivo fora de UTF-8"]),
    ("V1: citação em bloco de código do README é ignorada", [BOA], {"tools/validacao/README.md": "```\n[FONTE:EMB-X-2020-Y]\n```\n"}, []),
    ("V1: .md em subpasta e com nome com espaço e acento é conferido", [BOA], {"tools/validacao/sub/nota técnica.md": "[FONTE:EMB-X-2020-Y]\n"}, ["nota técnica.md", "EMB-X-2020-Y"]),
    ("V1: .md fora de tools/validacao não é conferido", [BOA], {"tools/outra/README.md": "[FONTE:EMB-X-2020-Y]\n"}, []),
    ("V1: fonte pendente citada no README do catálogo sem rótulo", [BOA], {"docs/BASE_MODELOS.md": SEC10, "tools/validacao/README.md": "Kc [FONTE:" + ID_B + "].\n"}, ["tools/validacao/README.md:1", "pendente na BASE_MODELOS §10"]),
    ("V1: fonte pendente citada no README do catálogo com rótulo", [BOA], {"docs/BASE_MODELOS.md": SEC10, "tools/validacao/README.md": "Kc [FONTE:" + ID_B + "] [VERIFICAR NA FONTE].\n"}, []),
])


# Limites que não bloqueiam (o QA classificou assim no relatório): o caso descreve o comportamento certo, aparece na
# saída como "limite" e não muda o código de saída. Cada um falha hoje por um motivo conhecido.
LIMITES = [  # (nome, registro bruto ou lista de fontes, arquivos, trecho esperado; None = sem exceção e sem erro)
    ("LIMITE: registro que é lista vira erro listado, não AttributeError", "[]", {}, "fontes.json"),
    ("LIMITE: registro null vira erro listado, não AttributeError", "null", {}, "fontes.json"),
    ("LIMITE: id_proposto em lista na fila vira erro listado, não TypeError", {"dominios_permitidos": ["embrapa.br"], "fontes": [BOA],
     "fila_de_verificacao": [{"id_proposto": ["x"], "referencia": "r", "falta": "f"}]}, {}, "id_proposto"),
    ("LIMITE: citação sem o colchete final", None, {"docs/q.md": "[FONTE:EMB-X-2020-Y e mais texto"}, "EMB-X-2020-Y"),
    ("LIMITE: rótulo em minúsculas [fonte:ID]", None, {"docs/q.md": "[fonte:EMB-X-2020-Y]"}, "EMB-X-2020-Y"),
    ("LIMITE: citação em cerca ~~~ é ignorada como código", None, {"docs/q.md": "~~~\n[FONTE:EMB-X-2020-Y]\n~~~\n"}, "ignorada"),
    ("LIMITE: campo 'falta' da fila só com espaços", {"dominios_permitidos": ["embrapa.br"], "fontes": [BOA],
     "fila_de_verificacao": [{"id_proposto": "A-B", "referencia": "r", "falta": "  "}]}, {}, "falta"),
    ("LIMITE: id_proposto repetido na fila", {"dominios_permitidos": ["embrapa.br"], "fontes": [BOA],
     "fila_de_verificacao": [{"id_proposto": "A-B", "referencia": "r", "falta": "f"}] * 2}, {}, "repetido"),
    ("LIMITE: id_proposto fora do formato na fila", {"dominios_permitidos": ["embrapa.br"], "fontes": [BOA],
     "fila_de_verificacao": [{"id_proposto": "ab", "referencia": "r", "falta": "f"}]}, {}, "formato"),
    ("LIMITE: contagem com ponto de milhar", None, {"docs/q.md": "1.000<!-- contagem:fontes -->"}, "1.000"),
    # REV18: defeitos de licença, decisões e MAPA achados pelo QA.
    ("LIMITE: licença 'a  conferir' com dois espaços escapa da checagem", {"dominios_permitidos": ["embrapa.br"], "fontes": [dict(BOA, licenca="licença a  conferir")]}, {}, "a conferir"),
    ("LIMITE: licença 'a conferir' com espaço não separável escapa", {"dominios_permitidos": ["embrapa.br"], "fontes": [dict(BOA, licenca="licença a\u00a0conferir")]}, {}, "a conferir"),
    ("LIMITE: decisão repetida com BOM na primeira linha escapa", None, {"docs/DECISOES.md": "\ufeff| 1 | a |\n| 1 | b |\n"}, "decisão 1 repetida"),
    ("LIMITE: decisão repetida em linha recuada escapa", None, {"docs/DECISOES.md": "  | 1 | a |\n  | 1 | b |\n"}, "decisão 1 repetida"),
    ("LIMITE: tabela de exemplo em bloco de código conta como decisão real", None, {"docs/DECISOES.md": "```\n| 1 | a |\n```\n| 1 | b |\n"}, "ignorada"),
    ("LIMITE: número de 5000 dígitos na tabela quebra com ValueError", None, {"docs/DECISOES.md": "| " + "9" * 5000 + " | a |\n"}, "ignorada"),
    ("LIMITE: MAPA fora de UTF-8 lista o erro uma vez só", None, {"docs/MAPA_DO_PROJETO.md": b"**B1.** \xe9"}, ("unico", "UTF-8")),
    ("LIMITE: DECISOES fora de UTF-8 lista o erro uma vez só", None, {"docs/DECISOES.md": b"| 1 | \xe9 |\n"}, ("unico", "UTF-8")),
    ("LIMITE: passo só escrito em bloco de código do MAPA não é passo", {"dominios_permitidos": ["embrapa.br"], "fontes": [BOA], "fila_de_verificacao": [dict(FILA, etapa="Z9")]},
     {"docs/MAPA_DO_PROJETO.md": "```\n- **Z9.** exemplo\n```\n"}, "etapa 'Z9' não existe"),
    ("LIMITE: negrito **Z9.** citado no texto vira passo", {"dominios_permitidos": ["embrapa.br"], "fontes": [BOA], "fila_de_verificacao": [dict(FILA, etapa="Z9")]},
     {"docs/MAPA_DO_PROJETO.md": "- **B1.** a\nO passo **Z9.** ainda não existe.\n"}, "etapa 'Z9' não existe"),
    ("LIMITE: dado do pacote .json com fonte pendente na §10 não exige o rótulo", None,
     {"docs/BASE_MODELOS.md": SEC10, "packs/p/x.json": json.dumps({"kc": {"value": 0.85, "unit": "-", "fonte": ID_B, "local": "Tabela 1"}})},
     "pendente"),
    # Lição REV18: BASE_MODELOS.md:188 citava "o capítulo IntechOpen" sem [FONTE:ID] e escapou da varredura.
    ("LIMITE: fonte pendente citada só pelo nome do autor ou da editora, sem [FONTE:ID]", None,
     {"docs/BASE_MODELOS.md": SEC10, "docs/a.md": "Segundo o capítulo IntechOpen, o Kc é 0,85.\n"}, "pendente"),
    # V1: o catálogo cita fontes só nos .json; a pendência da §10 não chega lá (mesmo limite dos .json de packs/).
    ("LIMITE: dado do catálogo com fonte pendente na §10 não exige o rótulo", None,
     {"docs/BASE_MODELOS.md": SEC10, "tools/validacao/c.json": json.dumps({"a": {"valor": 1, "fonte": ID_B, "local": "p. 1"}})}, "pendente"),
    # V1: json.loads guarda a última chave repetida; a primeira, que pode ser a inválida, escapa.
    ("LIMITE: chave repetida no catálogo esconde o valor sem fonte", None,
     {"tools/validacao/c.json": '{"a": {"valor": 1, "valor": "x"}}'}, "'valor' numérico"),
    ("LIMITE: chave 'derivado' repetida no catálogo esconde o valor verdadeiro", None,
     {"tools/validacao/c.json": '{"a": {"derivado": true, "derivado": false}}'}, "sem 'metodo'"),
    # V1: cenarios.json:193 cita [FONTE:FAO-1998-FAO56] dentro de um texto; só o .md tem a citação conferida.
    ("LIMITE: [FONTE:ID] inexistente dentro de texto do catálogo não é conferido", None,
     {"tools/validacao/c.json": json.dumps({"a": {"lacuna": "x", "onde_procurar": "ver [FONTE:EMB-X-2020-Y]"}})}, "EMB-X-2020-Y"),
]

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
    try:
        erros = rodar(fontes, arquivos, caso[4] if len(caso) > 4 else None)
    except Exception as e:  # o verificador não pode quebrar com entrada estranha: precisa listar o problema
        falhas.append(f"{nome}: exceção {type(e).__name__}: {e}")
        continue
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

limites = []
for nome, reg, arquivos, trecho in LIMITES:
    with tempfile.TemporaryDirectory() as d:
        raiz = Path(d)
        (raiz / "docs/referencias").mkdir(parents=True)
        if reg is None:
            reg = {"dominios_permitidos": ["embrapa.br"], "fontes": [BOA]}
        (raiz / "docs/referencias/fontes.json").write_text(reg if isinstance(reg, str) else json.dumps(reg), encoding="utf-8")
        for n, c in arquivos.items():
            (raiz / n).parent.mkdir(parents=True, exist_ok=True)
            (raiz / n).write_bytes(c) if isinstance(c, bytes) else (raiz / n).write_text(c, encoding="utf-8")
        cf.RAIZ = raiz
        try:
            erros = cf.checar()[0]
        except Exception as e:
            limites.append(f"{nome}: exceção {type(e).__name__}")
            continue
        if isinstance(trecho, tuple):
            achados = [e for e in erros if trecho[1] in e]
            if len(achados) != 1:
                limites.append(f"{nome}: esperava um só erro com {trecho[1]!r}, vieram {len(achados)}: {achados}")
        elif trecho == "ignorada":
            if erros:
                limites.append(f"{nome}: veio {erros}")
        elif not any(trecho in e for e in erros):
            limites.append(f"{nome}: esperava erro com {trecho!r}, veio {erros}")

for f in falhas:
    print("FALHOU:", f)
for l in limites:
    print("limite:", l)
total = len(CASOS) + len(AVISOS)
print(f"{len(falhas)} falha(s) em {total} casos" if falhas else f"{total}/{total} casos OK")
sys.exit(1 if falhas else 0)
