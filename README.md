# SUSmetria

**Reinternação em 30 dias após internação por insuficiência cardíaca no SUS: internação prévia como marcador de risco na coorte Nexus.**

Projeto do **Time 15** no **Study-a-thon 2026 (Dasa)**, com análise científica e dashboard interativo sobre dados públicos do DATASUS vinculados (SIA/SUS e SIH/SUS).

🔗 **Dashboard:** https://susmetria.fture.tech

---

## Sumário

- [Sobre o projeto](#sobre-o-projeto)
- [Pergunta de pesquisa](#pergunta-de-pesquisa)
- [Dados](#dados)
- [Metodologia](#metodologia)
- [Principais resultados](#principais-resultados)
- [Dashboard](#dashboard)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Como executar](#como-executar)
- [Limitações](#limitações)
- [Privacidade e uso dos dados](#privacidade-e-uso-dos-dados)
- [Autores](#autores)
- [Referências](#referências)

---

## Sobre o projeto

A insuficiência cardíaca (IC) é uma das principais causas de internação no SUS, e o retorno ao hospital logo após a alta é frequente. O SUSmetria usa registros administrativos vinculados por paciente para olhar duas coisas:

- o histórico assistencial **antes** da internação por IC;
- os retornos **depois** da alta.

O objetivo é identificar perfis associados à reinternação em 30 dias.

## Pergunta de pesquisa

> Quais características demográficas, comorbidades registradas e padrões prévios de utilização estão associados à reinternação por qualquer causa em até 30 dias após a alta de adultos internados por insuficiência cardíaca na coorte Nexus?

## Dados

| Item | Descrição |
|---|---|
| Fonte | Nexus Cardiometabólico, versão 2026.11 (Precision Data) |
| Sistemas | SIA/SUS e SIH/SUS, vinculados por `patient_id` |
| Período de referência | 2023–2024 |
| Histórico | 365 dias antes da internação (base desde 01/01/2022) |
| Termos | Termos de Uso de Dados v1.0 do Study-a-thon |

> ⚠️ Os dados brutos **não** estão neste repositório. O acesso segue os termos do Study-a-thon.

## Metodologia

**Desenho:** coorte retrospectiva.

**Critérios de inclusão**
- Primeira internação elegível por **CID-10 I50** (ou subcategoria) em 2023–2024
- Adultos com alta viva
- Datas válidas
- 30 dias completos de observação após a alta

**Desfecho**
- Nova internação por **qualquer causa** entre 2 e 30 dias após a alta.
- Uma entrada até 1 dia depois da alta é tratada como a mesma internação.
- São contados `atendimento_id` distintos.

**Variáveis explicativas** (janela de 365 dias)

| Comorbidade | CID-10 |
|---|---|
| Diabetes | E10–E14 |
| Hipertensão | I10–I15 |
| Doença isquêmica | I20–I25 |

Além das comorbidades, entram idade, sexo, região, ano e número de internações anteriores.

**Análise estatística**
- Proporções com IC 95% (Wilson)
- Risco relativo (RR)
- Regressão logística ajustada por idade, sexo, diabetes, HAS, DIC, região e ano
- Motivos de reinternação: CID principal agrupado (proposta da mentoria, inspirada no OPTIMIZE-HF; não validada)

**Modelos preditivos:** Regressão Logística, Random Forest e XGBoost, com treino em 2023 e teste em 2024.

## Principais resultados

**Seleção da coorte**

```
Pacientes com internação por I50 ........ 20.960
  Excluídos ............................. 1.427
    óbito durante a internação .......... 1.425
    < 30 dias de observação ............. 2
Coorte final (alta viva) ................ 19.533
  Com reinternação em 30 dias ........... 2.811 (14,4%)
```

**Reinternação por número de internações prévias (365 dias)**

| Internações prévias | n | Reinternação 30 d | IC 95% | RR |
|---|---|---|---|---|
| Nenhuma | 12.379 | 11,9% | 11,4–12,5 | ref. |
| Uma | 4.587 | 15,9% | 14,8–17,0 | 1,33 |
| Duas ou mais | 2.567 | 23,6% | 22,0–25,2 | 1,97 |

**Associação ajustada:** ter ao menos uma internação prévia apresentou **OR ajustado de 1,62 (IC 95% 1,49–1,76)**.

**Modelos (teste 2024)**

| Modelo | AUC |
|---|---|
| Regressão logística | 0,584 (IC 95% 0,567–0,604) |
| Random Forest | 0,582 |
| XGBoost | 0,578 |
| Só internação prévia | 0,560 |

- O Brier score foi de 0,121, contra 0,123 sem modelo.
- O desempenho é modesto: os modelos **não servem para decisão individual**.

**Mensagem principal:** quem já vinha internando é o grupo de maior risco. A internação prévia funciona como **marcador de gravidade, não como causa**.

## Dashboard

O dashboard usa a mesma coorte da análise e apresenta:

- perfil dos pacientes;
- taxa de reinternação em 30 dias;
- comparações por comorbidades registradas e por uso prévio;
- recortes por idade, sexo e região, com mapa por UF.

Todos os indicadores mostram denominadores e definições explícitos.

<!-- TODO: adicionar prints do dashboard (ex.: docs/img/dashboard.png) -->

## Estrutura do repositório

<!-- TODO: ajustar à estrutura real -->
```
susmetria/
├── data/            # (não versionado) dados da coorte Nexus
├── notebooks/       # análises exploratórias e estatísticas
├── src/             # pipeline de coorte, métricas e modelos
├── app/             # código do dashboard
├── requirements.txt
└── README.md
```

## Como executar

<!-- TODO: confirmar stack, versões e comandos -->
```bash
git clone https://github.com/ryanjeimysson/susmetria.git
cd susmetria
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# TODO: comando para gerar a coorte / rodar a análise
# TODO: comando para subir o dashboard
```

## Limitações

- **Desfecho por qualquer causa.** No Medicare, 35,2% das reinternações após IC foram pela própria IC. Aqui foram 42,3%, pelo CID principal registrado.
- **Comorbidades não são prevalência.** Elas vêm do CID principal em 365 dias, sem diagnóstico secundário nem atenção básica. Para comparação, no BREATHE 70,8% tinham HAS e 34% tinham DM.
- **Sem SIM.** Óbito após a alta conta como "sem reinternação", então os 14,4% tendem a estar subestimados.
- **Coorte selecionada.** A Nexus usa pareamento determinístico e é enriquecida de cuidado especializado. Diferenças regionais podem refletir a cobertura do pareamento.
- **Associação, não causa.**

## Privacidade e uso dos dados

- Apenas resultados **agregados** são divulgados.
- Células com **menos de 10 pessoas** são suprimidas.
- O uso dos dados segue os Termos de Uso de Dados v1.0 do Study-a-thon Dasa Brasil 2026.

## Autores

- **Ryan Jeimysson** (FIAP)
- **Isabelly Viana** (FIAP)

Study-a-thon 2026 · Dasa, Dasa Educa, ABSS, Precision Data, Myralis

## Referências

1. Precision Data. *Guia Nexus Cardiometabólico*, v. 2026.11.
2. Oliveira JCB et al. *Pharmacoepidemiol Drug Saf* 2026;35(6):e70391. doi:10.1002/pds.70391
3. Dharmarajan K et al. *JAMA* 2013;309(4):355-63.
4. Albuquerque DC et al. *Arq Bras Cardiol* 2015;104(6):433-42.
5. Fonarow GC et al. *Arch Intern Med* 2008;168(8):847-54.

<!-- TODO: adicionar licença (ex.: MIT para o código; dados sob os termos do Study-a-thon) -->
