# Inteligência e Gestão de Segurança Viária - Porto Alegre (EPTC)

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?logo=postgresql&logoColor=white)](https://neon.tech/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-Automated_ETL-2088FF?logo=github-actions&logoColor=white)](https://github.com/features/actions)
[![Statsmodels](https://img.shields.io/badge/Statsmodels-Logit_&_OR-1F77B4)](https://www.statsmodels.org/)
[![SciPy](https://img.shields.io/badge/SciPy-Empirical_Bayes-8CAAE6?logo=scipy&logoColor=white)](https://scipy.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)](https://eptc-poa-dashboard.streamlit.app/)
[![Plotly](https://img.shields.io/badge/Plotly-Interactive_Charts-3F4F75?logo=plotly&logoColor=white)](https://plotly.com/)

Plataforma analítica automatizada e painel executivo interativo sobre os sinistros de trânsito registrados pela **EPTC (Empresa Pública de Transporte e Circulação)** em Porto Alegre (**2021-2026**).

O projeto transforma mais de **87 mil ocorrências oficiais** em inteligência prática para tomada de decisão em mobilidade urbana, fiscalização e engenharia de tráfego, estruturada em cinco perguntas de gestão: **O quê** está acontecendo, **Por quê** certos acidentes são fatais, **Onde** estão os corredores críticos, **Quando** concentrar operações e **Quem** são as vítimas mais vulneráveis.

<a href="https://eptc-poa-dashboard.streamlit.app/" target="_blank">
  <img src="https://img.shields.io/badge/ACESSAR_PAINEL_AO_VIVO-MONITORAMENTO_DE_ACIDENTES_DE_TR%C3%82NSITO_--_PORTO_ALEGRE_(RS)-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Acessar Painel Ao Vivo | Monitoramento de Acidentes de Trânsito - Porto Alegre (RS)">
</a>

---

## Principais Descobertas e Impacto para Gestão Pública

### 1. A Mortalidade Oculta Pós-Acidente
- Dos **87.323 sinistros** analisados (01/01/2021 a 30/09/2026), **63,26%** envolvem apenas danos materiais e **6,83%** (`5.962` casos) resultam em feridos graves ou mortes.
- Os `447` acidentes fatais causaram **462 óbitos** - sendo **46,5% (`215` mortes) ocorridas até 30 dias após o atendimento inicial**.
- **Implicação prática:** Avaliar a segurança viária apenas pelos boletins registrados no local subestima quase metade da letalidade real do trânsito. Por isso, o painel separa automaticamente os últimos 60 dias (janela de consolidação oficial) para evitar falsas quedas nos indicadores.

### 2. Por Que Alguns Acidentes São Graves ou Fatais? (Regressão Logística)
- **O desafio analítico:** Cruzar variáveis isoladamente engana a tomada de decisão - um acidente grave de moto à noite na Zona Sul mistura três fatores simultâneos. Sem controle estatístico, não é possível separar quanto da gravidade vem do veículo, do horário ou da região.
- **Por que Regressão Logística:** Ajustada sobre **83.928 ocorrências consolidadas** (`ROC-AUC = 0,84`), ela isola o impacto líquido de cada fator ao comparar acidentes equivalentes em tipo, veículos, horário, dia da semana, região e ano (`2021-2026`). Em políticas públicas, a estatística clássica supera algoritmos "caixa-preta" de Machine Learning porque entrega **transparência para a tomada de decisão**: multiplicadores de risco (*Odds Ratios*) e intervalos de confiança claros para justificar intervenções viárias e blitz, mesmo diante de limitações naturais do boletim (como a ausência de registros de velocidade e alcoolemia, por exemplo).
- **O que os multiplicadores revelam:**
  - **Tipos de ocorrência:** `Colisão` (`41,72%`) e `Abalroamento` (`38,12%`) respondem por ~80% do volume urbano, mas têm baixa letalidade relativa. Já o `Atropelamento`, embora represente apenas **4,66%** das ocorrências, concentra **27,10% de gravidade** (`145` óbitos) e multiplica em **10,70x** a chance de desfecho grave ou fatal frente a uma colisão equivalente.
  - **Vulnerabilidade por modal:** **Motocicletas** (`6,28x` mais chance de gravidade; presentes em `4.131` casos graves/fatais e `243` mortes), **bicicletas** (`5,40x`) e **patinetes** (`3,93x`) dominam o risco físico no trânsito.
  - **Choque externo (Enchente de 2024):** Em maio e junho de 2024, o volume mensal despencou devido às enchentes em Porto Alegre, mas a taxa de gravidade atingiu o pico da série histórica - reflexo de vias arterializadas operando sob desvio e menor fluidez.

### 3. O "Efeito das 18h" e a Janela Crítica de Fiscalização
- O pico diário de acidentes ocorre às **18h** (`6.635` sinistros), mas com gravidade moderada (`7,87%`), típica de colisões leves em horário de congestionamento.
- A partir das **19h**, com o esvaziamento das vias e aumento da velocidade média, a severidade dispara - atingindo **24,34% às 22h**.
- Mesmo isolando tipo de acidente, veículo e região na Regressão Logística, o turno da **Noite (`19h-23h`) eleva em `3,11x`** a chance de gravidade em relação à tarde (`12h-18h`), superando inclusive a própria **Madrugada (`00h-05h`, `2,17x`)**.
- **Direcionamento operacional:** Equipes de fluidez e engenharia de tráfego devem priorizar o horário comercial (`07h-19h`), enquanto **blitz de velocidade e alcoolemia precisam ser antecipadas para começar às 19h**, e não apenas na madrugada.

### 4. Desigualdade Espacial e Corredores Prioritários (Empirical Bayes)
- Ranquear ruas apenas pela taxa bruta (`graves / total`) distorce a priorização por causa de vias pequenas com poucos registros (ex.: `1/1 = 100%`), enquanto olhar apenas o volume absoluto favorece apenas as maiores avenidas centrais.
- Aplicando **Empirical Bayes (Beta-Binomial)** sobre **2.889 logradouros**, o ranking ordena as vias pelo **risco mínimo confirmado** (limite inferior de 95% de credibilidade), equilibrando gravidade e histórico acumulado.
- O Top 15 revela severidade concentrada em **corredores periféricos e eixos da Zona Sul, Extremo Sul e Lomba do Pinheiro** - liderados por *R. Ten. Alpoim* (risco mínimo confirmado de `12,11%`), *Av. Edgar Pires de Castro* (`11,04%`), *Estr. João Antônio Silveira* (`10,78%`), *Av. Lami* (`10,68%`), *Estr. Costa Gama* (`10,28%`), *Estr. João de Oliveira Remião* (`9,32%`) e *Av. Prof. Oscar Pereira* (`8,90%`) - todos praticamente o dobro da média municipal (**6,66%**).
- Mesmo controlando veículo e horário, **Zona Sul (`1,54x`)** e **Zona Leste (`1,23x`)** permanecem mais letais que o Centro, indicando necessidade de intervenções viárias (iluminação, travessias seguras e fiscalização eletrônica).

### 5. Público-Alvo para Campanhas Educativas
- **Foco em volume:** Homens condutores entre **18 e 35 anos** concentram **~68%** de todas as vítimas registradas.
- **Foco em vulnerabilidade:** Os extremos etários sofrem as maiores taxas de gravidade - **11 a 17 anos (~30%)** e **60+ anos (~27%)** - impulsionados pela exposição como pedestres (`28,9%` e `34,5%` das vítimas nessas faixas, respectivamente).

---

## Como a Plataforma Apoia a Gestão da EPTC

O projeto transforma dados reativos de boletins de ocorrência em inteligência preventiva e alocação eficiente de recursos públicos em cinco frentes operacionais:

1. **Direcionamento Inteligente de Fiscalização e Blitz (Operação e Escala):**
   - **Antecipação das operações noturnas:** O contraste entre o pico de congestionamento às 18h e o salto de severidade a partir das 19h permite redistribuir agentes — concentrando controle semafórico e fluidez no horário comercial (`07h–19h`) e antecipando blitz de velocidade, alcoolemia e fiscalização de motos para o início da noite (`19h–23h`).
   - **Matriz Dia × Hora para escalas de turno:** Separa visualmente onde está o gargalo de tráfego de onde está o risco à vida, otimizando horas extras e posicionamento de viaturas.

2. **Priorização de Engenharia de Tráfego e Obras Viárias (Orçamento):**
   - **Fim da distorção por amostras pequenas:** O ranking conservador (`Empirical Bayes`) evita desperdício de orçamento em ruas com 1 ocorrência isolada (`100%` bruto) e aponta corredores da Zona Sul, Extremo Sul e Lomba do Pinheiro com risco estrutural comprovado para receberem redutores de velocidade, iluminação, travessias elevadas e fiscalização eletrônica.
   - **Visão dupla (Risco vs. Escala):** Permite à engenharia equilibrar intervenções onde a letalidade por ocorrência é crítica e nas grandes arteriais que concentram o maior volume absoluto de vítimas.

3. **Proteção aos Usuários Mais Vulneráveis (Visão Zero):**
   - **Embasamento técnico por modal:** A quantificação isolada do risco para atropelamentos (`10,70x`), motocicletas (`6,28x`), bicicletas (`5,40x`) e patinetes (`3,93x`) fundamenta a expansão de áreas calmas (Zona 30), faixas dedicadas, tempo semafórico de travessia e infraestrutura cicloviária.
   - **Campanhas educativas segmentadas:** Direciona ações em escolas, centros comunitários e terminais para os públicos mais vulneráveis em gravidade (pedestres jovens de 11–17 anos e idosos 60+) e em volume (condutores homens de 18–35 anos).

4. **Governança de Indicadores, Auditoria e Planejamento (Gestão):**
   - **Correção da subnotificação de óbitos (Regra dos 30 dias):** O corte automático dos últimos 60 dias evita interpretações prematuras de queda nos números recentes antes da consolidação hospitalar/IML.
   - **Auditoria de preenchimento em campo:** A identificação de maior gravidade relativa em boletins com tipo `"Não informado"` (`2,31x`) sinaliza falhas de registro em atendimentos críticos, orientando melhorias nos formulários digitais e na integração pós-ocorrência.
   - **Simulação de cenários:** O *Simulador de Perfil de Risco* apoia notas técnicas, audiências públicas e planos municipais ao estimar o impacto combinado de múltiplos fatores.

5. **Eficiência Tecnológica e Confiabilidade Operacional (TI e Dados):**
   - **Automação sem retrabalho:** Atualiza indicadores e recalibra modelos automaticamente direto do portal de Dados Abertos da prefeitura, eliminando planilhas manuais.
   - **Blindagem contra falhas na origem:** Travas de qualidade (*Quality Gates*), controle de hash `SHA-256` e proteção contra encolhimento de histórico garantem que o painel nunca exiba dados zerados ou corrompidos por instabilidades na fonte.

---

## O Painel Executivo (`app.py`)

O dashboard consome dados consolidados do **Neon PostgreSQL** e organiza a análise em **5 abas**:

1. **Visão Geral (*O quê*):** KPIs com variação anual (YoY), tendências mensais de volume vs. gravidade, alerta da enchente de 2024 e proporção de óbitos no local vs. até 30 dias.
2. **Fatores de Risco (*Por quê*):** Comparação visual do impacto isolado de cada fator (*Odds Ratios*), **Simulador de Perfil de Risco** para testar cenários (ex.: *Moto + Noite + Atropelamento*) e trilha de auditoria do modelo.
3. **Corredores Prioritários (*Onde*):** Alternância entre **Risco Real (Empirical Bayes)** e **Volume Absoluto**, mapa interativo de Porto Alegre e busca rápida por qualquer logradouro da cidade.
4. **Horários de Ação (*Quando*):** Curva horária e mapas de calor (Dia da Semana x Hora) separando onde está o volume (trânsito) de onde está a gravidade (fiscalização).
5. **Perfil das Vítimas (*Quem*):** Cruzamento de faixa etária, sexo e papel no trânsito (condutor, passageiro, pedestre) com taxas de gravidade e letalidade.

---

## Arquitetura e Automação

O pipeline é atualizado automaticamente via **GitHub Actions** (`main.py`), processando os CSVs públicos da EPTC até o banco analítico com validações automáticas de integridade (idempotência por hash `SHA-256`, snapshots históricos compactados, proteção contra arquivos truncados ou alteração de layout na fonte e travas de estabilidade estatística antes de atualizar o painel):

```text
Dados Abertos EPTC (CSV)
        │
        ▼
GitHub Actions / main.py (atualização agendada + validação de integridade)
        │
        ├── 1. Extração & Snapshots  (src/extract.py)
        ├── 2. Padronização & Carga  (src/transform.py -> src/load.py)
        ├── 3. Camada Analítica Gold (src/gold.py)
        └── 4. Modelos Estatísticos  (src/model_empirical_bayes.py & src/fatores_risco_logit.py)
        │
        ▼
Neon PostgreSQL ──► Painel Executivo Interativo (Streamlit + Plotly)
```

---

## Estrutura do Repositório

```text
├── .github/workflows/                # Orquestração automatizada do pipeline
├── notebooks/
│   ├── 01_eda.ipynb                  # Diagnóstico exploratório e regras de negócio
│   ├── 02_empirical_bayes.ipynb      # Modelagem espacial Empirical Bayes
│   └── 03_regressao_logistica.ipynb  # Seleção temporal e fatores de risco (Odds Ratios)
├── src/
│   ├── config.py                     # Configurações e variáveis de ambiente
│   ├── extract.py                    # Ingestão dos dados abertos da EPTC
│   ├── transform.py                  # Limpeza, padronização e validações
│   ├── load.py                       # Carga transacional no Neon PostgreSQL
│   ├── gold.py                       # Indicadores executivos e tabela analítica
│   ├── model_empirical_bayes.py      # Ranking conservador de vias críticas
│   └── fatores_risco_logit.py        # Estimação dos multiplicadores de risco
├── main.py                           # Orquestrador ponta a ponta
├── app.py                            # Painel Executivo em Streamlit
└── requirements.txt                  # Dependências do projeto
```

---

## Como Executar Localmente

Os diagnósticos detalhados podem ser consultados diretamente na pasta [`notebooks/`](notebooks/). Para rodar o pipeline e abrir o dashboard em seu ambiente:

1. **Clone o repositório e instale as dependências:**
   ```bash
   git clone [https://github.com/seu-usuario/seu-repositorio.git](https://github.com/seu-usuario/seu-repositorio.git)
   cd seu-repositorio
   python -m venv .venv
   source .venv/bin/activate  # Linux/macOS
   # .venv\Scripts\activate   # Windows
   pip install -r requirements.txt
   ```

2. **Configure a conexão com o PostgreSQL:**
   Crie um arquivo `.env` na raiz do projeto:
   ```env
   DATABASE_URL=postgresql://usuario:senha@host/banco?sslmode=require
   ```

3. **Execute o pipeline e inicie o painel:**
   ```bash
   python main.py --forcar
   streamlit run app.py
   ```

---

## Conecte-se Comigo

*Siga os links abaixo para saber mais sobre minha trajetória profissional e me contatar:*

<div> 
  <a href="mailto:miguel.gms31@gmail.com"><img src="https://img.shields.io/badge/-Gmail-%23333?style=for-the-badge&logo=gmail&logoColor=white" target="_blank"></a>
  <a href="https://www.linkedin.com/in/miguelgms31/" target="_blank"><img src="https://img.shields.io/badge/-LinkedIn-%230077B5?style=for-the-badge&logo=linkedin&logoColor=white" target="_blank"></a>
  <a href="http://lattes.cnpq.br/2943203054995050" target="_blank"><img src="https://img.shields.io/badge/-Lattes-%230077B5?style=for-the-badge&logo=google-scholar&logoColor=white" target="_blank"></a>
</div>
