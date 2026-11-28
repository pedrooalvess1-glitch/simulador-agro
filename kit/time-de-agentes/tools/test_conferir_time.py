#!/usr/bin/env python3
"""Testes do conferir_time.py e do instalar.sh do kit time-de-agentes.

Uso: python3 kit/time-de-agentes/tools/test_conferir_time.py  (sai com código 1 se algum caso falhar)
"""
import importlib.util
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


def esperar(caso, erros, trecho):
    if trecho is None:
        if erros:
            falhas.append(f"{caso}: esperado sem erro, veio {erros}")
    elif not any(trecho in e for e in erros):
        falhas.append(f"{caso}: esperado erro com '{trecho}', veio {erros}")


def projeto_valido(agentes, origem="kit"):
    donos = "\n".join(f"| `{a}` | {origem} | x |" for a in agentes)
    notas = "\n\n".join(f"### {a}\nx" for a in agentes)
    return (
        "# P\n\n## 1. Domínio\nx\n\n## 2. Documentos do projeto\nx\n\n## 3. Donos de arquivo\n\n"
        "| Agente | Origem | Dono de |\n|---|---|---|\n| orquestrador | sessão | x |\n" + donos +
        "\n\n## 4. Notas por papel\n\n" + notas +
        "\n\n## 5. Modelos\n\n| Agente ou área | Modelo | Motivo |\n|---|---|---|\n| nenhum | | x |\n\n"
        "## 6. Verificações\nx\n\n## 7. Fonte do kit\nx\n"
    )


LICOES_OK = "# L\n\n## 1. Gerais\nx\n\n## 2. Do projeto\nx\n\n## 3. Placar\nx\n"


def instalar(kit, raiz, *agentes):
    r = subprocess.run(["bash", str(kit / "instalar.sh"), str(raiz), *agentes], capture_output=True, text=True)
    if r.returncode != 0:
        falhas.append(f"instalar.sh falhou: {r.stderr.strip()}")
    return r


def montar(tmp, agentes=("arquiteto", "dev", "revisor-dominio")):
    """Copia o kit para tmp/kit, instala em tmp/proj e escreve PROJETO.md e LICOES.md válidos."""
    kit = tmp / "kit"
    shutil.copytree(KIT, kit)
    proj = tmp / "proj"
    proj.mkdir()
    instalar(kit, proj, *agentes)
    (proj / ".claude" / "time" / "PROJETO.md").write_text(projeto_valido(agentes), encoding="utf-8")
    (proj / ".claude" / "time" / "LICOES.md").write_text(LICOES_OK, encoding="utf-8")
    return kit, proj


# ---------------------------------------------------------------- instalação

with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    proj = tmp / "novo"
    proj.mkdir()
    instalar(KIT, proj)
    esperar("modelo recém-instalado", ct.checar_instalacao(proj, KIT), "<preencher")
    todos = sorted(p.stem for p in (KIT / "agents").glob("*.md"))
    (proj / ".claude" / "time" / "PROJETO.md").write_text(projeto_valido(todos), encoding="utf-8")
    (proj / ".claude" / "time" / "LICOES.md").write_text(LICOES_OK, encoding="utf-8")
    esperar("kit inteiro preenchido", ct.checar_instalacao(proj, KIT), None)
    antes = (proj / ".claude" / "time" / "PROJETO.md").read_text(encoding="utf-8")
    instalar(KIT, proj)
    if (proj / ".claude" / "time" / "PROJETO.md").read_text(encoding="utf-8") != antes:
        falhas.append("reinstalar sobrescreveu o PROJETO.md")
    r = subprocess.run(["bash", str(KIT / "instalar.sh"), str(proj), "nao-existe"], capture_output=True, text=True)
    if r.returncode == 0:
        falhas.append("instalar.sh aceitou agente desconhecido")

casos = {}


def caso(nome):
    def reg(f):
        casos[nome] = f
        return f
    return reg


@caso("subconjunto válido")
def _(kit, proj):
    return ct.checar_instalacao(proj, kit), None


@caso("agente alterado na cópia")
def _(kit, proj):
    arq = proj / ".claude" / "agents" / "dev.md"
    arq.write_text(arq.read_text(encoding="utf-8") + "\nextra\n", encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "difere da fonte do kit"


@caso("protocolo alterado na cópia")
def _(kit, proj):
    arq = proj / ".claude" / "time" / "PROTOCOLO.md"
    arq.write_text("mudado", encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "PROTOCOLO.md: difere"


@caso("versão divergente")
def _(kit, proj):
    (kit / "VERSION").write_text("9.9.9\n", encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "KIT_VERSION difere"


@caso("versão fora do formato")
def _(kit, proj):
    (proj / ".claude" / "time" / "KIT_VERSION").write_text("v1\n", encoding="utf-8")
    return ct.checar_instalacao(proj, None), "fora do formato"


@caso("revisor com Write na fonte e na cópia")
def _(kit, proj):
    for base in (kit / "agents", proj / ".claude" / "agents"):
        arq = base / "revisor-dominio.md"
        arq.write_text(arq.read_text(encoding="utf-8").replace("tools: Read,", "tools: Write, Read,", 1), encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "só de leitura"


@caso("modelo inválido")
def _(kit, proj):
    for base in (kit / "agents", proj / ".claude" / "agents"):
        arq = base / "dev.md"
        arq.write_text(arq.read_text(encoding="utf-8").replace("model: sonnet", "model: gpt", 1), encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "inválido"


@caso("agente sem seção no PROJETO")
def _(kit, proj):
    arq = proj / ".claude" / "time" / "PROJETO.md"
    arq.write_text(arq.read_text(encoding="utf-8").replace("### dev\n", "### outro\n"), encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "falta a seção '### dev'"


@caso("agente fora da tabela de donos")
def _(kit, proj):
    arq = proj / ".claude" / "time" / "PROJETO.md"
    arq.write_text(arq.read_text(encoding="utf-8").replace("| `dev` | kit | x |\n", ""), encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "fora da tabela de donos"


@caso("tabela cita agente sem arquivo")
def _(kit, proj):
    (proj / ".claude" / "agents" / "dev.md").unlink()
    return ct.checar_instalacao(proj, kit), "não tem arquivo"


@caso("agente próprio do projeto")
def _(kit, proj):
    proprio = (kit / "agents" / "dev.md").read_text(encoding="utf-8").replace("name: dev", "name: dev-extra", 1)
    (proj / ".claude" / "agents" / "dev-extra.md").write_text(proprio, encoding="utf-8")
    arq = proj / ".claude" / "time" / "PROJETO.md"
    texto = arq.read_text(encoding="utf-8").replace("| `dev` | kit | x |", "| `dev` | kit | x |\n| `dev-extra` | projeto | x |")
    arq.write_text(texto.replace("### dev\nx", "### dev\nx\n\n### dev-extra\nx"), encoding="utf-8")
    return ct.checar_instalacao(proj, kit), None


@caso("agente do projeto com nome do kit")
def _(kit, proj):
    arq = proj / ".claude" / "time" / "PROJETO.md"
    arq.write_text(arq.read_text(encoding="utf-8").replace("| `dev` | kit |", "| `dev` | projeto |"), encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "mesmo nome de um agente do kit"


@caso("modelo de troca inválido no §5")
def _(kit, proj):
    arq = proj / ".claude" / "time" / "PROJETO.md"
    arq.write_text(arq.read_text(encoding="utf-8").replace("| nenhum | | x |", "| `dev` (núcleo) | gpt | x |"), encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "modelo de 'dev (núcleo)' inválido"


@caso("comando do kit ausente")
def _(kit, proj):
    (proj / ".claude" / "commands" / "continuar.md").unlink()
    return ct.checar_instalacao(proj, kit), "continuar.md: ausente"


@caso("LICOES sem placar")
def _(kit, proj):
    (proj / ".claude" / "time" / "LICOES.md").write_text("# L\n\n## 1. Gerais\n\n## 2. Do projeto\n", encoding="utf-8")
    return ct.checar_instalacao(proj, kit), "## 3. Placar"


for nome, f in casos.items():
    with tempfile.TemporaryDirectory() as d:
        kit, proj = montar(Path(d))
        erros, trecho = f(kit, proj)
        esperar(nome, erros, trecho)

# ---------------------------------------------------------------- relatório

BASE = {
    "agente": "qa", "passo": "B5", "status": "concluido", "veredito": "aprovado",
    "arquivos": ["engine/native/x.cpp"], "verificacoes": ["tools/testar_nucleo.sh -> 15 testes OK"],
    "evidencias": ["FAO-56 exemplo 8"], "nao_conferido": ["nenhum"], "perguntas_p1": ["nenhum"], "licoes": ["nenhum"],
}


def bloco(campos, extra=""):
    linhas = ["Resumo.", "", "```relatorio"]
    for k, v in campos.items():
        if isinstance(v, list):
            linhas.append(f"{k}:")
            linhas += [f"- {i}" for i in v]
        else:
            linhas.append(f"{k}: {v}")
    linhas.append(extra) if extra else None
    linhas.append("```")
    return "\n".join(linhas) + "\n"


def com(**mud):
    c = dict(BASE)
    c.update(mud)
    return c


relatorios = {
    "relatório válido": (bloco(BASE), None),
    "sem bloco": ("texto sem bloco\n", "ausente"),
    "status inválido": (bloco(com(status="feito")), "status 'feito'"),
    "veredito inválido": (bloco(com(veredito="ok")), "veredito 'ok'"),
    "lista vazia": (bloco(com(licoes=[])), "lista 'licoes'"),
    "campo ausente": (bloco({k: v for k, v in BASE.items() if k != "passo"}), "campo 'passo'"),
    "campo desconhecido": (bloco(BASE, "nota: x"), "campo desconhecido 'nota'"),
    "texto do modelo": (bloco(com(passo="<ID do passo>")), "texto do modelo"),
    "bloqueado sem motivo": (bloco(com(status="bloqueado")), "sem motivo"),
    "bloqueado com motivo": (bloco(com(status="bloqueado", nao_conferido=["CI fora do ar"])), None),
    "qa sem veredito": (bloco(com(veredito="nao_se_aplica")), "precisa dar veredito"),
    "dev sem veredito": (bloco(com(agente="dev", veredito="nao_se_aplica")), None),
    "revisor aprova sem evidência": (bloco(com(agente="revisor-dominio", evidencias=["nenhum"])), "sem evidência"),
    "linha de continuação": (bloco(com(evidencias=["URL longa"]), "").replace("- URL longa", "- URL longa\n  continua aqui"), None),
    "linha solta": (bloco(BASE).replace("arquivos:", "texto solto\narquivos:"), "fora do formato"),
    "vale o último bloco": ("```relatorio\nlixo\n```\n" + bloco(BASE), None),
}
for nome, (texto, trecho) in relatorios.items():
    esperar(nome, ct.checar_relatorio(texto), trecho)

for f in falhas:
    print(f)
if falhas:
    sys.exit(1)
print(f"Testes do kit OK: {4 + len(casos) + len(relatorios)} caso(s).")
