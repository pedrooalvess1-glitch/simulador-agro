# Kit time-de-agentes

> Time de agentes do Claude Code reaproveitável em qualquer projeto. A parte genérica fica neste kit e é copiada sem mudança. A parte de cada projeto fica num só arquivo, o `.claude/time/PROJETO.md`.

## 1. Ideia
1. Os agentes são genéricos. Cada agente lê o `PROJETO.md` antes de agir e encontra ali o domínio, os caminhos de que é dono, as regras do papel com ID e os comandos do projeto.
2. O mesmo arquivo de agente serve num simulador agronômico, numa DLL em C++ ou num artigo em LaTeX. Só o `PROJETO.md` muda.
3. Pedido e relatório têm formato fixo e conferido por script. O relatório diz o commit lido, os arquivos alterados, as evidências e a resposta a cada regra do papel.
4. O instalador grava um manifesto com o hash de cada cópia. O verificador denuncia cópia editada à mão mesmo sem a fonte do kit no repositório.
5. O time melhora a cada sessão. Todo relatório traz lições, o auditor-processo as classifica e as lições gerais voltam para a fonte do kit com versão nova.

## 2. Conteúdo

| Caminho | O que é |
|---|---|
| `VERSION` | Versão do kit (N.N.N) |
| `CONTEUDO` | Selo com a versão e o hash do conteúdo da fonte |
| `agents/` | Os onze agentes genéricos |
| `commands/` | `/continuar`, `/revisar`, `/registrar-fonte` e `/retrospectiva` |
| `time/PROTOCOLO.md` | Papéis, cadeia por esforço, pedido, relatório, regras comuns, independência, paralelismo, pontos de parada, restrições do ambiente e versão |
| `time/PROJETO.modelo.md` | Modelo do vínculo com o projeto |
| `time/LICOES.modelo.md` | Modelo das lições e do placar |
| `tools/conferir_time.py` | Verificador da instalação, dos pedidos e dos relatórios, instalador e selo |
| `tools/test_conferir_time.py` | Testes da ferramenta |
| `instalar.sh` | Atalho para `conferir_time.py instalar` |

## 3. Instalar num projeto novo
1. Copie esta pasta ou clone o repositório que a contém.
2. Rode `bash instalar.sh <raiz do projeto>`. Para instalar só alguns papéis, liste os nomes depois da raiz. Projeto sem conteúdo técnico com fontes pode ficar sem `especialista-dominio`, `curador-fontes` e `revisor-dominio`.
3. Preencha `.claude/time/PROJETO.md`. Cada papel instalado precisa de uma linha no §3, de uma seção no §4 e de uma linha no placar do `LICOES.md`.
4. Copie para o `LICOES.md` do projeto as lições gerais que valem para ele.
5. Rode `python3 .claude/time/conferir_time.py --kit <pasta do kit>` até não sobrar erro.
6. Ponha `python3 .claude/time/conferir_time.py` no CI do projeto. Se a fonte do kit ficar no mesmo repositório, rode a ferramenta da fonte (`python3 <kit>/tools/conferir_time.py --raiz .`), os testes do kit e `comparar-base` contra a base do PR.
7. Abra uma sessão nova do Claude Code com o projeto. Os agentes e os comandos aparecem nessa sessão.

## 4. Atualizar
1. Mude a fonte do kit, nunca a cópia instalada.
2. Suba a `VERSION` conforme o `PROTOCOLO.md` §10 e rode `python3 tools/conferir_time.py selar --base <ref da base>`. O selo recusa conteúdo novo com uma versão já publicada na base.
3. Rode `bash instalar.sh <raiz do projeto>` em cada projeto. Sem lista, ele reinstala os papéis de origem kit do `PROJETO.md` §3, remove o que saiu do kit e não toca no `PROJETO.md` nem no `LICOES.md`.
4. Rode o verificador no projeto e os testes do kit.
5. Recarregue a sessão antes de chamar os agentes atualizados.

## 5. Arquivos próprios de um projeto
1. Agente próprio fica em `.claude/agents/`, leva origem `projeto` no §3 do `PROJETO.md` e não pode ter o nome de um agente do kit. O verificador aplica a ele as mesmas regras de formato. Se a coluna Dono de diz `nenhum (só leitura)`, ele não pode ter ferramenta de escrita.
2. Comando próprio fica em `.claude/commands/` com o prefixo `projeto-` no nome do arquivo.
