#!/usr/bin/env python3
"""Testes da ferramenta do kit time-de-agentes (verificador, instalador, selo, pedido e relatório).

Uso: python3 kit/time-de-agentes/tools/test_conferir_time.py  (sai com código 1 se algum caso falhar)

Casos marcados com "QA:" vieram do qa no passo T1. Os que mudaram de expectativa por decisão de especificação
trazem o motivo num comentário logo acima.
"""
import contextlib
import importlib.util
import io
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("conferir_time", KIT / "tools" / "conferir_time.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

falhas = []
total = 0


def esperar(caso, erros, trecho):
    global total
    total += 1
    if trecho is None:
        if erros:
            falhas.append(f"{caso}: esperado sem erro, veio {erros}")
    elif not any(trecho in e for e in erros):
        falhas.append(f"{caso}: esperado erro com '{trecho}', veio {erros}")


def calado(f, *a):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a)


# ---------------------------------------------------------------- montagem

def projeto_valido(agentes, origem="kit"):
    linhas = ["# P", "", "## 1. Domínio", "x", "", "## 2. Documentos do projeto", "",
              "| Papel do documento | Arquivo |", "|---|---|"]
    linhas += [f"| {d} | x |" for d in ct.DOCUMENTOS_PROJETO]
    linhas += ["", "## 3. Papéis instalados", "", "| Agente | Origem | Modelo | Dono de |", "|---|---|---|---|",
               "| orquestrador | sessão | o da sessão | x |"]
    for a in agentes:
        dono = ct.SO_LEITURA_DONO if a in ct.SO_LEITURA_KIT else ("por área (§4)" if a == "dev" else f"`{a}/`")
        linhas.append(f"| `{a}` | {origem} | padrão | {dono} |")
    linhas += ["", "## 4. Notas por papel", ""]
    for a in agentes:
        linhas += [f"### {a}", ""]
        if a == "dev":
            linhas += ["| Área | Modelo | Dono de |", "|---|---|---|", "| `nucleo` | padrão | `src/`, `tests/` |", "",
                       "1. `DEV-1` regra geral", "", "#### nucleo", "1. `DEV-NUCLEO-1` regra da área", ""]
        else:
            linhas += [f"1. `{a.upper()}-1` regra", ""]
    linhas += ["## 5. Verificações", "x", "", "## 6. Ambiente", "x", "", "## 7. Fonte do kit", "x", ""]
    return "\n".join(linhas)


def licoes_validas(agentes):
    linhas = ["# L", "", "## 1. Gerais", "x", "", "## 2. Do projeto", "x", "", "## 3. Placar", "",
              "| Agente | Chamadas | Aprovado de primeira | Defeitos pegos | Defeitos escapados | Tokens |",
              "|---|---|---|---|---|---|"]
    linhas += [f"| `{a}` | 0 | 0 | 0 | 0 | 0 |" for a in agentes]
    return "\n".join(linhas) + "\n"


def escrever_vinculo(proj, agentes):
    (proj / ".claude" / "time" / "PROJETO.md").write_text(projeto_valido(agentes), encoding="utf-8")
    (proj / ".claude" / "time" / "LICOES.md").write_text(licoes_validas(agentes), encoding="utf-8")


def instalar_sh(kit, raiz, *agentes, cwd=None):
    return subprocess.run(["bash", str(kit / "instalar.sh"), str(raiz), *agentes], capture_output=True, text=True, cwd=cwd)


PADRAO = ("arquiteto", "dev", "revisor-dominio")


def montar(tmp, agentes=PADRAO):
    """Copia o kit para tmp/kit, instala em tmp/proj e escreve PROJETO.md e LICOES.md válidos."""
    kit = tmp / "kit"
    shutil.copytree(KIT, kit, ignore=shutil.ignore_patterns("__pycache__"))
    proj = tmp / "proj"
    proj.mkdir()
    r = instalar_sh(kit, proj, *agentes)
    if r.returncode != 0:
        falhas.append(f"instalar.sh falhou na montagem: {r.stdout} {r.stderr}")
    escrever_vinculo(proj, agentes)
    return kit, proj


def subir_versao(kit):
    v = ct.ler_versao(kit).split(".")
    (kit / "VERSION").write_text(f"{v[0]}.{v[1]}.{int(v[2]) + 1}\n", encoding="utf-8")


def ressincronizar(kit, proj):
    """Depois de mudar a fonte: sobe a versão, sela e reinstala, como manda o PROTOCOLO.md §10."""
    subir_versao(kit)
    calado(ct.selar, kit)
    calado(ct.instalar, proj, [], kit)


def mudar_agente(kit, proj, nome, fn):
    arq = kit / "agents" / f"{nome}.md"
    arq.write_bytes(fn(arq.read_bytes()))
    ressincronizar(kit, proj)


def editar(arq, a, b):
    texto = arq.read_text(encoding="utf-8")
    if a not in texto:
        falhas.append(f"montagem: trecho '{a[:40]}' não achado em {arq.name}")
    arq.write_text(texto.replace(a, b, 1), encoding="utf-8")


# ---------------------------------------------------------------- coerência do próprio kit

esperar("fonte do kit selada", ct.checar_fonte(KIT), None)
protocolo = (KIT / "time" / "PROTOCOLO.md").read_text(encoding="utf-8")
blocos = re.findall(r"```(?:pedido|relatorio)\n(.*?)```", protocolo, re.S)
marcas = set(re.findall(r"<[^<>]+>", "".join(blocos)))
esperar("marcadores do código iguais aos do PROTOCOLO", [] if marcas == ct.MARCADORES else
        [f"no protocolo e não no código: {sorted(marcas - ct.MARCADORES)}; no código e não no protocolo: {sorted(ct.MARCADORES - marcas)}"], None)
tabela1 = {n: c for n, _, c in ct.linhas_tabela(ct.secao(protocolo, "## 1. Papéis"))}
so_leitura = {n for n, c in tabela1.items() if c[1] == "não"}
veredito = {n for n, c in tabela1.items() if c[2] == "sim"}
agentes_kit = {p.stem for p in (KIT / "agents").glob("*.md")}
esperar("papéis só de leitura iguais ao PROTOCOLO §1", [] if so_leitura == ct.SO_LEITURA_KIT else [f"{so_leitura}"], None)
esperar("papéis com veredito iguais ao PROTOCOLO §1", [] if veredito == ct.VEREDITO_KIT else [f"{veredito}"], None)
esperar("agentes do PROTOCOLO §1 iguais aos arquivos", [] if set(tabela1) == agentes_kit else [f"{set(tabela1) ^ agentes_kit}"], None)
licoes_modelo = (KIT / "time" / "LICOES.modelo.md").read_text(encoding="utf-8")
placar_modelo = {n for n, _, _ in ct.linhas_tabela(ct.secao(licoes_modelo, "## 3. Placar"))}
esperar("placar do modelo cobre todos os agentes", [] if agentes_kit <= placar_modelo else [f"{agentes_kit - placar_modelo}"], None)

# ---------------------------------------------------------------- instalação inteira e ciclo de atualização

with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    proj = tmp / "novo"
    proj.mkdir()
    r = instalar_sh(KIT, proj)
    esperar("instalar.sh sem lista num projeto novo", [] if r.returncode == 0 else [r.stdout + r.stderr], None)
    esperar("modelo recém-instalado", ct.checar_instalacao(proj, KIT), "<preencher")
    todos = sorted(agentes_kit)
    escrever_vinculo(proj, todos)
    esperar("kit inteiro preenchido", ct.checar_instalacao(proj, KIT), None)
    antes = (proj / ".claude" / "time" / "PROJETO.md").read_text(encoding="utf-8")
    instalar_sh(KIT, proj)
    esperar("reinstalar não sobrescreve o PROJETO.md",
            [] if (proj / ".claude" / "time" / "PROJETO.md").read_text(encoding="utf-8") == antes else ["sobrescreveu"], None)
    r = instalar_sh(KIT, proj, "nao-existe")
    esperar("instalar.sh recusa agente desconhecido", ["aceitou"] if r.returncode == 0 else [], None)

casos = {}


def caso(nome):
    def reg(f):
        casos[nome] = f
        return f
    return reg


@caso("subconjunto válido")
def _(kit, proj):
    return ct.checar_instalacao(proj, kit), None


@caso("reinstalar sem lista mantém os papéis do PROJETO.md")
def _(kit, proj):
    instalar_sh(kit, proj)
    n = len(list((proj / ".claude" / "agents").glob("*.md")))
    return ct.checar_instalacao(proj, kit) + ([] if n == 3 else [f"{n} agentes"]), None


@caso("arquivo que saiu do kit é removido")
def _(kit, proj):
    (kit / "commands" / "revisar.md").unlink()
    ressincronizar(kit, proj)
    resto = (proj / ".claude" / "commands" / "revisar.md").exists()
    return ct.checar_instalacao(proj, kit) + (["revisar.md ficou"] if resto else []), None


@caso("arquivo editado que saiu do kit fica e é denunciado")
def _(kit, proj):
    editar(proj / ".claude" / "commands" / "revisar.md", "Revise", "Revise com cuidado")
    (kit / "commands" / "revisar.md").unlink()
    ressincronizar(kit, proj)
    return ct.checar_instalacao(proj, kit), "prefixo 'projeto-'"


@caso("instalar recusa fonte sem selo")
def _(kit, proj):
    editar(kit / "agents" / "dev.md", "Você é o **dev**", "Você é o **dev novo**")
    try:
        calado(ct.instalar, proj, [], kit)
        return ["instalou com a fonte sem selo"], None
    except ct.ErroUso as e:
        return [str(e)], "sem selo válido"


@caso("selar recusa conteúdo novo com a mesma versão")
def _(kit, proj):
    editar(kit / "agents" / "dev.md", "Você é o **dev**", "Você é o **dev novo**")
    try:
        calado(ct.selar, kit)
        return ["selou sem subir a versão"], None
    except ct.ErroUso as e:
        return [str(e)], "suba a versão"


@caso("selar aceita depois de subir a versão")
def _(kit, proj):
    editar(kit / "agents" / "dev.md", "Você é o **dev**", "Você é o **dev novo**")
    subir_versao(kit)
    calado(ct.selar, kit)
    return ct.checar_fonte(kit), None


@caso("agente alterado na cópia")
def _(kit, proj):
    editar(proj / ".claude" / "agents" / "dev.md", "Você é o **dev**", "Você é o **dev mexido**")
    return ct.checar_instalacao(proj, kit), "difere do manifesto"


@caso("agente alterado na cópia sem a fonte do kit à mão")
def _(kit, proj):
    editar(proj / ".claude" / "agents" / "dev.md", "Você é o **dev**", "Você é o **dev mexido**")
    return ct.checar_instalacao(proj, None), "difere do manifesto"


@caso("protocolo alterado na cópia")
def _(kit, proj):
    (proj / ".claude" / "time" / "PROTOCOLO.md").write_text("mudado", encoding="utf-8")
    return ct.checar_instalacao(proj, None), "PROTOCOLO.md: difere do manifesto"


@caso("fonte mudou sem selar")
def _(kit, proj):
    editar(kit / "time" / "PROTOCOLO.md", "# Protocolo", "# Protocolo novo")
    return ct.checar_instalacao(proj, kit), "conteúdo mudou desde o selo"


@caso("versão divergente do selo")
def _(kit, proj):
    (kit / "VERSION").write_text("9.9.9\n", encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "difere da versão do selo"


@caso("instalação desatualizada em relação à fonte")
def _(kit, proj):
    editar(kit / "time" / "PROTOCOLO.md", "# Protocolo", "# Protocolo novo")
    subir_versao(kit)
    calado(ct.selar, kit)
    return ct.checar_instalacao(proj, kit), "desatualizada"


@caso("manifesto com versão fora do formato")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "KIT_MANIFEST", "versao ", "versao v")
    return ct.checar_instalacao(proj, None), "KIT_MANIFEST: versão ausente ou fora"


# QA: o caso "KIT_VERSION com CRLF" virou manifesto com CRLF, porque o KIT_VERSION foi trocado pelo KIT_MANIFEST.
@caso("QA: KIT_MANIFEST com CRLF")
def _(kit, proj):
    arq = proj / ".claude" / "time" / "KIT_MANIFEST"
    arq.write_bytes(arq.read_bytes().replace(b"\n", b"\r\n"))
    return ct.checar_instalacao(proj, kit), None


@caso("comando do kit ausente")
def _(kit, proj):
    (proj / ".claude" / "commands" / "continuar.md").unlink()
    return ct.checar_instalacao(proj, kit), "continuar.md: ausente"


# QA: o caso pedia tolerar qualquer comando extra. A revisão do arquiteto (A3) mostrou que um comando retirado
# do kit continuaria ativo. Comando extra sem o prefixo projeto- passou a ser barrado.
@caso("QA: comando extra sem prefixo é barrado")
def _(kit, proj):
    (proj / ".claude" / "commands" / "extra.md").write_text("x", encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "prefixo 'projeto-'"


@caso("QA: comando do projeto com prefixo é tolerado")
def _(kit, proj):
    (proj / ".claude" / "commands" / "projeto-extra.md").write_text("x", encoding="utf-8")
    return ct.checar_instalacao(proj, kit), None


# QA: com o manifesto, comando novo na fonte aparece como instalação desatualizada.
@caso("QA: comando novo na fonte e não instalado")
def _(kit, proj):
    (kit / "commands" / "novo.md").write_text("x", encoding="utf-8")
    subir_versao(kit)
    calado(ct.selar, kit)
    return ct.checar_instalacao(proj, kit), "desatualizada"


# ---- formato dos agentes (a fonte muda, é selada e reinstalada; o erro vem do formato)

@caso("revisor com Write")
def _(kit, proj):
    mudar_agente(kit, proj, "revisor-dominio", lambda b: b.replace(b"tools: Read,", b"tools: Write, Read,", 1))
    return ct.checar_instalacao(proj, kit), "só de leitura"


@caso("revisor com MultiEdit")
def _(kit, proj):
    mudar_agente(kit, proj, "revisor-dominio", lambda b: b.replace(b"tools: Read,", b"tools: MultiEdit, Read,", 1))
    return ct.checar_instalacao(proj, kit), "só de leitura"


@caso("modelo inválido no agente")
def _(kit, proj):
    mudar_agente(kit, proj, "dev", lambda b: b.replace(b"model: sonnet", b"model: gpt", 1))
    return ct.checar_instalacao(proj, kit), "inválido"


@caso("QA: agente com BOM é recusado")
def _(kit, proj):
    mudar_agente(kit, proj, "dev", lambda b: b"\xef\xbb\xbf" + b)
    return ct.checar_instalacao(proj, kit), "frontmatter"


@caso("QA: tools em lista YAML é recusado")
def _(kit, proj):
    mudar_agente(kit, proj, "dev", lambda b: re.sub(rb"tools:[^\n]*", b"tools:\n  - Read\n  - Bash", b, count=1))
    return ct.checar_instalacao(proj, kit), "tools"


@caso("QA: ferramenta desconhecida")
def _(kit, proj):
    mudar_agente(kit, proj, "dev", lambda b: b.replace(b"tools: ", b"tools: Foo, ", 1))
    return ct.checar_instalacao(proj, kit), "ferramenta desconhecida 'Foo'"


@caso("QA: model com maiúscula")
def _(kit, proj):
    mudar_agente(kit, proj, "dev", lambda b: b.replace(b"model: sonnet", b"model: Sonnet", 1))
    return ct.checar_instalacao(proj, kit), "inválido"


@caso("QA: frontmatter com espaço depois do ---")
def _(kit, proj):
    mudar_agente(kit, proj, "dev", lambda b: b.replace(b"---\n", b"--- \n", 1))
    return ct.checar_instalacao(proj, kit), "frontmatter"


@caso("QA: seções do agente citadas no meio da frase não valem")
def _(kit, proj):
    mudar_agente(kit, proj, "dev", lambda b: (
        b"---\nname: dev\ndescription: x\ntools: Read\nmodel: sonnet\n---\n"
        b"Cita ## Leia antes de agir ## Limites ## Resposta ao orquestrador, commit, push, PR nem merge, relatorio.\n"))
    return ct.checar_instalacao(proj, kit), "seção '## Leia antes de agir' ausente"


@caso("proibição fora da seção Limites")
def _(kit, proj):
    mudar_agente(kit, proj, "dev", lambda b: b.replace(b"commit, push, PR nem merge", b"commit ou push", 1) + b"\nNada de commit, push, PR nem merge.\n")
    return ct.checar_instalacao(proj, kit), "na seção Limites"


@caso("QA: tools só com vírgulas")
def _(kit, proj):
    mudar_agente(kit, proj, "dev", lambda b: re.sub(rb"tools:[^\n]*", b"tools: ,,", b, count=1))
    return ct.checar_instalacao(proj, kit), "tools"


@caso("QA: ferramenta MCP em agente")
def _(kit, proj):
    mudar_agente(kit, proj, "dev", lambda b: b.replace(b"tools: ", b"tools: mcp__memory__memory_read, ", 1))
    return ct.checar_instalacao(proj, kit), None


@caso("ferramenta com padrão de permissão")
def _(kit, proj):
    mudar_agente(kit, proj, "dev", lambda b: b.replace(b"Bash", b"Bash(git:*)", 1))
    return ct.checar_instalacao(proj, kit), None


@caso("QA: name e model entre aspas")
def _(kit, proj):
    mudar_agente(kit, proj, "dev", lambda b: b.replace(b"name: dev", b'name: "dev"', 1).replace(b"model: sonnet", b'model: "sonnet"', 1))
    return ct.checar_instalacao(proj, kit), None


# ---- agentes próprios do projeto

@caso("QA: agente novo sem frontmatter e fora do PROJETO")
def _(kit, proj):
    (proj / ".claude" / "agents" / "zz.md").write_text("sem frontmatter", encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "frontmatter ausente"


@caso("QA: nome de agente com maiúscula")
def _(kit, proj):
    texto = (proj / ".claude" / "agents" / "dev.md").read_text(encoding="utf-8").replace("name: dev", "name: Zz", 1)
    (proj / ".claude" / "agents" / "Zz.md").write_text(texto, encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "kebab-case"


def _agente_proprio(proj, nome, dono, tools="Read, Edit"):
    base = (proj / ".claude" / "agents" / "dev.md").read_text(encoding="utf-8")
    base = re.sub(r"name: dev", f"name: {nome}", base, count=1)
    base = re.sub(r"tools:[^\n]*", f"tools: {tools}", base, count=1)
    (proj / ".claude" / "agents" / f"{nome}.md").write_text(base, encoding="utf-8")
    arq = proj / ".claude" / "time" / "PROJETO.md"
    editar(arq, "| `dev` | kit | padrão | por área (§4) |", f"| `dev` | kit | padrão | por área (§4) |\n| `{nome}` | projeto | padrão | {dono} |")
    editar(arq, "## 5. Verificações", f"### {nome}\n1. `{nome.upper()}-1` x\n\n## 5. Verificações")
    editar(proj / ".claude" / "time" / "LICOES.md", "| `dev` |", f"| `{nome}` | 0 | 0 | 0 | 0 | 0 |\n| `dev` |")


@caso("agente próprio do projeto")
def _(kit, proj):
    _agente_proprio(proj, "dev-extra", "`extra/`")
    return ct.checar_instalacao(proj, kit), None


@caso("agente próprio só de leitura com Edit")
def _(kit, proj):
    _agente_proprio(proj, "revisor-texto", ct.SO_LEITURA_DONO)
    return ct.checar_instalacao(proj, kit), "só de leitura"


@caso("agente do projeto com nome do kit")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "| `dev` | kit |", "| `dev` | projeto |")
    return ct.checar_instalacao(proj, kit), "declarado como origem projeto, mas veio do kit"


@caso("agente fora do manifesto e não declarado")
def _(kit, proj):
    shutil.copyfile(proj / ".claude" / "agents" / "dev.md", proj / ".claude" / "agents" / "dev2.md")
    return ct.checar_instalacao(proj, kit), "fora do manifesto e não declarado"


# ---- PROJETO.md e LICOES.md

@caso("agente sem seção no PROJETO")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "### dev\n", "### outro\n")
    return ct.checar_instalacao(proj, kit), "falta a seção '### dev'"


@caso("QA: '### developer' não vale como '### dev'")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "### dev\n", "### developer\n")
    return ct.checar_instalacao(proj, kit), "falta a seção '### dev'"


@caso("QA: '### dev' dentro de bloco de código não conta")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "### dev\n", "```\n### dev\n```\n")
    return ct.checar_instalacao(proj, kit), "falta a seção '### dev'"


@caso("agente fora da tabela de papéis")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "| `dev` | kit | padrão | por área (§4) |\n", "")
    return ct.checar_instalacao(proj, kit), "fora da tabela de papéis"


@caso("tabela cita agente sem arquivo")
def _(kit, proj):
    (proj / ".claude" / "agents" / "dev.md").unlink()
    return ct.checar_instalacao(proj, kit), "não tem arquivo"


@caso("QA: origem 'Kit' maiúscula é recusada")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "| `dev` | kit |", "| `dev` | Kit |")
    return ct.checar_instalacao(proj, kit), "deve ser kit ou projeto"


@caso("modelo inválido no §3")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "| `dev` | kit | padrão |", "| `dev` | kit | gpt |")
    return ct.checar_instalacao(proj, kit), "modelo de 'dev' inválido"


@caso("área do dev sem dono")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "| `nucleo` | padrão | `src/`, `tests/` |", "| `nucleo` | padrão | x |")
    return ct.checar_instalacao(proj, kit), "precisa de caminhos"


@caso("dev sem tabela de áreas")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "| `nucleo` | padrão | `src/`, `tests/` |\n", "")
    return ct.checar_instalacao(proj, kit), "tabela de áreas"


@caso("ID de regra repetido")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "`DEV-NUCLEO-1`", "`DEV-1`")
    return ct.checar_instalacao(proj, kit), "ID de regra repetido"


@caso("falta a linha Registro de referências")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "| Registro de referências | x |\n", "")
    return ct.checar_instalacao(proj, kit), "falta a linha 'Registro de referências'"


@caso("arquiteto com dono de arquivo")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", f"| `arquiteto` | kit | padrão | {ct.SO_LEITURA_DONO} |", "| `arquiteto` | kit | padrão | `docs/` |")
    return ct.checar_instalacao(proj, kit), "é só de leitura"


@caso("dono sem caminho entre crases")
def _(kit, proj):
    _agente_proprio(proj, "dev-extra", "a pasta extra")
    return ct.checar_instalacao(proj, kit), "precisa de caminhos entre crases"


@caso("QA: <preencher no PROJETO.md")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "## 1. Domínio\nx", "## 1. Domínio\n<preencher: domínio>")
    return ct.checar_instalacao(proj, kit), "<preencher"


@caso("QA: PROJETO.md e LICOES.md com CRLF")
def _(kit, proj):
    for n in ("PROJETO.md", "LICOES.md"):
        arq = proj / ".claude" / "time" / n
        arq.write_bytes(arq.read_bytes().replace(b"\n", b"\r\n"))
    return ct.checar_instalacao(proj, kit), None


@caso("LICOES sem placar")
def _(kit, proj):
    (proj / ".claude" / "time" / "LICOES.md").write_text("# L\n\n## 1. Gerais\n\n## 2. Do projeto\n", encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "## 3. Placar"


@caso("agente fora do placar")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "LICOES.md", "| `dev` | 0 | 0 | 0 | 0 | 0 |\n", "")
    return ct.checar_instalacao(proj, kit), "fora do placar"


# ---- instalador (QA)

@caso("QA: caminho do projeto com espaço")
def _(kit, proj):
    alvo = kit.parent / "meu projeto com espaço"
    alvo.mkdir()
    instalar_sh(kit, alvo, *PADRAO)
    escrever_vinculo(alvo, PADRAO)
    return ct.checar_instalacao(alvo, kit), None


@caso("QA: instalar duas vezes seguidas não muda nada")
def _(kit, proj):
    def foto():
        return sorted((str(f.relative_to(proj)), f.read_bytes()) for f in proj.rglob("*") if f.is_file())
    antes = foto()
    instalar_sh(kit, proj, *PADRAO)
    return ([] if foto() == antes else ["reinstalar mudou arquivos"]), None


@caso("QA: reinstalar preserva LICOES.md editado")
def _(kit, proj):
    arq = proj / ".claude" / "time" / "LICOES.md"
    arq.write_text(arq.read_text(encoding="utf-8") + "\nminha lição\n", encoding="utf-8")
    instalar_sh(kit, proj, "dev")
    return ([] if "minha lição" in arq.read_text(encoding="utf-8") else ["LICOES.md sobrescrito"]), None


@caso("QA: instalar.sh recusa nome com caminho ou vazio e não cria nada")
def _(kit, proj):
    alvo = kit.parent / "limpo"
    alvo.mkdir()
    erros = []
    for args in (["../x"], ["dev", "nao-existe"], [""], ["dev/../dev"]):
        if instalar_sh(kit, alvo, *args).returncode == 0:
            erros.append(f"instalar.sh aceitou {args}")
    if (alvo / ".claude").exists():
        erros.append("instalação parcial: .claude criado apesar do erro")
    return erros, None


@caso("QA: raiz relativa no instalar.sh")
def _(kit, proj):
    alvo = kit.parent / "rel"
    alvo.mkdir()
    r = instalar_sh(kit, ".", "dev", cwd=alvo)
    return ([] if r.returncode == 0 and (alvo / ".claude" / "agents" / "dev.md").is_file() else [r.stdout + r.stderr]), None


@caso("instalar.sh com agente repetido instala uma vez")
def _(kit, proj):
    r = instalar_sh(kit, proj, "dev", "dev", "arquiteto", "revisor-dominio")
    return ([] if "3 agente(s)" in r.stdout else [r.stdout]), None


# ---- linha de comando (QA)

def _cli(args, entrada=None):
    return subprocess.run([sys.executable, str(KIT / "tools" / "conferir_time.py"), *args],
                          capture_output=True, text=True, input=entrada)


def _linhas_cli(r):
    return [] if r.returncode == 0 else (r.stdout.splitlines() or ["(sem saída)"]) + (["Traceback"] if "Traceback" in r.stderr else [])


@caso("QA: --kit inexistente sem traceback")
def _(kit, proj):
    r = _cli(["--raiz", str(proj), "--kit", str(kit.parent / "nada")])
    return ([] if "Traceback" not in r.stderr and r.returncode == 2 else [r.stderr or r.stdout]), None


@caso("QA: --raiz inexistente sai com erro")
def _(kit, proj):
    r = _cli(["--raiz", str(kit.parent / "nada")])
    return ([] if r.returncode != 0 and "Traceback" not in r.stderr else [r.stderr]), None


@caso("QA: relatório com arquivo inexistente sem traceback")
def _(kit, proj):
    r = _cli(["relatorio", str(kit.parent / "nao-existe.md")])
    return ([] if "Traceback" not in r.stderr and r.returncode == 2 else [r.stderr]), None


@caso("relatório fora de UTF-8 sem traceback")
def _(kit, proj):
    arq = kit.parent / "latin1.md"
    arq.write_bytes("relatório çã".encode("latin-1"))
    r = _cli(["relatorio", str(arq)])
    return ([] if "Traceback" not in r.stderr and "UTF-8" in r.stdout else [r.stderr + r.stdout]), None


for nome, f in casos.items():
    with tempfile.TemporaryDirectory() as d:
        kit, proj = montar(Path(d))
        erros, trecho = f(kit, proj)
        esperar(nome, erros, trecho)

# ---------------------------------------------------------------- relatório

SHA = "0ceaa3d1b2c3d4e5f60718293a4b5c6d7e8f9012"
BASE = {
    "agente": "qa", "passo": "B5", "commit": SHA, "status": "concluido", "veredito": "aprovado",
    "alterados": ["tests/test_x.py"], "lidos": ["src/x.cpp"], "verificacoes": ["make test -> 15 testes OK"],
    "evidencias": ["src/x.cpp:12"], "nao_conferido": ["nenhum"], "perguntas_p1": ["nenhum"], "licoes": ["nenhum"],
}


def bloco(campos, extra="", tipo="relatorio"):
    linhas = ["Resumo.", "", f"```{tipo}"]
    for k, v in campos.items():
        if isinstance(v, list):
            linhas.append(f"{k}:")
            linhas += [f"- {i}" for i in v]
        else:
            linhas.append(f"{k}: {v}")
    if extra:
        linhas.append(extra)
    linhas.append("```")
    return "\n".join(linhas) + "\n"


def com(_base=None, **mud):
    c = dict(_base or BASE)
    c.update(mud)
    for k in [k for k, v in c.items() if v is None]:
        del c[k]
    return c


BASE_TXT = bloco(BASE)
REL_OK = BASE_TXT

relatorios = {
    "relatório válido": (BASE_TXT, None),
    "sem bloco": ("texto sem bloco\n", "ausente"),
    "status inválido": (bloco(com(status="feito")), "status 'feito'"),
    "veredito inválido": (bloco(com(veredito="ok")), "veredito 'ok'"),
    "lista vazia": (bloco(com(licoes=[])), "lista 'licoes'"),
    "campo ausente": (bloco(com(passo=None)), "campo 'passo'"),
    "commit ausente": (bloco(com(commit=None)), "campo 'commit'"),
    "commit inválido": (bloco(com(commit="HEAD")), "não é um SHA"),
    "campo desconhecido": (bloco(BASE, "nota: x"), "campo desconhecido 'nota'"),
    "campo antigo 'arquivos' é desconhecido": (bloco(com(arquivos=["a.py"])), "campo desconhecido 'arquivos'"),
    "texto do modelo": (bloco(com(passo="<ID do passo>")), "texto do modelo"),
    "bloqueado sem motivo": (bloco(com(status="bloqueado")), "sem motivo"),
    "bloqueado com motivo": (bloco(com(status="bloqueado", nao_conferido=["CI fora do ar"])), None),
    "qa sem veredito": (bloco(com(veredito="nao_se_aplica")), "precisa dar veredito"),
    "dev sem veredito": (bloco(com(agente="dev", area="nucleo", veredito="nao_se_aplica")), None),
    "dev sem área": (bloco(com(agente="dev", veredito="nao_se_aplica")), "campo 'area'"),
    "revisor aprova sem evidência": (bloco(com(agente="revisor-dominio", evidencias=["nenhum"])), "sem evidência"),
    "evidência do qa sem localizador": (bloco(com(evidencias=["olhei o código"])), "sem localizador"),
    "evidência com URL": (bloco(com(evidencias=["https://scielo.br/x"])), None),
    "evidência com página": (bloco(com(evidencias=["FAO-56 p. 47"])), None),
    "evidência do dev sem localizador é aceita": (bloco(com(agente="dev", area="nucleo", veredito="nao_se_aplica", evidencias=["olhei"])), None),
    "linha de continuação": (BASE_TXT.replace("- src/x.cpp:12", "- src/x.cpp:12\n  continua aqui"), None),
    "linha solta": (BASE_TXT.replace("alterados:", "texto solto\nalterados:"), "fora do formato"),
    "vale o último bloco": ("```relatorio\nlixo\n```\n" + BASE_TXT, None),
    "status com acento": (BASE_TXT.replace("status: concluido", "status: concluído"), None),
    "marcador asterisco": (BASE_TXT.replace("- tests/test_x.py", "* tests/test_x.py"), None),
    "chave em negrito": (BASE_TXT.replace("status:", "**status**:"), None),
    "regra violada com aprovado": (bloco(com(regras=["QA-1 violada"])), "regra violada"),
    "regra violada com reprovado": (bloco(com(regras=["QA-1 violada"], veredito="reprovado")), None),
    "regra fora do formato": (bloco(com(regras=["QA-1 talvez"])), "fora do formato"),
    "QA: status em maiúsculas": (bloco(com(status="CONCLUIDO")), "status 'CONCLUIDO'"),
    "QA: veredito com espaços ao redor": (BASE_TXT.replace("veredito: aprovado", "veredito:   aprovado   "), None),
    "QA: chave em maiúscula": (BASE_TXT.replace("passo:", "Passo:"), "fora do formato"),
    "QA: agente em maiúsculas": (bloco(com(agente="QA")), "kebab-case"),
    "QA: campo repetido": (BASE_TXT.replace("```\n", "passo: T2\n```\n"), "repetido"),
    "QA: item '-' sem espaço": (BASE_TXT.replace("- src/x.cpp:12", "-"), "fora do formato"),
    "QA: lista na mesma linha": (BASE_TXT.replace("licoes:\n- nenhum", "licoes: nenhum"), "lista 'licoes'"),
    "QA: escalar escrito como lista": (BASE_TXT.replace("status: concluido", "status:\n- concluido"), "campo 'status'"),
    "QA: item com tabulação": (BASE_TXT.replace("- src/x.cpp:12", "\t- src/x.cpp:12"), None),
    "QA: veredito com comentário": (BASE_TXT.replace("veredito: aprovado", "veredito: aprovado # ok"), "veredito 'aprovado # ok'"),
    "QA: 'Nenhum.' não serve de motivo": (bloco(com(status="bloqueado", nao_conferido=["Nenhum."])), "sem motivo"),
    "QA: bloqueado com pergunta ao usuário": (bloco(com(status="bloqueado", perguntas_p1=["Posso usar X? Recomendo sim."])), None),
    "QA: dois válidos e um inválido no fim": (BASE_TXT + "\n" + BASE_TXT + "\n```relatorio\nlixo\n```\n", "fora do formato"),
    "QA: bloco sem fechar": (BASE_TXT.rstrip("`\n"), "ausente"),
    "QA: arquiteto precisa_decisao com pergunta": (bloco(com(agente="arquiteto", status="precisa_decisao", veredito="reprovado", perguntas_p1=["Qual contrato?"])), None),
    "QA: seta e sinal de maior em texto": (bloco(com(verificacoes=["make -> 15 testes OK (tempo > 3s)"])), None),
    "QA: item vazio numa lista obrigatória": (bloco(com(licoes=[""])), "item vazio"),
    "QA: revisor aprova com evidência vazia": (bloco(com(agente="revisor-dominio", evidencias=[""])), "sem evidência"),
    # QA: o caso pedia veredito também com status não concluído. A especificação ficou com o código
    # (PROTOCOLO.md §4.7), porque quem não conclui pode não ter como julgar. O caso agora espera aceitação.
    "QA: qa precisa_decisao com nao_se_aplica": (bloco(com(status="precisa_decisao", veredito="nao_se_aplica", perguntas_p1=["Q?"])), None),
    "QA: comparação com < e > em verificação": (bloco(com(verificacoes=["erro < 1e-6 e tempo > 3s -> OK"])), None),
    "template C++ em verificação": (bloco(com(verificacoes=["std::vector<double> compila -> OK"])), None),
    "QA: bloco com espaços antes das crases": (BASE_TXT.replace("```relatorio", "  ```relatorio").replace("\n```\n", "\n  ```\n"), None),
}
for nome, (texto, trecho) in relatorios.items():
    esperar(nome, ct.checar_relatorio(texto), trecho)

# relatório e pedido conferidos contra o PROJETO.md

with tempfile.TemporaryDirectory() as d:
    kit, proj = montar(Path(d))
    DEV = com(agente="dev", area="nucleo", veredito="nao_se_aplica", alterados=["src/a.cpp"],
              regras=["DEV-1 ok", "DEV-NUCLEO-1 ok"])
    REV = com(agente="revisor-dominio", alterados=["nenhum"], regras=["REVISOR-DOMINIO-1 ok"])
    com_raiz = {
        "dev válido no projeto": (bloco(DEV), None),
        "dev alterou fora da área": (bloco(com(DEV, alterados=["docs/x.md"])), "fora dos arquivos de 'dev'"),
        "dev com área inexistente": (bloco(com(DEV, area="godot")), "área 'godot' não existe"),
        "dev sem responder regra da área": (bloco(com(DEV, regras=["DEV-1 ok"])), "regra 'DEV-NUCLEO-1'"),
        "dev sem campo regras": (bloco(com(DEV, regras=None)), "regra 'DEV-1'"),
        "revisor válido no projeto": (bloco(REV), None),
        "revisor alterou arquivo": (bloco(com(REV, alterados=["src/a.cpp"])), "fora dos arquivos de 'revisor-dominio'"),
        "agente não instalado": (bloco(com(agente="validador")), "não está instalado"),
        "orquestrador aceito": (bloco(com(agente="orquestrador", veredito="nao_se_aplica")), None),
        "caminho com ./ e comentário": (bloco(com(DEV, alterados=["./tests/t.py (novo)"])), None),
    }
    for nome, (texto, trecho) in com_raiz.items():
        esperar(nome, ct.checar_relatorio(texto, proj), trecho)

    PED = {"agente": "dev", "passo": "B5", "esforco": "alto", "area": "nucleo", "branch": "feat/b5", "base": "main",
           "entradas": ["docs/BASE_MODELOS.md"], "entregar": ["código e testes"], "criterio_de_pronto": ["make test verde"]}
    PREV = {"agente": "revisor-dominio", "passo": "B5", "esforco": "alto", "branch": "feat/b5", "base": "main",
            "fontes": ["FAO-1998-FAO56"]}
    pedidos = {
        "pedido válido ao dev": (bloco(PED, tipo="pedido"), None, False),
        "pedido com esforço acentuado": (bloco(com(PED, esforco="médio"), tipo="pedido"), None, False),
        "pedido com esforço inválido": (bloco(com(PED, esforco="baixo"), tipo="pedido"), "esforco 'baixo'", False),
        "pedido sem base": (bloco(com(PED, base=None), tipo="pedido"), "campo 'base'", False),
        "pedido ao dev sem área": (bloco(com(PED, area=None), tipo="pedido"), "campo 'area'", False),
        "pedido com texto do modelo": (bloco(com(PED, branch="<branch de trabalho>"), tipo="pedido"), "texto do modelo", False),
        "pedido válido ao revisor": (bloco(PREV, tipo="pedido"), None, False),
        "pedido ao revisor com entradas": (bloco(com(PREV, entradas=["raciocínio do autor"]), tipo="pedido"), "não pode levar 'entradas'", False),
        "pedido ao revisor com área": (bloco(com(PREV, area="nucleo"), tipo="pedido"), "não pode levar 'area'", False),
        "pedido sem bloco": ("nada", "ausente", False),
        "pedido no projeto com área inexistente": (bloco(com(PED, area="godot"), tipo="pedido"), "área 'godot'", True),
        "pedido no projeto a agente não instalado": (bloco(com(PED, agente="validador", area=None), tipo="pedido"), "não está instalado", True),
        "pedido válido no projeto": (bloco(PED, tipo="pedido"), None, True),
    }
    for nome, (texto, trecho, usa_raiz) in pedidos.items():
        esperar(nome, ct.checar_pedido(texto, proj if usa_raiz else None), trecho)

    arq = Path(d) / "r.md"
    arq.write_bytes(REL_OK.replace("\n", "\r\n").encode("utf-8"))
    esperar("QA: relatório com CRLF pelo CLI", _linhas_cli(_cli(["relatorio", str(arq)])), None)
    esperar("QA: relatório pela entrada padrão", _linhas_cli(_cli(["relatorio", "-"], entrada=REL_OK)), None)
    arq.write_bytes(b"\xef\xbb\xbf" + REL_OK.split("\n", 2)[2].encode("utf-8"))
    esperar("QA: relatório com BOM pelo CLI", _linhas_cli(_cli(["relatorio", str(arq)])), None)
    arq.write_text(bloco(DEV), encoding="utf-8")
    esperar("relatório com --raiz pela linha de comando", _linhas_cli(_cli(["relatorio", str(arq), "--raiz", str(proj)])), None)

# ---------------------------------------------------------------- comparar-base (precisa de git)

with tempfile.TemporaryDirectory() as d:
    repo = Path(d) / "repo"
    shutil.copytree(KIT, repo / "kit" / "time-de-agentes", ignore=shutil.ignore_patterns("__pycache__"))
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(git + ["add", "-A"], check=True)
    subprocess.run(git + ["commit", "-q", "-m", "base"], check=True)
    ferramenta = repo / "kit" / "time-de-agentes" / "tools" / "conferir_time.py"

    def comparar():
        return subprocess.run([sys.executable, str(ferramenta), "comparar-base", "HEAD"], capture_output=True, text=True)

    r = comparar()
    esperar("comparar-base sem mudança", [] if r.returncode == 0 else [r.stdout], None)
    editar(repo / "kit" / "time-de-agentes" / "agents" / "dev.md", "Você é o **dev**", "Você é o **dev novo**")
    r = comparar()
    esperar("comparar-base com mudança e mesma versão", [r.stdout] if r.returncode == 1 else ["passou"], "VERSION continua")
    subir_versao(repo / "kit" / "time-de-agentes")
    r = comparar()
    esperar("comparar-base com mudança e versão nova", [] if r.returncode == 0 else [r.stdout], None)

for f in falhas:
    print(f)
if falhas:
    print(f"{len(falhas)} de {total} caso(s) falharam.")
    sys.exit(1)
print(f"Testes do kit OK: {total} caso(s).")
