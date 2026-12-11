#!/usr/bin/env python3
"""Confere o registro de fontes e todas as citações do repositório.

Uso (na raiz do repositório):
    python3 tools/conferir_fontes.py

O que faz:
  1. Lê docs/referencias/fontes.json e confere cada fonte: campos obrigatórios, ID no formato
     da CONVENCOES §1, ID único, ano inteiro, data de acesso AAAA-MM-DD, URL https num domínio
     da lista "dominios_permitidos", "licenca" sem "a conferir" e, se houver, "pendencias"
     como lista de textos.
     Confere também a "fila_de_verificacao" (publicações achadas e ainda não registradas):
     cada item tem "id_proposto", "referencia" e "falta" e, se tiver, "etapa" não vazia e igual a um passo
     **ID.** do docs/MAPA_DO_PROJETO.md (quando o arquivo existe). A tabela de docs/DECISOES.md precisa de
     número único.
     Item da fila não pode ser citado.
  2. Percorre os .md de docs/ e packs/ (fora de blocos de código) e confere cada citação
     [FONTE:ID]: o ID precisa existir no registro. Rótulo [FONTE] sem ID é erro.
  3. Percorre os .json de packs/ e confere cada objeto:
       - com a chave "fonte": o ID existe no registro e "local" não está vazio;
       - no formato de dado agronômico ({"value": número, "unit": ...}): precisa ter "fonte".
  3b. Percorre também tools/validacao/ (catálogo dos cenários de referência da Etapa V). Os .md valem como no item 2
     e entram na conferência do item 5. Nos .json, além do item 3:
       - todo objeto com "fonte" tem ID do registro (um item da fila não vale) e "local" não vazio;
       - todo objeto cujo "valor" é número, lista ou objeto com número dentro tem "fonte". "valor" booleano ou texto não conta;
       - objeto com "derivado" verdadeiro tem "metodo" não vazio e "rotulo" exatamente [MODELO] ou [INFERÊNCIA];
         "derivado" que não é verdadeiro nem falso é erro.
       - número fora de "valor" (por exemplo dia do ano em "janelas"), solto ou em lista, precisa de "fonte" no
         próprio objeto ou em um ancestral. Parte do objeto que contém o número e sobe; o primeiro objeto com
         "fonte" ou "lacuna" decide. Com "fonte" (inclusive junto de "lacuna"), o número está coberto. Só com
         "lacuna", o número é erro: lacuna cobre só texto. Lista com número segue a regra a partir do objeto que
         contém a lista. Booleano não é número.
  4. Confere as contagens do registro marcadas nos .md de docs/ com N<!-- contagem:fontes --> ou
     N<!-- contagem:fila -->: cada número precisa ser igual ao do registro. Contagem que parece do
     registro e não tem marcador sai como aviso, sem barrar o PR.
  5. Fonte pendente: toda fonte citada como [FONTE:ID] numa linha da tabela da docs/BASE_MODELOS.md §10
     que leva [VERIFICAR NA FONTE] está pendente. Cada linha dos .md de docs/ e packs/ que cita essa fonte
     precisa levar também [VERIFICAR NA FONTE]. Os .json de packs/ ainda não são conferidos nesse item.
  6. Confere o "Próximo passo" do docs/STATUS.md (lição G32). O parágrafo que começa com **Próximo passo.**
     cita ao menos um ID de passo (V1, B4, T2b); cada ID citado existe como **ID.** no docs/MAPA_DO_PROJETO.md;
     cada esforço (`médio`, `alto` ou `extra`) que o MAPA dá a esses IDs aparece no parágrafo; e o parágrafo não
     cita esforço que nenhum deles tem. Sem STATUS ou sem MAPA a verificação não roda. Passo do MAPA sem esforço
     fica de fora. Esforço conta como palavra solta em minúsculas, com ou sem crases.
  7. Sai com código 1 e lista os erros, para o CI barrar o PR.

Só lê arquivos; não altera nada. Requisito: Python 3.9+ (só biblioteca padrão).
"""
from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

RAIZ = Path(__file__).resolve().parent.parent
REGISTRO = Path("docs/referencias/fontes.json")
PASTAS_MD = ("docs", "packs", "tools/validacao")
PASTA_JSON = "packs"
PASTA_CATALOGO = "tools/validacao"
ROTULOS_DERIVADO = ("[MODELO]", "[INFERÊNCIA]")
IGNORAR = {".git", "node_modules", ".godot", "__pycache__", "pdf"}

CAMPOS = ("id", "titulo", "autoria", "tipo", "ano", "url", "acesso", "licenca")
FORMATO_ID = re.compile(r"^[A-Z0-9]+(?:-[A-Z0-9]+)+$")
CITACAO = re.compile(r"\[FONTE(?::([^\]]*))?\]")
TEXTOS = ("id", "titulo", "autoria", "tipo", "url", "acesso", "licenca")
CODIGO = re.compile(r"```.*?```|~~~.*?~~~|`[^`\n]*`", re.S)
ROTULO_ERRADO = re.compile(r"\[(?!(?-i:FONTE)[:\]])(?i:fonte)\b[^\]\n]*\]?|\[FONTE:[^\]\n]*$", re.M)


def _ler(arq: Path, erros: list[str]) -> str | None:
    """Texto do arquivo em UTF-8, ou None com o erro listado."""
    try:
        return arq.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        msg = f"{arq.relative_to(RAIZ)}: arquivo fora de UTF-8"
        if msg not in erros:
            erros.append(msg)
        return None


def _arquivos(pasta: str, sufixo: str) -> list[Path]:
    base = RAIZ / pasta
    if not base.is_dir():
        return []
    return sorted(
        p for p in base.rglob(f"*{sufixo}")
        if not any(parte in IGNORAR for parte in p.relative_to(RAIZ).parts)
    )


MAPA = Path("docs/MAPA_DO_PROJETO.md")
DECISOES = Path("docs/DECISOES.md")
PASSO_NEGRITO = re.compile(r"^[ \t]*-[ \t]+(?:\[[ xX]\][ \t]+)?\*\*([A-Z]\d+[a-z]?(?:\.\d+)?)\.\*\*", re.M)
LINHA_DECISAO = re.compile(r"^ {0,3}\|[ \t]*(\d+)[ \t]*\|", re.M)


def _passos_do_mapa(erros: list[str]) -> set[str] | None:
    """IDs dos passos escritos como **B1.** no MAPA_DO_PROJETO, ou None se o arquivo não existe."""
    arq = RAIZ / MAPA
    if not arq.is_file():
        return None
    texto = _ler(arq, erros)
    return None if texto is None else set(PASSO_NEGRITO.findall(CODIGO.sub("", texto.lstrip("\ufeff"))))


STATUS = Path("docs/STATUS.md")
FENCAS = re.compile(r"```.*?```|~~~.*?~~~", re.S)
ESFORCO_NA_LINHA = re.compile(r"`(médio|alto|extra)`")
ESFORCO_NO_TEXTO = re.compile(r"(?<!\w)(médio|alto|extra)(?!\w)")
ID_NO_TEXTO = re.compile(r"(?<![\w.])[A-Z]\d+[a-z]?(?:\.\d+)?(?!\w)")
PROXIMO_PASSO = "**Próximo passo.**"


def _sem_cercas(texto: str) -> str:
    """Texto NFC sem BOM e sem blocos cercados, mantendo as quebras de linha."""
    texto = unicodedata.normalize("NFC", texto.lstrip("\ufeff"))
    return FENCAS.sub(lambda c: "\n" * c.group(0).count("\n"), texto)


def conferir_proximo_passo(erros: list[str]) -> None:
    """O "Próximo passo" do STATUS cita passos que existem no MAPA e os esforços deles, e só esses (G32)."""
    arq_status, arq_mapa = RAIZ / STATUS, RAIZ / MAPA
    if not arq_status.is_file() or not arq_mapa.is_file():
        return
    bruto_status, bruto_mapa = _ler(arq_status, erros), _ler(arq_mapa, erros)
    if bruto_status is None or bruto_mapa is None:
        return
    esforco_de: dict[str, str | None] = {}
    mapa = _sem_cercas(bruto_mapa)
    for m in PASSO_NEGRITO.finditer(mapa):
        fim = mapa.find("\n", m.end())
        e = ESFORCO_NA_LINHA.search(mapa[m.end():fim if fim >= 0 else len(mapa)])
        esforco_de[m.group(1)] = e.group(1) if e else None
    paragrafos, atual = [], None
    for linha in _sem_cercas(bruto_status).splitlines():
        if linha.strip() == "":
            atual = None
        elif atual is not None:
            atual.append(linha)
        elif linha.lstrip().startswith(PROXIMO_PASSO):
            atual = [linha]
            paragrafos.append(atual)
    if not paragrafos:
        erros.append(f"{STATUS}: não há parágrafo que comece com {PROXIMO_PASSO}")
        return
    for par in paragrafos:
        texto = " ".join(par)
        resto = texto.lstrip()[len(PROXIMO_PASSO):]
        ids = sorted(set(ID_NO_TEXTO.findall(resto)))
        if not ids:
            erros.append(f"{STATUS}: o Próximo passo não cita nenhum ID de passo do MAPA_DO_PROJETO")
            continue
        for i in ids:
            if i not in esforco_de:
                erros.append(f"{STATUS}: o Próximo passo cita '{i}', que não existe no MAPA_DO_PROJETO")
        esperados = {esforco_de[i] for i in ids if esforco_de.get(i)}
        citados = set(ESFORCO_NO_TEXTO.findall(resto))
        for e in sorted(esperados - citados):
            erros.append(f"{STATUS}: o Próximo passo não cita o esforço `{e}` de {', '.join(i for i in ids if esforco_de.get(i) == e)}")
        for e in sorted(citados - esperados):
            erros.append(f"{STATUS}: o Próximo passo cita o esforço `{e}`, que nenhum dos passos citados tem no MAPA_DO_PROJETO")


def conferir_decisoes(erros: list[str]) -> None:
    """A tabela de DECISOES.md tem número único. Lacuna é aceita (decisão retirada) e a ordem das datas não é conferida."""
    arq = RAIZ / DECISOES
    if not arq.is_file():
        return
    texto = _ler(arq, erros)
    if texto is None:
        return
    numeros = [n.lstrip("0") or "0" for n in LINHA_DECISAO.findall(CODIGO.sub("", texto.lstrip("\ufeff")))]
    for n in sorted({n for n in numeros if numeros.count(n) > 1}, key=lambda n: (len(n), n)):
        erros.append(f"{DECISOES}: decisão {n} repetida")


def conferir_registro(erros: list[str]) -> set[str]:
    """Valida o registro e devolve o conjunto de IDs válidos."""
    caminho = RAIZ / REGISTRO
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except FileNotFoundError:
        erros.append(f"{REGISTRO}: registro de fontes não existe")
        return set()
    except json.JSONDecodeError as e:
        erros.append(f"{REGISTRO}: JSON inválido ({e})")
        return set()

    if not isinstance(dados, dict):
        erros.append(f"{REGISTRO}: o registro precisa ser um objeto JSON")
        return set()
    dominios = dados.get("dominios_permitidos")
    fontes = dados.get("fontes")
    if not isinstance(dominios, list) or not all(isinstance(d, str) and d for d in dominios):
        erros.append(f"{REGISTRO}: 'dominios_permitidos' precisa ser uma lista de domínios")
        dominios = []
    if not isinstance(fontes, list):
        erros.append(f"{REGISTRO}: 'fontes' precisa ser uma lista")
        return set()

    ids: set[str] = set()
    fila = dados.get("fila_de_verificacao", [])
    if not isinstance(fila, list):
        erros.append(f"{REGISTRO}: 'fila_de_verificacao' precisa ser uma lista")
        fila = []
    vistos_fila: set[str] = set()
    passos_mapa = _passos_do_mapa(erros)
    for i, item in enumerate(fila):
        onde = f"{REGISTRO} fila_de_verificacao[{i}]"
        if not isinstance(item, dict):
            erros.append(f"{onde}: cada item precisa ser um objeto")
            continue
        faltam = [c for c in ("id_proposto", "referencia", "falta")
                  if not isinstance(item.get(c), str) or not item[c].strip()]
        if faltam:
            erros.append(f"{onde}: campos obrigatórios ausentes ou fora do formato texto: {', '.join(faltam)}")
        pid = item.get("id_proposto")
        if isinstance(pid, str) and pid.strip():
            if not FORMATO_ID.match(pid):
                erros.append(f"{onde}: id_proposto '{pid}' fora do formato (maiúsculas, números e hífens)")
            if pid in vistos_fila:
                erros.append(f"{onde}: id_proposto '{pid}' repetido na fila")
            vistos_fila.add(pid)
        if "etapa" in item and (not isinstance(item["etapa"], str) or not item["etapa"].strip()):
            erros.append(f"{onde}: 'etapa' precisa ser o passo do MAPA_DO_PROJETO que usa a publicação")
        elif isinstance(item.get("etapa"), str) and passos_mapa is not None and item["etapa"].strip() not in passos_mapa:
            erros.append(f"{onde}: etapa '{item['etapa'].strip()}' não existe no MAPA_DO_PROJETO")
    for i, f in enumerate(fontes):
        onde = f"{REGISTRO} fontes[{i}]"
        if not isinstance(f, dict):
            erros.append(f"{onde}: cada fonte precisa ser um objeto")
            continue
        faltam = [c for c in CAMPOS if f.get(c) is None or (isinstance(f.get(c), str) and not f[c].strip())]
        if faltam:
            erros.append(f"{onde}: campos obrigatórios ausentes: {', '.join(faltam)}")
        for c in TEXTOS:
            if f.get(c) is not None and not isinstance(f[c], str):
                erros.append(f"{onde}: '{c}' precisa ser texto")
        fid = f.get("id")
        if isinstance(fid, str) and fid:
            onde = f"{REGISTRO} {fid}"
            if not FORMATO_ID.match(fid):
                erros.append(f"{onde}: ID fora do formato (maiúsculas, números e hífens; ex.: EMB-CNPH-2020-ALFACE)")
            if fid in ids:
                erros.append(f"{onde}: ID repetido")
            ids.add(fid)
        ano = f.get("ano")
        if ano is not None and (not isinstance(ano, int) or isinstance(ano, bool) or not 1900 <= ano <= date.today().year):
            erros.append(f"{onde}: 'ano' precisa ser um inteiro entre 1900 e o ano atual")
        acesso = f.get("acesso")
        if isinstance(acesso, str) and acesso:
            try:
                if date.fromisoformat(acesso) > date.today():
                    erros.append(f"{onde}: data de acesso no futuro")
            except ValueError:
                erros.append(f"{onde}: 'acesso' precisa estar no formato AAAA-MM-DD")
        lic = f.get("licenca")
        if isinstance(lic, str) and "a conferir" in re.sub(r"\s+", " ", lic.lower()):
            erros.append(f"{onde}: 'licenca' ainda 'a conferir' (FONTES.md §4)")
        pend = f.get("pendencias")
        if pend is not None and (not isinstance(pend, list) or not all(isinstance(x, str) and x.strip() for x in pend)):
            erros.append(f"{onde}: 'pendencias' precisa ser uma lista de textos")
        url = f.get("url")
        if isinstance(url, str) and url:
            u = urlparse(url)
            host = (u.hostname or "").lower()
            if u.scheme != "https":
                erros.append(f"{onde}: URL precisa ser https")
            elif not any(host == d or host.endswith("." + d) for d in dominios):
                erros.append(f"{onde}: domínio '{host}' fora de 'dominios_permitidos'")
    na_fila = {item.get("id_proposto") for item in fila if isinstance(item, dict) and isinstance(item.get("id_proposto"), str)}
    for fid in sorted(na_fila & ids):
        erros.append(f"{REGISTRO}: '{fid}' está no registro e na fila ao mesmo tempo")
    return ids


BASE_MODELOS = Path("docs/BASE_MODELOS.md")
VERIFICAR_NA_FONTE = "[VERIFICAR NA FONTE]"
SECAO_LACUNAS = re.compile(r"^## 10\.[^\n]*\n(.*?)(?=^## |\Z)", re.M | re.S)


def fontes_pendentes(erros: list[str]) -> set[str]:
    """IDs citados nas linhas de tabela da BASE_MODELOS §10 que levam [VERIFICAR NA FONTE]."""
    arq = RAIZ / BASE_MODELOS
    if not arq.is_file():
        return set()
    texto = _ler(arq, erros)
    if texto is None:
        return set()
    m = SECAO_LACUNAS.search(CODIGO.sub("", texto.lstrip("\ufeff")))
    if m is None:
        return set()
    pendentes: set[str] = set()
    for linha in m.group(1).splitlines():
        if linha.lstrip().startswith("|") and VERIFICAR_NA_FONTE.lower() in linha.lower():  # na §10 qualquer caixa marca a pendência
            pendentes.update(i for i in CITACAO.findall(linha) if i)
    return pendentes


def conferir_pendentes(pendentes: set[str], erros: list[str]) -> None:
    """Linha que cita fonte pendente sem o rótulo [VERIFICAR NA FONTE] é erro."""
    if not pendentes:
        return
    for pasta in PASTAS_MD:
        for md in _arquivos(pasta, ".md"):
            bruto = _ler(md, [])
            if bruto is None:
                continue
            onde = md.relative_to(RAIZ)
            for n, linha in enumerate(CODIGO.sub(lambda c: "\n" * c.group(0).count("\n"), bruto).splitlines(), 1):
                if VERIFICAR_NA_FONTE in linha:
                    continue
                for fid in sorted(set(CITACAO.findall(linha)) & pendentes):
                    erros.append(f"{onde}:{n}: cita [FONTE:{fid}], pendente na BASE_MODELOS §10, "
                                 f"sem o rótulo {VERIFICAR_NA_FONTE}")


def conferir_md(ids: set[str], erros: list[str]) -> int:
    total = 0
    for pasta in PASTAS_MD:
        for md in _arquivos(pasta, ".md"):
            bruto = _ler(md, erros)
            if bruto is None:
                continue
            texto = CODIGO.sub("", bruto)
            onde = md.relative_to(RAIZ)
            for m in ROTULO_ERRADO.finditer(texto):
                erros.append(f"{onde}: rótulo de fonte malformado '{m.group(0).strip()[:60]}'; use [FONTE:ID] em maiúsculas e com ']'")
            for m in CITACAO.finditer(texto):
                dentro = m.group(1)
                if dentro is None:
                    erros.append(f"{onde}: rótulo [FONTE] sem ID; use [FONTE:ID]")
                    continue
                total += 1
                if not re.fullmatch(r"[^\s,;]+", dentro):
                    erros.append(f"{onde}: citação malformada '{m.group(0)}'; use um [FONTE:ID] por ID, sem espaço")
                elif dentro not in ids:
                    erros.append(f"{onde}: citação [FONTE:{dentro}] — ID não existe no registro")
    return total


def _tem_numero(v) -> bool:
    """True para número (não booleano) ou lista ou objeto, em qualquer nível, que contém número."""
    if isinstance(v, list):
        return any(_tem_numero(x) for x in v)
    if isinstance(v, dict):
        return any(_tem_numero(x) for x in v.values())
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _eh_numero(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _erro_cobertura(cobertura: str | None, o_que: str, onde: str) -> str | None:
    """Mensagem do item 3b para número sem fonte, ou None se a "fonte" mais próxima o cobre."""
    if cobertura == "fonte":
        return None
    if cobertura == "lacuna":
        return f"{o_que} sob 'lacuna' sem 'fonte': lacuna cobre só texto (catálogo de validação)"
    return f"{o_que} sem 'fonte' nem 'lacuna' {onde} (catálogo de validação)"


def _percorrer(no, caminho: str, arquivo: Path, ids: set[str], erros: list[str], catalogo: bool = False,
               cobertura: str | None = None, em_valor: bool = False) -> int:
    """`cobertura` (só no catálogo): o que o objeto mais próximo, do atual para cima, que tem "fonte" ou
    "lacuna" tem: "fonte" (vale também com os dois), "lacuna" ou None (nenhum). `em_valor`: dentro de um "valor",
    já conferido no objeto que o contém."""
    total = 0
    if isinstance(no, dict):
        onde = f"{arquivo.relative_to(RAIZ)} {caminho or '/'}"
        if "fonte" in no:
            cobertura = "fonte"
        elif "lacuna" in no:
            cobertura = "lacuna"
        if "fonte" in no:
            total += 1
            if not isinstance(no["fonte"], str):
                erros.append(f"{onde}: 'fonte' precisa ser um ID em texto")
            elif no["fonte"] not in ids:
                erros.append(f"{onde}: fonte '{no['fonte']}' não existe no registro")
            local = no.get("local")
            if not isinstance(local, str) or not local.strip():
                erros.append(f"{onde}: 'local' (página, tabela ou seção) ausente")
        elif "value" in no and "unit" in no and isinstance(no["value"], (int, float)) and not isinstance(no["value"], bool):
            erros.append(f"{onde}: dado agronômico sem 'fonte' (CONVENCOES §4)")
        if catalogo:
            if "valor" in no and _tem_numero(no["valor"]) and "fonte" not in no:
                erros.append(f"{onde}: 'valor' numérico sem 'fonte' (catálogo de validação)")
            if "derivado" in no:
                if not isinstance(no["derivado"], bool):
                    erros.append(f"{onde}: 'derivado' precisa ser verdadeiro ou falso")
                elif no["derivado"]:
                    if not isinstance(no.get("metodo"), str) or not no["metodo"].strip():
                        erros.append(f"{onde}: valor derivado sem 'metodo'")
                    if no.get("rotulo") not in ROTULOS_DERIVADO:
                        erros.append(f"{onde}: valor derivado precisa de 'rotulo' {' ou '.join(ROTULOS_DERIVADO)}")
        for k, v in no.items():
            if catalogo and k != "valor" and not em_valor and _eh_numero(v):
                erro = _erro_cobertura(cobertura, f"número em '{k}'", "no objeto ou num ancestral")
                if erro:
                    erros.append(f"{onde}: {erro}")
            # o "valor" já foi conferido acima neste objeto; o que há dentro dele não repete o erro
            total += _percorrer(v, f"{caminho}/{k}", arquivo, ids, erros, catalogo, cobertura, em_valor or k == "valor")
    elif isinstance(no, list):
        if catalogo and not em_valor and any(_eh_numero(v) for v in no):
            erro = _erro_cobertura(cobertura, "lista com número", "em objeto ancestral")
            if erro:
                erros.append(f"{arquivo.relative_to(RAIZ)} {caminho or '/'}: {erro}")
        for i, v in enumerate(no):
            total += _percorrer(v, f"{caminho}/{i}", arquivo, ids, erros, catalogo, cobertura, em_valor)
    return total


def conferir_json(ids: set[str], erros: list[str]) -> int:
    total = 0
    arquivos = [(a, False) for a in _arquivos(PASTA_JSON, ".json")] + [(a, True) for a in _arquivos(PASTA_CATALOGO, ".json")]
    for arq, catalogo in arquivos:
        bruto = _ler(arq, erros)
        if bruto is None:
            continue
        try:
            dados = json.loads(bruto)
        except json.JSONDecodeError as e:
            erros.append(f"{arq.relative_to(RAIZ)}: JSON inválido ({e})")
            continue
        total += _percorrer(dados, "", arq, ids, erros, catalogo)
    return total


MARCADOR = re.compile(r"(\d{1,3}(?:\.\d{3})+|\d+)\s*<!--\s*contagem:(fontes|fila)\s*-->")
NUMERO = r"(\d{1,3}(?:\.\d{3})+|\d+)"
SUSPEITAS = (  # contagem escrita sem marcador: vira aviso, não erro
    re.compile(rf"(?<![\d.,]){NUMERO}\**\s+(?:fontes?|publicaç(?:ão|ões))\s+(?:registradas?|no registro)", re.I),
    re.compile(rf"(?<![\d.,]){NUMERO}\s+registradas,\s+\d+\s+na fila", re.I),
    re.compile(rf"(?<![\d.,]){NUMERO}\s+(?:(?:publicaç(?:ão|ões)|itens?)\s+)?na fila de verificação", re.I),
    re.compile(rf"\|\s*(?:fontes registradas|na fila de verificação)\s*\|\s*{NUMERO}\s*\|", re.I),
)


def conferir_contagens(n_fontes: int, n_fila: int, erros: list[str], avisos: list[str] | None = None) -> None:
    """Contagem marcada com <!-- contagem:fontes --> ou <!-- contagem:fila --> precisa bater com o registro.

    Contagem que parece do registro e não tem marcador vira aviso, porque a busca por frase erra nos dois sentidos.
    """
    real = {"fontes": n_fontes, "fila": n_fila}
    for arq in _arquivos("docs", ".md"):
        bruto = _ler(arq, [])
        if bruto is None:
            continue
        texto = CODIGO.sub("", bruto)
        for m in re.finditer(r"<!--\s*contagem:(\S*?)\s*-->", texto):
            nome_ok = m.group(1) in real
            numero_ok = re.search(r"\d+\s*$", texto[:m.start()]) is not None
            if not (nome_ok and numero_ok):
                erros.append(f"{arq.relative_to(RAIZ)}: marcador de contagem malformado '{m.group(0)}'; "
                             f"use N<!-- contagem:fontes --> ou N<!-- contagem:fila --> com o número colado")
        for m in MARCADOR.finditer(texto):
            if int(m.group(1).replace(".", "")) != real[m.group(2)]:
                erros.append(f"{arq.relative_to(RAIZ)}: contagem '{m.group(2)}' = {m.group(1)} difere do registro "
                             f"({real[m.group(2)]})")
        if avisos is None:
            continue
        resto = re.sub(r"\s+", " ", MARCADOR.sub(" ", texto).replace("\u00a0", " ").replace("**", ""))
        for padrao in SUSPEITAS:
            for m in padrao.finditer(resto):
                avisos.append(f"{arq.relative_to(RAIZ)}: contagem sem marcador '{m.group(0).strip()}' "
                              f"(use N<!-- contagem:fontes --> ou N<!-- contagem:fila -->)")


def checar() -> tuple[list[str], int, int, list[str]]:
    erros: list[str] = []
    avisos: list[str] = []
    ids = conferir_registro(erros)
    conferir_decisoes(erros)
    conferir_proximo_passo(erros)
    citacoes = conferir_md(ids, erros) + conferir_json(ids, erros)
    conferir_pendentes(fontes_pendentes(erros), erros)
    try:
        dados = json.loads((RAIZ / REGISTRO).read_text(encoding="utf-8"))
        fila = dados.get("fila_de_verificacao", []) if isinstance(dados, dict) else []
        conferir_contagens(len(ids), len(fila) if isinstance(fila, list) else 0, erros, avisos)
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    return erros, len(ids), citacoes, avisos


def main() -> int:
    erros, n_fontes, n_citacoes, avisos = checar()
    for a in avisos:
        print(f"aviso: {a}")
    if erros:
        print(f"{len(erros)} problema(s) no registro de fontes ou nas citações:")
        anotar = bool(os.environ.get("GITHUB_ACTIONS"))
        for e in erros:
            print(f"::error::{e}" if anotar else f"  - {e}")
        return 1
    print(f"Fontes OK: {n_fontes} fonte(s) no registro, {n_citacoes} citação(ões) conferida(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
