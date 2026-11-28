# Kit time-de-agentes

> Time de agentes do Claude Code reaproveitável em qualquer projeto. A parte genérica fica neste kit e é copiada sem mudança. A parte de cada projeto fica num só arquivo, o `.claude/time/PROJETO.md`.

## 1. Ideia
1. Os agentes são genéricos. Cada agente lê o `PROJETO.md` antes de agir e encontra ali o domínio, os caminhos, as regras e os comandos do projeto.
2. O mesmo arquivo de agente serve num simulador agronômico, numa DLL em C++ ou num artigo em LaTeX. Só o `PROJETO.md` muda.
3. O verificador `conferir_time.py` garante que a cópia instalada é igual ao kit, que os papéis só de leitura não ganharam permissão de escrita e que todo relatório de agente segue o contrato.
4. O time melhora a cada sessão. Todo relatório traz lições, o auditor-processo as classifica e as lições gerais voltam para o kit com versão nova.

## 2. Conteúdo

| Caminho | O que é |
|---|---|
| `VERSION` | Versão do kit (N.N.N) |
| `agents/` | Os onze agentes genéricos |
| `commands/` | `/continuar`, `/revisar`, `/registrar-fonte` e `/retrospectiva` |
| `time/PROTOCOLO.md` | Papéis, cadeia por esforço, formato do pedido e do relatório, regras comuns, pontos de parada e evolução do kit |
| `time/PROJETO.modelo.md` | Modelo do vínculo com o projeto |
| `time/LICOES.modelo.md` | Modelo das lições e do placar |
| `tools/conferir_time.py` | Verificador da instalação e dos relatórios |
| `tools/test_conferir_time.py` | Testes do verificador e do instalador |
| `instalar.sh` | Instala ou atualiza o kit num projeto |

## 3. Instalar num projeto novo
1. Copie esta pasta ou clone o repositório que a contém.
2. Rode `bash instalar.sh <raiz do projeto>`. Para instalar só alguns papéis, liste os nomes depois da raiz.
3. Preencha `.claude/time/PROJETO.md`. Cada papel instalado precisa de uma linha no §3 e de uma seção no §4.
4. Rode `python3 .claude/time/conferir_time.py --kit <pasta do kit>` até não sobrar erro.
5. Ponha a verificação no CI do projeto.
6. Abra uma sessão nova do Claude Code com o projeto. Os agentes e os comandos aparecem nessa sessão.

## 4. Atualizar
1. Mude a fonte do kit, nunca a cópia instalada.
2. Suba a `VERSION` conforme o `PROTOCOLO.md` §10.
3. Rode o `instalar.sh` de novo em cada projeto. Ele não toca no `PROJETO.md` nem no `LICOES.md`.
4. Rode o verificador e os testes do kit.

## 5. Agente próprio de um projeto
Um projeto pode ter agente que não existe no kit. O arquivo fica em `.claude/agents/`, a linha do §3 do `PROJETO.md` leva origem `projeto` e o nome não pode coincidir com o de um agente do kit. O verificador aplica a ele as mesmas regras de formato.
