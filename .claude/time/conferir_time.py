#!/usr/bin/env python3
"""Verificador do kit time-de-agentes.

Instalação no projeto:
    python3 .claude/time/conferir_time.py [--raiz DIR] [--kit DIR]
    Sem --kit, usa kit/time-de-agentes da raiz quando a pasta existe.
Relatório de um agente:
    python3 .claude/time/conferir_time.py relatorio ARQUIVO   (use - para ler da entrada padrão)

Sai com código 1 se houver erro.
"""
import argparse
import re
import sys
from pathlib import Path

MODELOS = {"opus", "sonnet", "haiku", "inherit"}
FERRAMENTAS = {"Read", "Grep", "Glob", "Bash", "Edit", "Write", "NotebookEdit", "WebSearch", "WebFetch"}
ESCRITA = {"Edit", "Write", "NotebookEdit"}
SO_LEITURA = {"arquiteto", "revisor-dominio", "auditor-processo"}
SECOES_AGENTE = ("## Leia antes de agir", "## Limites", "## Resposta ao orquestrador")
PROIBICAO = "commit, push, PR nem merge"
SECOES_PROJETO = (
    "## 1. Domínio", "## 2. Documentos do projeto", "## 3. Donos de arquivo", "## 4. Notas por papel",
    "## 5. Modelos", "## 6. Verificações", "## 7. Fonte do kit",
)
SECOES_LICOES = ("## 1. Gerais", "## 2. Do projeto", "## 3. Placar")
ARQUIVOS_TIME = ("PROTOCOLO.md", "PROJETO.md", "LICOES.md", "KIT_VERSION", "conferir_time.py")
NOME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")

STATUS = {"concluido", "bloqueado", "precisa_decisao"}
VEREDITOS = {"aprovado", "aprovado_com_ressalvas", "reprovado", "nao_se_aplica"}
ESCALARES = ("agente", "passo", "status", "veredito")
LISTAS = ("arquivos", "verificacoes", "evidencias", "nao_conferido", "perguntas_p1", "licoes")
VEREDITO_OBRIGATORIO = {"arquiteto", "revisor-dominio", "qa"}
VAZIO = {"nenhum", "nenhuma"}


# ---------------------------------------------------------------- utilidades

def ler_frontmatter(texto):
    """Devolve (campos, corpo) de um arquivo com frontmatter 'chave: valor' entre linhas '---'."""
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


def secao(texto, titulo):
    """Trecho de um .md entre o título '## ...' dado e o próximo título de mesmo nível."""
    ini = texto.find(titulo + "\n")
    if ini < 0:
        return ""
    resto = texto[ini + len(titulo) + 1:]
    prox = re.search(r"^## ", resto, re.M)
    return resto[:prox.start()] if prox else resto


def linhas_tabela(trecho):
    """Linhas de tabela markdown cuja primeira célula começa com um nome entre crases.

    Devolve (nome, rótulo da célula sem crases, [demais colunas]).
    """
    for linha in trecho.splitlines():
        m = re.match(r"^\|\s*`([^`]+)`([^|]*)\|(.*)\|\s*$", linha)
        if m:
            rotulo = (m.group(1) + m.group(2)).strip()
            yield m.group(1), rotulo, [c.strip() for c in m.group(3).split("|")]


# ---------------------------------------------------------------- instalação

def checar_agente(arq, raiz):
    erros = []
    onde = arq.relative_to(raiz)
    campos, corpo = ler_frontmatter(arq.read_text(encoding="utf-8"))
    if campos is None:
        return [f"{onde}: frontmatter ausente ou mal fechado"]
    for c in ("name", "description", "tools", "model"):
        if not campos.get(c):
            erros.append(f"{onde}: campo '{c}' ausente")
    if campos.get("name") and campos["name"] != arq.stem:
        erros.append(f"{onde}: name '{campos['name']}' difere do nome do arquivo")
    if not NOME.match(arq.stem):
        erros.append(f"{onde}: nome de arquivo fora do padrão kebab-case")
    if campos.get("model") and campos["model"] not in MODELOS:
        erros.append(f"{onde}: model '{campos['model']}' inválido")
    tools = {t.strip() for t in campos.get("tools", "").split(",") if t.strip()}
    for t in sorted(tools - FERRAMENTAS):
        erros.append(f"{onde}: ferramenta desconhecida '{t}'")
    if arq.stem in SO_LEITURA and tools & ESCRITA:
        erros.append(f"{onde}: papel só de leitura com {sorted(tools & ESCRITA)}")
    for s in SECOES_AGENTE:
        if s not in corpo:
            erros.append(f"{onde}: seção '{s}' ausente")
    if PROIBICAO not in corpo:
        erros.append(f"{onde}: falta a regra '{PROIBICAO}'")
    if "relatorio" not in corpo:
        erros.append(f"{onde}: não pede o bloco 'relatorio'")
    return erros


def checar_projeto(raiz, agentes):
    erros = []
    arq = raiz / ".claude" / "time" / "PROJETO.md"
    if not arq.is_file():
        return erros, {}
    texto = arq.read_text(encoding="utf-8")
    if "<preencher" in texto:
        erros.append(".claude/time/PROJETO.md: ainda tem campos <preencher>")
    for s in SECOES_PROJETO:
        if s + "\n" not in texto:
            erros.append(f".claude/time/PROJETO.md: seção '{s}' ausente")
    donos = {nome: cols for nome, _, cols in linhas_tabela(secao(texto, "## 3. Donos de arquivo"))}
    for nome, cols in donos.items():
        origem = cols[0] if cols else ""
        if origem not in ("kit", "projeto"):
            erros.append(f".claude/time/PROJETO.md §3: origem de '{nome}' deve ser kit ou projeto")
        if nome not in agentes:
            erros.append(f".claude/time/PROJETO.md §3: '{nome}' não tem arquivo em .claude/agents/")
    notas = secao(texto, "## 4. Notas por papel")
    for nome in sorted(agentes):
        if nome not in donos:
            erros.append(f".claude/time/PROJETO.md §3: agente '{nome}' fora da tabela de donos")
        if not re.search(rf"^### {re.escape(nome)}\s*$", notas, re.M):
            erros.append(f".claude/time/PROJETO.md §4: falta a seção '### {nome}'")
    for nome, rotulo, cols in linhas_tabela(secao(texto, "## 5. Modelos")):
        if nome not in agentes:
            erros.append(f".claude/time/PROJETO.md §5: '{rotulo}' não é agente instalado")
        if not cols or cols[0] not in MODELOS:
            erros.append(f".claude/time/PROJETO.md §5: modelo de '{rotulo}' inválido")
    return erros, {n: (c[0] if c else "") for n, c in donos.items()}


def checar_licoes(raiz):
    erros = []
    arq = raiz / ".claude" / "time" / "LICOES.md"
    if not arq.is_file():
        return erros
    texto = arq.read_text(encoding="utf-8")
    if "<preencher" in texto:
        erros.append(".claude/time/LICOES.md: ainda tem campos <preencher>")
    for s in SECOES_LICOES:
        if s + "\n" not in texto:
            erros.append(f".claude/time/LICOES.md: seção '{s}' ausente")
    return erros


def checar_fidelidade(raiz, kit, origens):
    """Arquivos de origem kit precisam ser cópias exatas da fonte do kit."""
    erros = []
    pares = [
        (kit / "time" / "PROTOCOLO.md", raiz / ".claude" / "time" / "PROTOCOLO.md"),
        (kit / "tools" / "conferir_time.py", raiz / ".claude" / "time" / "conferir_time.py"),
    ]
    pares += [(c, raiz / ".claude" / "commands" / c.name) for c in sorted((kit / "commands").glob("*.md"))]
    for nome, origem in sorted(origens.items()):
        fonte = kit / "agents" / f"{nome}.md"
        if origem == "kit":
            if not fonte.is_file():
                erros.append(f"agente '{nome}' marcado como kit, mas não existe em {kit / 'agents'}")
            else:
                pares.append((fonte, raiz / ".claude" / "agents" / f"{nome}.md"))
        elif origem == "projeto" and fonte.is_file():
            erros.append(f"agente '{nome}' marcado como projeto tem o mesmo nome de um agente do kit")
    for fonte, copia in pares:
        if not copia.is_file():
            erros.append(f"{copia.relative_to(raiz)}: ausente (reinstale o kit)")
        elif fonte.read_bytes() != copia.read_bytes():
            erros.append(f"{copia.relative_to(raiz)}: difere da fonte do kit (mude a fonte e reinstale)")
    versao_kit = (kit / "VERSION").read_text(encoding="utf-8").strip() if (kit / "VERSION").is_file() else ""
    instalada = raiz / ".claude" / "time" / "KIT_VERSION"
    if instalada.is_file() and instalada.read_text(encoding="utf-8").strip() != versao_kit:
        erros.append(f".claude/time/KIT_VERSION difere da versão do kit ({versao_kit})")
    return erros


def checar_instalacao(raiz, kit=None):
    raiz = Path(raiz)
    erros = []
    pasta_time = raiz / ".claude" / "time"
    for a in ARQUIVOS_TIME:
        if not (pasta_time / a).is_file():
            erros.append(f".claude/time/{a}: ausente")
    versao = pasta_time / "KIT_VERSION"
    if versao.is_file() and not SEMVER.match(versao.read_text(encoding="utf-8").strip()):
        erros.append(".claude/time/KIT_VERSION: versão fora do formato N.N.N")
    arquivos = sorted((raiz / ".claude" / "agents").glob("*.md"))
    if not arquivos:
        erros.append(".claude/agents/: nenhum agente instalado")
    for arq in arquivos:
        erros += checar_agente(arq, raiz)
    agentes = {a.stem for a in arquivos}
    erros_proj, origens = checar_projeto(raiz, agentes)
    erros += erros_proj
    erros += checar_licoes(raiz)
    if kit is None and (raiz / "kit" / "time-de-agentes" / "VERSION").is_file():
        kit = raiz / "kit" / "time-de-agentes"
    if kit is not None:
        erros += checar_fidelidade(raiz, Path(kit), origens)
    return erros


# ---------------------------------------------------------------- relatório

def ler_relatorio(texto):
    """Devolve (campos, erros) do último bloco ```relatorio``` do texto."""
    blocos = re.findall(r"^```relatorio[ \t]*\n(.*?)^```[ \t]*$", texto, re.S | re.M)
    if not blocos:
        return None, ["bloco ```relatorio``` ausente"]
    campos, erros, atual = {}, [], None
    for n, linha in enumerate(blocos[-1].splitlines(), 1):
        if not linha.strip():
            continue
        m = re.match(r"^([a-z_0-9]+):(.*)$", linha)
        if m:
            chave, valor = m.group(1), m.group(2).strip()
            if chave in campos:
                erros.append(f"linha {n}: campo '{chave}' repetido")
            if valor:
                campos[chave], atual = valor, None
            else:
                campos[chave], atual = [], chave
        elif re.match(r"^\s*- ", linha) and atual is not None:
            campos[atual].append(linha.strip()[2:].strip())
        elif linha.startswith("  ") and atual is not None and campos[atual]:
            campos[atual][-1] += " " + linha.strip()
        else:
            erros.append(f"linha {n}: fora do formato ('{linha.strip()[:40]}')")
    return campos, erros


def real(itens):
    return [i for i in itens if i.lower().rstrip(".") not in VAZIO]


def checar_relatorio(texto):
    campos, erros = ler_relatorio(texto)
    if campos is None:
        return erros
    for c in sorted(set(campos) - set(ESCALARES) - set(LISTAS)):
        erros.append(f"campo desconhecido '{c}'")
    for c in ESCALARES:
        if not isinstance(campos.get(c), str):
            erros.append(f"campo '{c}' ausente ou vazio")
    for c in LISTAS:
        if not isinstance(campos.get(c), list) or not campos[c]:
            erros.append(f"lista '{c}' ausente ou vazia (use '- nenhum')")
    for c, v in campos.items():
        valores = v if isinstance(v, list) else [v]
        if any(re.search(r"<[^<>]+>", x) for x in valores):
            erros.append(f"campo '{c}' ainda tem texto do modelo entre < >")
    if erros:
        return erros
    agente, status, veredito = campos["agente"], campos["status"], campos["veredito"]
    if not NOME.match(agente):
        erros.append(f"agente '{agente}' fora do padrão kebab-case")
    if status not in STATUS:
        erros.append(f"status '{status}' inválido; use {sorted(STATUS)}")
    if veredito not in VEREDITOS:
        erros.append(f"veredito '{veredito}' inválido; use {sorted(VEREDITOS)}")
    if status in ("bloqueado", "precisa_decisao") and not (real(campos["nao_conferido"]) or real(campos["perguntas_p1"])):
        erros.append(f"status '{status}' sem motivo em nao_conferido ou perguntas_p1")
    if status == "concluido" and agente in VEREDITO_OBRIGATORIO and veredito == "nao_se_aplica":
        erros.append(f"'{agente}' precisa dar veredito")
    if agente == "revisor-dominio" and veredito in ("aprovado", "aprovado_com_ressalvas") and not real(campos["evidencias"]):
        erros.append("aprovação do revisor-dominio sem evidência")
    return erros


# ---------------------------------------------------------------- entrada

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "relatorio":
        if len(argv) != 2:
            print("uso: conferir_time.py relatorio ARQUIVO|-")
            return 2
        texto = sys.stdin.read() if argv[1] == "-" else Path(argv[1]).read_text(encoding="utf-8")
        erros = checar_relatorio(texto)
        for e in erros:
            print(f"relatório: {e}")
        if not erros:
            print("Relatório OK.")
        return 1 if erros else 0
    p = argparse.ArgumentParser(description="Confere a instalação do time de agentes.")
    p.add_argument("--raiz", default=None, help="raiz do projeto (padrão: dois níveis acima deste arquivo)")
    p.add_argument("--kit", default=None, help="pasta da fonte do kit, para conferir as cópias")
    a = p.parse_args(argv)
    raiz = Path(a.raiz) if a.raiz else Path(__file__).resolve().parent.parent.parent
    erros = checar_instalacao(raiz, a.kit)
    for e in erros:
        print(e)
    if not erros:
        n = len(list((raiz / ".claude" / "agents").glob("*.md")))
        v = (raiz / ".claude" / "time" / "KIT_VERSION").read_text(encoding="utf-8").strip()
        print(f"Time OK: kit {v}, {n} agente(s).")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
