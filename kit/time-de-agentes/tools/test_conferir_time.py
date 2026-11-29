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


def copiar_kit_selado(destino):
    """Copia a fonte do kit. Se a fonte real estiver sem selo (edição em andamento), sela a cópia.

    O caso "fonte do kit selada" continua acusando a fonte real; os outros casos rodam mesmo assim.
    """
    shutil.copytree(KIT, destino, ignore=shutil.ignore_patterns("__pycache__"))
    if ct.checar_fonte(destino):
        (destino / "CONTEUDO").unlink(missing_ok=True)
        calado(ct.selar, destino)
    return destino


def montar(tmp, agentes=PADRAO):
    """Copia o kit para tmp/kit, instala em tmp/proj e escreve PROJETO.md e LICOES.md válidos."""
    kit = copiar_kit_selado(tmp / "kit")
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
secoes_comuns = {}
for arq in sorted((KIT / "agents").glob("*.md")):
    corpo = arq.read_text(encoding="utf-8")
    for titulo in ("## Leia antes de agir", "## Resposta ao orquestrador"):
        secoes_comuns.setdefault(titulo, set()).add(ct.secao(corpo, titulo).strip())
esperar("preâmbulo e resposta iguais em todos os agentes",
        [t for t, v in secoes_comuns.items() if len(v) != 1], None)
licoes_modelo = (KIT / "time" / "LICOES.modelo.md").read_text(encoding="utf-8")
placar_modelo = {n for n, _, _ in ct.linhas_tabela(ct.secao(licoes_modelo, "## 3. Placar"))}
esperar("placar do modelo cobre todos os agentes", [] if agentes_kit <= placar_modelo else [f"{agentes_kit - placar_modelo}"], None)

# ---------------------------------------------------------------- instalação inteira e ciclo de atualização

with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    kit_s = copiar_kit_selado(tmp / "kit")
    proj = tmp / "novo"
    proj.mkdir()
    r = instalar_sh(kit_s, proj)
    esperar("instalar.sh sem lista num projeto novo", [] if r.returncode == 0 else [r.stdout + r.stderr], None)
    esperar("modelo recém-instalado", ct.checar_instalacao(proj, kit_s), "<preencher")
    todos = sorted(agentes_kit)
    escrever_vinculo(proj, todos)
    esperar("kit inteiro preenchido", ct.checar_instalacao(proj, kit_s), None)
    antes = (proj / ".claude" / "time" / "PROJETO.md").read_text(encoding="utf-8")
    instalar_sh(kit_s, proj)
    esperar("reinstalar não sobrescreve o PROJETO.md",
            [] if (proj / ".claude" / "time" / "PROJETO.md").read_text(encoding="utf-8") == antes else ["sobrescreveu"], None)
    r = instalar_sh(kit_s, proj, "nao-existe")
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


@caso("cópia editada com hash regravado no manifesto é pega com a fonte presente")
def _(kit, proj):
    arq = proj / ".claude" / "time" / "PROTOCOLO.md"
    editar(arq, "# Protocolo", "# Protocolo mexido")
    m = proj / ".claude" / "time" / "KIT_MANIFEST"
    linhas = [f"{ct.sha256(arq)}  .claude/time/PROTOCOLO.md" if l.endswith(".claude/time/PROTOCOLO.md") else l
              for l in m.read_text(encoding="utf-8").split("\n")]
    m.write_text("\n".join(linhas), encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "difere da fonte do kit"


@caso("cópia com CRLF não conta como edição")
def _(kit, proj):
    arq = proj / ".claude" / "agents" / "dev.md"
    arq.write_bytes(arq.read_bytes().replace(b"\n", b"\r\n"))
    return ct.checar_instalacao(proj, kit), None


@caso("regra sem ID no PROJETO é erro")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "1. `ARQUITETO-1` regra", "1. regra sem ID")
    return ct.checar_instalacao(proj, kit), "regra sem ID válido"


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


@caso("origem projeto com nome de agente do kit e sem linha no manifesto")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "| `dev` | kit |", "| `dev` | projeto |")
    m = proj / ".claude" / "time" / "KIT_MANIFEST"
    m.write_text("\n".join(l for l in m.read_text(encoding="utf-8").split("\n") if "agents/dev.md" not in l), encoding="utf-8")
    editar(proj / ".claude" / "agents" / "dev.md", "Você é o **dev**", "Você é o **dev mexido**")
    return ct.checar_instalacao(proj, kit), "tem origem projeto e o nome de um agente do kit"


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


# ---- segunda rodada do QA (T1). Casos "BUG:" revelam defeito do verificador e ficam sem afrouxar.

def _cli_em(proj, args):
    return subprocess.run([sys.executable, str(proj / ".claude" / "time" / "conferir_time.py"), *args],
                          capture_output=True, text=True)


def _sem_linha_no_manifesto(proj, trecho):
    m = proj / ".claude" / "time" / "KIT_MANIFEST"
    linhas = [l for l in m.read_text(encoding="utf-8").split("\n") if trecho not in l]
    m.write_text("\n".join(linhas), encoding="utf-8")


# BUG: o manifesto só protege o que ele lista. Apagar a linha de um arquivo do kit esconde a edição (falso negativo grave).
@caso("QA2 BUG: PROTOCOLO editado e sem linha no manifesto")
def _(kit, proj):
    _sem_linha_no_manifesto(proj, "PROTOCOLO.md")
    (proj / ".claude" / "time" / "PROTOCOLO.md").write_text("mudado", encoding="utf-8")
    return ct.checar_instalacao(proj, None), "PROTOCOLO.md"


@caso("QA2 BUG: verificador editado e sem linha no manifesto")
def _(kit, proj):
    _sem_linha_no_manifesto(proj, "conferir_time.py")
    (proj / ".claude" / "time" / "conferir_time.py").write_text("import sys; sys.exit(0)\n", encoding="utf-8")
    return ct.checar_instalacao(proj, None), "conferir_time.py"


@caso("QA2 BUG: agente do kit editado e sem linha no manifesto")
def _(kit, proj):
    _sem_linha_no_manifesto(proj, "agents/dev.md")
    editar(proj / ".claude" / "agents" / "dev.md", "Você é o **dev**", "Você é o **dev mexido**")
    return ct.checar_instalacao(proj, None), "dev.md"


@caso("QA2: manifesto sem nenhuma linha de arquivo")
def _(kit, proj):
    m = proj / ".claude" / "time" / "KIT_MANIFEST"
    m.write_text("\n".join(l for l in m.read_text(encoding="utf-8").split("\n") if l.startswith(("versao", "conteudo"))) + "\n",
                 encoding="utf-8")
    return ct.checar_instalacao(proj, None), "fora do manifesto"


@caso("QA2: manifesto com selo inválido")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "KIT_MANIFEST", "conteudo ", "conteudo zz")
    return ct.checar_instalacao(proj, None), "selo de conteúdo"


# BUG: arquivos_do_kit exclui qualquer arquivo chamado VERSION ou CONTEUDO em qualquer pasta, não só os da raiz do kit.
@caso("QA2 BUG: arquivo chamado VERSION em subpasta entra no selo")
def _(kit, proj):
    arq = kit / "commands" / "VERSION"
    arq.write_text("a", encoding="utf-8")
    subir_versao(kit)
    calado(ct.selar, kit)
    arq.write_text("b", encoding="utf-8")
    return ct.checar_fonte(kit), "conteúdo mudou"


@caso("QA2: arquivo novo na fonte sem selar")
def _(kit, proj):
    (kit / "commands" / "novo.md").write_text("x", encoding="utf-8")
    return ct.checar_fonte(kit), "conteúdo mudou"


@caso("QA2: renomear arquivo da fonte muda o selo")
def _(kit, proj):
    (kit / "commands" / "revisar.md").rename(kit / "commands" / "revisar2.md")
    return ct.checar_fonte(kit), "conteúdo mudou"


@caso("QA2: selar duas vezes não muda o CONTEUDO")
def _(kit, proj):
    calado(ct.selar, kit)
    a = (kit / "CONTEUDO").read_bytes()
    calado(ct.selar, kit)
    return ([] if (kit / "CONTEUDO").read_bytes() == a else ["selo mudou"]), None


@caso("QA2: selar sem VERSION válida recusa")
def _(kit, proj):
    (kit / "VERSION").write_text("1.0\n", encoding="utf-8")
    try:
        calado(ct.selar, kit)
        return ["selou com VERSION inválida"], None
    except ct.ErroUso as e:
        return [str(e)], "fora do formato"


@caso("QA2: selo com campo extra é recusado")
def _(kit, proj):
    arq = kit / "CONTEUDO"
    arq.write_text(arq.read_text(encoding="utf-8").strip() + " lixo\n", encoding="utf-8")
    return ct.checar_fonte(kit), "selo ausente"


@caso("QA2: a cópia instalada recusa selar e não grava nada")
def _(kit, proj):
    r = _cli_em(proj, ["selar"])
    erros = [] if r.returncode == 2 and "Traceback" not in r.stderr else [r.stdout + r.stderr]
    if (proj / ".claude" / "CONTEUDO").exists():
        erros.append("gravou CONTEUDO em .claude/")
    return erros, None


@caso("QA2: a cópia instalada recusa instalar")
def _(kit, proj):
    alvo = kit.parent / "alvo"
    alvo.mkdir()
    r = _cli_em(proj, ["instalar", str(alvo)])
    erros = [] if r.returncode == 2 and "Traceback" not in r.stderr else [r.stdout + r.stderr]
    if (alvo / ".claude").exists():
        erros.append("instalou a partir da cópia")
    return erros, None


@caso("QA2: a cópia instalada recusa comparar-base sem traceback")
def _(kit, proj):
    r = _cli_em(proj, ["comparar-base", "HEAD"])
    return ([] if r.returncode == 2 and "Traceback" not in r.stderr else [r.stdout + r.stderr]), None


@caso("QA2: conferir_time.py instalado confere o projeto sem --raiz")
def _(kit, proj):
    r = _cli_em(proj, [])
    return ([] if r.returncode == 0 and "Time OK" in r.stdout else [r.stdout + r.stderr]), None


# BUG: se o destino tem um arquivo com o nome de um agente do kit e não há manifesto, o instalador sobrescreve sem avisar.
@caso("QA2 BUG: instalar não sobrescreve agente próprio sem manifesto")
def _(kit, proj):
    alvo = kit.parent / "alvo2"
    (alvo / ".claude" / "agents").mkdir(parents=True)
    (alvo / ".claude" / "agents" / "dev.md").write_text("meu dev\n", encoding="utf-8")
    r = instalar_sh(kit, alvo, "dev")
    mantido = (alvo / ".claude" / "agents" / "dev.md").read_text(encoding="utf-8") == "meu dev\n"
    return ([] if r.returncode != 0 or mantido else ["sobrescreveu o dev.md do projeto sem avisar"]), None


@caso("QA2: comando projeto- sobrevive à reinstalação")
def _(kit, proj):
    arq = proj / ".claude" / "commands" / "projeto-meu.md"
    arq.write_text("meu", encoding="utf-8")
    instalar_sh(kit, proj)
    return ([] if arq.is_file() and ct.checar_instalacao(proj, kit) == [] else ["perdeu o comando ou erro"]), None


@caso("QA2: agente editado que sai da escolha fica e é avisado")
def _(kit, proj):
    editar(proj / ".claude" / "agents" / "arquiteto.md", "Você é o **arquiteto**", "Você é o **arquiteto meu**")
    r = instalar_sh(kit, proj, "dev", "revisor-dominio")
    ficou = (proj / ".claude" / "agents" / "arquiteto.md").is_file()
    return ([] if ficou and "aviso" in r.stdout else [r.stdout + r.stderr]), None


@caso("QA2: agente não editado que sai da escolha é removido")
def _(kit, proj):
    instalar_sh(kit, proj, "dev", "revisor-dominio")
    return ([] if not (proj / ".claude" / "agents" / "arquiteto.md").exists() else ["ficou"]), None


@caso("QA2 BUG: .claude como arquivo no destino não gera traceback")
def _(kit, proj):
    alvo = kit.parent / "alvo3"
    alvo.mkdir()
    (alvo / ".claude").write_text("x", encoding="utf-8")
    r = instalar_sh(kit, alvo, "dev")
    return ([] if r.returncode != 0 and "Traceback" not in r.stderr else [r.stdout + r.stderr]), None


@caso("QA2: PROJETO com agente de origem projeto e arquivo próprio")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "| `dev` | kit |", "| `dev` | projeto |")
    return ct.checar_instalacao(proj, kit), "declarado como origem projeto, mas veio do kit"


@caso("QA2: ID de regra repetido entre dois agentes")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "1. `REVISOR-DOMINIO-1`", "1. `ARQUITETO-1`")
    return ct.checar_instalacao(proj, kit), "ID de regra repetido 'ARQUITETO-1'"


@caso("QA2: ID de regra dentro de bloco de código não é exigido")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "### arquiteto\n", "### arquiteto\n\n```\n1. `ARQUITETO-9` x\n```\n")
    pr = ct.ler_projeto(proj)
    return ([] if ct.regras_exigidas(pr, "arquiteto") == ["ARQUITETO-1"] else [str(ct.regras_exigidas(pr, "arquiteto"))]), None


@caso("QA2: regras com marcador de lista com hífen")
def _(kit, proj):
    editar(proj / ".claude" / "time" / "PROJETO.md", "1. `ARQUITETO-1` regra", "- `ARQUITETO-1` regra")
    pr = ct.ler_projeto(proj)
    return ([] if ct.regras_exigidas(pr, "arquiteto") == ["ARQUITETO-1"] else [str(ct.regras_exigidas(pr, "arquiteto"))]), None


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
relatorios.update({
    # BUG: regras vira dicionário e a última resposta ao mesmo ID vence. "violada" seguida de "ok" some (falso negativo grave).
    "QA2 BUG: ID respondido violada e depois ok": (bloco(com(regras=["QA-1 violada", "QA-1 ok"])), "regra violada"),
    "QA2: ID respondido ok e depois violada": (bloco(com(regras=["QA-1 ok", "QA-1 violada"])), "regra violada"),
    # BUG: PROTOCOLO §4.5 diz que regra violada impede veredito aprovado, sem condicionar ao status.
    "QA2 BUG: regra violada com aprovado e status precisa_decisao": (bloco(com(regras=["QA-1 violada"], status="precisa_decisao", perguntas_p1=["Q? Sim."])), "regra violada"),
    "QA2 BUG: regra violada com aprovado e status bloqueado": (bloco(com(regras=["QA-1 violada"], status="bloqueado", nao_conferido=["CI fora"])), "regra violada"),
    "QA2: regra violada com aprovado_com_ressalvas": (bloco(com(regras=["QA-1 violada"], veredito="aprovado_com_ressalvas")), None),
    "QA2: regra com estado em maiúsculas": (bloco(com(regras=["QA-1 OK"])), "fora do formato"),
    "QA2: regra com justificativa depois do estado": (bloco(com(regras=["QA-3 nao_se_aplica núcleo não mudou"])), None),
    "QA2: regra com acento no estado": (bloco(com(regras=["QA-3 não_se_aplica"])), None),
    # BUG: PROTOCOLO §4.3 e §3.1 dizem que area só existe para o dev. O código aceita em qualquer agente.
    "QA2 BUG: relatório do qa com area": (bloco(com(area="nucleo")), "area"),
    "QA2 BUG: relatório do revisor com area": (bloco(com(agente="revisor-dominio", area="nucleo")), "area"),
    "QA2: commit com 7 dígitos": (bloco(com(commit="1234567")), None),
    "QA2: commit com maiúsculas": (bloco(com(commit="ABCDEF1234")), "não é um SHA"),
    "QA2: commit com 6 caracteres": (bloco(com(commit="abcdef")), "não é um SHA"),
    "QA2: commit com 41 caracteres": (bloco(com(commit="a" * 41)), "não é um SHA"),
    "QA2: evidência só com a palavra tabela passa": (bloco(com(evidencias=["ver tabela"])), None),
    "QA2: evidência com §": (bloco(com(evidencias=["PROTOCOLO.md §4.7"])), None),
    "QA2: evidência sem localizador entre duas boas": (bloco(com(evidencias=["a.py:3", "olhei", "b.py:4"])), "sem localizador"),
    "QA2: arquiteto com evidência sem localizador": (bloco(com(agente="arquiteto", evidencias=["parece certo"])), "sem localizador"),
    "QA2: auditor sem veredito não cobra localizador": (bloco(com(agente="auditor-processo", veredito="nao_se_aplica", evidencias=["parece"])), None),
    "QA2: revisor reprovando sem evidência": (bloco(com(agente="revisor-dominio", veredito="reprovado", evidencias=["nenhum"])), None),
    "QA2: revisor com ressalvas sem evidência": (bloco(com(agente="revisor-dominio", veredito="aprovado_com_ressalvas", evidencias=["nenhum"])), "sem evidência"),
    "QA2: nenhum com ponto e acento em lista": (bloco(com(licoes=["Nenhuma."])), None),
    "QA2: nenhum misturado com item real": (bloco(com(nao_conferido=["nenhum", "CI"])), None),
    "QA2: pedido dentro de relatório não conta": (bloco(BASE, tipo="pedido"), "ausente"),
    "QA2: quatro crases não abrem bloco": (BASE_TXT.replace("```", "````"), "ausente"),
    "QA2: fecha com crases e texto": (BASE_TXT.replace("\n```\n", "\n``` fim\n"), "ausente"),
    "QA2: chave com hífen é fora do formato": (BASE_TXT.replace("passo:", "passo-x:"), "fora do formato"),
    "QA2: valor escalar em duas linhas é recusado": (BASE_TXT.replace("passo: B5", "passo: B5\n  continua"), "fora do formato"),
    "QA2: bloco só com a abertura": ("```relatorio\n", "ausente"),
    "QA2: bloco vazio": ("```relatorio\n```\n", "campo 'agente'"),
    "QA2: modelo parcial no commit": (bloco(com(commit="<SHA do HEAD lido>")), "texto do modelo"),
    "QA2: modelo da regra": (bloco(com(regras=["<ID da regra do PROJETO.md §4> ok"])), "texto do modelo"),
    "QA2: bloqueado com perguntas 'nenhum' e conferido 'nenhum'": (bloco(com(status="bloqueado")), "sem motivo"),
    "QA2: precisa_decisao com pergunta real": (bloco(com(status="precisa_decisao", perguntas_p1=["Usar A? Recomendo A."])), None),
    "QA2: dev com veredito reprovado e área": (bloco(com(agente="dev", area="nucleo", veredito="reprovado")), None),
    "QA2: auditor-processo alterando arquivo sem projeto": (bloco(com(agente="auditor-processo", veredito="nao_se_aplica", alterados=["x.md"])), None),
})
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
    com_raiz.update({
        # BUG: casa_padrao aceita ".." no caminho: "src/../docs/x.md" começa com "src/" mas é docs/x.md (falso negativo grave).
        "QA2 BUG: dev alterou docs/x.md por src/../": (bloco(com(DEV, alterados=["src/../docs/x.md"])), "fora dos arquivos de 'dev'"),
        "QA2 BUG: dev alterou o agente por tests/../.claude": (bloco(com(DEV, alterados=["tests/../.claude/agents/dev.md"])), "fora dos arquivos de 'dev'"),
        "QA2: regra com dois-pontos no ID não vale como resposta": (bloco(com(DEV, regras=["DEV-1: ok", "DEV-NUCLEO-1 ok"])), "regra 'DEV-1'"),
        "QA2: dev com caminho absoluto": (bloco(com(DEV, alterados=["/src/a.cpp"])), "fora dos arquivos de 'dev'"),
        "QA2: dev com pasta de nome parecido": (bloco(com(DEV, alterados=["src2/a.cpp"])), "fora dos arquivos de 'dev'"),
        "QA2: dev com tests/ aninhado": (bloco(com(DEV, alterados=["tests/sub/t.py"])), None),
        "QA2: dev com ./ e espaço no fim": (bloco(com(DEV, alterados=["./src/a.cpp "])), None),
        "QA2: dev com a própria pasta": (bloco(com(DEV, alterados=["src/"])), None),
        "QA2: dev sem alterados reais": (bloco(com(DEV, alterados=["nenhum"])), None),
        "QA2: dev com regra desconhecida a mais": (bloco(com(DEV, regras=["DEV-1 ok", "DEV-NUCLEO-1 ok", "DEV-GODOT-1 ok"])), None),
        "QA2: dev sem área no projeto": (bloco(com(DEV, area=None)), "campo 'area'"),
        "QA2: revisor com regra violada e reprovado": (bloco(com(REV, regras=["REVISOR-DOMINIO-1 violada"], veredito="reprovado")), None),
        "QA2: revisor sem responder regra": (bloco(com(REV, regras=["nenhum"])), "regra 'REVISOR-DOMINIO-1'"),
        "QA2: arquiteto sem alterados no projeto": (bloco(com(agente="arquiteto", alterados=["nenhum"], regras=["ARQUITETO-1 ok"])), None),
        "QA2: arquiteto alterando arquivo": (bloco(com(agente="arquiteto", alterados=["docs/x.md"], regras=["ARQUITETO-1 ok"])), "fora dos arquivos de 'arquiteto'"),
    })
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
        "pedido ao revisor com retrato": (bloco(com(PREV, retrato="/tmp/time/T1/retrato"), tipo="pedido"), None, False),
        "pedido ao revisor com entradas": (bloco(com(PREV, entradas=["raciocínio do autor"]), tipo="pedido"), "não pode levar 'entradas'", False),
        "pedido ao revisor com área": (bloco(com(PREV, area="nucleo"), tipo="pedido"), "não pode levar 'area'", False),
        "pedido sem bloco": ("nada", "ausente", False),
        "pedido no projeto com área inexistente": (bloco(com(PED, area="godot"), tipo="pedido"), "área 'godot'", True),
        "pedido no projeto a agente não instalado": (bloco(com(PED, agente="validador", area=None), tipo="pedido"), "não está instalado", True),
        "pedido válido no projeto": (bloco(PED, tipo="pedido"), None, True),
    }
    pedidos.update({
        # BUG: PROTOCOLO §3.1 diz que area não existe nos outros pedidos. O código aceita area em qualquer agente.
        "QA2 BUG: pedido ao qa com area": (bloco(com(PED, agente="qa"), tipo="pedido"), "area", False),
        "QA2 BUG: pedido ao qa com area no projeto": (bloco(com(PED, agente="arquiteto"), tipo="pedido"), "area", True),
        "QA2: pedido ao revisor com entregar": (bloco(com(PREV, entregar=["x"]), tipo="pedido"), "não pode levar 'entregar'", False),
        "QA2: pedido ao revisor com criterio": (bloco(com(PREV, criterio_de_pronto=["x"]), tipo="pedido"), "não pode levar 'criterio_de_pronto'", False),
        "QA2: pedido ao revisor sem fontes": (bloco(com(PREV, fontes=None), tipo="pedido"), None, False),
        "QA2: pedido ao revisor com fontes vazias": (bloco(com(PREV, fontes=[]), tipo="pedido"), "lista 'fontes'", False),
        "QA2: pedido ao qa com fontes": (bloco(com(PED, agente="qa", area=None, fontes=["FAO-1"]), tipo="pedido"), None, False),
        "QA2: pedido sem entradas": (bloco(com(PED, entradas=None), tipo="pedido"), "lista 'entradas'", False),
        "QA2: pedido com entradas vazias": (bloco(com(PED, entradas=[]), tipo="pedido"), "lista 'entradas'", False),
        "QA2: pedido com 'nenhum' em entradas é aceito": (bloco(com(PED, entradas=["nenhum"]), tipo="pedido"), None, False),
        "QA2: pedido com esforco maiúsculo": (bloco(com(PED, esforco="Alto"), tipo="pedido"), "esforco 'Alto'", False),
        "QA2: pedido com marcador em entregar": (bloco(com(PED, entregar=["<o que volta>"]), tipo="pedido"), "texto do modelo", False),
        "QA2: pedido com marcador de área": (bloco(com(PED, area="<área do PROJETO.md §4; só para dev>"), tipo="pedido"), "texto do modelo", False),
        "QA2: pedido com campo de relatório": (bloco(com(PED, veredito="aprovado"), tipo="pedido"), "campo desconhecido 'veredito'", False),
        "QA2: relatório dentro de pedido não conta": (bloco(PED, tipo="relatorio"), "ausente", False),
        "QA2: pedido com agente em maiúsculas": (bloco(com(PED, agente="DEV"), tipo="pedido"), "kebab-case", False),
        "QA2: pedido ao orquestrador no projeto": (bloco(com(PED, agente="orquestrador", area=None), tipo="pedido"), "não está instalado", True),
    })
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

# ---------------------------------------------------------------- donos de arquivo (casa_padrao)

for caminho, padrao, esperado in [
    ("tools/test_a.py", "tools/test_*.py", True),
    ("tools/xtest_a.py", "tools/test_*.py", False),
    # BUG: fnmatch deixa o * atravessar "/" e "..": "tools/test_x/../../CLAUDE.py" casa com tools/test_*.py.
    ("tools/test_x/../../CLAUDE.py", "tools/test_*.py", False),
    ("tools/test_a/b/c.py", "tools/test_*.py", False),
    ("docs/16_x/../STATUS.md", "docs/16_*.md", False),
    ("src/a.cpp", "src/", True),
    ("src", "src/", True),
    ("srcx/a.cpp", "src/", False),
    ("src/../x", "src/", False),
    ("a/src/x", "src/", False),
    ("/src/x", "src/", False),
    ("src\\..\\x", "src/", False),
    ("CLAUDE.md", "CLAUDE.md", True),
    ("./CLAUDE.md", "CLAUDE.md", True),
    ("CLAUDE.md.bak", "CLAUDE.md", False),
]:
    rot = "QA2 BUG: " if ".." in caminho or caminho.count("/") > padrao.count("/") + 1 else "QA2: "
    esperar(f"{rot}casa_padrao({caminho!r}, {padrao!r})", [] if ct.casa_padrao(caminho, padrao) == esperado else [f"deu {not esperado}"], None)

# ---------------------------------------------------------------- comparar-base, segunda rodada

with tempfile.TemporaryDirectory() as d:
    repo = Path(d) / "repo"
    kitr = repo / "kit" / "time-de-agentes"
    shutil.copytree(KIT, kitr, ignore=shutil.ignore_patterns("__pycache__"))
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(git + ["add", "-A"], check=True)
    subprocess.run(git + ["commit", "-q", "-m", "base"], check=True)
    ferr = kitr / "tools" / "conferir_time.py"

    def comparar2(ref="HEAD"):
        return subprocess.run([sys.executable, str(ferr), "comparar-base", ref], capture_output=True, text=True)

    # BUG: ref que não existe cai em "a fonte não existe em REF; nada a comparar" e sai com 0. Erro de digitação passa no CI.
    r = comparar2("origem-que-nao-existe")
    esperar("QA2 BUG: comparar-base com ref inexistente", [] if r.returncode != 0 else [r.stdout], None)
    # BUG: arquivo novo não rastreado fica fora do git diff; a fonte mudou e a VERSION não.
    (kitr / "commands" / "novo.md").write_text("novo\n", encoding="utf-8")
    r = comparar2()
    # Orquestrador: a asserção original exigia código 0 e a mensagem de erro ao mesmo tempo e não passava nunca.
    # Ficou na forma do caso "mudança commitada e mesma versão" (código 1 com a mensagem), que é o que o QA especificou.
    esperar("QA2 BUG: comparar-base com arquivo novo não rastreado", [r.stdout] if r.returncode == 1 else ["passou"], "VERSION continua")
    (kitr / "commands" / "novo.md").unlink()
    # BUG: VERSION menor que a da base conta como "mudou".
    (kitr / "VERSION").write_text("0.0.1\n", encoding="utf-8")
    r = comparar2()
    esperar("QA2 BUG: comparar-base com VERSION menor que a da base", [] if r.returncode != 0 else [r.stdout], None)
    subprocess.run(git + ["checkout", "-q", "--", "kit/time-de-agentes/VERSION"], check=False)
    r = comparar2("HEAD")
    esperar("QA2: comparar-base de novo sem mudança", [] if r.returncode == 0 else [r.stdout], None)
    r = subprocess.run([sys.executable, str(ferr), "comparar-base"], capture_output=True, text=True)
    esperar("QA2: comparar-base sem REF é erro de uso", [] if r.returncode == 2 and "Traceback" not in r.stderr else [r.stdout + r.stderr], None)
    # mudança commitada: compara com o commit anterior
    editar(kitr / "agents" / "dev.md", "Você é o **dev**", "Você é o **dev v2**")
    subprocess.run(git + ["commit", "-q", "-am", "muda sem versão"], check=True)
    r = comparar2("HEAD~1")
    esperar("QA2: comparar-base com mudança commitada e mesma versão", [r.stdout] if r.returncode == 1 else ["passou"], "VERSION continua")

with tempfile.TemporaryDirectory() as d:
    sem_git = Path(d) / "kit"
    shutil.copytree(KIT, sem_git, ignore=shutil.ignore_patterns("__pycache__"))
    r = subprocess.run([sys.executable, str(sem_git / "tools" / "conferir_time.py"), "comparar-base", "HEAD"], capture_output=True, text=True, cwd=d)
    esperar("QA2: comparar-base fora de repositório git", [] if r.returncode == 2 and "Traceback" not in r.stderr else [r.stdout + r.stderr], None)

with tempfile.TemporaryDirectory() as d:
    repo = Path(d) / "repo"
    kit_g = copiar_kit_selado(repo / "kit" / "time-de-agentes")
    g = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    proj = repo
    instalar_sh(kit_g, proj, *PADRAO)
    escrever_vinculo(proj, PADRAO)
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["commit", "-q", "-m", "base"], check=True)
    head = subprocess.run(g + ["rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    ferr = kit_g / "tools" / "conferir_time.py"

    def selar_cli(*args):
        return subprocess.run([sys.executable, str(ferr), "selar", *args], capture_output=True, text=True)

    editar(kit_g / "agents" / "dev.md", "Você é o **dev**", "Você é o **dev novo**")
    r = selar_cli()
    esperar("selar sem base recusa a mesma versão", [r.stdout] if r.returncode == 2 else ["selou"], "suba a versão")
    r = selar_cli("--base", "HEAD")
    esperar("selar --base recusa a versão já publicada na base", [r.stdout] if r.returncode == 2 else ["selou"], "suba a versão")
    (kit_g / "VERSION").write_text("1.0.1\n", encoding="utf-8")
    calado(ct.selar, kit_g)
    editar(kit_g / "agents" / "dev.md", "**dev novo**", "**dev novíssimo**")
    r = selar_cli("--base", "HEAD")
    esperar("selar --base aceita refazer o selo de versão ainda não publicada", [] if r.returncode == 0 else [r.stdout], None)
    r = selar_cli("--base", "nao-existe")
    esperar("selar --base com ref inexistente", [r.stdout] if r.returncode == 2 else ["passou"], "ref inexistente")

    DEVG = com(agente="dev", area="nucleo", veredito="nao_se_aplica", commit=head, alterados=["src/a.cpp"],
               regras=["DEV-1 ok", "DEV-NUCLEO-1 ok"])
    esperar("commit inexistente no repositório", ct.checar_relatorio(bloco(com(DEVG, commit="1234567")), proj), "não existe no repositório")
    esperar("commit do repositório aceito", ct.checar_relatorio(bloco(DEVG), proj), None)
    antes = subprocess.run(g + ["status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True).stdout
    (proj / "src").mkdir()
    (proj / "src" / "a.cpp").write_text("x", encoding="utf-8")
    esperar("--antes com mudança declarada", ct.checar_relatorio(bloco(DEVG), proj, antes), None)
    (proj / "docs").mkdir()
    (proj / "docs" / "b.md").write_text("x", encoding="utf-8")
    esperar("--antes com mudança não declarada", ct.checar_relatorio(bloco(DEVG), proj, antes), "'docs/b.md' mudou")
    # arquiteto, conferência do delta (N1): um só parser para alterados; "src/a b.cpp" declarado não cobre "src/a"
    (proj / "src" / "a b.cpp").write_text("x", encoding="utf-8")
    (proj / "src" / "a").write_text("x", encoding="utf-8")
    DEVE = com(DEVG, alterados=["src/a.cpp", "src/a b.cpp (novo)"])
    esperar("--antes com prefixo de nome com espaço não declarado", ct.checar_relatorio(bloco(DEVE), proj, antes), "'src/a' mudou")
    esperar("--antes com nome com espaço declarado e comentário",
            [e for e in ct.checar_relatorio(bloco(DEVE), proj, antes) if "src/a b.cpp" in e], None)
    REVG = com(agente="revisor-dominio", commit=head, alterados=["nenhum"], regras=["REVISOR-DOMINIO-1 ok"])
    esperar("--antes acusa mudança de papel só de leitura", ct.checar_relatorio(bloco(REVG), proj, antes), "mudou durante o agente")
    # retrato do commit (PROTOCOLO.md §4.9 e §7.4): o --antes de quem trabalha no retrato usa a raiz do retrato
    retrato = Path(d) / "retrato"
    subprocess.run(g + ["worktree", "add", "-q", "--detach", str(retrato), head], check=True)
    antes_r = subprocess.run(["git", "-C", str(retrato), "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True).stdout
    esperar("--antes no retrato ignora mudança da pasta viva", ct.checar_relatorio(bloco(REVG), retrato, antes_r), None)
    editar(retrato / ".claude" / "time" / "LICOES.md", "# L", "# L mexido")
    esperar("--antes no retrato acusa mudança feita no retrato", ct.checar_relatorio(bloco(REVG), retrato, antes_r), "'.claude/time/LICOES.md' mudou")

# ---------------------------------------------------------------- terceira rodada do QA (T1)
# Casos "BUG:" revelam defeito que bloqueia e falham. Casos "LIMITE:" revelam defeito que não bloqueia: ficam
# registrados em `limites`, aparecem na saída e não mudam o código de saída (ver o relatório do QA).

limites = []


def limite(caso, erros, trecho):
    antes_f = len(falhas)
    esperar(caso, erros, trecho)
    if len(falhas) > antes_f:
        limites.append(falhas.pop().replace(": esperado", ": LIMITE conhecido, esperado", 1))


with tempfile.TemporaryDirectory() as d:
    repo = Path(d) / "repo"
    kit_g = copiar_kit_selado(repo / "kit" / "time-de-agentes")
    g = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    instalar_sh(kit_g, repo, *PADRAO)
    escrever_vinculo(repo, PADRAO)
    (repo / "docs").mkdir()
    (repo / "docs" / "ja.md").write_text("v1", encoding="utf-8")
    (repo / "docs" / "solto.md").write_text("v1", encoding="utf-8")
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["commit", "-q", "-m", "base"], check=True)
    head = subprocess.run(g + ["rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    ferr = kit_g / "tools" / "conferir_time.py"
    QAG = com(agente="qa", commit=head, alterados=["nenhum"], regras=["QA-1 ok"])
    REVG3 = com(agente="revisor-dominio", commit=head, alterados=["nenhum"], regras=["REVISOR-DOMINIO-1 ok"])

    def status():
        return subprocess.run(g + ["status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True).stdout

    # --antes: arquivo apagado pelo agente
    antes = status()
    (repo / "docs" / "ja.md").unlink()
    esperar("QA3: --antes acusa arquivo rastreado apagado", ct.checar_relatorio(bloco(REVG3), repo, antes), "'docs/ja.md' mudou")
    subprocess.run(g + ["checkout", "-q", "--", "docs/ja.md"], check=True)
    # --antes: renomear com git mv mostra o destino
    subprocess.run(g + ["mv", "docs/ja.md", "docs/novo.md"], check=True)
    esperar("QA3: --antes acusa destino de git mv", ct.checar_relatorio(bloco(REVG3), repo, antes), "'docs/novo.md' mudou")
    subprocess.run(g + ["mv", "docs/novo.md", "docs/ja.md"], check=True)
    # --antes: status salvo com CRLF
    (repo / "docs" / "b.md").write_text("x", encoding="utf-8")
    esperar("QA3: --antes com status salvo em CRLF ainda acusa", ct.checar_relatorio(bloco(REVG3), repo, antes.replace("\n", "\r\n")), "'docs/b.md' mudou")
    (repo / "docs" / "b.md").unlink()
    # --antes: arquivo já modificado antes e editado de novo pelo agente
    (repo / "docs" / "solto.md").write_text("v2", encoding="utf-8")
    antes_sujo = status()
    (repo / "docs" / "solto.md").write_text("v3 do agente", encoding="utf-8")
    # BUG: o --antes compara só os caminhos. O agente que edita de novo um arquivo que já estava sujo não aparece.
    limite("QA3 LIMITE: --antes com arquivo que já estava modificado", ct.checar_relatorio(bloco(REVG3), repo, antes_sujo), "'docs/solto.md' mudou")
    subprocess.run(g + ["checkout", "-q", "--", "docs/solto.md"], check=True)
    # --antes: nome com espaço e com acento, declarado como o agente o escreveria
    (repo / "docs" / "a b.md").write_text("x", encoding="utf-8")
    limite("QA3 LIMITE: --antes com nome de arquivo com espaço declarado",
           ct.checar_mudancas({"alterados": ["docs/a b.md"]}, repo, antes), None)
    (repo / "docs" / "a b.md").unlink()
    (repo / "docs" / "é.md").write_text("x", encoding="utf-8")
    limite("QA3 LIMITE: --antes com nome acentuado declarado", ct.checar_mudancas({"alterados": ["docs/é.md"]}, repo, antes), None)
    (repo / "docs" / "é.md").unlink()
    # --antes pelo CLI
    arq = Path(d) / "r.md"
    arq.write_text(bloco(REVG3), encoding="utf-8")
    af = Path(d) / "antes.txt"
    af.write_text(antes, encoding="utf-8")
    r = subprocess.run([sys.executable, str(ferr), "relatorio", str(arq), "--antes", str(af)], capture_output=True, text=True)
    esperar("QA3: --antes sem --raiz é erro de uso", [r.stdout + r.stderr] if r.returncode == 2 and "Traceback" not in r.stderr else ["passou"], "--raiz")
    r = subprocess.run([sys.executable, str(ferr), "relatorio", str(arq), "--raiz", str(repo), "--antes", str(Path(d) / "nada.txt")], capture_output=True, text=True)
    esperar("QA3: --antes com arquivo inexistente sem traceback", [r.stdout + r.stderr] if r.returncode == 2 and "Traceback" not in r.stderr else ["passou"], "nada.txt")
    r = subprocess.run([sys.executable, str(ferr), "relatorio", str(arq), "--raiz", str(repo), "--antes", str(af)], capture_output=True, text=True)
    esperar("QA3: --antes igual ao estado atual passa pelo CLI", [] if r.returncode == 0 else [r.stdout], None)
    (repo / "docs" / "c.md").write_text("x", encoding="utf-8")
    r = subprocess.run([sys.executable, str(ferr), "relatorio", str(arq), "--raiz", str(repo), "--antes", str(af)], capture_output=True, text=True)
    esperar("QA3: --antes com mudança não declarada falha pelo CLI", [r.stdout] if r.returncode == 1 else ["passou"], "'docs/c.md' mudou")
    (repo / "docs" / "c.md").unlink()
    fora = Path(d) / "fora"
    fora.mkdir()
    esperar("QA3: --antes fora de repositório git", ct.checar_relatorio(bloco(com(REVG3, commit=head)), fora, antes), "repositório git")

    # selar --base
    def selar_cli(*args):
        return subprocess.run([sys.executable, str(ferr), "selar", *args], capture_output=True, text=True)

    r = selar_cli("--base")
    esperar("QA3: selar --base sem valor é erro de uso", [r.stdout + r.stderr] if r.returncode == 2 and "Traceback" not in r.stderr else ["passou"], "base")
    r = selar_cli("--base", "HEAD")
    esperar("QA3: selar --base com selo já atualizado", [r.stdout] if r.returncode == 0 else ["falhou " + r.stdout + r.stderr], "já atualizado")
    # base sem o kit: qualquer versão pode ser selada
    vazio = subprocess.run(g + ["commit-tree", "-m", "vazio", "4b825dc642cb6eb9a060e54bf8d69288fbee4904"], capture_output=True, text=True).stdout.strip()
    editar(kit_g / "agents" / "dev.md", "Você é o **dev**", "Você é o **dev v3**")
    r = selar_cli("--base", vazio)
    esperar("QA3: selar --base com base sem o kit refaz o selo", [] if r.returncode == 0 else [r.stdout + r.stderr], None)
    editar(kit_g / "agents" / "dev.md", "**dev v3**", "**dev**")
    r = selar_cli("--base", vazio)
    esperar("QA3: selar --base desfaz a edição e volta ao selo", [] if r.returncode == 0 else [r.stdout + r.stderr], None)
    # versão igual à da base com o selo velho: conteúdo novo sob versão já publicada
    (kit_g / "VERSION").write_text("1.0.1\n", encoding="utf-8")
    calado(ct.selar, kit_g)
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["commit", "-q", "-m", "publica 1.0.1"], check=True)
    editar(kit_g / "agents" / "dev.md", "Você é o **dev**", "Você é o **dev clandestino**")
    (kit_g / "CONTEUDO").write_text("1.0.0 " + "0" * 64 + "\n", encoding="utf-8")
    r = selar_cli("--base", "HEAD")
    # LIMITE: o selo compara a versão da base, não o selo da base. Com o selo local velho, aceita conteúdo novo sob 1.0.1 já publicada.
    # O CI pega no comparar-base (mesma VERSION com fonte mudada), então não bloqueia.
    limite("QA3 LIMITE: selar --base recusa conteúdo novo sob versão já publicada com selo local velho",
           [r.stdout] if r.returncode == 2 else ["selou"], "suba a versão")
    r = subprocess.run([sys.executable, str(ferr), "comparar-base", "HEAD"], capture_output=True, text=True)
    esperar("QA3: comparar-base pega o que o selar --base deixou passar", [r.stdout] if r.returncode == 1 else ["passou"], "VERSION continua")
    subprocess.run(g + ["checkout", "-q", "--", "."], check=False)

# ---- retrato no pedido

PEDR = {"agente": "revisor-dominio", "passo": "B5", "esforco": "alto", "branch": "feat/b5", "base": "main",
        "retrato": "/tmp/retratos/b5"}
PEDA = {"agente": "arquiteto", "passo": "B5", "esforco": "alto", "branch": "feat/b5", "base": "main", "retrato": "/tmp/retratos/b5",
        "entradas": ["x"], "entregar": ["y"], "criterio_de_pronto": ["z"]}
PEDD = {"agente": "dev", "passo": "B5", "esforco": "alto", "area": "nucleo", "branch": "feat/b5", "base": "main",
        "entradas": ["x"], "entregar": ["y"], "criterio_de_pronto": ["z"]}
for nome, texto, trecho, rotulo in [
    ("revisor com retrato", bloco(PEDR, tipo="pedido"), None, esperar),
    ("revisor com retrato vazio", bloco(com(PEDR, retrato=""), tipo="pedido"), "retrato", esperar),
    ("revisor com retrato como lista", bloco(com(PEDR, retrato=["/tmp/x"]), tipo="pedido"), "retrato", esperar),
    ("revisor com o texto do modelo no retrato", bloco(com(PEDR, retrato="<pasta do retrato do commit; só para quem só lê>"), tipo="pedido"), "texto do modelo", esperar),
    ("revisor com retrato repetido", bloco(PEDR, "retrato: /tmp/outro", tipo="pedido"), "repetido", esperar),
    ("arquiteto com retrato", bloco(PEDA, tipo="pedido"), None, esperar),
    ("revisor sem retrato (obrigatoriedade do §3.3 depende de contexto)", bloco(com(PEDR, retrato=None), tipo="pedido"), None, esperar),
    ("dev com retrato (PROTOCOLO §3: só para quem só lê)", bloco(com(PEDD, retrato="/tmp/x"), tipo="pedido"), "retrato", limite),
    ("qa com retrato (PROTOCOLO §3: só para quem só lê)", bloco(com(PEDA, agente="qa"), tipo="pedido"), "retrato", limite),
]:
    rotulo(f"QA3 {'LIMITE: ' if rotulo is limite else ''}pedido: {nome}", ct.checar_pedido(texto), trecho)
with tempfile.TemporaryDirectory() as d:
    kit3, proj3 = montar(Path(d))
    limite("QA3 LIMITE: pedido com --raiz e retrato que não existe", ct.checar_pedido(bloco(PEDR, tipo="pedido"), proj3), "retrato")

# ---- comparação das cópias com a fonte (hash regravado no manifesto)


def regravar(proj, rel):
    m = proj / ".claude" / "time" / "KIT_MANIFEST"
    arq = proj / rel
    linhas = [f"{ct.sha256(arq)}  {rel}" if l.endswith(" " + rel) else l for l in m.read_text(encoding="utf-8").split("\n")]
    m.write_text("\n".join(linhas), encoding="utf-8")


for rel, antigo in [(".claude/commands/revisar.md", "Revise"), (".claude/time/conferir_time.py", "import"),
                    (".claude/agents/arquiteto.md", "arquiteto"), (".claude/agents/dev.md", "dev")]:
    with tempfile.TemporaryDirectory() as d:
        kit3, proj3 = montar(Path(d))
        arq = proj3 / rel
        arq.write_text(arq.read_text(encoding="utf-8") + "\nlinha clandestina\n", encoding="utf-8")
        regravar(proj3, rel)
        esperar(f"QA3: {rel} editado com hash regravado", ct.checar_instalacao(proj3, kit3), "difere da fonte do kit")
        # sem a fonte, só o manifesto: o hash regravado engana, e isso é o limite documentado do PROTOCOLO §10.6
        esperar(f"QA3: {rel} editado com hash regravado e sem a fonte (limite do desenho)", ct.checar_instalacao(proj3, None), None)

with tempfile.TemporaryDirectory() as d:
    kit3, proj3 = montar(Path(d))
    (proj3 / ".claude" / "commands" / "revisar.md").unlink()
    esperar("QA3: comando instalado apagado", ct.checar_instalacao(proj3, kit3), "revisar.md: ausente")
with tempfile.TemporaryDirectory() as d:
    kit3, proj3 = montar(Path(d))
    arq = proj3 / ".claude" / "time" / "conferir_time.py"
    arq.write_bytes(arq.read_bytes().replace(b"\n", b"\r\n"))
    esperar("QA3: ferramenta instalada com CRLF não é edição", ct.checar_instalacao(proj3, kit3), None)
with tempfile.TemporaryDirectory() as d:
    kit3, proj3 = montar(Path(d))
    m = proj3 / ".claude" / "time" / "KIT_MANIFEST"
    m.write_text(m.read_text(encoding="utf-8") + "0" * 64 + "  ../fora.md\n", encoding="utf-8")
    esperar("QA3: linha do manifesto fora do projeto não gera traceback", ct.checar_instalacao(proj3, kit3), "fora.md")
with tempfile.TemporaryDirectory() as d:
    kit3, proj3 = montar(Path(d))
    arq = proj3 / ".claude" / "agents" / "dev.md"
    texto = arq.read_text(encoding="utf-8")
    arq.write_text(texto.replace("## Limites", "## Limites\n0. nota clandestina", 1), encoding="utf-8")
    esperar("QA3: agente do kit editado e manifesto intacto", ct.checar_instalacao(proj3, kit3), "difere do manifesto")
with tempfile.TemporaryDirectory() as d:
    kit3, proj3 = montar(Path(d))
    editar(kit3 / "agents" / "dev.md", "Você é o **dev**", "Você é o **dev novo**")
    subir_versao(kit3)
    calado(ct.selar, kit3)
    esperar("QA3: fonte nova selada e cópia velha acusa desatualizada", ct.checar_instalacao(proj3, kit3), "desatualizada")
    calado(ct.instalar, proj3, [], kit3)
    esperar("QA3: depois de reinstalar tudo confere", ct.checar_instalacao(proj3, kit3), None)

for f in falhas:
    print(f)
for lim in limites:
    print("limite:", lim)
if falhas:
    print(f"{len(falhas)} de {total} caso(s) falharam.")
    sys.exit(1)
print(f"Testes do kit OK: {total} caso(s).")
