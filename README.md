# Análise de Sinistros de Trânsito — Porto Alegre (EPTC)

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?logo=postgresql&logoColor=white)](https://neon.tech/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-Automated_ETL-2088FF?logo=github-actions&logoColor=white)](https://github.com/features/actions)
[![Statsmodels](https://img.shields.io/badge/Statsmodels-Logit_&_OR-1F77B4)](https://www.statsmodels.org/)
[![SciPy](https://img.shields.io/badge/SciPy-Empirical_Bayes-8CAAE6?logo=scipy&logoColor=white)](https://scipy.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Plotly](https://img.shields.io/badge/Plotly-Interactive_Charts-3F4F75?logo=plotly&logoColor=white)](https://plotly.com/)

Pipeline de dados ponta a ponta, modelagem estatística e painel executivo interativo sobre os sinistros de trânsito registrados pela **EPTC (Empresa Pública de Transporte e Circulação)** em Porto Alegre (**2021–2026**).

O projeto combina **engenharia de dados em arquitetura Medallion** (Bronze → Silver → Gold no Neon PostgreSQL), **inferência bayesiana (Empirical Bayes)** para responder *"Onde priorizar intervenções?"* e **Regressão Logística (Odds Ratios)** para responder *"Quais fatores explicam a gravidade?"*, disponibilizando os resultados em um painel executivo em **Streamlit**.

---

## Principais Resultados

### 1. Diagnóstico Exploratório (EDA)
Documentação completa em [`notebooks/01_eda.ipynb`](notebooks/01_eda.ipynb).

- **Escala e letalidade real:** Dos **87.323 sinistros** analisados (01/01/2021 a 30/09/2026), **63,26%** envolvem apenas danos materiais e **6,83%** (`5.962`) resultam em feridos graves ou mortes. Os `447` acidentes fatais causaram **462 óbitos** — sendo **46,5% (`215`) mortes posteriores** (até 30 dias após a ocorrência).
- **Tendência temporal e choque externo:** O volume mensal cresce de forma consistente entre 2021 e 2025, com queda abrupta em **maio–junho/2024** (enchentes em Porto Alegre) acompanhada de pico na taxa de gravidade. Os últimos 60 dias sofrem subnotificação temporária pela janela de consolidação de óbitos (30 dias).
- **Volume vs. Gravidade:** `Colisão` (`41,72%`) e `Abalroamento` (`38,12%`) somam ~80% das ocorrências, mas `Atropelamento` (`4,66%` do volume) lidera a taxa de gravidade (**27,10%**) e o total de óbitos (`145`). Entre veículos, **bicicletas (`17,58%`)** e **motos (`15,47%`)** lideram em severidade — com motos presentes em `4.131` casos graves/fatais e `243` mortes.
- **Inversão horária:** O volume concentra-se de **segunda a sexta, das 07h às 19h**, enquanto a gravidade dispara **das 19h às 05h** (pico entre **20h e 23h**).
- **Perfil das vítimas:** Homens condutores concentram **~68%** das vítimas entre 18 e 35 anos, mas a severidade é maior nos extremos etários: **11–17 anos (~30%)** e **60+ (~27%)**, onde a participação de pedestres salta para `28,9%` e `34,5%`, respectivamente.

---

### 2. Onde Atuar: Ranking Conservador de Vias Críticas (Empirical Bayes)
Documentação completa em [`notebooks/02_empirical_bayes.ipynb`](notebooks/02_empirical_bayes.ipynb) e módulo de produção em [`src/model_empirical_bayes.py`](src/model_empirical_bayes.py).

- **Problema de negócio:** Ranquear vias pela taxa bruta (`graves / total`) é distorcido pela *Lei dos Pequenos Números* (becos com `1/1 = 100%` dominam o topo), enquanto cortes arbitrários de volume descartam vias menores com anomalias reais.
- **Solução metodológica:** Modelo **Empirical Bayes (Beta-Binomial)** sobre **2.889 vias consolidadas** (excluindo os últimos 60 dias):
  - **Validação de pressupostos:** Análise de sensibilidade via correlação de Spearman ($\rho$) em 15 patamares de volume (`n >= 10` a `n >= 1.000`) confirmou ausência de viés sistemático entre volume e gravidade após remoção dos zeros amostrais ($\rho \approx 0$).
  - **Estimação do *Prior* (MLE):** $\text{Beta}(\alpha_0 = 3{,}84,\; \beta_0 = 53{,}86)$, com média de referência de **6,66%** e força de **$M = 57{,}7$ sinistros equivalentes**.
  - **Critério conservador:** Ordenação pelo limite inferior do Intervalo de Credibilidade de 95% (`ic_inf`), garantindo **97,5% de confiança estatística** de que o risco real da via supera o piso estimado.
- **Insights acionáveis:**
  - Acessos com `1/1 = 100%` sofreram *shrinkage* automático para `8,25%` (`ic_inf = 2,72%`), saindo do topo sem cortes manuais.
  - O Top 15 conservador expõe severidade concentrada em **corredores periféricos e eixos da Zona Sul, Extremo Sul e Lomba do Pinheiro** — como *R. Ten. Alpoim* (`ic_inf = 12,11%`), *Av. Edgar Pires de Castro* (`11,04%`), *Estr. João Antônio Silveira* (`10,78%`), *Av. Lami* (`10,68%`), *Estr. Costa Gama* (`10,28%`), *Estr. João de Oliveira Remião* (`9,32%`) e *Av. Prof. Oscar Pereira* (`8,90%`) — todas 100% acima da média municipal.

---

### 3. O Que Explica a Gravidade: Fatores de Risco (Regressão Logística / Odds Ratios)
Documentação completa em [`notebooks/03_regressao_logistica.ipynb`](notebooks/03_regressao_logistica.ipynb) e módulo de produção em [`src/fatores_risco_logit.py`](src/fatores_risco_logit.py).

- **Objetivo:** Isolar o efeito líquido (*ceteris paribus*) de horário, fim de semana, modais envolvidos, tipo de sinistro e região sobre a chance de gravidade (`target_grave_fatal = 1`), controlando simultaneamente pela tendência anual (`2021–2026`).
- **Rigor metodológico e diagnóstico:**
  - **Base limpa (`N = 83.928`):** exclusão dos últimos 60 dias em consolidação e remoção de `Incêndio` (35 ocorrências com `0` casos graves, prevenindo *separação completa* no MLE).
  - **Seleção temporal guiada por dados ("Efeito das 18h"):** a auditoria hora a hora revelou que **18h** é a hora de maior volume do dia (`6.635` sinistros), mas de severidade moderada (`7,87%`, típico de congestionamento), enquanto a gravidade dispara a partir das **19h** (atingindo **24,34% às 22h**). Comparando 4 especificações temporais, o modelo de **4 turnos com corte às 19h** venceu em **AIC (`34.212,1`)**, **BIC (`34.464,3`)**, **Pseudo-$R^2$ (`0,1984`)** e **PR-AUC (`0,2633` — `3,76x` acima do acaso)**, com **ROC-AUC = `0,8368`**, superando inclusive a codificação cíclica (`seno/cosseno`).
  - **Ausência de multicolinearidade:** VIF máximo de **`2,29`** (muito abaixo do limite prático de `5,0`).
- **Principais achados (efeito líquido controlado):**
  - **Vulnerabilidade física no topo:** `Atropelamento` (**`10,70x`** vs. Colisão), `Motocicleta` (**`6,28x`**), `Bicicleta` (**`5,40x`**) e `Patinete` (**`3,93x`**).
  - **Noite supera a Madrugada:** o bloco **Noite `19h–23h` (`3,11x` `[2,90–3,33]`)** apresenta risco estatisticamente superior à própria **Madrugada `00h–05h` (`2,17x` `[1,92–2,45]`)** frente à Tarde/Pico (`12h–18h`), enquanto a **Manhã (`06h–11h`)** é o turno de menor gravidade relativa (**`0,89x`**).
  - **Espaço e calendário:** **Zona Sul (`1,54x`)** e **Leste (`1,23x`)** apresentam maior gravidade que o Centro mesmo mantendo modais e horários iguais — corroborando o ranking *Empirical Bayes*. **Fins de semana** elevam as chances em **`1,35x`**.
  - **Auditoria de dados:** ocorrências com tipo `Não informado` apresentam **`2,31x`** mais chances de gravidade, indicando sub-preenchimento concentrado em sinistros severos.
- **Engenharia em produção (*Quality Gate* & Monitoramento):**
  - O módulo `src/fatores_risco_logit.py` possui travas automáticas contra separação no MLE (incluindo proteção para virada de ano), valida convergência, finitude dos intervalos (`IC_sup <= 100`) e piso de `ROC-AUC >= 0,75` antes de gravar no banco de forma atômica, e registra métricas e ORs-sentinela (`Atropelamento`, `Motocicleta`, `Noite`) em `gold.historico_metricas_logit` a cada execução.

---

### 4. Painel Executivo Interativo (Streamlit)
O dashboard consome exclusivamente a camada `gold` do Neon PostgreSQL e organiza a tomada de decisão em **5 abas**:

1. **Visão Geral:** KPIs com variação YoY e sparklines, evolução mensal (com destaque para a enchente de 2024 e filtro de consolidação de 60 dias) e proporção de óbitos no local vs. até 30 dias.
2. **Horários de Ação:** perfil horário combinado e matrizes dia × hora separando volume (gestão de fluidez) de severidade (escala de blitz e fiscalização).
3. **Corredores Prioritários:** ranking interativo *Empirical Bayes* (risco mínimo confirmado vs. estimado), mapa espacial de Porto Alegre, busca de logradouros e exportação em CSV.
4. **Perfil das Vítimas:** distribuição demográfica e taxa de vulnerabilidade por faixa etária, sexo e papel no trânsito.
5. **Fatores de Risco:** *Forest Plot* interativo em escala logarítmica, **Simulador de Perfil de Risco ("E se...?")**, tabela completa auditável e monitoramento histórico do pipeline.

---

## Arquitetura do Projeto

```text
Dados Abertos EPTC (CSV)
        │
        ▼
GitHub Actions / main.py (orquestração automatizada)
        │
        ├── 1. Bronze / Extração   (src/extract.py)
        ├── 2. Silver / Limpeza    (src/transform.py → src/load.py)
        │       ├── silver.acidentes
        │       └── silver.vitimas
        ├── 3. Gold / Analytics    (src/gold.py)
        │       ├── gold.abt_acidentes
        │       ├── gold.kpi_mensal
        │       ├── gold.risco_horario
        │       ├── gold.ranking_vias
        │       └── gold.perfil_vitimas
        └── 4. Modelagem Estatística (com Quality Gates)
                ├── src/model_empirical_bayes.py → gold.vias_risco_eb
                └── src/fatores_risco_logit.py   → gold.fatores_risco_logit
                                                 → gold.historico_metricas_logit
        │
        ▼
Consumo Analítico
  ├── Notebooks de auditoria (notebooks/01 a 03)
  └── Painel Executivo Interativo (Streamlit + Plotly)
```

## Estrutura do Repositório

```
├── .github/workflows/                # Automação periódica do pipeline no Neon
├── notebooks/
│   ├── 01_eda.ipynb                  # EDA (queries SQL, gráficos e regras de negócio)
│   ├── 02_empirical_bayes.ipynb      # Modelagem Empirical Bayes e ranking conservador
│   └── 03_regressao_logistica.ipynb  # Regressão Logística, seleção temporal e Odds Ratios
├── src/
│   ├── extract.py                    # Extração dos dados abertos da EPTC
│   ├── transform.py                  # Limpeza, tipagem e padronização (Silver)
│   ├── load.py                       # Carga no PostgreSQL (Neon)
│   ├── gold.py                       # Construção da ABT e tabelas analíticas (Gold)
│   ├── model_empirical_bayes.py      # Cálculo automatizado de gold.vias_risco_eb
│   └── fatores_risco_logit.py        # Regressão Logística + Quality Gate + Histórico
├── main.py                           # Orquestrador completo (Bronze → Gold → Modelos)
├── app.py                            # Painel Executivo em Streamlit
├── requirements.txt                  # Dependências do projeto
└── README.md
```

## Como Reproduzir o Projeto

Os resultados e gráficos da análise já podem ser visualizados diretamente em [`notebooks/01_eda.ipynb`](notebooks/01_eda.ipynb). Caso queira executar o pipeline e a EDA em seu próprio ambiente:

1. Clone o repositório e instale as dependências (`pip install -r requirements.txt`).
2. Crie um banco PostgreSQL próprio (ex.: [Neon](https://neon.tech/) ou local) e configure um arquivo `.env` na raiz com a sua string de conexão:
```env
   DATABASE_URL=postgresql://usuario:senha@host/banco
```
