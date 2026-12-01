# Análise de Sinistros de Trânsito — Porto Alegre (EPTC)

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?logo=postgresql&logoColor=white)](https://neon.tech/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-Automated_ETL-2088FF?logo=github-actions&logoColor=white)](https://github.com/features/actions)
[![Pandas](https://img.shields.io/badge/Pandas-EDA-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Status](https://img.shields.io/badge/Status-Em%20Desenvolvimento-yellow.svg)]()

Pipeline de dados automatizado e análise exploratória sobre os sinistros de trânsito registrados pela **EPTC (Empresa Pública de Transporte e Circulação)** em Porto Alegre, cobrindo o período de **2021 a 2026**. O projeto investiga padrões temporais, espaciais, de severidade e demográficos para subsidiar ações de segurança viária e preparar a base para modelagem preditiva e visualização interativa.

---

## Principais Achados da EDA

A investigação completa (queries SQL, gráficos e validação de regras de negócio) está documentada em [`notebooks/01_eda.ipynb`](notebooks/01_eda.ipynb).

* **Escala e letalidade real:** Dos **87.323 sinistros** analisados (01/01/2021 a 30/09/2026), **63,26%** envolvem apenas danos materiais e **6,83%** (`5.962`) resultam em feridos graves ou mortes. Os `447` acidentes fatais causaram **462 óbitos** — sendo **46,5% (`215`) mortes posteriores** (até 30 dias após a ocorrência).
* **Tendência temporal e choque externo:** O volume mensal cresce de forma consistente entre 2021 e 2025, com queda abrupta em **maio–junho/2024** (enchentes em Porto Alegre) acompanhada de pico na taxa de gravidade. Os dois últimos meses da série exibem queda artificial na severidade pela janela de consolidação de 30 dias.
* **Volume vs. Gravidade:** `Colisão` (`41,72%`) e `Abalroamento` (`38,12%`) somam ~80% das ocorrências, mas `Atropelamento` (`4,66%` do volume) lidera a taxa de gravidade (**27,10%**) e o total de óbitos (`145`). Entre veículos, **bicicletas (`17,58%`)** e **motos (`15,47%`)** lideram em severidade — com motos presentes em `4.131` casos graves/fatais e `243` mortes.
* **Inversão horária e vias críticas:** O volume concentra-se de **segunda a sexta, das 07h às 19h**, enquanto a gravidade dispara **das 19h às 05h** (todos os dias, com pico entre **20h e 23h**). Grandes arteriais (*Av. Protásio Alves*, *Av. Bento Gonçalves*, *Av. Ipiranga*) concentram o volume absoluto, enquanto vias de ligação e estradas (*R. Ten. Alpoim*, *Estr. Costa Gama*, *Av. Edgar Pires de Castro*) registram as maiores taxas de gravidade.
* **Perfil das vítimas ("Curva em U"):** Homens condutores concentram **~68%** das vítimas entre 18 e 35 anos, mas a taxa de gravidade é maior nos extremos etários: **11–17 anos (~30%)** e **60+ (~27%)**, onde a fatia de pedestres salta para `28,9%` e `34,5%`, respectivamente. Entre menores de 11–17 anos registrados como condutores (`161`), destacam-se bicicletas (`94`) e motocicletas (`58`).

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
├── .github/workflows/    # Automação mensal de carga no Neon
├── notebooks/
│   └── 01_eda.ipynb      # EDA completa (queries SQL, gráficos e conclusões)
├── src/                  # Scripts de extração, transformação e carga (ETL)
├── requirements.txt      # Dependências do projeto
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

## Roadmap

- [x] Pipeline automatizado de extração, limpeza e carga na camada `silver` (GitHub Actions + Neon)
- [x] Análise Exploratória de Dados (EDA) documentada em `notebooks/01_eda.ipynb`
