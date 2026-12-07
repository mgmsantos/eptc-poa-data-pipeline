# Inteligência e Gestão de Segurança Viária: Porto Alegre (EPTC)

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?logo=postgresql&logoColor=white)](https://neon.tech/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-Automated_ETL-2088FF?logo=github-actions&logoColor=white)](https://github.com/features/actions)
[![Statsmodels](https://img.shields.io/badge/Statsmodels-Logit_%E2%80%A2_OR_%E2%80%A2_AME_%E2%80%A2_PAF-1F77B4)](https://www.statsmodels.org/)
[![SciPy](https://img.shields.io/badge/SciPy-Empirical_Bayes-8CAAE6?logo=scipy&logoColor=white)](https://scipy.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)](https://eptc-poa-dashboard.streamlit.app/)
[![Plotly](https://img.shields.io/badge/Plotly-Interactive_Charts-3F4F75?logo=plotly&logoColor=white)](https://plotly.com/)

Pipeline de dados ponta a ponta (arquitetura Medallion automatizada), modelagem estatística inferencial e painel executivo interativo sobre os sinistros de trânsito registrados pela **EPTC (Empresa Pública de Transporte e Circulação)** em Porto Alegre, entre **2021 e 2026**.

O projeto transforma mais de **87 mil ocorrências oficiais** em subsídios auditáveis para decisões de mobilidade urbana, fiscalização e engenharia de tráfego. A análise responde a cinco perguntas de gestão: **o quê** está acontecendo, **por quê** certos sinistros são graves ou fatais, **onde** estão os corredores críticos, **quando** concentrar operações e **quem** são as vítimas mais vulneráveis.

<a href="https://eptc-poa-dashboard.streamlit.app/" target="_blank">
  <img src="https://img.shields.io/badge/ACESSAR_PAINEL_AO_VIVO-Monitoramento_de_Acidentes_de_Tr%C3%A2nsito_Porto_Alegre-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Acessar o painel ao vivo">
</a>

## Resumo dos resultados

| Indicador | Valor |
| :--- | :---: |
| Sinistros analisados (01/01/2021 a 30/09/2026)* | **87.323** |
| Com feridos graves ou mortes | **5.962** (6,83%) |
| Acidentes fatais / óbitos | **447** / **462** |
| Óbitos ocorridos até 30 dias após o atendimento inicial | **215** (46,5%) |
| Desempenho do modelo de gravidade (histórico / OOT 2026) | **ROC-AUC 0,84 / 0,854** |
| Precisão em classe rara e calibração (OOT 2026) | **PR-AUC 0,269 • Brier Skill +12,3%** |
| Poder de priorização (OOT 2026) | **Top 20% dos perfis concentram 66% dos graves/fatais** |
| Logradouros ranqueados com Empirical Bayes | **2.889** |

<sub>*Snapshot da série histórica consolidada; os indicadores no painel ao vivo são atualizados automaticamente a cada nova carga do portal de Dados Abertos.</sub>

## Sumário

- [Principais descobertas](#principais-descobertas)
- [Como o projeto apoia a gestão](#como-o-projeto-apoia-a-gestão)
- [O painel executivo](#o-painel-executivo)
- [Arquitetura e automação](#arquitetura-e-automação)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Como executar localmente](#como-executar-localmente)
- [Limitações e cuidados de interpretação](#limitações-e-cuidados-de-interpretação)
- [Conecte-se Comigo](#conecte-se-comigo)

## Principais descobertas

### 1. A mortalidade que não aparece no boletim

- Dos 87.323 sinistros, **63,26%** envolvem apenas danos materiais e **6,83%** resultam em feridos graves ou mortes.
- Os 447 acidentes fatais causaram 462 óbitos, e **46,5% (215 mortes) ocorreram até 30 dias depois do atendimento inicial**.
- **Implicação:** avaliar a segurança viária apenas pelo que consta no boletim no local subestima quase metade da letalidade real. Por isso, o painel separa automaticamente os últimos 60 dias (janela de consolidação) para evitar falsas quedas nos indicadores.

### 2. Por que alguns acidentes são graves ou fatais (Regressão Logística: OR, AME e PAF)

**O problema.** Cruzar variáveis isoladamente engana: um acidente grave de moto, à noite, na Zona Sul, mistura três fatores ao mesmo tempo. Sem controle estatístico, não dá para saber quanto da gravidade vem do veículo, do horário ou da região — nem distinguir fatores muito perigosos porém raros daqueles que realmente explicam o volume de vítimas graves na cidade.

**A abordagem.** Uma **Regressão Logística clássica** por Máxima Verossimilhança (`statsmodels`), ajustada sobre **83.928 ocorrências consolidadas** com **erros-padrão robustos clusterizados por logradouro** (corrigindo a correlação entre sinistros ocorridos na mesma via), isola o efeito líquido de cada fator controlando simultaneamente tipo de sinistro, veículos envolvidos, turno (corte oficial às 19h), fim de semana, **feriados oficiais de Porto Alegre**, região e ano.

Em vez de um algoritmo "caixa-preta", a inferência estatística foi escolhida pela auditabilidade e validada **fora do tempo (OOT: treino 2021–2025 → teste 2026)**, alcançando **ROC-AUC de 0,854**, **PR-AUC de 0,269**, **Brier Skill de +12,3%** e concentrando **66% dos sinistros graves e fatais nos 20% de cenários de maior risco**.

Para apoiar tanto a análise técnica quanto a priorização de orçamento, o modelo traduz os resultados em **três lentes complementares**:

| Lente | O que responde | Como é calculada no projeto |
| :--- | :--- | :--- |
| **Odds Ratio (OR)** | Quanto um fator altera as chances individuais de gravidade? | Exponencial dos coeficientes ($\exp(\beta)$) com IC 95% clusterizado por logradouro. |
| **Efeito Marginal Médio (AME, p.p.)** | Quantos pontos percentuais o fator adiciona à probabilidade média de gravidade? | Diferença discreta finita (*Average Discrete Change*) com IC 95% via **Método Delta** clusterizado. |
| **Impacto na Cidade (PAF %)** | Qual fatia de todos os sinistros graves/fatais de Porto Alegre está associada ao excesso de severidade do fator? | **Fração Atribuível Populacional** pelo método contrafactual de **Greenland & Drescher**, combinando gravidade e frequência real na cidade (em % e casos atribuíveis). |

**O que os resultados mostram:**

| Fator | Resultado |
| :--- | :--- |
| Atropelamento | Apenas **4,66%** das ocorrências, mas **27,10%** de gravidade (145 óbitos). OR de **10,70** frente a uma colisão equivalente. |
| Colisão e abalroamento | **41,72%** e **38,12%** do volume (~80%), com letalidade relativa baixa. |
| Motocicleta | OR de **6,28**. Presente em 4.131 casos graves ou fatais e 243 mortes — combina alto risco individual e alto impacto populacional (PAF). |
| Bicicleta e patinete | OR de **5,40** e **3,93** (alto risco por ocorrência; patinete com menor PAF por ainda representar baixo volume na série). |
| Região (vs. Centro) | **Zona Sul** com OR de 1,54 e **Zona Leste** com 1,23, mesmo controlando veículo, tipo e horário. |
| Boletim com tipo "Não informado" | OR de **2,31**, sinal de falha de registro em atendimentos críticos. |

**Choque externo (enchente de 2024).** Em maio e junho de 2024, o volume mensal despencou, mas a taxa de gravidade atingiu o pico da série. Uma hipótese plausível é o efeito de vias arteriais operando sob desvio e com menor fluidez.

**Teste de robustez — Clima horário e luminosidade (`notebooks/04_clima_precipitacao.ipynb`).** A base consolidada foi cruzada com precipitação e luminosidade astronômica horária em 5 células espaciais (~9 km, `ECMWF IFS`, 99,0% de cobertura) para testar possíveis confundidores:
- **Gravidade:** adicionar chuva não melhorou o `BIC` nem a validação fora do tempo (`PR-AUC OOT 0,2688 → 0,2698`), e os ORs centrais variaram menos de **0,37%** — confirmando a robustez do modelo oficial enxuto. O efeito aparente de escuridão solar (`is_escuro`) nos 4 turnos também caiu para não significativo ao fixar a hora exata do relógio nas janelas de crepúsculo (`OR 1,11x`, `p = 0,098`).
- **Mudança de exposição (base para EDA):** em modelo Poisson horário (50.400 horas, clusterizado por dia), horas com chuva moderada a forte apresentaram queda de **-22,5% a -32,8%** nos sinistros envolvendo **motocicletas/hora**, explicando por que a severidade bruta cai de 7,25% (seco) para ~5,5% (chuva). Por isso, os dados climáticos permanecem no pipeline para **análise exploratória**, sem poluir o modelo inferencial.

### 3. O efeito das 18h e a janela crítica de fiscalização

- O pico diário de acidentes ocorre às **18h** (6.635 sinistros), mas com gravidade moderada (**7,87%**), típica de colisões leves em horário de congestionamento.
- A partir das **19h**, com as vias mais vazias e a velocidade média maior, a severidade sobe e chega a **24,34% às 22h**.
- Mesmo controlando tipo de acidente, veículo, feriado e região, o turno da **noite (19h–23h)** tem OR de **3,11** em relação à tarde/pico (12h–18h), acima até da **madrugada (00h–05h)**, com OR de 2,17.
- **Direcionamento operacional:** concentrar fluidez e engenharia de tráfego no horário comercial (07h–18h) e **antecipar para as 19h as blitz de velocidade e alcoolemia**, que hoje tendem a ficar restritas à madrugada.

### 4. Desigualdade espacial e corredores prioritários (Empirical Bayes)

- Ranquear ruas pela taxa bruta (graves/total) distorce a priorização por causa de vias com poucos registros (por exemplo, 1/1 = 100%). Já o volume absoluto favorece apenas as grandes avenidas centrais.
- Com **Empirical Bayes (Beta-Binomial)** aplicado a **2.889 logradouros**, o ranking usa o **risco mínimo confirmado** (limite inferior do intervalo de credibilidade de 95%), que equilibra gravidade e histórico acumulado.
- O Top 15 concentra-se em **corredores periféricos da Zona Sul, Extremo Sul e Lomba do Pinheiro**. Os primeiros colocados:

| Posição | Logradouro | Risco mínimo confirmado |
| :---: | :--- | :---: |
| 1 | R. Ten. Alpoim | 12,11% |
| 2 | Av. Edgar Pires de Castro | 11,04% |
| 3 | Estr. João Antônio Silveira | 10,78% |
| 4 | Av. Lami | 10,68% |
| 5 | Estr. Costa Gama | 10,28% |
| 6 | Estr. João de Oliveira Remião | 9,32% |
| 7 | Av. Prof. Oscar Pereira | 8,90% |

Para comparação, a média municipal é de **6,66%**.

### 5. Público-alvo de campanhas educativas

- **Por volume:** homens condutores de **18 a 35 anos** concentram cerca de **68%** das vítimas registradas.
- **Por vulnerabilidade:** as maiores taxas de gravidade estão nos extremos etários, **11 a 17 anos (~30%)** e **60 anos ou mais (~27%)**, com forte peso da exposição como pedestres (28,9% e 34,5% das vítimas nessas faixas, respectivamente).

## Como o projeto apoia a gestão

| Frente | Evidência | Aplicação possível |
| :--- | :--- | :--- |
| **Fiscalização e escala** | Pico de volume às 18h e salto de severidade a partir das 19h. Matriz Dia x Hora separa gargalo de tráfego de risco à vida. | Redistribuir agentes: fluidez no horário comercial e blitz de velocidade, alcoolemia e motos a partir das 19h. |
| **Priorização de orçamento** | Comparação entre risco individual (OR/AME) e impacto populacional na cidade (**PAF %** e casos atribuíveis). | Direcionar verba para fatores que unem alta severidade e alto volume real, evitando dispersão em cenários raros. |
| **Engenharia e obras** | Ranking Empirical Bayes evita priorizar ruas com 1 ocorrência isolada. Visão dupla: risco confirmado e volume absoluto. | Redutores de velocidade, iluminação, travessias elevadas e fiscalização eletrônica nos corredores da Zona Sul, Extremo Sul e Lomba do Pinheiro. |
| **Usuários vulneráveis (Visão Zero)** | OR de atropelamento (10,70), moto (6,28), bicicleta (5,40) e patinete (3,93). | Zonas 30, faixas dedicadas, tempo semafórico de travessia e infraestrutura cicloviária. |
| **Campanhas educativas** | Gravidade alta em pedestres jovens (11–17) e idosos (60+); volume alto em condutores homens (18–35). | Ações em escolas, centros comunitários e terminais, segmentadas por público. |
| **Governança de indicadores** | Subnotificação de óbitos (regra dos 30 dias), maior gravidade em boletins "Não informado" e trilha de monitoramento do modelo. | Janela de consolidação de 60 dias, melhoria dos formulários digitais e **Simulador de Perfil de Risco com IC 95%** para notas técnicas e audiências públicas. |
| **Confiabilidade técnica** | Pipeline automatizado direto do portal de Dados Abertos, sem planilhas manuais. | *Quality Gates*, hash `SHA-256`, trava contra encolhimento de histórico (≥ 95%), escrita transacional e alertas de falha via webhook. |

## O painel executivo

O arquivo `app.py` consome a camada analítica Gold no **Neon PostgreSQL**, exibe transparência de escopo por aba (filtros dinâmicos vs. série consolidada completa) e organiza a análise em cinco abas:

| Aba | Pergunta | Conteúdo |
| :--- | :--- | :--- |
| **Visão Geral** | O quê | KPIs com variação anual ajustada (YTD vs. YTD), tendência mensal de volume vs. gravidade, alerta da enchente de 2024, proporção de óbitos no local vs. até 30 dias, **Escada de Severidade** e **Raio-X Exploratório** sob demanda (5 lentes: Tipo, Modais, Regiões, Anual/Sazonalidade e **Clima & Precipitação**). |
| **Fatores de Risco** | Por quê | Gráfico interativo com alternância entre **Odds Ratio (OR)**, **Efeito Marginal (AME em p.p.)** e **Impacto na Cidade (PAF %)**; **Simulador de Perfil de Risco com IC 95%** (via matriz de covariância clusterizada); guia de **Aplicação Prática** e **Monitoramento do Modelo** (histórico de execuções). |
| **Corredores Prioritários** | Onde | Alternância entre risco real confirmado (Empirical Bayes) e volume absoluto, mapa interativo e busca por qualquer logradouro. |
| **Horários de Ação** | Quando | Curva horária e mapas de calor (dia da semana x hora), separando volume de gravidade. |
| **Perfil das Vítimas** | Quem | Faixa etária, sexo e papel no trânsito (condutor, passageiro, pedestre) cruzados com gravidade e letalidade. |

## Arquitetura e automação

O pipeline segue a **arquitetura Medallion (Bronze → Silver → Gold → Modelagem)** e roda de forma automatizada via **GitHub Actions** (`main.py`), com controles de produção pensados para evitar que falhas na fonte corrompam o banco ou o painel:

- **Idempotência e rastreabilidade:** validação de contrato de schema na entrada, detecção de mudança por hash `SHA-256` e snapshots históricos compactados (`.gz`);
- **Integridade transacional:** carga atômica no PostgreSQL com proteção contra encolhimento abrupto de volume (bloqueia se a nova base tiver < 95% das linhas existentes);
- **Enriquecimento externo:** carga idempotente de feriados oficiais de Porto Alegre (IBGE `4314902`) via Feriados API em `silver.dim_feriados`, e precipitação/clima horário via Open-Meteo (`ECMWF IFS` ~9 km em 5 pontos espaciais) em `silver.dim_clima_horario`, integrados à `gold.abt_acidentes` por coordenada mais próxima com *fallback* regional;
- **Quality Gates estatísticos e observabilidade:** travas de convergência MLE, `ROC-AUC` mínimo, finitude de `OR`/`AME`/`PAF`, histórico de métricas em `gold.historico_metricas_logit` e alertas automáticos de falha via webhook (Discord/Slack).

```text
Dados Abertos EPTC (CSV)        Feriados API (IBGE 4314902) / Open-Meteo (ECMWF IFS ~9 km)
        │                                                │
        ▼                                                ▼
GitHub Actions / main.py                 src/feriados.py + src/clima.py (carga incremental)
        │                                                │
        ├── 1. Extração e snapshots   (src/extract.py -> Bronze)
        ├── 2. Padronização e carga   (src/transform.py -> src/load.py -> Silver) ◄──────┘
        ├── 3. Camada analítica Gold  (src/gold.py -> KPIs, ABT com clima/feriados e EDA)
        └── 4. Modelos estatísticos   (src/model_empirical_bayes.py e src/fatores_risco_logit.py)
        │                             └─ gera OR, AME, PAF, matriz de covariância e histórico
        ▼
Neon PostgreSQL ──► Painel executivo interativo (Streamlit + Plotly)
```

## Estrutura do repositório

```text
├── .github/workflows/                # Orquestração automatizada do pipeline
├── notebooks/
│   ├── 01_eda.ipynb                  # Diagnóstico exploratório e regras de negócio
│   ├── 02_empirical_bayes.ipynb      # Modelagem espacial Empirical Bayes
│   ├── 03_regressao_logistica.ipynb  # Seleção temporal e fatores de risco (Odds Ratios)
│   └── 04_clima_precipitacao.ipynb   # Teste de robustez: chuva horária, frequência e luminosidade
├── src/
│   ├── config.py                     # Configurações, URLs e variáveis de ambiente
│   ├── extract.py                    # Ingestão dos dados abertos da EPTC + snapshots
│   ├── transform.py                  # Limpeza, padronização e validações cruzadas
│   ├── load.py                       # Carga transacional Silver com trava de volume
│   ├── feriados.py                   # Carga idempotente de silver.dim_feriados (Feriados API)
│   ├── clima.py                      # Carga incremental Open-Meteo ~9 km (silver.dim_clima_horario)
│   ├── gold.py                       # Indicadores executivos, ABT (com clima/feriados) e EDA
│   ├── model_empirical_bayes.py      # Ranking conservador de vias críticas (Beta-Binomial)
│   └── fatores_risco_logit.py        # Regressão Logística clusterizada (OR, AME, PAF e Cov)
├── ui/
│   ├── theme.py                      # Design tokens, paletas e folha de estilos do painel
│   ├── formatters.py                 # Formatação pt-BR, logradouros e cálculos de variação YoY
│   ├── components.py                 # Cards KPI, sparklines SVG, gráficos estilizados e mapas
│   ├── data.py                       # Conexão Neon PostgreSQL e carga cacheada da camada Gold
│   └── tabs/                         # Módulos independentes para cada uma das 5 abas executivas
├── main.py                           # Orquestrador ponta a ponta + alertas via webhook
├── app.py                            # Entrypoint do painel executivo em Streamlit
└── requirements.txt                  # Dependências do projeto
```

## Como executar localmente

Os diagnósticos detalhados estão na pasta [`notebooks/`](notebooks/). Para rodar o pipeline e abrir o painel:

**1. Clone o repositório e instale as dependências**

```bash
git clone https://github.com/mgmsantos/eptc-poa-data-pipeline.git
cd eptc-poa-data-pipeline
python -m venv .venv
source .venv/bin/activate      # Linux/macOS
# .venv\Scripts\activate       # Windows
pip install -r requirements.txt
```

**2. Configure as variáveis de ambiente**

Crie um arquivo `.env` na raiz do projeto:

```env
# Obrigatória: conexão com o PostgreSQL (Neon ou local)
DATABASE_URL=postgresql://usuario:senha@host/banco?sslmode=require

# Opcional: token da feriadosapi.com para popular silver.dim_feriados (2021-2026)
FERIADOS_API_TOKEN=seu_token_aqui

# Opcional: webhook do Discord ou Slack para alertas de falha na orquestração
ALERT_WEBHOOK_URL=https://...
```

**3. Popule feriados/clima, execute o pipeline e inicie o painel**

```bash
python -m src.feriados         # opcional: carrega feriados oficiais de Porto Alegre (1x por ano)
python -m src.clima            # carrega precipitação/clima horário (~9 km, também roda via main.py)
python main.py --forcar        # executa Bronze -> Silver -> Gold -> Modelos
streamlit run app.py           # inicia o painel executivo
```

## Limitações e cuidados de interpretação

- **Associação vs. causalidade:** os resultados descrevem associações estatísticas, não causalidade estrita. Os *Odds Ratios* comparam chances ($p/(1-p)$) entre acidentes equivalentes, e não devem ser lidos diretamente como multiplicadores de probabilidade.
- **Leitura correta do PAF:** os percentuais de PAF **não somam 100%** porque múltiplos fatores coexistem no mesmo sinistro (ex.: moto + noite + Zona Sul). Além disso, como a base registra sinistros ocorridos (sem denominador de fluxo viário), o PAF estima a fração atribuível ao **excesso de severidade condicional ao sinistro**, e não uma promessa literal de eliminação causal de ocorrências.
- **Variáveis ausentes no boletim e exposição viária:** o registro oficial da EPTC não inclui velocidade, alcoolemia nem contagem de fluxo de veículos/hora (VMD). Fatores de velocidade/álcool ficam parcialmente absorvidos por *proxies* como turno noturno e região, e análises climáticas refletem conjuntamente condições da pista e mudança de exposição modal (ex.: menor circulação de motos na chuva).
- **Janela de consolidação (60 dias):** os indicadores mais recentes estão sujeitos a revisão até a consolidação hospitalar e do IML (regra dos 30 dias para óbitos posteriores).
- **Auditoria de dados (2025):** a partir de 2025 houve mudança de critério de tipificação na EPTC entre *Colisão* (maior proporção de sinistros leves) e *Abalroamento* (maior concentração de graves), monitorada continuamente na tabela `gold.historico_metricas_logit`.
- **Qualidade espacial:** a análise de corredores depende do preenchimento padronizado do logradouro no boletim.

## Conecte-se Comigo

*Siga os links abaixo para saber mais sobre minha trajetória profissional e me contatar:*

<div>
  <a href="mailto:miguel.gms31@gmail.com"><img src="https://img.shields.io/badge/-Gmail-%23333?style=for-the-badge&logo=gmail&logoColor=white" target="_blank"></a>
  <a href="https://www.linkedin.com/in/miguelgms31/" target="_blank"><img src="https://img.shields.io/badge/-LinkedIn-%230077B5?style=for-the-badge&logo=linkedin&logoColor=white" target="_blank"></a>
  <a href="http://lattes.cnpq.br/2943203054995050" target="_blank"><img src="https://img.shields.io/badge/-Lattes-%230077B5?style=for-the-badge&logo=google-scholar&logoColor=white" target="_blank"></a>
</div>
