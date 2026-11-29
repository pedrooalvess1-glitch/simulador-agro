#!/usr/bin/env python3
"""Ferramenta do kit time-de-agentes: confere a instalação, os pedidos e os relatórios e instala o kit.

Uso:
    conferir_time.py [--raiz DIR] [--kit DIR]          confere a instalação do time no projeto
    conferir_time.py relatorio ARQ|- [--raiz DIR] [--antes ARQ]
                                                       confere o bloco ```relatorio``` de um agente; com --antes,
                                                       confere os arquivos mudados contra `git status` salvo antes
    conferir_time.py pedido ARQ|- [--raiz DIR]         confere o bloco ```pedido``` do orquestrador
    conferir_time.py instalar DEST [agente ...]        instala ou atualiza o kit (só a partir da fonte do kit)
    conferir_time.py selar [--base REF]                grava o selo de conteúdo da fonte do kit
    conferir_time.py comparar-base REF                 com git, exige VERSION nova se a fonte mudou desde REF

Sem --raiz, a raiz é a pasta acima de .claude/ (cópia instalada). Sem --kit, a fonte é kit/time-de-agentes da raiz
quando existe. Sai com código 1 se houver erro e 2 se o uso estiver errado.
"""
import argparse
import hashlib
import re
import shutil
import sys
import unicodedata
from pathlib import Path

# ---------------------------------------------------------------- contrato (espelha o PROTOCOLO.md; o teste confere)

MODELOS = {"opus", "sonnet", "haiku", "inherit"}
MODELO_PADRAO = {"padrão", "padrao"}
FERRAMENTAS = {"Read", "Grep", "Glob", "Bash", "Edit", "MultiEdit", "Write", "NotebookEdit",
               "WebSearch", "WebFetch", "TodoWrite", "Task", "Agent"}
ESCRITA = {"Edit", "MultiEdit", "Write", "NotebookEdit"}
SO_LEITURA_KIT = {"arquiteto", "revisor-dominio", "auditor-processo"}
VEREDITO_KIT = {"arquiteto", "revisor-dominio", "qa"}
SECOES_AGENTE = ("## Leia antes de agir", "## Limites", "## Resposta ao orquestrador")
PROIBICAO = "commit, push, PR nem merge"
SECOES_PROJETO = ("## 1. Domínio", "## 2. Documentos do projeto", "## 3. Papéis instalados",
                  "## 4. Notas por papel", "## 5. Verificações", "## 6. Ambiente", "## 7. Fonte do kit")
DOCUMENTOS_PROJETO = ("Regras permanentes", "Estado atual", "Plano e passos", "Decisões", "Registro de referências")
SECOES_LICOES = ("## 1. Gerais", "## 2. Do projeto", "## 3. Placar")
ARQUIVOS_TIME = ("PROTOCOLO.md", "PROJETO.md", "LICOES.md", "KIT_MANIFEST", "conferir_time.py")
OBRIGATORIOS_MANIFESTO = (".claude/time/PROTOCOLO.md", ".claude/time/conferir_time.py")
SO_LEITURA_DONO = "nenhum (só leitura)"
PREFIXO_COMANDO_PROJETO = "projeto-"

STATUS = {"concluido", "bloqueado", "precisa_decisao"}
VEREDITOS = {"aprovado", "aprovado_com_ressalvas", "reprovado", "nao_se_aplica"}
ESFORCOS = {"medio", "alto", "extra"}
ESTADOS_REGRA = {"ok", "violada", "nao_se_aplica"}
REL_ESCALARES = ("agente", "passo", "commit", "status", "veredito")
REL_OPCIONAIS = ("area",)
REL_LISTAS = ("alterados", "lidos", "verificacoes", "evidencias", "nao_conferido", "perguntas_p1", "licoes")
REL_LISTAS_OPCIONAIS = ("regras",)
PED_ESCALARES = ("agente", "passo", "esforco", "branch", "base")
PED_OPCIONAIS = ("area", "retrato")
PED_LISTAS = ("entradas", "entregar", "criterio_de_pronto")
PED_LISTAS_OPCIONAIS = ("fontes",)
PED_REVISOR = {"agente", "passo", "esforco", "branch", "base", "retrato", "fontes"}
MARCADORES = {  # texto do modelo dos blocos do PROTOCOLO.md §3 e §4; o teste confere que são os mesmos
    "<nome do agente>", "<ID do passo no plano>", "<área do PROJETO.md §4; só para dev>", "<branch de trabalho>",
    "<ref da base do diff>", "<pasta do retrato do commit; só para quem só lê>", "<arquivo ou comando>", "<o que volta>", "<condição verificável>", "<ID de fonte>",
    "<ID do passo>", "<SHA do HEAD lido>", "<caminho alterado>", "<caminho lido>", "<comando>", "<resultado>",
    "<URL, caminho:linha ou ID da fonte com página>", "<ID da regra do PROJETO.md §4>",
    "<o que ficou sem verificação e por quê>", "<pergunta ao usuário com a opção recomendada>",
    "<o que faltou ou estava ambíguo nas instruções do agente>",
}

NOME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
SHA = re.compile(r"^[0-9a-f]{7,40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
ID_REGRA = re.compile(r"^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-\d+$")
LOCALIZADOR = re.compile(r"https?://\S+|\S+:\d+|§\s*\d|\bpp?\.\s*\d|[Tt]abela|[Ff]igura|[Ll]inhas?\s+\d|[Ee]q(?:uação|\.)\s*\d")
FERRAMENTA_PADRAO = re.compile(r"^(\w+)\((.+)\)$")
FERRAMENTA_MCP = re.compile(r"^mcp__[A-Za-z0-9_-]+__[A-Za-z0-9_-]+$")
VAZIO = {"nenhum", "nenhuma"}


class ErroUso(Exception):
    pass


def git(pasta, *args):
    """Roda git na pasta e devolve o resultado, ou None se o git não existir."""
    import subprocess
    try:
        return subprocess.run(["git", "-C", str(pasta), *args], capture_output=True, text=True)
    except FileNotFoundError:
        return None


def caminho_git(texto):
    """Desfaz as aspas e os escapes em octal que o git põe em nome com espaço ou acento."""
    texto = texto.strip()
    if len(texto) >= 2 and texto[0] == texto[-1] == '"':
        import codecs
        texto = codecs.escape_decode(texto[1:-1].encode("ascii", "backslashreplace"))[0].decode("utf-8", "replace")
    return texto


def caminhos_status(texto):
    """Caminhos da saída de `git status --porcelain --untracked-files=all`."""
    saida = set()
    for linha in normalizar(texto).split("\n"):
        if len(linha) > 3:
            saida.add(caminho_git(linha[3:].split(" -> ")[-1]))
    return saida


# ---------------------------------------------------------------- texto

def normalizar(texto):
    return texto.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n")


def ler_texto(caminho):
    """Lê um arquivo como UTF-8, sem BOM e com fim de linha LF."""
    try:
        texto = Path(caminho).read_bytes().decode("utf-8")
    except FileNotFoundError:
        raise ErroUso(f"arquivo não encontrado: {caminho}")
    except IsADirectoryError:
        raise ErroUso(f"esperava um arquivo e veio uma pasta: {caminho}")
    except UnicodeDecodeError:
        raise ErroUso(f"arquivo fora de UTF-8: {caminho}")
    return normalizar(texto)


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def sem_codigo(texto):
    """Apaga o conteúdo dos blocos de código cercados por ```, mantendo o número de linhas."""
    saida, dentro = [], False
    for linha in texto.split("\n"):
        if re.match(r"^ {0,3}```", linha):
            dentro = not dentro
            saida.append("")
            continue
        saida.append("" if dentro else linha)
    return "\n".join(saida)


def secao(texto, titulo, nivel="## "):
    """Trecho entre a linha de título dada e o próximo título de mesmo nível ou acima."""
    m = re.search(rf"^{re.escape(titulo)}[ \t]*$", texto, re.M)
    if not m:
        return ""
    resto = texto[m.end():]
    niveis = "|".join(re.escape("#" * n + " ") for n in range(1, len(nivel.strip()) + 1))
    prox = re.search(rf"^(?:{niveis})", resto, re.M)
    return resto[:prox.start()] if prox else resto


def tem_titulo(texto, titulo):
    return re.search(rf"^{re.escape(titulo)}[ \t]*$", texto, re.M) is not None


def linhas_tabela(trecho):
    """Linhas de tabela cuja primeira célula começa com nome entre crases: (nome, rótulo, [colunas])."""
    for linha in trecho.split("\n"):
        m = re.match(r"^\|\s*`([^`]+)`([^|]*)\|(.*)\|\s*$", linha)
        if m:
            yield m.group(1), (m.group(1) + m.group(2)).strip(), [c.strip() for c in m.group(3).split("|")]


def padroes(celula):
    """Caminhos entre crases numa célula de tabela."""
    return re.findall(r"`([^`]+)`", celula)


def normalizar_caminho(caminho):
    """Caminho relativo com '/', sem './' no início. Devolve None para caminho absoluto ou com '..'."""
    c = caminho.replace("\\", "/")
    while c.startswith("./"):
        c = c[2:]
    if c.startswith("/") or re.match(r"^[A-Za-z]:", c) or ".." in c.split("/"):
        return None
    return c


def caminho_declarado(item):
    """Caminho de um item de `alterados` ou `lidos`. O caminho vem antes de ' (' ou de ' -> '.

    Nome com espaço é aceito: "docs/a b.md (novo)" dá "docs/a b.md". Devolve None para caminho absoluto ou com '..'.
    """
    item = item.strip()
    for separador in (" (", " -> ", " — "):
        if separador in item:
            item = item.split(separador, 1)[0]
    return normalizar_caminho(item.strip().strip("`"))


def casa_padrao(caminho, padrao):
    """Padrão terminado em '/' vale para a pasta inteira. '*' não atravessa '/' e '**' atravessa."""
    c = normalizar_caminho(caminho)
    if c is None:
        return False
    if padrao.endswith("/"):
        return c.startswith(padrao) or c + "/" == padrao
    regex = ""
    i = 0
    while i < len(padrao):
        if padrao.startswith("**", i):
            regex, i = regex + ".*", i + 2
        elif padrao[i] == "*":
            regex, i = regex + "[^/]*", i + 1
        elif padrao[i] == "?":
            regex, i = regex + "[^/]", i + 1
        else:
            regex, i = regex + re.escape(padrao[i]), i + 1
    return re.fullmatch(regex, c) is not None


def ler_frontmatter(texto):
    """Devolve (campos, corpo, erro) de um arquivo com frontmatter 'chave: valor' entre linhas '---'."""
    if texto.startswith("﻿"):
        return None, texto, "frontmatter ausente ou mal fechado (o arquivo começa com BOM)"
    texto = texto.replace("\r\n", "\n")
    if not texto.startswith("---\n"):
        return None, texto, "frontmatter ausente ou mal fechado"
    fim = texto.find("\n---\n", 3)
    if fim < 0:
        return None, texto, "frontmatter ausente ou mal fechado"
    campos = {}
    for linha in texto[4:fim].split("\n"):
        m = re.match(r"^([A-Za-z_][\w-]*):(.*)$", linha)
        if m:
            valor = m.group(2).strip()
            if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
                valor = valor[1:-1]
            campos[m.group(1)] = valor
        elif linha.strip().startswith("- "):
            campos["_lista_yaml"] = "sim"
    return campos, texto[fim + 5:], None


# ---------------------------------------------------------------- manifesto e selo

def sha256(caminho):
    """Hash do arquivo com fim de linha normalizado para LF, para CRLF de um clone no Windows não contar como edição."""
    return hashlib.sha256(Path(caminho).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def temporario(rel):
    """Arquivo que não faz parte do kit: pasta ou arquivo oculto, cache do Python ou cópia de editor."""
    partes = Path(rel).parts
    return any(x.startswith(".") or x == "__pycache__" for x in partes) or rel.endswith(("~", ".pyc", ".swp"))


def arquivos_do_kit(kit):
    """Arquivos que entram no selo de conteúdo da fonte do kit, em ordem fixa.

    Ficam fora só o VERSION e o CONTEUDO da raiz do kit e os arquivos temporários.
    """
    kit = Path(kit)
    saida = []
    for p in kit.rglob("*"):
        rel = p.relative_to(kit).as_posix()
        if p.is_file() and rel not in ("VERSION", "CONTEUDO") and not temporario(rel):
            saida.append(p)
    return sorted(saida)


def conteudo_do_kit(kit):
    kit = Path(kit)
    h = hashlib.sha256()
    for p in arquivos_do_kit(kit):
        h.update(p.relative_to(kit).as_posix().encode("utf-8") + b"\0" + sha256(p).encode("ascii") + b"\n")
    return h.hexdigest()


def ler_selo(kit):
    """Devolve (versão, hash) gravados em CONTEUDO, ou (None, None)."""
    arq = Path(kit) / "CONTEUDO"
    if not arq.is_file():
        return None, None
    partes = arq.read_text(encoding="utf-8").split()
    return (partes[0], partes[1]) if len(partes) == 2 else (None, None)


def ler_versao(kit):
    arq = Path(kit) / "VERSION"
    return arq.read_text(encoding="utf-8").strip() if arq.is_file() else ""


def ler_manifesto(raiz):
    """Devolve (versão, selo de conteúdo, {caminho: sha256}) do KIT_MANIFEST, ou None."""
    arq = Path(raiz) / ".claude" / "time" / "KIT_MANIFEST"
    if not arq.is_file():
        return None
    versao = conteudo = None
    arquivos = {}
    for linha in normalizar(arq.read_text(encoding="utf-8")).split("\n"):
        partes = linha.split()
        if len(partes) == 2 and partes[0] == "versao":
            versao = partes[1]
        elif len(partes) == 2 and partes[0] == "conteudo":
            conteudo = partes[1]
        elif len(partes) == 2 and SHA256.match(partes[0]):
            arquivos[partes[1]] = partes[0]
    return versao, conteudo, arquivos


# ---------------------------------------------------------------- PROJETO.md

def ler_projeto(raiz):
    """Devolve o texto do PROJETO.md sem blocos de código, ou None."""
    arq = Path(raiz) / ".claude" / "time" / "PROJETO.md"
    return sem_codigo(ler_texto(arq)) if arq.is_file() else None


def papeis(projeto):
    """{agente: {'origem', 'modelo', 'dono'}} da tabela do §3."""
    tabela = {}
    for nome, _, cols in linhas_tabela(secao(projeto, "## 3. Papéis instalados")):
        cols = cols + [""] * (3 - len(cols))
        tabela[nome] = {"origem": cols[0], "modelo": cols[1], "dono": cols[2]}
    return tabela


def notas(projeto, agente):
    return secao(secao(projeto, "## 4. Notas por papel"), f"### {agente}", "### ")


def areas_dev(projeto):
    """{área: {'modelo', 'dono'}} da tabela de áreas na seção ### dev."""
    areas = {}
    for nome, _, cols in linhas_tabela(notas(projeto, "dev")):
        cols = cols + ["", ""]
        areas[nome] = {"modelo": cols[0], "dono": cols[1]}
    return areas


def ids_regras(trecho):
    return [i for i in re.findall(r"^\s*(?:\d+\.|-)\s+`([^`]+)`", trecho, re.M) if ID_REGRA.match(i)]


def regras_exigidas(projeto, agente, area=None):
    """IDs que o relatório do agente precisa responder."""
    trecho = notas(projeto, agente)
    if agente != "dev":
        return ids_regras(trecho)
    ids = ids_regras(re.split(r"^#### ", trecho, maxsplit=1, flags=re.M)[0])
    if area:
        ids += ids_regras(secao(trecho, f"#### {area}", "#### "))
    return ids


# ---------------------------------------------------------------- instalação

def checar_ferramentas(tools_txt, onde):
    erros, nomes = [], set()
    tools = [t.strip() for t in tools_txt.split(",") if t.strip()]
    if not tools:
        erros.append(f"{onde}: 'tools' vazio")
    for t in tools:
        m = FERRAMENTA_PADRAO.match(t)
        base = m.group(1) if m else t
        if not (base in FERRAMENTAS or FERRAMENTA_MCP.match(t)):
            erros.append(f"{onde}: ferramenta desconhecida '{t}'")
        nomes.add(base)
    return erros, nomes


def checar_agente(arq, raiz, so_leitura):
    onde = arq.relative_to(raiz).as_posix()
    campos, corpo, erro = ler_frontmatter(arq.read_bytes().decode("utf-8", errors="replace"))
    if erro:
        return [f"{onde}: {erro}"]
    erros = []
    if campos.get("_lista_yaml"):
        erros.append(f"{onde}: 'tools' deve ser uma linha com nomes separados por vírgula, não lista YAML")
    for c in ("name", "description", "model"):
        if not campos.get(c):
            erros.append(f"{onde}: campo '{c}' ausente")
    if "tools" not in campos:
        erros.append(f"{onde}: campo 'tools' ausente")
    if campos.get("name") and campos["name"] != arq.stem:
        erros.append(f"{onde}: name '{campos['name']}' difere do nome do arquivo")
    if not NOME.match(arq.stem):
        erros.append(f"{onde}: nome de arquivo fora do padrão kebab-case")
    if campos.get("model") and campos["model"] not in MODELOS:
        erros.append(f"{onde}: model '{campos['model']}' inválido")
    if "tools" in campos and not campos.get("_lista_yaml"):
        e, tools = checar_ferramentas(campos["tools"], onde)
        erros += e
        if so_leitura and tools & ESCRITA:
            erros.append(f"{onde}: papel só de leitura com {sorted(tools & ESCRITA)}")
    corpo = sem_codigo(corpo)
    for s in SECOES_AGENTE:
        if not tem_titulo(corpo, s):
            erros.append(f"{onde}: seção '{s}' ausente")
    if PROIBICAO not in secao(corpo, "## Limites"):
        erros.append(f"{onde}: falta a regra '{PROIBICAO}' na seção Limites")
    if "relatorio" not in secao(corpo, "## Resposta ao orquestrador"):
        erros.append(f"{onde}: a seção Resposta ao orquestrador não pede o bloco 'relatorio'")
    return erros


def checar_projeto(raiz, agentes):
    erros = []
    caminho = ".claude/time/PROJETO.md"
    bruto = ler_texto(Path(raiz) / caminho)
    texto = sem_codigo(bruto)
    if "<preencher" in bruto:
        erros.append(f"{caminho}: ainda tem campos <preencher>")
    for s in SECOES_PROJETO:
        if not tem_titulo(texto, s):
            erros.append(f"{caminho}: seção '{s}' ausente")
    docs = secao(texto, "## 2. Documentos do projeto")
    for d in DOCUMENTOS_PROJETO:
        if not re.search(rf"^\|\s*{re.escape(d)}\s*\|", docs, re.M):
            erros.append(f"{caminho} §2: falta a linha '{d}'")
    tabela = papeis(texto)
    for nome, p in tabela.items():
        if p["origem"] not in ("kit", "projeto"):
            erros.append(f"{caminho} §3: origem de '{nome}' deve ser kit ou projeto")
        if p["modelo"] not in MODELOS | MODELO_PADRAO:
            erros.append(f"{caminho} §3: modelo de '{nome}' inválido ('{p['modelo']}')")
        if nome not in agentes:
            erros.append(f"{caminho} §3: '{nome}' não tem arquivo em .claude/agents/")
        if nome in SO_LEITURA_KIT and p["origem"] == "kit" and p["dono"] != SO_LEITURA_DONO:
            erros.append(f"{caminho} §3: '{nome}' é só de leitura; a coluna Dono de deve ser '{SO_LEITURA_DONO}'")
        if nome != "dev" and p["dono"] != SO_LEITURA_DONO and not padroes(p["dono"]):
            erros.append(f"{caminho} §3: 'Dono de' de '{nome}' precisa de caminhos entre crases ou '{SO_LEITURA_DONO}'")
    notas_txt = secao(texto, "## 4. Notas por papel")
    for nome in sorted(agentes):
        if nome not in tabela:
            erros.append(f"{caminho} §3: agente '{nome}' fora da tabela de papéis")
        if not tem_titulo(notas_txt, f"### {nome}"):
            erros.append(f"{caminho} §4: falta a seção '### {nome}'")
    if "dev" in agentes and tem_titulo(notas_txt, "### dev"):
        areas = areas_dev(texto)
        if not areas:
            erros.append(f"{caminho} §4: a seção '### dev' precisa da tabela de áreas (| `area` | modelo | dono de |)")
        for area, a in areas.items():
            if a["modelo"] not in MODELOS | MODELO_PADRAO:
                erros.append(f"{caminho} §4: modelo da área '{area}' inválido ('{a['modelo']}')")
            if not padroes(a["dono"]):
                erros.append(f"{caminho} §4: área '{area}' precisa de caminhos entre crases em Dono de")
    for n, linha in enumerate(notas_txt.split("\n"), 1):
        m = re.match(r"^\s*\d+\.\s+(.*)$", linha)
        if m:
            id_m = re.match(r"^`([^`]+)`", m.group(1))
            if not id_m or not ID_REGRA.match(id_m.group(1)):
                erros.append(f"{caminho} §4: regra sem ID válido ('{m.group(1)[:40]}'); comece com `ID-N`")
    vistos = set()
    for i in ids_regras(notas_txt):
        if i in vistos:
            erros.append(f"{caminho} §4: ID de regra repetido '{i}'")
        vistos.add(i)
    return erros, tabela


def checar_licoes(raiz, agentes):
    erros = []
    caminho = ".claude/time/LICOES.md"
    bruto = ler_texto(Path(raiz) / caminho)
    texto = sem_codigo(bruto)
    if "<preencher" in bruto:
        erros.append(f"{caminho}: ainda tem campos <preencher>")
    for s in SECOES_LICOES:
        if not tem_titulo(texto, s):
            erros.append(f"{caminho}: seção '{s}' ausente")
    if tem_titulo(texto, "## 3. Placar"):
        placar = {n for n, _, _ in linhas_tabela(secao(texto, "## 3. Placar"))}
        for nome in sorted(agentes - placar):
            erros.append(f"{caminho} §3: agente '{nome}' fora do placar")
    return erros


def checar_manifesto(raiz, tabela):
    raiz = Path(raiz)
    m = ler_manifesto(raiz)
    if m is None:
        return [], None
    erros = []
    versao, conteudo, arquivos = m
    if not versao or not SEMVER.match(versao):
        erros.append(".claude/time/KIT_MANIFEST: versão ausente ou fora do formato N.N.N")
    if not conteudo or not SHA256.match(conteudo):
        erros.append(".claude/time/KIT_MANIFEST: selo de conteúdo ausente ou inválido")
    for rel in OBRIGATORIOS_MANIFESTO:
        if rel not in arquivos:
            erros.append(f".claude/time/KIT_MANIFEST: falta a linha de {rel} (reinstale o kit)")
    for rel, h in sorted(arquivos.items()):
        arq = raiz / rel
        if not arq.is_file():
            erros.append(f"{rel}: ausente (reinstale o kit)")
        elif sha256(arq) != h:
            erros.append(f"{rel}: difere do manifesto (mude a fonte do kit e reinstale)")
    for arq in sorted((raiz / ".claude" / "agents").glob("*.md")):
        rel = arq.relative_to(raiz).as_posix()
        origem = tabela.get(arq.stem, {}).get("origem")
        if rel not in arquivos and origem != "projeto":
            erros.append(f"{rel}: fora do manifesto e não declarado como origem projeto no PROJETO.md §3")
        if rel in arquivos and origem == "projeto":
            erros.append(f"{rel}: declarado como origem projeto, mas veio do kit")
    for arq in sorted((raiz / ".claude" / "commands").glob("*.md")):
        rel = arq.relative_to(raiz).as_posix()
        if rel not in arquivos and not arq.name.startswith(PREFIXO_COMANDO_PROJETO):
            erros.append(f"{rel}: fora do manifesto; comando próprio do projeto precisa do prefixo '{PREFIXO_COMANDO_PROJETO}'")
    for nome, p in sorted(tabela.items()):
        rel = f".claude/agents/{nome}.md"
        if p["origem"] == "kit" and rel not in arquivos:
            erros.append(f"{rel}: marcado como kit, mas fora do manifesto (reinstale o kit)")
    return erros, (versao, conteudo)


def checar_fonte(kit):
    """Confere a fonte do kit: VERSION no formato e selo de conteúdo atualizado."""
    erros = []
    kit = Path(kit)
    versao = ler_versao(kit)
    if not SEMVER.match(versao):
        erros.append(f"{kit.name}/VERSION: versão ausente ou fora do formato N.N.N")
    v_selo, h_selo = ler_selo(kit)
    if h_selo is None:
        erros.append(f"{kit.name}/CONTEUDO: selo ausente (rode conferir_time.py selar)")
    elif h_selo != conteudo_do_kit(kit):
        erros.append(f"{kit.name}: conteúdo mudou desde o selo (suba a VERSION e rode conferir_time.py selar)")
    elif v_selo != versao:
        erros.append(f"{kit.name}: VERSION {versao} difere da versão do selo {v_selo} (rode conferir_time.py selar)")
    return erros


def validar_kit(kit):
    kit = Path(kit)
    if not (kit / "VERSION").is_file() or not (kit / "agents").is_dir() or not (kit / "time" / "PROTOCOLO.md").is_file():
        raise ErroUso(f"fonte do kit inválida ou inexistente: {kit}")
    return kit


def checar_instalacao(raiz, kit=None):
    raiz = Path(raiz)
    if not raiz.is_dir():
        raise ErroUso(f"raiz inexistente: {raiz}")
    erros = []
    for a in ARQUIVOS_TIME:
        if not (raiz / ".claude" / "time" / a).is_file():
            erros.append(f".claude/time/{a}: ausente")
    arquivos = sorted((raiz / ".claude" / "agents").glob("*.md"))
    if not arquivos:
        erros.append(".claude/agents/: nenhum agente instalado")
    agentes = {a.stem for a in arquivos}
    tabela = {}
    if (raiz / ".claude" / "time" / "PROJETO.md").is_file():
        e, tabela = checar_projeto(raiz, agentes)
        erros += e
    for arq in arquivos:
        so_leitura = arq.stem in SO_LEITURA_KIT or tabela.get(arq.stem, {}).get("dono") == SO_LEITURA_DONO
        erros += checar_agente(arq, raiz, so_leitura)
    if (raiz / ".claude" / "time" / "LICOES.md").is_file():
        erros += checar_licoes(raiz, agentes)
    e, instalado = checar_manifesto(raiz, tabela)
    erros += e
    if kit is None and (raiz / "kit" / "time-de-agentes" / "VERSION").is_file():
        kit = raiz / "kit" / "time-de-agentes"
    if kit is not None:
        kit = validar_kit(kit)
        erros += checar_fonte(kit)
        if instalado and (instalado[1] != ler_selo(kit)[1] or instalado[0] != ler_versao(kit)):
            erros.append(f".claude/time/KIT_MANIFEST: instalação do kit {instalado[0]} desatualizada em relação à "
                         f"fonte {ler_versao(kit)} (reinstale o kit)")
        elif instalado:
            erros += checar_copias_contra_fonte(raiz, kit, tabela)
        for nome, p in sorted(tabela.items()):
            if p["origem"] == "projeto" and (kit / "agents" / f"{nome}.md").is_file():
                erros.append(f".claude/time/PROJETO.md §3: '{nome}' tem origem projeto e o nome de um agente do kit")
    return erros


def copias_esperadas(kit, nomes):
    """[(arquivo da fonte, caminho da cópia)] para os agentes dados, todos os comandos, o protocolo e a ferramenta."""
    kit = Path(kit)
    copias = [(kit / "agents" / f"{n}.md", f".claude/agents/{n}.md") for n in nomes]
    copias += [(c, f".claude/commands/{c.name}") for c in sorted((kit / "commands").glob("*.md"))]
    copias += [(kit / "time" / "PROTOCOLO.md", ".claude/time/PROTOCOLO.md"),
               (kit / "tools" / "conferir_time.py", ".claude/time/conferir_time.py")]
    return copias


def checar_copias_contra_fonte(raiz, kit, tabela):
    """Com a fonte presente, cada cópia e cada hash do manifesto precisam bater com a fonte."""
    erros = []
    raiz, kit = Path(raiz), Path(kit)
    arquivos = ler_manifesto(raiz)[2]
    nomes = [n for n, p in tabela.items() if p["origem"] == "kit" and (kit / "agents" / f"{n}.md").is_file()]
    for fonte, rel in copias_esperadas(kit, nomes):
        copia = raiz / rel
        if not copia.is_file():
            erros.append(f"{rel}: ausente (reinstale o kit)")
            continue
        h = sha256(fonte)
        if sha256(copia) != h:
            erros.append(f"{rel}: difere da fonte do kit (mude a fonte e reinstale; nunca regrave o manifesto)")
        if rel in arquivos and arquivos[rel] != h:
            erros.append(f".claude/time/KIT_MANIFEST: hash de {rel} não bate com a fonte do kit")
    return erros


# ---------------------------------------------------------------- blocos de pedido e relatório

def ler_bloco(texto, tipo):
    """Devolve (campos, erros) do último bloco ```tipo``` do texto, tolerante na forma e estrito no conteúdo."""
    texto = normalizar(texto)
    blocos = re.findall(rf"^( {{0,3}})```{tipo}[ \t]*\n(.*?)^ {{0,3}}```[ \t]*$", texto, re.S | re.M)
    if not blocos:
        return None, [f"bloco ```{tipo}``` ausente"]
    recuo, corpo = blocos[-1]
    campos, erros, atual = {}, [], None
    for n, linha in enumerate(corpo.split("\n"), 1):
        if recuo and linha.startswith(recuo):
            linha = linha[len(recuo):]
        if not linha.strip():
            continue
        m = re.match(r"^\*{0,2}([a-z_0-9]+)\*{0,2}:(.*)$", linha)
        if m:
            chave, valor = m.group(1), m.group(2).strip()
            if chave in campos:
                erros.append(f"linha {n}: campo '{chave}' repetido")
            if valor:
                campos[chave], atual = valor, None
            else:
                campos[chave], atual = [], chave
        elif re.match(r"^\s*[-*] ", linha) and atual is not None:
            item = re.sub(r"^\s*[-*] ", "", linha, count=1).strip()
            if not item:
                erros.append(f"linha {n}: item vazio em '{atual}'")
            campos[atual].append(item)
        elif linha.startswith("  ") and atual is not None and campos[atual]:
            campos[atual][-1] += " " + linha.strip()
        else:
            erros.append(f"linha {n}: fora do formato ('{linha.strip()[:40]}')")
    return campos, erros


def real(itens):
    return [i for i in itens if i and sem_acento(i).lower().rstrip(". ") not in VAZIO]


def checar_campos(campos, escalares, opcionais, listas, listas_opcionais):
    """Devolve (erros, estrutura_ok). estrutura_ok é falso quando falta campo obrigatório."""
    erros, ok = [], True
    conhecidos = set(escalares) | set(opcionais) | set(listas) | set(listas_opcionais)
    for c in sorted(set(campos) - conhecidos):
        erros.append(f"campo desconhecido '{c}'")
    for c in escalares:
        if not isinstance(campos.get(c), str):
            erros.append(f"campo '{c}' ausente ou vazio")
            ok = False
    for c in opcionais:
        if c in campos and not isinstance(campos[c], str):
            erros.append(f"campo '{c}' deve ter um valor na mesma linha")
            ok = False
    for c in listas:
        if not isinstance(campos.get(c), list) or not campos[c]:
            erros.append(f"lista '{c}' ausente ou vazia (use '- nenhum')")
            ok = False
    for c in listas_opcionais:
        if c in campos and (not isinstance(campos[c], list) or not campos[c]):
            erros.append(f"lista '{c}' vazia (use '- nenhum' ou retire o campo)")
            ok = False
    for c, v in campos.items():
        for x in (v if isinstance(v, list) else [v]):
            for marca in sorted(MARCADORES):
                if marca in x:
                    erros.append(f"campo '{c}' ainda tem o texto do modelo {marca}")
    return erros, ok


def checar_relatorio(texto, raiz=None, antes=None):
    campos, erros = ler_bloco(texto, "relatorio")
    if campos is None:
        return erros
    e, ok = checar_campos(campos, REL_ESCALARES, REL_OPCIONAIS, REL_LISTAS, REL_LISTAS_OPCIONAIS)
    erros += e
    if not ok:
        return erros
    agente, status, veredito = campos["agente"], campos["status"], campos["veredito"]
    st, vd = sem_acento(status), sem_acento(veredito)
    if not NOME.match(agente):
        erros.append(f"agente '{agente}' fora do padrão kebab-case")
    if not SHA.match(campos["commit"]):
        erros.append(f"commit '{campos['commit']}' não é um SHA (use git rev-parse HEAD)")
    if st not in STATUS:
        erros.append(f"status '{status}' inválido; use {sorted(STATUS)}")
    if vd not in VEREDITOS:
        erros.append(f"veredito '{veredito}' inválido; use {sorted(VEREDITOS)}")
    if st in ("bloqueado", "precisa_decisao") and not (real(campos["nao_conferido"]) or real(campos["perguntas_p1"])):
        erros.append(f"status '{status}' sem motivo em nao_conferido ou perguntas_p1")
    if agente == "dev" and not campos.get("area"):
        erros.append("relatório do dev precisa do campo 'area'")
    if agente != "dev" and "area" in campos:
        erros.append("campo 'area' só existe no relatório do dev")
    da_veredito = agente in VEREDITO_KIT
    if st == "concluido" and da_veredito and vd == "nao_se_aplica":
        erros.append(f"'{agente}' precisa dar veredito quando conclui")
    evid = real(campos["evidencias"])
    if agente == "revisor-dominio" and vd in ("aprovado", "aprovado_com_ressalvas") and not evid:
        erros.append("aprovação do revisor-dominio sem evidência")
    if da_veredito:
        for ev in evid:
            if not LOCALIZADOR.search(ev):
                erros.append(f"evidência sem localizador (URL, caminho:linha, página, tabela ou §): '{ev[:50]}'")
    regras = {}
    for item in real(campos.get("regras", [])):
        partes = item.split()
        if len(partes) < 2 or sem_acento(partes[1]) not in ESTADOS_REGRA:
            erros.append(f"regra '{item[:40]}' fora do formato 'ID ok|violada|nao_se_aplica'")
            continue
        if partes[0] in regras:
            erros.append(f"regra '{partes[0]}' respondida mais de uma vez")
        if regras.get(partes[0]) != "violada":
            regras[partes[0]] = sem_acento(partes[1])
    if "violada" in regras.values():
        if vd == "aprovado":
            erros.append("regra violada com veredito aprovado")
        elif vd == "nao_se_aplica" and st == "concluido":
            erros.append("regra violada com status concluido e veredito nao_se_aplica")
    if raiz is not None:
        erros += checar_relatorio_no_projeto(campos, agente, regras, raiz)
        r = git(raiz, "rev-parse", "--is-inside-work-tree")
        if r is not None and r.returncode == 0 and SHA.match(campos["commit"]):
            if git(raiz, "cat-file", "-e", campos["commit"] + "^{commit}").returncode != 0:
                erros.append(f"commit '{campos['commit']}' não existe no repositório")
        if antes is not None:
            erros += checar_mudancas(campos, raiz, antes)
    return erros


def checar_mudancas(campos, raiz, antes):
    """Arquivos que o git mostra como mudados desde `antes` precisam estar em `alterados`."""
    agora = git(raiz, "status", "--porcelain", "--untracked-files=all")
    if agora is None or agora.returncode != 0:
        return ["--antes precisa de um repositório git"]
    novos = caminhos_status(agora.stdout) - caminhos_status(antes)
    declarados = {caminho_declarado(i) for i in real(campos["alterados"])}
    return [f"'{c}' mudou durante o agente e não está em alterados" for c in sorted(novos) if c not in declarados]


def checar_relatorio_no_projeto(campos, agente, regras, raiz):
    projeto = ler_projeto(raiz)
    if projeto is None:
        return [f"PROJETO.md não encontrado em {raiz}/.claude/time"]
    tabela = papeis(projeto)
    if agente == "orquestrador":
        return []
    if agente not in tabela:
        return [f"agente '{agente}' não está instalado (PROJETO.md §3)"]
    erros = []
    area = campos.get("area")
    if agente == "dev":
        areas = areas_dev(projeto)
        if area not in areas:
            return [f"área '{area}' não existe na tabela de áreas do dev"]
        donos = padroes(areas[area]["dono"])
    else:
        donos = [] if tabela[agente]["dono"] == SO_LEITURA_DONO else padroes(tabela[agente]["dono"])
    for item in real(campos["alterados"]):
        caminho = caminho_declarado(item) or item
        if not any(casa_padrao(caminho, p) for p in donos):
            erros.append(f"'{caminho}' alterado fora dos arquivos de '{agente}'" + (f" (área {area})" if area else ""))
    for i in regras_exigidas(projeto, agente, area):
        if i not in regras:
            erros.append(f"regra '{i}' do PROJETO.md §4 sem resposta no campo regras")
    return erros


def checar_pedido(texto, raiz=None):
    campos, erros = ler_bloco(texto, "pedido")
    if campos is None:
        return erros
    agente = campos.get("agente") if isinstance(campos.get("agente"), str) else ""
    if agente == "revisor-dominio":
        for c in sorted(set(campos) - PED_REVISOR):
            erros.append(f"pedido ao revisor-dominio não pode levar '{c}' (independência, PROTOCOLO.md §6)")
        e, ok = checar_campos(campos, PED_ESCALARES, PED_OPCIONAIS, [], PED_LISTAS + PED_LISTAS_OPCIONAIS)
    else:
        e, ok = checar_campos(campos, PED_ESCALARES, PED_OPCIONAIS, PED_LISTAS, PED_LISTAS_OPCIONAIS)
    erros += e
    if not ok:
        return erros
    if not NOME.match(agente):
        erros.append(f"agente '{agente}' fora do padrão kebab-case")
    if sem_acento(campos["esforco"]) not in ESFORCOS:
        erros.append(f"esforco '{campos['esforco']}' inválido; use médio, alto ou extra")
    if agente == "dev" and not campos.get("area"):
        erros.append("pedido ao dev precisa do campo 'area'")
    if agente not in ("dev", "revisor-dominio") and "area" in campos:
        erros.append("campo 'area' só existe no pedido ao dev")
    so_leitura = agente in SO_LEITURA_KIT
    if raiz is not None and ler_projeto(raiz) is not None:
        so_leitura = so_leitura or papeis(ler_projeto(raiz)).get(agente, {}).get("dono") == SO_LEITURA_DONO
    if "retrato" in campos and not so_leitura:
        erros.append("campo 'retrato' só existe no pedido a papel só de leitura (PROTOCOLO.md §3.3)")
    if "retrato" in campos and raiz is not None and not Path(campos["retrato"]).is_dir():
        erros.append(f"retrato '{campos['retrato']}' não existe")
    if raiz is not None:
        projeto = ler_projeto(raiz)
        if projeto is None:
            return erros + [f"PROJETO.md não encontrado em {raiz}/.claude/time"]
        if agente not in papeis(projeto):
            erros.append(f"agente '{agente}' não está instalado (PROJETO.md §3)")
        if agente == "dev" and campos.get("area") not in areas_dev(projeto):
            erros.append(f"área '{campos.get('area')}' não existe na tabela de áreas do dev")
    return erros


# ---------------------------------------------------------------- instalar e selar

def instalar(dest, nomes, kit):
    """Instala ou atualiza o kit em dest. Valida tudo antes de escrever qualquer arquivo."""
    kit, dest = validar_kit(kit), Path(dest)
    if not dest.is_dir():
        raise ErroUso(f"pasta inexistente: {dest}")
    erros_fonte = checar_fonte(kit)
    if erros_fonte:
        raise ErroUso("fonte do kit sem selo válido: " + "; ".join(erros_fonte))
    disponiveis = sorted(p.stem for p in (kit / "agents").glob("*.md"))
    anterior = ler_manifesto(dest)
    if not nomes:
        projeto = ler_projeto(dest)
        if projeto is not None and papeis(projeto):
            nomes = [n for n, p in papeis(projeto).items() if p["origem"] == "kit"]
        elif anterior is not None:
            nomes = [Path(r).stem for r in anterior[2] if r.startswith(".claude/agents/")]
        else:
            nomes = disponiveis
    escolhidos = []
    for n in nomes:
        if not NOME.match(n or "") or n not in disponiveis:
            raise ErroUso(f"agente desconhecido no kit: '{n}'")
        if n not in escolhidos:
            escolhidos.append(n)
    copias = copias_esperadas(kit, escolhidos)
    novos = {rel for _, rel in copias}
    for pasta in (".claude", ".claude/agents", ".claude/commands", ".claude/time"):
        if (dest / pasta).exists() and not (dest / pasta).is_dir():
            raise ErroUso(f"{pasta} existe no destino e não é pasta")
    conhecidos = anterior[2] if anterior is not None else {}
    conflitos = [rel for fonte, rel in copias
                 if (dest / rel).is_file() and rel not in conhecidos and sha256(dest / rel) != sha256(fonte)]
    if conflitos:
        raise ErroUso("arquivos do projeto com nome de arquivo do kit (renomeie ou apague antes de instalar): "
                      + ", ".join(conflitos))
    editados = [rel for _, rel in copias
                if rel in conhecidos and (dest / rel).is_file() and sha256(dest / rel) != conhecidos[rel]]
    removidos, mantidos = [], []
    if anterior is not None:
        for rel, h in sorted(anterior[2].items()):
            arq = dest / rel
            if rel not in novos and arq.is_file():
                if sha256(arq) == h:
                    arq.unlink()
                    removidos.append(rel)
                else:
                    mantidos.append(rel)
    for pasta in (".claude/agents", ".claude/commands", ".claude/time"):
        (dest / pasta).mkdir(parents=True, exist_ok=True)
    for fonte, rel in copias:
        shutil.copyfile(fonte, dest / rel)
    criados = []
    for modelo, rel in (("PROJETO.modelo.md", ".claude/time/PROJETO.md"), ("LICOES.modelo.md", ".claude/time/LICOES.md")):
        if not (dest / rel).is_file():
            shutil.copyfile(kit / "time" / modelo, dest / rel)
            criados.append(rel)
    linhas = [f"versao {ler_versao(kit)}", f"conteudo {ler_selo(kit)[1]}"]
    linhas += [f"{sha256(dest / rel)}  {rel}" for rel in sorted(novos)]
    (dest / ".claude" / "time" / "KIT_MANIFEST").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"Kit {ler_versao(kit)} instalado em {dest} com {len(escolhidos)} agente(s).")
    if criados:
        print("Criados a partir dos modelos: " + ", ".join(criados))
    if removidos:
        print("Removidos porque saíram do kit ou da escolha: " + ", ".join(removidos))
    for rel in mantidos:
        print(f"aviso: {rel} saiu do kit ou da escolha mas foi editado à mão; não foi removido")
    for rel in editados:
        print(f"aviso: {rel} tinha sido editado à mão e foi sobrescrito pela fonte do kit")
    return 0


def versao_tupla(v):
    return tuple(int(x) for x in v.split(".")) if SEMVER.match(v or "") else None


def selo_na_base(raiz, rel, ref):
    r = git(raiz, "show", f"{ref}:{rel}/CONTEUDO")
    partes = r.stdout.split() if r is not None and r.returncode == 0 else []
    return partes[1] if len(partes) == 2 else None


def versao_na_base(kit, ref):
    """Devolve (raiz do repositório, caminho do kit no repositório, VERSION em ref ou None)."""
    kit = validar_kit(kit)
    r = git(kit, "rev-parse", "--show-toplevel")
    if r is None or r.returncode != 0:
        raise ErroUso("esta operação precisa de um repositório git")
    raiz = Path(r.stdout.strip())
    if git(raiz, "rev-parse", "--verify", "--quiet", ref + "^{commit}").returncode != 0:
        raise ErroUso(f"ref inexistente: {ref}")
    rel = kit.resolve().relative_to(raiz.resolve()).as_posix()
    antes = git(raiz, "show", f"{ref}:{rel}/VERSION")
    return raiz, rel, (antes.stdout.strip() if antes.returncode == 0 else None)


def comparar_base(kit, ref):
    """Se a fonte do kit mudou desde ref, a VERSION precisa ser maior que a de ref."""
    raiz, rel, v_antes = versao_na_base(kit, ref)
    if v_antes is None:
        print(f"A fonte do kit não existe em {ref}; nada a comparar.")
        return 0
    rastreado = git(raiz, "diff", "--quiet", ref, "--", rel).returncode != 0
    soltos = [c for c in git(raiz, "ls-files", "--others", "--exclude-standard", "--", rel).stdout.split("\n")
              if c and not temporario(c)]
    if not rastreado and not soltos:
        print(f"Fonte do kit igual a {ref}.")
        return 0
    v_agora = ler_versao(kit)
    if v_agora == v_antes:
        print(f"erro: a fonte do kit mudou desde {ref} e a VERSION continua {v_agora} (PROTOCOLO.md §10)")
        return 1
    if versao_tupla(v_agora) is None or versao_tupla(v_antes) is None or versao_tupla(v_agora) <= versao_tupla(v_antes):
        print(f"erro: a VERSION {v_agora} não é maior que a de {ref} ({v_antes})")
        return 1
    print(f"Fonte do kit mudou de {v_antes} para {v_agora}.")
    return 0


def selar(kit, base=None):
    """Grava o selo. Com base, aceita selar de novo uma versão que ainda não existe na base."""
    kit = validar_kit(kit)
    versao = ler_versao(kit)
    if not SEMVER.match(versao):
        raise ErroUso(f"{kit.name}/VERSION fora do formato N.N.N")
    publicada = True
    novo = conteudo_do_kit(kit)
    if base is not None:
        raiz_git, rel, v_base = versao_na_base(kit, base)
        publicada = v_base == versao
        h_base = selo_na_base(raiz_git, rel, base) if publicada else None
        if publicada and h_base is not None and h_base != novo:
            raise ErroUso(f"a versão {versao} já está publicada em {base} com outro conteúdo; suba a versão (PROTOCOLO.md §10)")
    v_selo, h_selo = ler_selo(kit)
    if h_selo == novo and v_selo == versao:
        print(f"Selo já atualizado: {versao}.")
        return 0
    if h_selo is not None and h_selo != novo and v_selo == versao and publicada:
        raise ErroUso(f"o conteúdo mudou e a VERSION continua {versao}; suba a versão (PROTOCOLO.md §10) antes de selar")
    (kit / "CONTEUDO").write_text(f"{versao} {novo}\n", encoding="utf-8")
    print(f"Selo gravado: {versao} {novo[:12]}.")
    return 0


# ---------------------------------------------------------------- entrada

def _imprimir(rotulo, erros, ok):
    for e in erros:
        print(f"{rotulo}{e}")
    if not erros:
        print(ok)
    return 1 if erros else 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    kit_proprio = Path(__file__).resolve().parent.parent
    try:
        if argv and argv[0] in ("relatorio", "pedido"):
            p = argparse.ArgumentParser(prog=f"conferir_time.py {argv[0]}")
            p.add_argument("arquivo")
            p.add_argument("--raiz", default=None)
            if argv[0] == "relatorio":
                p.add_argument("--antes", default=None)
            a = p.parse_args(argv[1:])
            texto = normalizar(sys.stdin.read()) if a.arquivo == "-" else ler_texto(a.arquivo)
            raiz = Path(a.raiz) if a.raiz else None
            if argv[0] == "relatorio":
                antes = getattr(a, "antes", None)
                if antes is not None and raiz is None:
                    raise ErroUso("--antes precisa de --raiz")
                texto_antes = ler_texto(antes) if antes is not None else None
                return _imprimir("relatório: ", checar_relatorio(texto, raiz, texto_antes), "Relatório OK.")
            return _imprimir("pedido: ", checar_pedido(texto, raiz), "Pedido OK.")
        if argv and argv[0] == "instalar":
            if len(argv) < 2:
                raise ErroUso("uso: conferir_time.py instalar DEST [agente ...]")
            return instalar(argv[1], argv[2:], kit_proprio)
        if argv and argv[0] == "selar":
            p = argparse.ArgumentParser(prog="conferir_time.py selar")
            p.add_argument("--base", default=None)
            return selar(kit_proprio, p.parse_args(argv[1:]).base)
        if argv and argv[0] == "comparar-base":
            if len(argv) != 2:
                raise ErroUso("uso: conferir_time.py comparar-base REF")
            return comparar_base(kit_proprio, argv[1])
        p = argparse.ArgumentParser(description="Confere a instalação do time de agentes.")
        p.add_argument("--raiz", default=None)
        p.add_argument("--kit", default=None)
        a = p.parse_args(argv)
        raiz = Path(a.raiz) if a.raiz else Path(__file__).resolve().parent.parent.parent
        erros = checar_instalacao(raiz, a.kit)
        m = ler_manifesto(raiz)
        n = len(list((raiz / ".claude" / "agents").glob("*.md")))
        return _imprimir("", erros, f"Time OK: kit {m[0] if m else '?'}, {n} agente(s).")
    except ErroUso as e:
        print(f"erro: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
