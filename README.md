# Análise de Sinistros de Trânsito - Porto Alegre (EPTC)

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?logo=postgresql&logoColor=white)](https://neon.tech/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-Automated_ETL-2088FF?logo=github-actions&logoColor=white)](https://github.com/features/actions)
[![Pandas](https://img.shields.io/badge/Pandas-Analytics-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![SciPy](https://img.shields.io/badge/SciPy-Empirical_Bayes-8CAAE6?logo=scipy&logoColor=white)](https://scipy.org/)
[![Status](https://img.shields.io/badge/Status-Em%20Desenvolvimento-yellow.svg)]()

Pipeline de dados automatizado e análise exploratória sobre os sinistros de trânsito registrados pela **EPTC (Empresa Pública de Transporte e Circulação)** em Porto Alegre, cobrindo o período de **2021 a 2026**. O projeto investiga padrões temporais, espaciais, de severidade e demográficos para subsidiar ações de segurança viária e preparar a base para modelagem preditiva e visualização interativa.

---

## Principais Resultados

### 1. Diagnóstico Exploratório (EDA)
A análise exploratória dos dados (queries SQL, gráficos e validação de regras de negócio) está documentada em [`notebooks/01_eda.ipynb`](notebooks/01_eda.ipynb).

- **Escala e letalidade real:** Dos **87.323 sinistros** analisados (01/01/2021 a 30/09/2026), **63,26%** envolvem apenas danos materiais e **6,83%** (`5.962`) resultam em feridos graves ou mortes. Os `447` acidentes fatais causaram **462 óbitos** — sendo **46,5% (`215`) mortes posteriores** (até 30 dias após a ocorrência).

- **Tendência temporal e choque externo:** O volume mensal cresce de forma consistente entre 2021 e 2025, com queda abrupta em **maio–junho/2024** (enchentes em Porto Alegre) acompanhada de pico na taxa de gravidade. Os dois últimos meses da série exibem queda artificial na severidade pela janela de consolidação de 30 dias.

- **Volume vs. Gravidade:** `Colisão` (`41,72%`) e `Abalroamento` (`38,12%`) somam ~80% das ocorrências, mas `Atropelamento` (`4,66%` do volume) lidera a taxa de gravidade (**27,10%**) e o total de óbitos (`145`). Entre veículos, **bicicletas (`17,58%`)** e **motos (`15,47%`)** lideram em severidade — com motos presentes em `4.131` casos graves/fatais e `243` mortes.

- **Inversão horária:** O volume concentra-se de **segunda a sexta, das 07h às 19h**, enquanto a gravidade dispara **das 19h às 05h** (todos os dias, com pico entre **20h e 23h**).

- **Perfil das vítimas:** Homens condutores concentram **~68%** das vítimas entre 18 e 35 anos, mas a taxa de gravidade é maior nos extremos etários: **11–17 anos (~30%)** e **60+ (~27%)**, onde a fatia de pedestres salta para `28,9%` e `34,5%`, respectivamente.

---

### 2. Ranking Conservador de Vias Críticas (Empirical Bayes)
A modelagem completa, validação de pressupostos e gráficos estão em [`notebooks/02_empirical_bayes.ipynb`](notebooks/02_empirical_bayes.ipynb).

- **O problema de negócio:** Ranquear logradouros pela taxa bruta de gravidade (`graves / total`) é distorcido pela *Lei dos Pequenos Números* — o Top 10 ingênuo é dominado por becos e acessos com apenas 1 sinistro (`1/1 = 100%`). Por outro lado, aplicar cortes arbitrários de volume (ex.: `n >= 50`) descarta vias menores que podem apresentar anomalias reais de risco.

- **Solução metodológica:** Implementação de um modelo **Empirical Bayes (Beta-Binomial)** sobre **2.889 vias consolidadas** (excluindo a janela móvel de 60 dias em consolidação):
  - **Validação de pressupostos:** Análise de sensibilidade via correlação de Spearman ($\rho$) em 15 patamares de volume (`n >= 10` até `n >= 1.000`) confirmou que o volume de sinistros não enviesa sistematicamente a taxa de gravidade após a remoção dos zeros amostrais (`n >= 80–100`, $\rho \approx 0$).
  
  - **Estimação do *Prior* (MLE):** Otimização numérica (`L-BFGS-B`) resultou em $\text{Beta}(\alpha_0 = 3{,}84,\; \beta_0 = 53{,}86)$, com média de referência de **6,66%** e força do *prior* de **$M = 57{,}7$ sinistros equivalentes** (ponto de equilíbrio 50/50 entre o histórico da cidade e os dados próprios da via). O encaixe da curva foi validado visualmente contra as 144 vias de alto volume (`n >= 100`).
  
  - **Critério Conservador para Decisão:** As vias foram ordenadas pelo **limite inferior do Intervalo de Credibilidade de 95% (`ic_inf`)**, garantindo **97,5% de confiança estatística** de que o risco real da via supera o piso estimado.

- **Insights acionáveis:**
  - **Eliminação automática de ruído:** Acessos com `1/1 = 100%` foram encolhidos (*shrinkage*) para `8,25%` (`ic_inf = 2,72%`), saindo naturalmente do topo sem cortes manuais.
  
  - **Concentração espacial de severidade:** Enquanto grandes arteriais centrais concentram o volume absoluto de batidas leves, o Top 15 conservador expõe risco severo concentrado em **corredores de ligação periféricos e nos eixos da Zona Sul, Extremo Sul e Lomba do Pinheiro** — como *R. Ten. Alpoim* (`ic_inf = 12,11%`), *Av. Edgar Pires de Castro* (`11,04%`), *Estr. João Antônio Silveira* (`10,78%`), *Av. Lami* (`10,68%`), *Estr. Costa Gama* (`10,28%`), *Estr. João de Oliveira Remião* (`9,32%`) e *Av. Prof. Oscar Pereira* (`8,90%`).
  
  - **Alta confiança estatística:** Todas as 15 vias do ranking apresentam o intervalo de credibilidade 100% acima da média de Porto Alegre (`6,66%`), oferecendo base segura para priorização de radares, fiscalização e intervenções viárias.

---

## Arquitetura Atual

```text
Dados Abertos EPTC (CSV)
        │
        ▼
GitHub Actions (orquestração mensal automatizada)
        │
        ▼
Neon PostgreSQL — Camada Silver
  ├── silver.acidentes (87.323 ocorrências únicas)
  └── silver.vitimas   (37.857 registros de vítimas)
        │
        ▼
Análise Exploratória — notebooks/01_eda.ipynb (SQL + Python)
```

## Estrutura do Repositório

```
├── .github/workflows/           # Automação mensal de carga no Neon
├── notebooks/
│   ├── 01_eda.ipynb             # EDA (queries SQL, gráficos e conclusões)
│   └── 02_empirical_bayes.ipynb # Modelagem Empirical Bayes e ranking conservador de vias
├── reports/
│   └── figures/                 # Gráficos exportados em alta resolução (opcional)
├── src/                         # Scripts de extração, transformação e carga (ETL)
├── requirements.txt             # Dependências do projeto
└── README.md
```

## Como Executar

## Como Reproduzir o Projeto

Os resultados e gráficos da análise já podem ser visualizados diretamente em [`notebooks/01_eda.ipynb`](notebooks/01_eda.ipynb). Caso queira executar o pipeline e a EDA em seu próprio ambiente:

1. Clone o repositório e instale as dependências (`pip install -r requirements.txt`).
2. Crie um banco PostgreSQL próprio (ex.: [Neon](https://neon.tech/) ou local) e configure um arquivo `.env` na raiz com a sua string de conexão:
```env
   DATABASE_URL=postgresql://usuario:senha@host/banco
```
