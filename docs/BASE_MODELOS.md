# Base de modelos do simulador

> Documento-base da Fase 0. Ele guarda a escolha dos modelos e os dados levantados em quatro rodadas de pesquisa. A arquitetura de simulação está em `ARQUITETURA_SIMULACAO.md`. Na Etapa C do `MAPA_DO_PROJETO` o conteúdo passa para os documentos 04, 05, 09 e 14 e este arquivo sai do repositório.
> Número com `[FONTE:ID]` está no registro de fontes. Número sem ID vem de publicação que está na fila de verificação do registro (`docs/referencias/fontes.json`). Ele só entra no pacote depois de registrado, com ID e local.
> Equações vêm de manuais técnicos, livros e artigos. Dados vêm da Embrapa e de órgãos brasileiros. Parâmetro estrangeiro leva o rótulo [PROVISÓRIO].

## 1. Critérios e matriz de decisão

O usuário fixou sete critérios. Cada modelo candidato é avaliado contra todos.

| # | Critério | Por que importa |
|---|---|---|
| C1 | Baixa complexidade inicial | A fatia vertical precisa sair inteira antes de qualquer refinamento |
| C2 | Escalabilidade | O modelo precisa trocar estado com modelos de fases posteriores sem reescrita |
| C3 | Parâmetros publicados ou mensuráveis pela Embrapa ou por órgão brasileiro | Regra de fonte do projeto (`00_INDICE` §1.4) |
| C4 | Cobertura de vários cultivos | Cultura nova deve ser só dado novo |
| C5 | Estabilidade quando vários modelos interagem | O acoplamento não pode divergir nem depender da velocidade do relógio |
| C6 | Poder explicativo biológico | Um mesmo modelo deve explicar vários fenômenos do cultivo |
| C7 | Documentação aberta | O agente precisa ler as equações para implementar e testar |

O simulador pode revelar fenômenos difíceis de ver no campo. Por isso o modelo precisa ser causal. Bônus fixo de produtividade não explica nada e fica fora.

Nota de 1 a 5 (5 é o melhor). O traço indica critério que não se aplica.

| Domínio e candidato | C1 | C2 | C3 | C4 | C5 | C6 | C7 | Escolha |
|---|---|---|---|---|---|---|---|---|
| Agenda única de eventos, *splitting* sequencial, árbitro de recurso e ledger inteiro | 4 | 5 | – | 5 | 5 | – | 5 | Fase 1 |
| Splitting de Strang | 2 | 3 | – | 4 | 4 | – | 5 | Descartado |
| Waveform relaxation | 1 | 3 | – | 4 | 5 | – | 4 | Descartado |
| Água por *bucket* FAO-56 com Curve Number | 5 | 4 | 4 | 5 | 5 | 2 | 5 | Fase 1 |
| Água em várias camadas (cascata) | 4 | 5 | 4 | 5 | 5 | 3 | 5 | Fase 2 |
| Equação de Richards | 1 | 4 | 3 | 5 | 2 | 4 | 5 | Fase 4 opcional |
| Planta AquaCrop simplificado (água) | 4 | 3 | 3 | 4 | 5 | 3 | 5 | Fase 1 |
| Planta por luz (RUE, tipo LINTUL) | 3 | 4 | 2 | 4 | 4 | 4 | 5 | Descartado |
| Planta híbrida, mínimo entre luz e água | 3 | 5 | 3 | 5 | 4 | 5 | 5 | Fase 2 |
| Daninha por curva de período de convivência | 5 | 2 | 4 | 2 | 5 | 1 | 4 | Fase 1 |
| Daninha logística com Cousens (densidade) | 5 | 2 | 2 | 2 | 5 | 1 | 4 | Teste de validação da fase 2 |
| Daninha com o mesmo código da planta | 3 | 5 | 2 | 5 | 4 | 5 | 4 | Fase 2 |
| Solo físico com Ds, bioporos e rugosidade | 3 | 5 | 4 | 5 | 4 | 4 | 4 | Fase 3 |
| Compactação completa (Söhne, SoilFlex) | 1 | 3 | 2 | 5 | 3 | 4 | 4 | Descartado |
| Química por inventário, pH–V e cinética do calcário | 4 | 4 | 5 | 5 | 5 | 3 | 5 | Fase 2 |
| Troca de Gapon e salinidade | 3 | 4 | 3 | 5 | 4 | 4 | 5 | Fase 3 |
| Húmus em dois compartimentos | 4 | 4 | 3 | 5 | 5 | 3 | 4 | Fase 3 |
| RothC ou CENTURY | 2 | 4 | 3 | 5 | 4 | 4 | 5 | Fase 4 |
| Especiação com PHREEQC em tempo real | 1 | 2 | 2 | 5 | 1 | 5 | 5 | Descartado |
| Clima por série real do INMET | 5 | 5 | 5 | 5 | 5 | – | 5 | Fase 1 |
| Gerador ClimaBR (Markov de 1ª ordem) | 4 | 5 | 5 | 5 | 5 | – | 4 | Referência de validação |
| Markov com exponencial mista | 3 | 5 | 4 | 5 | 5 | – | 4 | Fase 3 (modo semiaberto) |
| Encosta por CN, MUSLE e D8 em cascata | 4 | 5 | 4 | 5 | 5 | 3 | 5 | Fase 3 |
| Onda cinemática e *virtual pipes* | 2 | 3 | 2 | 5 | 2 | 3 | 4 | Fase 4 só visual |

## 2. Arquitetura de simulação

Agenda de eventos, relógio, ordem causal, árbitros, ledger, determinismo, núcleo C++, save e replay estão em `ARQUITETURA_SIMULACAO.md`.

## 3. Modelos por fase

### 3.0 Base de clima e solo

1. Clima e solo são a base do simulador. Eles não conhecem nenhuma cultura. A cultura só declara demandas de água, nitrogênio e luz e devolve raízes, resíduos e cobertura ao solo (`ARQUITETURA_SIMULACAO` §4.3). Por isso a base validada sem cultura continua válida para toda cultura nova.
2. A base precisa reproduzir solos e climas reais do Brasil. Ela é validada contra dados observados em cenários de referência sem cultura antes de receber culturas novas (Etapa V do `MAPA_DO_PROJETO`). É essa validação que permite tirar resultados do simulador sem ter uma propriedade.

```mermaid
flowchart LR
  A["Astronomia"] --> C["Clima do dia<br/>e ciclo diário"]
  C --> E["ET0"]
  C --> T["Temperatura<br/>do solo"]
  E --> W["Água no solo"]
  F["Física do solo<br/>retenção, densidade,<br/>bioporos"] --> W
  W --> T
  T --> B["Biologia do solo<br/>matéria orgânica,<br/>mineralização"]
  W --> B
  B --> Q["Química do solo<br/>N, P, K, pH, Al"]
  W --> Q
  P["Qualquer cultura<br/>(pacote)"] -->|demandas| W
  P -->|demandas| Q
  P -->|raízes e resíduos| B
  W -->|água alocada| P
  Q -->|N alocado| P
```

| Componente | O que calcula | Fase | Validado contra |
|---|---|---|---|
| Astronomia | Fotoperíodo, radiação extraterrestre e posição do sol | 1 | Exemplos numéricos do FAO-56 [FONTE:FAO-1998-FAO56] |
| Clima diário | Grade diária BR-DWGD para qualquer município [FONTE:IJOC-2022-XAVIER]; gerador só no modo semiaberto | 1 (série), 3 (gerador) | Estações do INMET; estatísticas de chuva mensal, dias com chuva e veranicos |
| Ciclo diário | Temperatura e umidade hora a hora | 1 (leitura e visual), 2 (processos horários) | Série horária de estação automática do INMET |
| ET0 | Penman–Monteith, com Hargreaves–Samani calibrado de reserva | 1 | Exemplos do FAO-56 e ET0 calculada com dados de estação |
| Água no solo | Uma camada na fase 1, camadas em cascata e evaporação em dois estágios na fase 2 [FONTE:APSIM-2020-SOILWAT] | 1 e 2 | Cinco cenários de solo nu (item 3). Semiárido com umidade por TDR a 20 cm em Pesqueira, PE [FONTE:AGRARIA-2015-SILVA]; Cerrado com potencial matricial por tensiômetro em Latossolos de Planaltina, DF [FONTE:PAB-1980-ESPINOZA]; Sudeste com evaporação do solo exposto em lisímetro de pesagem em Piracicaba, SP [FONTE:USP-2005-QUAGLIA]; Sul com evaporação do solo sem plantas em microlisímetro em Eldorado do Sul, RS [FONTE:PAB-2010-DALMAGO]; Amazônia com umidade do solo nos períodos de solo nu da torre do km 77 da BR-163, ao sul de Santarém, PA [FONTE:ORNL-2010-LBACD03], e umidade por FDR no km 77 de Belterra, PA, como apoio [FONTE:ESPCIENT-2010-OLIVEIRAJUNIOR] |
| Temperatura do solo | Temperatura por camada a partir do ar, da chuva e da radiação, no estilo do APSIM-soiltemp [FONTE:AJEA-2007-CHAUHAN] | 1 | Candidata do passo V6. Temperatura do solo em cinco profundidades, em médias de 30 min, na torre do km 77 nos períodos de solo nu [FONTE:ORNL-2010-LBACD03] |
| Física | Densidade, porosidade, curva de retenção, compactação e bioporos | 1 a 3 | [FONTE:VZJ-2018-HYBRAS]; [FONTE:RBCS-2008-NICOLOSO] |
| Química | CTC, bases, alumínio, pH–V, calcário, P, K e salinidade | 1 a 3 | Curvas de incubação de calcário; relação pH–V (§4.1) |
| Biologia | Matéria orgânica em compartimentos, mineralização e imobilização de N, respiração e bioporos | 2 e 3 | Incubações de mineralização de N em solos brasileiros (a levantar) |

3. **Cenários de referência.** Solo nu em pousio em cinco regiões climáticas (semiárido, Cerrado, Sudeste, Sul e Amazônia), com séries reais. O catálogo [`tools/validacao/cenarios.json`](../tools/validacao/cenarios.json) guarda o local, o período, o solo, a variável observada e os parâmetros de solo de cada cenário. A série climática do cenário é a da célula de 0,1° da grade BR-DWGD que contém o ponto da medida [FONTE:IJOC-2022-XAVIER]. A média do município não entra na validação, porque mistura células de clima diferente e soma esse erro ao erro do modelo (decisão 80). O núcleo roda o cenário por linha de comando, sem o jogo, e compara cada variável com o dado observado. As métricas são as do documento da Embrapa Cerrados (viés médio, raiz do erro quadrático médio, eficiência, índice d de Willmott e índice c = r·d) [FONTE:EMB-CPAC-2021-DOC381]. Os limites de aceite ficam no documento 22 [INFERÊNCIA]. O APSIM foi testado do mesmo jeito, simulando água e nitrato em pousio [FONTE:AGSY-1998-PROBERT].
4. **Cultura nova não muda a base.** Se uma cultura exigir um processo novo do solo, como a fixação biológica de N por leguminosa, o processo entra na base e passa pela validação antes da cultura.

### 3.1 Fase 1 (canteiro plano de alface)

| Módulo | Modelo | Mecanismo | Referência a registrar |
|---|---|---|---|
| Astronomia | Declinação, fotoperíodo e radiação extraterrestre do FAO-56 | Expressões fechadas para qualquer latitude do Brasil | FAO-56 cap. 3 |
| Clima | Série real de estação automática do INMET e curva diurna de temperatura | Auditável contra a fonte e sem calibração estatística | [FONTE:IJOC-2022-XAVIER]; Parton e Logan (fila, passo D8) |
| ET0 | Penman–Monteith com Hargreaves–Samani de reserva | Balanço de energia mais demanda aerodinâmica | [FONTE:FAO-1998-FAO56]; Hargreaves–Samani (fila) |
| Temperatura do solo | Temperatura por camada a partir do ar, da chuva e da radiação, no estilo do APSIM-soiltemp | Condução de calor amortecida com a profundidade | [FONTE:AJEA-2007-CHAUHAN] |
| Água | *Bucket* de uma camada, Ks e escoamento por CN (no núcleo, `water.hpp`). A transpiração usa o KcTr derivado do Kcb (§10, linha 22). A evaporação do solo é um dreno próprio do núcleo. O Kc simples de 1,05 já inclui a evaporação e por isso não entra como demanda de transpiração | Tanque com ladrão que conserva massa a cada passo | [FONTE:FAO-1998-FAO56] cap. 8; [FONTE:NRCS-2004-NEH630-CH10]; [FONTE:NRCS-1986-TR55] |
| Solo físico | Capacidade de campo, ponto de murcha e densidade por classe e textura | Tabela com fonte e curva de retenção (§4.6) | [FONTE:VZJ-2018-HYBRAS]; [FONTE:EMB-CNPS-2018-SIBCS] |
| Química | Laudo com V% e CTC, calagem por saturação por bases, NPK por formulação, nitrogênio mineral com lixiviação | Inventário e um compartimento dinâmico de nitrato | Embrapa Hortaliças; manuais estaduais |
| Planta | Modelo genérico por tipo de cultura (folhosa, raiz, fruto, grão) no estilo do AquaCrop, em graus-dia, com cobertura, transpiração, produtividade da água e índice de colheita. Na fase 1 só a água e a temperatura limitam o crescimento | Biomassa proporcional à transpiração normalizada pela ET0; o tipo define o órgão colhido | [FONTE:FAO-2012-FAO66] cap. 3 |
| Daninhas | Perda pela curva de produtividade em função dos dias de convivência e dos dias de controle (§4.8) | A perda cresce com o tempo de convivência depois do período anterior à interferência. A infestação fica implícita na curva de cada ensaio [MODELO] | [FONTE:HB-2023-DARIVA]; [FONTE:SEMINA-2010-GIANCOTTI] |
| Irrigação | Regador, gotejo com eficiência e fração de área molhada, tensiômetro virtual (gatilho de 15 kPa a 10 cm, §4.3) | Lâmina pela ETc e manejo pela tensão da água | Embrapa Hortaliças |
| Arquitetura | Agenda única, ledger inteiro, árbitros, núcleo C++ com detmath | `ARQUITETURA_SIMULACAO` | APSIM; [FONTE:BOX2D-2024-DETERMINISM] |
| Relatório | Atribuição da perda aos fatores água (Ks), temperatura e daninha; nitrogênio e V% aparecem como diagnóstico (balanço e laudo), sem perda atribuída | Cada fator multiplicativo é registrado por dia | [INFERÊNCIA] |

**Fatores de perda da fase 1.** O AquaCrop simplificado só tem estresse por água e por temperatura. A barra de temperatura do relatório vem do estresse de frio sobre a produção de biomassa, calculado por graus-dia como no AquaCrop. A folhosa não tem estresse de calor sobre a biomassa no AquaCrop. Calor, pendoamento e queima de bordas ficam na lacuna 3 da §10 [VERIFICAR NA FONTE]. O fator f(N) nasce na planta híbrida da fase 2 (§7), e o efeito da acidez entra pela saturação por Al no alongamento de raiz, também na fase 2 (§6). Por isso a fase 1 não atribui perda ao N nem ao V%. O laudo, a calagem, a adubação e o balanço de N rodam normalmente e aparecem no caderno e no painel do ledger. Atribuir perda sem mecanismo seria um bônus sem estado, que o projeto rejeita (§9) [INFERÊNCIA]. O N mineral inicial do canteiro não tem fonte, porque o laudo brasileiro de rotina não traz nitrato (§10).

A interface de planta já nasce preparada para o árbitro de luz da fase 2. A alface é a cultura da fatia porque o índice de colheita da alface é alto e quase constante. Isso dispensa florescimento e partição para frutos. O modelo de planta é um só para todas as culturas. Uma cultura nova entra só com parâmetros, preenchidos pelo fluxo de ingestão do documento 19, e os estádios seguem uma escala fenológica comum (BBCH [VERIFICAR]).

### 3.2 Fase 2 (horta completa e campanha em área plana)
1. Água em várias camadas por cascata [FONTE:APSIM-2020-SOILWAT], com a descrição do solo por camada do protocolo do APSIM [FONTE:MEX-2021-CICHOTA].
2. Planta híbrida com biomassa igual ao mínimo entre a limitada por luz e a limitada por água (§7), com árbitro de luz.
3. Daninhas com o mesmo código da planta e parâmetros próprios.
4. Calcário com cinética por classe granulométrica, relação pH–V e NPK por formulação (§4.1 e §6).
5. Biologia do solo com matéria orgânica em compartimentos (resíduo fresco, biomassa microbiana e húmus), mineralização e imobilização de N dependentes da temperatura e da umidade do solo. A referência é o SoilN do APSIM, reimplementado a partir dos artigos [FONTE:AGSY-1998-PROBERT], sem copiar código (decisão 55). A revisão do modelo de 2024 e os compartimentos de matéria orgânica fresca com C:N próprios (Probert et al. 2005) estão na fila de verificação (passo G3).
6. Séries do INMET de vários anos e de estações de todas as regiões. A campanha não usa gerador climático, porque a aleatoriedade fica só nos eventos do modo semiaberto (decisão 40).
7. Densidade do solo simples por preparo e tráfego, malha de canteiro de 5 cm, deformação do terreno e Terrain3D 1.1.x na propriedade (§8).
8. Defensivos com dose e carência do Agrofit [FONTE:MAPA-2026-AGROFIT] e meia-vida provisória com correção de temperatura e umidade (§4.2). A API do Agrofit da Embrapa está na fila (passo G6).
9. Compostagem, com relação C/N inicial de 25/1 a 35/1 e composto pronto em cerca de 45 dias [FONTE:EMB-CNPF-2021-COT473]. Palhada com Kc dual e cobertura do solo no fator de evaporação (FAO-56 cap. 10, Tabela 25, para cobertura plástica [FONTE:FAO-1998-FAO56]). Aspersão com eficiência da Tabela 1 da CT51 [FONTE:EMB-CNPH-2007-CT51] e molhamento foliar no passo horário. Microtrator. Tomate cereja [FONTE:EMB-CNPAT-2023-CT51] e beterraba do piloto de ingestão [FONTE:IAC-2011-TIVELLI]. A circular de compostagem da Embrapa Solos e o plantio direto do tomateiro com palhada (CT 168) estão na fila (passo G6).

### 3.3 Fase 3 (encosta, solo vivo e modo semiaberto)
1. Roteamento D8 em cascata, MUSLE e práticas conservacionistas (§8).
2. Solo físico com resistência à penetração, IHO e bioporos, e plantas de cobertura (§5).
3. Troca de Gapon e salinidade, fósforo em dois compartimentos e húmus em dois compartimentos (§6).
4. Consórcio por partição de luz, banco de sementes de daninhas, tempo hidrotérmico.
5. Gerador climático do modo semiaberto. Markov de primeira ordem com quantidades em exponencial mista, validado contra o ClimaBR nas mesmas estações.
6. ZARC na escolha da época de plantio.

### 3.4 Fases 4 e 5
Fase 4 reúne economia, combustível, NPCs, cidades, gases e deriva, micronutrientes por tabelas de especiação geradas offline, RothC, epidemiologia espacial e água visual por *virtual pipes*. Fase 5 reúne os animais, que reaproveitam o ledger de N e C, o árbitro de recurso (pastejo como consumidor) e a compactação por pisoteio.

## 4. Dados levantados

Valores das rodadas 2 e 3 de pesquisa. Os que têm `[FONTE:ID]` estão no registro. Os demais vêm de publicações da fila de verificação e entram no pacote só depois de registrados.

### 4.1 Calcário
1. **Reatividade da legislação.** RE é o percentual que reage em 3 meses (p. 19). RE = 0,2·F(10–20) + 0,6·F(20–50) + 1,0·F(<50), com partículas retidas na peneira 10 valendo zero (p. 20). PRNT = PN·RE/100, com classes A a D (p. 22) [FONTE:EMB-CPPSE-2004-DOC37].
2. **Cinética observada (Embrapa).** Depois de 6 meses de contato a reação é quase completa (p. 63) e depois de 3 meses mais de 60% do calcário mais fino já reagiu (p. 64). Sem água no solo a incorporação tem pouco efeito (p. 64). O PRNT mínimo recomendado é 80% (p. 65) [FONTE:EMB-CNPAF-2014-CALAGEM].
3. **Formulação adotada.** Cada classe granulométrica j segue dM_j/dt = −k_j·f(θ)·M_j. A dissolução do CaCO₃ exige H⁺ em solução. Por isso f(θ) vale zero abaixo do ponto de murcha e cresce linearmente até 1 na capacidade de campo. Para a classe fina, 1 − e^(−90k) ≈ 0,62 dá k ≈ 0,0107 por dia e 87% em 180 dias. Essa calibração é provisória.
4. **pH e V%.** pH em água = 4,50 + 0,025·V, relação atribuída a Raij, Cantarella e Zullo (1979) e chamada de modelo teórico por Guarçoni [FONTE:COFFEESCI-2017-GUARCONI]. O resumo do artigo de 1979 diz que o critério pH–saturação por bases dá necessidades de calagem muito baixas [FONTE:BRAGANTIA-1979-RAIJ]. A página da equação ainda não foi conferida no PDF. Vale para solos de São Paulo. O pacote guarda o par (a, b) por classe de solo.
5. Só existe o par (a, b) de solos de São Paulo. Até haver par de outra classe de solo, ele vale para todas as classes com o rótulo [PROVISÓRIO], e o laudo do jogo avisa a origem.
6. Não há equação publicada para pH em CaCl₂. A relação 4,1 + 0,025·V é derivação própria e provisória.

### 4.2 Meia-vida de defensivos
1. A Embrapa tem banco parcial (Circular Técnica 48, Produção Integrada de Maçãs). O IBAMA publica perfis ambientais com DT50, mas vários valores estão tarjados por proteção de dados. O Agrofit traz registro, doses e carência e não traz DT50 de forma sistemática.
2. Não há base brasileira aberta e completa. O banco PPDB (Universidade de Hertfordshire) entra como **provisório**, com campo de origem, para ser trocado por valores do IBAMA ou de estudos brasileiros.
3. Decaimento M(t) = M0·exp(−ln2·t/DT50), com DT50 corrigida pela temperatura e pela umidade do solo. Solo tropical quente degrada mais rápido que a medida de laboratório a 20 °C.
4. **Correções confirmadas.** Q10 = 2,58, equivalente a energia de ativação de 65,4 kJ/mol, e correção de umidade de Walker f = (θ/θ_ref)^B com B = 0,7 [FONTE:JRC-2021-FOCUSGW]. A origem do Q10 = 2,58 é a EFSA [FONTE:EFSA-2017-PECSOIL].
5. Nenhum DT50 medido no Brasil foi encontrado até a rodada 3.

### 4.3 Alface

| Parâmetro | Valor | Fonte e situação |
|---|---|---|
| Kc inicial, médio, final | 0,70, 1,05 e 0,95 | [FONTE:EMB-CNPH-2011-CAP5] Tabela 9, p. 194 |
| Fração de área molhada | 0,95 para hortaliças de menor espaçamento | [FONTE:EMB-CNPH-2011-CAP5] p. 183 |
| Fração de depleção p | 0,30, ajustada pela ETc | [FONTE:FAO-1998-FAO56] tabela 22 |
| Profundidade de raiz | 0,25 m em canteiro | raiz efetiva de 25 cm no exemplo da alface [FONTE:EMB-CNPH-2008-CT57] p. 12 |
| Gatilho de irrigação | Faixa de 10 a 20 kPa em aspersão e gotejo; 15 kPa no tensiômetro raso a 10 cm; 25 kPa em sulco | [FONTE:EMB-CNPH-2008-CT57] Tabela 1 e p. 12; [FONTE:EMB-CNPH-2009-CT69] Tabela 1, p. 7 |
| Relógio térmico da fenologia | Tb de 8 °C até o transplante e 10 °C do transplante à colheita, sem temperatura superior, com GD = Σ[(Tmax + Tmin)/2 − Tb]. Vale em par com a soma térmica da linha seguinte | [FONTE:RBMET-2019-FERNANDES] |
| Relógio térmico do dossel | Tb de 7 °C e Tu de 30 °C, o par da calibração do AquaCrop. Vale só para o CGC e o CDC convertidos (item 8) | [FONTE:INTECH-2020-AMIROUCHE] Tabela 1; [PROVISÓRIO]; [VERIFICAR NA FONTE] (§10, linha 20) |
| Soma térmica | 898 °C·dia em 45 dias (Simpson, Grand Rapids) e 1050 °C·dia em 52 dias (Bruna, Palmas), Bom Jesus, PI, em março e abril de 2017, calculada com o relógio da linha anterior | [FONTE:RBMET-2019-FERNANDES] Tabela 3 e texto; Tabela 2 por fase |
| Resposta à temperatura | desenvolvimento máximo perto de 22 °C e menor acima | [FONTE:BRAGANTIA-1976-BRUNINI] resumo. O ensaio de Fernandes teve média perto de 29 °C. Acima do ótimo a soma linear superestima a exigência térmica, e por isso a soma de Bom Jesus vale como [MODELO] fora do semiárido quente |
| Faixa térmica e pendoamento | ideal de 12 a 22 °C para folhas, com florescimento precoce acima disso; 21,1 a 26,6 °C por longos períodos promovem o pendoamento; máxima tolerável de cerca de 30 °C para a maioria das cultivares | [FONTE:EMB-CNPH-2013-COT89] p. 1; [FONTE:EMB-CPATSA-2015-RESENDE] p. 9 |
| Espaçamento | 0,25 × 0,25 m, dentro da faixa de 0,20 a 0,30 m entre plantas e entre linhas | [FONTE:EMB-CPATU-2020-FOLHOSAS] p. 297; ensaio a 0,25 × 0,25 m em [FONTE:EMB-CPATSA-2015-RESENDE] |
| Ciclo | Emerge da soma térmica. Referências de 33 dias após o transplante no verão e 39 no inverno, e cerca de 60 dias do plantio à colheita da crespa em campo | [FONTE:EMB-CPATSA-2015-RESENDE]; [FONTE:EMB-CNPH-2013-COT89] p. 2 |
| Calagem e adubação (Pará) | V2 = 70%; N 90 kg/ha em cobertura aos 7 e 14 dias após o transplante; P2O5 300, 200 ou 100 kg/ha e K2O 120, 90 ou 60 kg/ha pelas classes de Mehlich-1; 15 a 20 t/ha de esterco bovino ou composto; 1 kg/ha de B | [FONTE:EMB-CPATU-2020-FOLHOSAS] p. 298 e Tabela 1, p. 299 |
| Produtividade da água WP* | 15 g/m² (19 g/m² como limite superior) | [FONTE:MDPI-2018-KET]; [FONTE:MDPI-2026-ZHAI]; [FONTE:INTECH-2020-AMIROUCHE]; [PROVISÓRIO]; [VERIFICAR NA FONTE] no valor de Amirouche (§10, linha 20) |
| Cobertura máxima CCx | 81% | [FONTE:INTECH-2020-AMIROUCHE] Tabela 1; [PROVISÓRIO]; [VERIFICAR NA FONTE] |
| Cobertura inicial CC0 | densidade de plantas vezes área da muda | regra do AquaCrop [MODELO] |
| Crescimento e declínio do dossel CGC, CDC | 14,3 e 8,0% por dia de calendário, calibrados na Argélia; o motor usa o valor em graus-dia (item 8) | [FONTE:INTECH-2020-AMIROUCHE] Tabela 1; [PROVISÓRIO]; [VERIFICAR NA FONTE] |
| Estresse na expansão e nos estômatos | p_exp 0,25 a 0,55, p_sto 0,50, forma 3 | [FONTE:INTECH-2020-AMIROUCHE] Tabela 1; [PROVISÓRIO]; [VERIFICAR NA FONTE] |
| Índice de colheita de referência HIo | 95% | [FONTE:INTECH-2020-AMIROUCHE] Tabela 1; [PROVISÓRIO]; [VERIFICAR NA FONTE] |
| Curva crítica de N | %Nc = 4,56·DW^−0,357 (DW em t/ha de massa seca; válida de 0,9 a 3,4 t/ha). Alternativa espanhola %Nc = 3,39·DMP^−0,22 | [FONTE:ISHS-2003-TEI]; [FONTE:AAB-2025-SUAREZREY]; [PROVISÓRIO] |
| Eficiência de uso da radiação RUE | 1,44 g/MJ de radiação total interceptada, até 40 dias após a emergência | [FONTE:ANNBOT-1996-TEI]; [PROVISÓRIO]; [VERIFICAR NA FONTE] na base de radiação (§10, linha 19) |
| Coeficiente de extinção k | 0,60 até a conferência na fonte (§10) | [FONTE:ANNBOT-1996-TEI] [VERIFICAR NA FONTE]; [PROVISÓRIO] |
| Ky | não é parâmetro. Teste de validação com valor central 1,17 (lisímetro) e faixa de 0,9 a 1,4; valores publicados de 0,69 a 2,26 | [FONTE:ISHS-2022-ROUPHAEL]; [FONTE:SJAR-2008-KUSLU]; 0,69 e 2,26 em [FONTE:GESPFL-2023-CEREZ]; 0,88 em [FONTE:CTNS-2016-KIRNAK]; nenhum estudo brasileiro |

1. Não há calibração brasileira do AquaCrop para alface. A alface não consta do catálogo do AquaCrop [FONTE:MDPI-2018-KET].
2. O KcTr,x de 0,85 de Amirouche [FONTE:INTECH-2020-AMIROUCHE] [VERIFICAR NA FONTE] é menor que o Kc médio de 1,05 de Marouelli. O pacote deriva o KcTr,x do Kcb do FAO-56 e guarda 0,85 só como teste [INFERÊNCIA].
3. Na fase 1 o Ky não entra no cálculo, porque a resposta ao déficit emerge do Ks e do WP*. O teste de validação exige que a inclinação entre perda relativa de produção e déficit relativo de ET fique entre 0,9 e 1,4, perto do valor de lisímetro de 1,17 [INFERÊNCIA].
4. **Conflito de tensão.** O capítulo de manejo da Embrapa lista alface com 20 a 50 kPa em aspersão, citando Sammis (1980) [FONTE:EMB-CNPH-2011-CAP5]. As Circulares 57 e 69, mais recentes e específicas para hortaliças, indicam 10 a 20 kPa e 15 kPa. O pacote usa as circulares.
5. **Temperatura-base e soma térmica andam em par.** A soma térmica só vale com a Tb que a gerou. Fernandes et al. calcularam 898 e 1050 °C·dia com 8 °C até o transplante, citando Brunini [FONTE:RBMET-2019-FERNANDES]. O resumo de Brunini dá 6 °C [FONTE:BRAGANTIA-1976-BRUNINI]. Somar com 6 °C e comparar com 898 °C·dia acumula cerca de 2 °C·dia a mais por dia na sementeira e encurta o ciclo sem causa física. O pacote usa o par de Fernandes. O valor de Brunini fica registrado como divergência e só entra se a soma for recalculada com ele a partir de dados diários (decisão 61).
6. **Manejo prático.** Cartilha da Embrapa Amapá manda irrigar a alface quando a média dos tensiômetros passar de 20 kPa e parar quando o de 10 cm marcar 5 a 10 kPa [FONTE:EMB-CPAFAP-2011-TENSIOM]. Ela serve de regra didática da campanha.
7. Um valor de 410 °C·dia atribuído a Brunini em relatório português não foi verificado e não deve ser usado.
8. **Dossel em graus-dia.** No modo calendário do AquaCrop o CGC e o CDC embutem a temperatura do local de calibração. O motor usa o modo em graus-dia, que responde à temperatura do município simulado. A conversão exige a temperatura diária da calibração argelina ou os valores em graus-dia do manual 7.3 (fila). A conversão divide o valor de calendário pelos graus-dia médios por dia do período de calibração. Esse dado ainda precisa ser achado no capítulo [VERIFICAR NA FONTE]. Pela forma CC = CC0·e^(CGC·t), a divisão é exata só com graus-dia diários constantes. O AquaCrop reajusta os parâmetros pelos tempos até cada estádio com a série diária. Por isso a conversão é [MODELO] e usa o relógio do dossel (Tb 7 °C e Tu 30 °C) e o mesmo método de cálculo dos graus-dia. O valor convertido fica [PROVISÓRIO] (decisão 62).

### 4.4 Curve Number
O escoamento diário segue o método do NRCS. S = 25400/CN − 254 em mm, Ia = 0,2·S e Q = (P − Ia)²/(P − Ia + S) quando P passa de Ia (Eq. 10-9, 10-10 e 10-13) [FONTE:NRCS-2004-NEH630-CH10]. O núcleo aplica o CN só à chuva, porque a Eq. 85 do FAO-56 desconta o escoamento só da precipitação [FONTE:FAO-1998-FAO56]. A perda por escoamento da água aplicada vem da eficiência do método de irrigação (§4.5).

Sartori, Lombardi Neto e Genovez classificam os solos brasileiros nos grupos hidrológicos A a D (Tabela 4) e aplicam o método numa microbacia com CN de 80,9 [FONTE:RBRH-2005-SARTORI1] [FONTE:RBRH-2005-SARTORI2]. Não há CN brasileiro para canteiro. O pacote usa culturas em linha retas em boa condição (CN 67, 78, 85 e 89 nos grupos A a D) e pousio em solo nu (77, 86, 91 e 94) [FONTE:NRCS-1986-TR55] Tabela 2-2b, p. 2-6, com o grupo de Sartori, como [PROVISÓRIO].

O SoilWat do APSIM parte de um CN de solo nu, reduz o CN pela cobertura e pelo preparo (cn_red) e desfaz a redução do preparo com a chuva acumulada (cn_rain) [FONTE:APSIM-2020-SOILWAT]. A mesma documentação descreve a evaporação de Ritchie em dois estágios (U e CONA; exemplo U = 6 mm e CONA = 3,5) e a drenagem em cascata SWCON·(SW − DUL), adotadas como referência da fase 2. O código do APSIM não entra no projeto. Só as equações publicadas são reimplementadas (decisão 55).

### 4.5 Eficiência de irrigação

| Método | Faixa publicada | Fonte | Padrão do pacote |
|---|---|---|---|
| Gotejamento | 80 a 95% (75 a 95% na Tabela 1 da CT51) | [FONTE:EMB-CNPH-2011-CT98] p. 7; [FONTE:EMB-CNPH-2007-CT51] p. 3 | 0,90 |
| Superfície (sulco) | 40 a 70% | [FONTE:EMB-CNPH-2011-CT98] p. 7 | 0,60 |
| Aspersão convencional | 60 a 75% portátil e semiportátil; 70 a 85% fixa | [FONTE:EMB-CNPH-2007-CT51] Tabela 1, p. 3 | 0,70 (portátil, a do canteiro) [INFERÊNCIA] |
| Microaspersão | não consta da Tabela 1 da CT51; a Tabela 1 da CT98 não sai na extração do texto | [FONTE:EMB-CNPH-2011-CT98] p. 8 | pendente |
| Regador | sem fonte | nenhuma | 0,85 [INFERÊNCIA] |

A perda (1 menos a eficiência) é particionada em deriva e evaporação, percolação e escoamento. Assim ela fecha o ledger e alimenta a drenagem e a lixiviação de nitrogênio.

### 4.6 Capacidade de campo
A literatura brasileira de IHO usa a capacidade de campo a −10 kPa. Solos arenosos usam −6 kPa. O valor de −33 kPa é convenção norte-americana e subestima a capacidade em Latossolos. O pacote guarda os pontos da curva de retenção (−6, −10, −33, −100 e −1500 kPa) ou os parâmetros de van Genuchten, mais um campo `fc_potential_kPa` por classe (padrão −10, e −6 se a areia passar de 70%). O motor calcula θCC pela curva e nunca lê número solto.

A base HYBRAS reúne 445 perfis e 1075 amostras de solos brasileiros com parâmetros de van Genuchten e funções de pedotransferência brasileiras [FONTE:VZJ-2018-HYBRAS]. Ela é a fonte padrão da curva de retenção por classe e textura. Trabalho derivado mostra que a sucção da capacidade de campo medida no campo depende da textura e da gênese do solo. O valor fixo de −10 kPa é uma simplificação operacional [MODELO]. O uso de −6 kPa em solo arenoso ainda não tem fonte primária.

### 4.7 Clima
**Forçante padrão.** A grade diária BR-DWGD cobre todo o Brasil em 0,1°, com chuva, temperaturas, radiação, umidade, vento e ETo [FONTE:IJOC-2022-XAVIER]. O artigo descreve a grade de 1961 a 2020. A versão v3.2.4, de 1961 a 2025, vem da página do autor, como anota o registro, e não do artigo. Na Etapa V vale a célula da grade que contém o ponto da medida (§3.0, item 3). A estatística diária por município publicada no Zenodo vem da versão 3.2.3 da grade, de 1961 a março de 2024 [FONTE:ZENODO-2024-BRDWGDMUN]. A série da campanha fica a decidir antes da Etapa C, entre a célula da v3.2.4 e a média municipal da v3.2.3. A média municipal difere do forçante validado na escala e na versão [INFERÊNCIA]. O núcleo recalcula a ET0 do FAO-56 a partir das variáveis da grade e compara com a ETo da grade como teste. A grade é interpolada das estações do INMET e dos pluviômetros da ANA, então a comparação com essas estações mede só a perda por interpolação [MODELO]. O núcleo trata a RH da grade como a RHmean da Eq. 19 do FAO-56 [MODELO] e recusa o dia com Tmax menor que Tmin. As regras 1 e 8 da ligação do `run_scenario` no `engine/native/README.md` dão o motivo e o que o V4 mede.

**Gerador do modo semiaberto.** O ClimaBR usa cadeia de Markov e só dados pluviométricos [FONTE:RBEAA-2005-OLIVEIRA]. Para o semiárido a recomendação é Markov de primeira ordem com quantidades em exponencial mista (Wilks 1998), que captura melhor a cauda de eventos grandes que gera escoamento e erosão. O teste de aceitação é o comprimento dos veranicos. Ordem maior só entra se esse teste falhar. Parâmetros por estação do INMET e por mês. O gerador só roda no modo semiaberto (decisão 40).

### 4.8 Plantas daninhas na alface
1. Com 5% de perda tolerada, o período total de prevenção da interferência na alface Solaris foi de 21 dias após o transplante. A convivência no ciclo todo reduziu a produtividade em 25% [FONTE:SEMINA-2010-GIANCOTTI].
2. Espécies dominantes no mesmo trabalho. *Bidens pilosa*, *Amaranthus hybridus*, *Oxalis corniculata*, *Euphorbia heterophylla*, *Commelina benghalensis* e *Lepidium virginicum* [FONTE:SEMINA-2010-GIANCOTTI]. A fonte também lista *Spinacia oleracea* (p. 1301 e resumo), que é hortaliça e não daninha. O pacote não a usa até a fonte ser esclarecida [VERIFICAR].
3. Em três cultivares, o período anterior à interferência foi de 1 a 3 dias, o período total de prevenção de 35 a 37 dias e o período crítico de 2 a 37 dias (Elisa), 3 a 37 dias (Lucy Brown) e 3 a 35 dias (Solaris) após o transplante. A convivência total reduziu a produtividade em 48, 40 e 33% [FONTE:HB-2023-DARIVA]. Os resultados do mesmo artigo dão 48,3% (Elisa), 40,8% (Lucy Brown) e 35,5% (Solaris). O pacote guarda as duas leituras e cita o resumo e os resultados.
4. A janela de controle do jogo começa logo depois do transplante e vai até 35 a 37 dias, conforme a cultivar. O relatório de safra explica a perda quando o controle cai fora dela [INFERÊNCIA].
5. A hipérbole de Cousens é Pp = i·X/[1 + (i/a)·X], com i a perda por planta quando a densidade tende a zero e a a perda máxima [FONTE:PD-2020-FRANDOLOSO] eq. 2, p. 3. Ela relaciona perda e **densidade**. Os dois estudos acima relacionam perda e **tempo de convivência**. Os valores de i e a para alface e os parâmetros de crescimento das daninhas não foram encontrados.
6. **Modelo da fase 1.** A perda vem da curva de produtividade relativa em função dos dias de convivência e dos dias de controle, ajustada nos estudos de período crítico [FONTE:HB-2023-DARIVA] [FONTE:SEMINA-2010-GIANCOTTI]. Dariva et al. ajustam na convivência uma exponencial de três parâmetros, y = y0 + a·e^(−b·x), e uma reta na série de controle, sem publicar os coeficientes [FONTE:HB-2023-DARIVA]. Os coeficientes só saem por digitalização da figura e entram como [INFERÊNCIA]. O artigo de Dariva é paginado como e2566. Giancotti et al. ajustam a curva de Boltzmann Y = A2 + (A1 − A2)/(1 + e^((x − x0)/dx)), com A1 = 282,91 e A2 = 377,98 g por planta de massa fresca, x0 = 17,67 e dx = 2,18 (R² = 0,91), e não estimam o período anterior à interferência [FONTE:SEMINA-2010-GIANCOTTI] Fig. 2, p. 1303. A p. 1302 do mesmo artigo define A1 como a produtividade máxima das parcelas no limpo e A2 como a mínima das parcelas em convivência, o contrário dos números da Fig. 2. A legenda da Fig. 2 fala em período de convivência, e o texto da p. 1303 analisa o controle depois dos 21 dias após o transplante. O pacote lê a curva como série de controle [INFERÊNCIA] e usa os números publicados na figura. O motor usa Y/A2 como produtividade relativa [MODELO]. Os dois ensaios tinham cerca de 11 plantas de alface por m² (24 plantas em 2,16 m² em Londrina e 36 em 3,24 m² em Maringá). O padrão do pacote é 16 plantas por m². Uma cultura mais densa compete melhor, então a curva tende a superestimar a perda nesse padrão [INFERÊNCIA]. Cada curva do pacote guarda densidade, cultivar, local e época. A mesma cultivar Solaris teve período total de prevenção de 21 dias em Londrina e de 35 dias em Maringá. O pacote guarda as duas leituras com local e estação. Cousens volta na fase 2 como teste de validação da daninha com o código da planta (§7.6) [INFERÊNCIA].

### 4.9 Erosão
1. **Fator topográfico.** LS = 0,00984·L^0,63·S^1,18, com L em metros e S em porcentagem, de Bertoni e Lombardi Neto (1999), para relevo suave ondulado a ondulado (Equação 5, p. 157) [FONTE:CCT-2015-NAKAO].
2. **Fator P.** Vale 1 sem prática conservacionista (p. 158). Plantio em contorno vale 0,50, 0,50, 0,60 e 0,70 e plantio em contorno com cordão vegetado vale 0,35, 0,35, 0,45 e 0,55 para declives de 2, 5, 10 e 15% (Tabela 2, p. 160) [FONTE:CCT-2015-NAKAO].
3. **Fator C.** Vai de 0 (solo protegido) a 1 (solo exposto) (p. 158) [FONTE:CCT-2015-NAKAO]. Valores de C para hortaliças e K por classe de solo ainda não foram transcritos.
4. **MUSLE.** Y = 11,8·(Q·qp)^0,56·K·C·P·LS, com Y em t, Q em m³ e qp em m³/s (Williams 1975, reapresentada em [FONTE:JRM-1984-SMITH]).

## 5. Solo físico e descompactação biológica

Estados por camada. Densidade Ds, fração de bioporos contínuos fbio e rugosidade RR. Todos ficam em vetores de `double` do núcleo C++.

1. **Resistência à penetração.** RP = a·θ^b·Ds^c (forma de Busscher). RP sobe quando o solo seca e quando compacta. Por isso um veranico endurece o solo compactado. Num Latossolo Roxo sob plantio direto, RP = 0,0361·Ds^7,9683·θ^−2,2940, com RP em MPa, Ds em Mg/m³ e θ em m³/m³ (Equação 1, p. 577) [FONTE:RBCS-1998-TORMENA]. Num Latossolo Vermelho distrófico sob integração lavoura-pecuária, RP = e·θ^f·Ds^5,6262 com e e f iguais a 0,0123 e −1,2762 (0 a 0,10 m), 0,0049 e −1,8467 (0,10 a 0,20 m) e 0,0019 e −2,4172 (0,20 a 0,30 m) (Quadro 3) [FONTE:RBCS-2013-FIDALSKI]. O pacote guarda os coeficientes por classe de solo e camada.
2. **IHO.** Limite superior igual ao menor entre θCC e o θ com 10% de ar. Limite inferior igual ao maior entre θPMP e o θ em que RP chega ao valor crítico. Tormena et al. usaram RP de 2,0 MPa, CC a −0,01 MPa e PMP a −1,5 MPa [FONTE:RBCS-1998-TORMENA]. Fidalski et al. usaram RP de 2,5 MPa e CC a −80 hPa [FONTE:RBCS-2013-FIDALSKI]. O padrão do pacote é 2,0 MPa, e o valor crítico é parâmetro por classe de solo.
3. **Alongamento de raiz.** f_RP vale 1 até cerca de metade do valor crítico, cai linearmente até zero no crítico e a eficiência é f = fbio + (1 − fbio)·f_RP. Raízes da cultura seguinte passam pelos bioporos. Isso explica sem regra especial por que o plantio direto tolera RP maior.
4. **Estresse hídrico (fase 3).** O Ks usa o IHO no lugar de (CC − PMP). O mesmo solo com o mesmo θ pode estressar a planta se estiver compactado.
5. **Compactação por tráfego.** ΔDs = (Ds_max − Ds)·[1 − exp(−σ/σ_c(θ))]·α. A tensão σ é carga sobre área de contato. A tensão crítica σ_c cai com a umidade, então solo úmido compacta mais. É redução de baixa complexidade de Söhne e SoilFlex **proposta pelo projeto** [INFERÊNCIA].
6. **Descompactação.**
   1. Preparo leva Ds ao valor solto, eleva RR e reduz o CN. Depois a reconsolidação é exponencial com a chuva acumulada.
   2. Raízes formam bioporos segundo dfbio/dt = β·(incremento diário de raiz pivotante na camada)·(1 − fbio/fbio_max) − fbio/τ. O parâmetro β é da espécie e τ é a persistência do canal. A densidade do solo não muda numa estação (dDs/dt = 0). O efeito da raiz entra pela macroporosidade e pelos bioporos, que reduzem a RP e aumentam a infiltração [MODELO].
   3. Ciclos de umedecimento e secagem entram como termo pequeno proporcional à argila.
7. **Base empírica.** Num Latossolo muito argiloso compactado sob plantio direto, o nabo forrageiro dobrou a macroporosidade média de 0 a 0,20 m, manteve a RP em até 1,6 MPa contra mais de 2,0 MPa na testemunha e aumentou a infiltração em cerca de 46%, cerca de 4 meses depois do manejo do nabo. A densidade do solo não teve diferença significativa. Cada aumento de 0,01 m³/m³ de macroporosidade correspondeu a cerca de 0,1 MPa a menos de RP (R² = 0,89) [FONTE:RBCS-2008-NICOLOSO].
8. **Calibração.** O nabo forrageiro é a única espécie calibrada. Ele usa as três respostas acima como alvo. Sob alta compactação, o nabo penetra mais que a colza e o centeio [FONTE:PLSOIL-2010-CHEN], e raízes da cultura seguinte usam os canais deixados por ele [FONTE:SSSAJ-2004-WILLIAMS]. Num Argissolo franco-arenoso a crotalária não melhorou densidade nem macroporosidade superficiais, mas superou a escarificação mecânica na condutividade saturada [FONTE:RBCS-2004-ABREU]. Por isso o efeito da crotalária na RP fica fraco e o efeito na condutividade fica ligado. Braquiária, milheto e guandu ficam desligados até haver dado. Raízes de plantas de cobertura crescem normalmente até Ds de 1,75 Mg/m³, têm restrição média até 1,85 Mg/m³ e deformação significativa acima disso [FONTE:RBCS-2008-REINERT].
9. **Lacuna.** A persistência do efeito depois do manejo (τ) não foi quantificada em nenhuma fonte verificada. Uma revisão australiana lembra que a perfuração biológica só se comprova medindo tamanho, número e continuidade dos poros [FONTE:AJSR-1995-CRESSWELL]. É o maior risco de credibilidade da fase 3.

Mapa entre ação e estado.

| Ação | Malha | Estado agronômico |
|---|---|---|
| Arar ou enxada rotativa | eleva e aplaina, RR sobe | Ds solta, CN cai, mistura resíduos e calcário na camada |
| Encanteirar | sulcos e cristas | armazenamento em depressão sobe, drenagem lateral |
| Cavar | depressão local | remove e realoca massa de solo (ledger de solo) |
| Tráfego | trilha de 1 a 3 cm | Ds sobe, CN sobe |

## 6. Solo químico e formação de compostos

A interface do módulo é constante nas fases. Ele expõe N, P e K alocáveis, pH, fator de toxidez e condutividade elétrica. Cada fase acrescenta compartimentos e reações atrás dessa interface.

1. **Fase 1.** Laudo (SB, CTC, V%, H+Al, Al) e nitrogênio mineral com lixiviação L = D·[NO₃]/θ.
2. **Fase 2.** Dose NC (t/ha) = (V2 − V1)·T/PRNT. Cinética por classe (§4.1). Estequiometria em cmolc. O CaCO₃ dissolvido soma Ca e Mg à SB e reduz H+Al e Al. O Al³⁺ neutralizado precipita como Al(OH)₃, um compartimento inerte. O pH vem de a + b·V. A saturação por Al reduz o alongamento de raiz e soma efeito ao f_RP. Na subsuperfície o gesso dissolve por limite de solubilidade, leva Ca e reduz Al sem mudar o pH. É um fenômeno emergente didático.
3. **Fase 3. Troca e salinidade.** Razão de sódio trocável ESR = k_G·SAR, com SAR = Na/√((Ca+Mg)/2) em mmolc/L. O USDA Handbook 60 dá k_G = 0,01475, valor estrangeiro **provisório**. Balanço de sais no *bucket* e redução de produtividade de Maas e Hoffman, com limiar 1,3 dS/m e 13% por dS/m para alface (FAO, a partir do FAO-29). A fração de lixiviação é LR = CEw/(5·CEe_t − CEw).
4. **Fase 3. Fósforo.** Dois compartimentos, lábil e fixado (Fe e Al), com Langmuir e capacidade parametrizada pelo fósforo remanescente. A transferência lenta de primeira ordem faz a adubação fosfatada em Latossolo argiloso perder disponibilidade de forma realista. Em pH acima de 7 entra um compartimento análogo de Ca-P.
5. **Fase 3. Húmus (Hénin–Dupuis).** Resíduo fresco R decompõe com k_R·f(T)·f(θ). Uma fração h vira húmus H e o resto vira CO₂, que sai pelo ledger de carbono. dH/dt = h·k_R·R − k_H·f(T)·f(θ)·H e a mineralização de N é k_H·H/(C:N). Ácidos fúlvicos, húmicos e humina são **partição diagnóstica** de H, usada só no laudo didático. As constantes entre frações não são bem identificadas e estados mal identificados desestabilizam o acoplamento (C5).
6. **Fase 4.** Disponibilidade de Fe, Mn, Zn e Cu como função de pH e matéria orgânica, com a quelação amortecendo a queda em pH alto.
7. **Especiação.** PHREEQC em tempo real não serve. Exige iteração de Newton com dezenas de espécies por célula, pode não convergir (C5) e depende de constantes de superfície que não existem para os solos-alvo (C3). A alternativa é rodar o PHREEQC **offline** para poucas classes de solo e gerar tabelas de consulta de custo constante.

## 7. Planta e daninhas

A fase 1 usa o AquaCrop simplificado. A interface já aceita o híbrido da fase 2.

1. **Luz (árbitro).** Para as espécies i de uma célula com área foliar LAI_i e coeficiente k_i, a fração total interceptada é F = 1 − exp(−Σ k_i·LAI_i). A parte da espécie i é F·(k_i·LAI_i)/Σ(k_j·LAI_j). Na fase 3 refina-se por estratos de altura.
2. **Biomassa limitada por luz.** B_L,i = RUE_i·Rs·F_i·f(T)·f(N), com Rs a radiação global do dia. O resumo de Tei et al. cita coeficientes de atenuação para PAR e para radiação total, e a base do RUE de 1,44 g/MJ ainda não foi confirmada no texto completo [FONTE:ANNBOT-1996-TEI] [VERIFICAR NA FONTE]. A equação usa Rs, a radiação total. Se o RUE tiver sido medido sobre PAR e entrar aplicado a Rs, a biomassa sai com cerca do dobro do valor, e a luz quase nunca limita. O k precisa estar na mesma base do RUE. As duas leituras de k (0,60 e 0,655) podem ser o par radiação total e PAR. Todo RUE do pacote declara a base de radiação e o motor converte para Rs (decisão 63).
3. **Biomassa limitada por água.** B_W,i = WP*_i·Tr_alloc,i/ET0.
4. **Crescimento.** ΔB_i = min(B_L,i, B_W,i). É a lei de Liebig entre dois recursos co-limitantes. Com água farta a luz manda e aparecem sombreamento, densidade e competição por luz. Na seca a água manda e o modelo volta ao comportamento do AquaCrop.
5. **Nitrogênio.** A demanda é a concentração crítica vezes ΔB. A alocação vem do árbitro de N. O fator f(N) = N_alocado/N_demanda limita o RUE no dia seguinte.
6. **Daninhas** têm dois modelos separados [INFERÊNCIA] (a validar).
   1. **Crescimento.** A daninha emerge do banco de sementes do solo como densidade esperada (`ARQUITETURA_SIMULACAO` §8). A emergência segue a temperatura e a umidade do solo. Depois cresce com o mesmo código da planta e parâmetros próprios (temperatura-base, RUE, WP*, k, altura máxima, profundidade de raiz). Nenhuma regra desse modelo cita a cultura. A daninha nasce num canteiro vazio e cresce do mesmo jeito.
   2. **Competição.** A daninha e a cultura retiram luz, água e nitrogênio do mesmo estoque da célula. Os árbitros dos itens 1, 3 e 5 dividem cada recurso. O nitrogênio que a daninha absorve sai do ledger e falta à cultura. A perda da cultura nasce dessa divisão. A daninha também perde quando a cultura a sombreia, pela mesma regra de luz.
   3. **Validação.** A hipérbole de Cousens e as curvas de convivência da §4.8 passam a ser **testes de validação**. O simulador deve reproduzir a perda hiperbólica ao variar a densidade de daninhas e a forma da curva ao variar os dias de convivência. Se não reproduzir, os parâmetros estão errados.
   4. A fase 1 usa a curva de convivência como atalho, porque os parâmetros de crescimento e de emergência das daninhas ainda não têm fonte (§10, linha 10).

## 8. Terreno e encosta

1. **Propriedade.** Terrain3D 1.1.x (GDExtension em C++, licença MIT). A versão 1.1.0 suporta Godot 4.5 a 4.8 e o renderizador Compatibility [FONTE:GH-2026-TERRAIN3D110]. A série 1.x edita na CPU e a série 2.x não vai suportar o Compatibility [FONTE:TOKISAN-2025-T3DGPU]. A versão fica fixada na 1.1.x. Resolução de cerca de 1 m.
2. **Canteiro.** Malha própria (`ArrayMesh`) em grade de 5 cm. Um canteiro de 1,2 por 10 m tem 4800 vértices, regenerados na CPU em milissegundos apenas no evento de edição e nunca por quadro.
3. **Colisão.** `HeightMapShape3D` por canteiro em 10 cm, atualizado só ao fim da ação.
4. **Grade agronômica** de cerca de 1 m² por canteiro, separada da grade visual. Cada ação escreve a variação de altura na malha e os estados na célula (§5).
5. **Escoamento (fase 1).** CN diário por célula.
6. **Roteamento na encosta (fase 3).** D8 em grade de 1 a 2 m, com as células ordenadas por cota uma vez a cada edição do terreno. Numa passada de cima para baixo o escoamento de cada célula vira entrada da vizinha de jusante, que infiltra até o déficit do próprio *bucket*. É determinístico, conservativo em inteiros e sem restrição de CFL.
7. **Erosão por evento (MUSLE).** Sed = 11,8·(Q·q_p)^0,56·K·C·P·LS (Williams 1975). O fator LS segue Bertoni e Lombardi Neto. Os valores de P para plantio em contorno, cordões de vegetação e terraços vêm do livro e **precisam de conferência**.
8. **Terraços e curvas de nível** são geometria na malha e aparecem no D8 como interrupções do comprimento de rampa. O fator P só se aplica a práticas que não existem na malha.
9. Onda cinemática e *virtual pipes* exigem subpassos de CFL e ficam para a água visual da fase 4, sem efeito no ledger.

## 9. Jogos de referência

Qualidade das fontes baixa. Vêm de guias e fóruns de comunidade.

1. **Medieval Dynasty.** Não há fertilidade de longo prazo e a rotação não tem efeito agronômico. O adubo prepara cada parcela antes do plantio. Dez unidades de podridão ou duas de esterco viram um adubo. Rega, daninhas e porcentagem de fertilidade **não foram confirmados**.
2. **Farming Simulator 25.** O jogo permite de 1 a 28 dias por mês. Com 1 dia por mês, dormir uma noite avança um mês de calendário agronômico [FONTE:WIKIGG-2024-FS25MANUAL]. O simulador-agro não copia isso. O dia agronômico é físico e a aceleração vem só do multiplicador, do dormir e do pular até o evento (decisão 45). Bônus aditivos fixos. Calcário soma 15% a cada cerca de três colheitas, campo sem daninhas soma 20%, duas adubações somam 22,5% cada, aração soma 15% e rolagem soma 2,5%. Rotação detalhada, pH e N, P e K aparecem em *mods*. Escala de tempo, sono e duração do dia **não foram verificados**.
3. **Lição de projeto.** Os dois jogos usam bônus sem estado. O simulador-agro faz esses efeitos nascerem de estados (pH por V%, daninha por competição, adubo por compartimentos). Os *mods* do Farming Simulator mostram demanda por isso.

## 10. Lacunas abertas e riscos

| # | Lacuna | Situação | Próximo passo |
|---|---|---|---|
| 1 | Ky e calibração do AquaCrop da alface no Brasil | Só estudos estrangeiros [PROVISÓRIO] | Derivar Ky de experimento brasileiro de lâminas com ETa por tratamento |
| 2 | Recomendação estadual de N, P e K para alface | Pará registrado [FONTE:EMB-CPATU-2020-FOLHOSAS]; o Boletim 100 de 2022 do IAC é vendido e fica fora do registro; manual RS/SC sem a tabela transcrita | Tabela da alface do CQFS-RS/SC 2016 e da 5ª Aproximação MG |
| 3 | Temperatura máxima, pendoamento e queima de bordas da alface tropical | Faixa térmica e máxima tolerável com fonte da Embrapa (§4.3); queima de bordas sem dado | Embrapa Hortaliças (queima de bordas) |
| 4 | Eficiência do regador e da microaspersão | Aspersão com fonte (§4.5); regador e microaspersão sem fonte | Ler a Tabela 1 da CT98 pela imagem da página; procurar dado de regador |
| 5 | Página da equação pH–V; outras mineralogias; pH em CaCl₂ | Equação atribuída a Raij 1979 por fonte secundária | PDF de Raij 1979 e de Guarçoni 2017 |
| 6 | Cinética do calcário por classe granulométrica | Só RE legal e Fageria 2014 | Incubações brasileiras |
| 7 | DT50 de agrotóxicos medido no Brasil | Correções FOCUS confirmadas; DT50 do PPDB [PROVISÓRIO] | Revisões brasileiras; termos do PPDB |
| 8 | Descompactação por braquiária, milheto e guandu; persistência τ | Só nabo calibrado | Calonego e Rosolem; Silveira Junior et al. 2012 |
| 9 | Fatores C de hortaliças e K por classe de solo | P e LS confirmados | Teses abertas com a tabela de Bertoni e Lombardi Neto |
| 10 | Parâmetros das daninhas comuns em horta (emergência do banco de sementes por temperatura e umidade do solo; Tb, RUE, k, WP*, altura e raiz) e Cousens i e a para alface | Forma de Cousens com fonte; nenhum valor encontrado; a fase 1 usa a curva de convivência como atalho (§7.6) | *Planta Daninha*, *Horticultura Brasileira*, *Weed Research* |
| 11 | Dados observados para os cenários de referência, temperatura do solo e mineralização | Os cinco cenários têm candidato no catálogo da §3.0, item 3. Nenhum cenário tem a série da célula da BR-DWGD extraída nem θCC e θPM com fonte e local. O catálogo tem tabelas transcritas em `semiarido-pesqueira-pe`, `sudeste-piracicaba-sp`, `sul-eldorado-do-sul-rs` e `amazonia-km77-pa`. Em `cerrado-planaltina-df` nada foi transcrito. A variável observada do semiárido, do Cerrado e do Sudeste existe só em figura. A do Sul está em tabela e em figura. A da Amazônia está nos CSV da torre, ainda não abertos. A janela da Amazônia segue a decisão 84. O fato descritivo de cada fonte fica nas notas e nas pendências dela no registro `docs/referencias/fontes.json`. A tarefa de cada cenário fica nas `pendencias` dele no catálogo. A temperatura do solo tem candidata em `amazonia-km77-pa`. A mineralização não tem candidato | No V3 (documento 22), decidir as linhas 23 e 24 e fixar o limite de aceite de cada variável observada. Antes do V4, cumprir as `pendencias` de cada cenário no esquema 2 (decisão 82). Os parâmetros de solo com fonte e local entram no esquema 2 e são cobrados no V5, que valida o balanço hídrico. Procurar incubações de mineralização de N em solos brasileiros |
| 12 | Classes de aceite do índice c (Camargo e Sentelhas 1997) | Fonte primária não encontrada; item da fila para o passo V3 | Revista Brasileira de Agrometeorologia |
| 13 | Colunas do CSV do Agrofit | Base registrada; colunas não conferidas | Abrir o cabeçalho pelo navegador |
| 14 | Itens da fila de verificação | Contagem no `STATUS`, cada item com a etapa que o usa; o único da fase 1 é Parton e Logan (acesso fechado, passo D8) | Ver campo `etapa` da fila |
| 15 | Custo real por célula | Estimativa de ordem de grandeza | Benchmark no passo D1b |
| 16 | N mineral inicial do canteiro | O laudo de rotina não traz nitrato | Valor de referência por classe de solo em publicação da Embrapa |
| 17 | Coeficientes da curva de convivência da alface | Formas conhecidas (exponencial em Dariva, Boltzmann em Giancotti); coeficientes de Dariva não publicados. Os números da Boltzmann de Giancotti conferem na Fig. 2, p. 1303 [FONTE:SEMINA-2010-GIANCOTTI]. A p. 1302 define A1 e A2 ao contrário desses números, como anota a pendência do registro. A legenda da Fig. 2 diz convivência e o texto da p. 1303 analisa o controle. A leitura como série de controle é [INFERÊNCIA] (§4.8) | Digitalizar a figura de Dariva 2023; confirmar com os autores ou com outra fonte a série da curva de Giancotti 2010 |
| 18 | CGC e CDC da alface em graus-dia | Só valores de calendário da Argélia | Anexos do manual 7.3 do AquaCrop ou dados diários da calibração |
| 19 | Coeficiente de extinção k (0,60 ou 0,655) e base de radiação do RUE de 1,44 g/MJ | Duas leituras de k em Tei 1996 [FONTE:ANNBOT-1996-TEI]; o resumo não declara a base do RUE e o texto completo é fechado [VERIFICAR NA FONTE] | Conferir no artigo |
| 20 | Valores da Tabela 1 de Amirouche 2020 (Tb, Tu, CCx, CGC, CDC, p_exp, p_sto, HIo, WP* de 19 g/m² e KcTr,x de 0,85) | O texto [FONTE:INTECH-2020-AMIROUCHE] não abriu pelo IntechOpen nem pelo DOI; os valores vêm de leitura anterior e não foram conferidos [VERIFICAR NA FONTE] | Outro acesso ao capítulo ou a tese de origem |
| 21 | Camada evaporante do balanço hídrico | A camada inteira de 0,25 m faz o papel da camada evaporante [MODELO]. O Ze do FAO-56 vai de 0,10 a 0,15 m [FONTE:FAO-1998-FAO56] cap. 7, Eq. 73, e o TEW sai de 1,7 a 2,5 vezes maior. O erro dessa escolha não tem um sinal só. Num período seco a camada inteira guarda mais água evaporável e a evaporação acumulada sobe. Depois de chuva pequena em solo seco a evaporação cai, porque o Kr sobe 1/(TEW − REW) por mm infiltrado e esse passo fica menor com o TEW maior [MODELO]. O Kr usa a água do início do dia, antes da chuva do dia. É a opção de chuva tarde das notas do Exemplo 35 do FAO-56 cap. 7 [FONTE:FAO-1998-FAO56] [MODELO]. Dois cenários medem a evaporação do solo nu. O Sul usa microlisímetro de 0,15 m de diâmetro e de altura [FONTE:PAB-2010-DALMAGO]. O valor diário do microlisímetro foi em média 11% maior que o do lisímetro de pesagem numa lavoura de milho, com os microlisímetros a 15 cm da linha de plantas dentro do lisímetro, de 06/01 a 02/02/2005 [FONTE:PAB-2010-DALMAGO] p. 783 e Fig. 3, p. 789. Esse viés foi medido sob o dossel e não se transfere sem ressalva ao preparo sem plantas [INFERÊNCIA]. O Sudeste usa lisímetro de pesagem de 0,80 m de profundidade, e a evaporação diária sai da diferença de massa à meia-noite [FONTE:USP-2005-QUAGLIA] | No passo V5, medir o erro num período seco e depois de chuva pequena em solo seco, comparar a evaporação simulada com a do Sul e a do Sudeste, medir o efeito do Kr com a água do início do dia e separar a camada evaporante se o erro passar do limite de aceite |
| 22 | Kcb da alface para derivar o KcTr | O `BASE_MODELOS` só tem o Kc simples de Marouelli; o Kcb da Tabela 17 do FAO-56 não foi transcrito com local | O curador transcreve o Kcb inicial, médio e final com a tabela e a página do FAO-56 |
| 23 | Unidade da umidade observada no semiárido (escolha do V3) | O eixo das Figs. 6 e 7 (p. 299) e da Fig. 9 (p. 300) diz umidade do solo em g/g. A Eq. 1 trata θ como conteúdo volumétrico, a Eq. 2 dá θr e θs em m³ m⁻³ (p. 296), e a Tabela 4 dá θr e θs em cm cm⁻¹ (p. 297) [FONTE:AGRARIA-2015-SILVA]. A Fig. 7 põe a umidade medida e a simulada pelo Hydrus-1D no mesmo eixo, e a Fig. 8 (p. 299) faz a regressão direta de uma contra a outra. O texto não descreve conversão entre as duas. A Fig. 4 (p. 297) dá a umidade em % sem a base declarada. As opções são três. (1) Ler o eixo como m³ m⁻³, do jeito que o artigo usa na comparação com o Hydrus-1D, e tratar o rótulo g/g como erro de rótulo [INFERÊNCIA]. (2) Converter a umidade gravimétrica em volumétrica pela densidade do solo do horizonte Bt1, que vai de 17 a 92 cm e contém a sonda de 20 cm (Tabela 1, p. 295) [INFERÊNCIA]. (3) Pedir aos autores a série e a unidade antes do V5. Duas evidências pesam na escolha. A primeira é a base da Fig. 4, que pesa a favor da opção 1. A Tabela 3 (p. 297) dá θs = 0,30 e θr = 0,02 cm³ cm⁻³, α = 3,631 kPa⁻¹, n = 1,132 e m = 0,117 para o ajuste da curva da Fig. 4 [FONTE:AGRARIA-2015-SILVA]. A Eq. 2 (p. 296) tira o m da relação m = 1 − 1/n de Mualem (p. 296), e o m da Tabela 3 é esse valor arredondado (conta). Pela Eq. 2 com esses parâmetros e m = 1 − 1/n, θ sai em cerca de 0,149, 0,124 e 0,110 cm³ cm⁻³ a 100, 500 e 1500 kPa (conta). A curva da Fig. 4 passa por cerca de 14, 11 e 9,7% nessas tensões, por leitura visual. A curva é então 100 × θ volumétrico, com cerca de 1 ponto de diferença [INFERÊNCIA]. Em base gravimétrica, θ/Ds com a Ds de 1,73 g cm⁻³ do Ap daria cerca de 8,6, 7,2 e 6,4% (conta). O artigo usa θ volumétrico na curva de laboratório e no Hydrus-1D, e o rótulo g/g das Figs. 6, 7 e 9 fica isolado [INFERÊNCIA]. A segunda é que o teto da porosidade total não separa as opções 1 e 2. Com a Ds e a Dp da Tabela 1 (p. 295), 1 − Ds/Dp dá 0,350 no Ap e 0,356 no Bt1 (conta). O θs calibrado no Hydrus-1D, 0,38 (Tabela 4, p. 297, e p. 300), já passa desses dois valores [FONTE:AGRARIA-2015-SILVA]. O pico medido da parcela descoberta em 2012 está na curva PD da Fig. 6 (p. 299), perto de 0,22 por leitura visual [INFERÊNCIA]. Convertido pela opção 2 com a Ds de 1,74 g cm⁻³ do Bt1, ele daria cerca de 0,38 m³ m⁻³ (conta). Esse valor passa da porosidade total, mas fica perto do θs que o próprio artigo calibrou. O teste da porosidade deixa de pesar contra a opção 2 [INFERÊNCIA] | O V3 escolhe a opção e registra a decisão. A digitalização da Fig. 6 no esquema 2 confere o pico |
| 24 | Variável comparada no Sudeste e no Sul (escolha do V3) | No Sudeste o texto diz que as janelas dos dias 192 a 218 e 262 a 279 de 2003 não tiveram interferência da drenagem (p. 57) [FONTE:USP-2005-QUAGLIA]. A mesma seção atribui à drenagem o pico do dia 193 no Lis 1, a alta de Es + D do dia 263 nos dois lisímetros, o pico do dia 267 no Lis 1 e parte do efeito da irrigação do dia 271, e descarta o dia 266 do Lis 2 (pp. 57 e 58). A drenagem não foi medida de forma regular (p. 39). A p. 43 limita a perda por drenagem às primeiras 24 h depois da aplicação de água. A p. 58 diz do dia 268 que já não havia drenagem e, no mesmo parágrafo, que a evaporação acima da ETo indica drenagem ainda em curso, dois dias depois da água do dia 266. O dreno tem célula de carga própria, fora da pesagem do lisímetro (p. 27). As opções são duas. (1) Comparar a perda de massa diária com a evaporação mais a drenagem simuladas em todos os dias das janelas [INFERÊNCIA]. (2) Comparar só a evaporação simulada nos dias sem chuva nem irrigação no próprio dia e no dia anterior, pela regra de 24 h da p. 43, com a ressalva do dia 268 [INFERÊNCIA]. O dia da aplicação também sai, porque a diferença de massa desse dia soma a água aplicada [INFERÊNCIA]. O filtro depende de qual calendário de eventos vale. A Tabela 4 (p. 45) e o Apêndice 1 (p. 95) divergem no dia da chuva de 0,7 mm de 27/09, e só o Apêndice 1 traz as chuvas de 0,1 mm. A irrigação de 5,83 mm do dia 271 está só no texto do Lis 1 da p. 58 [FONTE:USP-2005-QUAGLIA]. O filtro inclui essa irrigação nos dois lisímetros, porque o texto não diz se o Lis 2 a recebeu [INFERÊNCIA]. Pela Tabela 4 com a irrigação do dia 271 saem os dias 192 e 193 da primeira janela e os dias 262, 263, 266, 267, 269, 270, 271 e 272 da segunda (conta) [INFERÊNCIA]. Pelo Apêndice 1 para a chuva, com as irrigações da Tabela 4 e a do dia 271, saem os dias 192, 193, 198, 199 e 200 e os dias 262, 263, 266, 267, 270, 271 e 272 (conta) [INFERÊNCIA]. Na opção 2 o V3 escolhe também o calendário e a chuva mínima que conta como evento. No Sul a Tabela 2 (p. 784) dá a evaporação acumulada do solo sem plantas em preparo convencional só nos cinco períodos com interação significativa entre os tratamentos [FONTE:PAB-2010-DALMAGO]. Nos outros períodos ela dá a média do preparo convencional com e sem plantas e a média do solo sem plantas nos dois preparos. A Tabela 3 (p. 785) isola a umidade do primeiro dia desse tratamento só em 8 a 9/1/2003. O texto liga dois dos três períodos com interação sem irrigação ao início das medições, logo depois da instalação dos microlisímetros, quando o solo ainda não tinha se consolidado (p. 783). As opções são três. (1) Usar só os cinco períodos isolados. (2) Usar também a média do solo sem plantas nos dois preparos, que inclui o plantio direto com palha [INFERÊNCIA]. (3) Usar a taxa diária do tratamento isolado digitalizada da Fig. 1 (p. 787), nos quatro períodos sem irrigação que ela plota, dois deles sem o tratamento isolado na Tabela 2 | O V3 escolhe a opção de cada cenário e registra a decisão. A opção define a coluna simulada e a agregação do esquema 2 (decisão 82) |
