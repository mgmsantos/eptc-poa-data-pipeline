# Inteligência e Gestão de Segurança Viária: Porto Alegre (EPTC)
 
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?logo=postgresql&logoColor=white)](https://neon.tech/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-Automated_ETL-2088FF?logo=github-actions&logoColor=white)](https://github.com/features/actions)
[![Statsmodels](https://img.shields.io/badge/Statsmodels-Logit_&_OR-1F77B4)](https://www.statsmodels.org/)
[![SciPy](https://img.shields.io/badge/SciPy-Empirical_Bayes-8CAAE6?logo=scipy&logoColor=white)](https://scipy.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)](https://eptc-poa-dashboard.streamlit.app/)
[![Plotly](https://img.shields.io/badge/Plotly-Interactive_Charts-3F4F75?logo=plotly&logoColor=white)](https://plotly.com/)
 
Pipeline de dados automatizado e painel executivo interativo sobre os sinistros de trânsito registrados pela **EPTC (Empresa Pública de Transporte e Circulação)** em Porto Alegre, entre **2021 e 2026**.
 
O projeto transforma mais de **87 mil ocorrências oficiais** em subsídios para decisões de mobilidade urbana, fiscalização e engenharia de tráfego. A análise é organizada em cinco perguntas de gestão: **o quê** está acontecendo, **por quê** certos acidentes são fatais, **onde** estão os corredores críticos, **quando** concentrar operações e **quem** são as vítimas mais vulneráveis.
 
<a href="https://eptc-poa-dashboard.streamlit.app/" target="_blank">
  <img src="https://img.shields.io/badge/ACESSAR_PAINEL_AO_VIVO-Monitoramento_de_Acidentes_de_Tr%C3%A2nsito_Porto_Alegre-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Acessar o painel ao vivo">
</a>
 
## Resumo dos resultados
 
| Indicador | Valor |
| :--- | :---: |
| Sinistros analisados (01/01/2021 a 30/09/2026) | **87.323** |
| Com feridos graves ou mortes | **5.962** (6,83%) |
| Acidentes fatais / óbitos | **447** / **462** |
| Óbitos ocorridos até 30 dias após o atendimento inicial | **215** (46,5%) |
| Desempenho do modelo de gravidade (ROC-AUC) | **0,84** |
| Logradouros ranqueados com Empirical Bayes | **2.889** |
 
## Sumário
 
- [Principais descobertas](#principais-descobertas)
- [Como o projeto apoia a gestão](#como-o-projeto-apoia-a-gestão)
- [O painel executivo](#o-painel-executivo)
- [Arquitetura e automação](#arquitetura-e-automação)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Como executar localmente](#como-executar-localmente)
- [Limitações e cuidados de interpretação](#limitações-e-cuidados-de-interpretação)
- [Contato](#contato)
 
## Principais descobertas
 
### 1. A mortalidade que não aparece no boletim
 
- Dos 87.323 sinistros, **63,26%** envolvem apenas danos materiais e **6,83%** resultam em feridos graves ou mortes.
- Os 447 acidentes fatais causaram 462 óbitos, e **46,5% (215 mortes) ocorreram até 30 dias depois do atendimento inicial**.
- **Implicação:** avaliar a segurança viária apenas pelo que consta no boletim no local subestima quase metade da letalidade real. Por isso, o painel separa automaticamente os últimos 60 dias (janela de consolidação) para evitar falsas quedas nos indicadores.
 
### 2. Por que alguns acidentes são graves ou fatais (Regressão Logística)
 
**O problema.** Cruzar variáveis isoladamente engana: um acidente grave de moto, à noite, na Zona Sul, mistura três fatores ao mesmo tempo. Sem controle estatístico, não dá para saber quanto da gravidade vem do veículo, do horário ou da região.
 
**A abordagem.** Uma Regressão Logística ajustada sobre **83.928 ocorrências consolidadas** (ROC-AUC de 0,84) isola o efeito de cada fator, comparando acidentes equivalentes em tipo, veículos, horário, dia da semana, região e ano. Optou-se por um modelo estatístico clássico, em vez de algoritmos "caixa-preta", porque ele entrega *Odds Ratios* (OR) e intervalos de confiança que justificam intervenções viárias e operações de fiscalização de forma transparente.
 
**O que os resultados mostram:**
 
| Fator | Resultado |
| :--- | :--- |
| Atropelamento | Apenas **4,66%** das ocorrências, mas **27,10%** de gravidade (145 óbitos). OR de **10,70** frente a uma colisão equivalente. |
| Colisão e abalroamento | **41,72%** e **38,12%** do volume (~80%), com letalidade relativa baixa. |
| Motocicleta | OR de **6,28**. Presente em 4.131 casos graves ou fatais e 243 mortes. |
| Bicicleta e patinete | OR de **5,40** e **3,93**. |
| Região (vs. Centro) | **Zona Sul** com OR de 1,54 e **Zona Leste** com 1,23, mesmo controlando veículo e horário. |
| Boletim com tipo "Não informado" | OR de **2,31**, sinal de falha de registro em atendimentos críticos. |
 
**Choque externo (enchente de 2024).** Em maio e junho de 2024, o volume mensal despencou, mas a taxa de gravidade atingiu o pico da série. Uma hipótese plausível é o efeito de vias arteriais operando sob desvio e com menor fluidez.
 
### 3. O efeito das 18h e a janela crítica de fiscalização
 
- O pico diário de acidentes ocorre às **18h** (6.635 sinistros), mas com gravidade moderada (**7,87%**), típica de colisões leves em horário de congestionamento.
- A partir das **19h**, com as vias mais vazias e a velocidade média maior, a severidade sobe e chega a **24,34% às 22h**.
- Mesmo controlando tipo de acidente, veículo e região, o turno da **noite (19h-23h)** tem OR de **3,11** em relação à tarde (12h-18h), acima até da **madrugada (00h-05h)**, com OR de 2,17.
- **Direcionamento operacional:** concentrar fluidez e engenharia de tráfego no horário comercial (07h-19h) e **antecipar para as 19h as blitz de velocidade e alcoolemia**, que hoje tendem a ficar restritas à madrugada.
 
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
| **Engenharia e obras** | Ranking Empirical Bayes evita priorizar ruas com 1 ocorrência isolada. Visão dupla: risco por ocorrência e volume absoluto. | Redutores de velocidade, iluminação, travessias elevadas e fiscalização eletrônica nos corredores da Zona Sul, Extremo Sul e Lomba do Pinheiro. |
| **Usuários vulneráveis (Visão Zero)** | OR de atropelamento (10,70), moto (6,28), bicicleta (5,40) e patinete (3,93). | Zonas 30, faixas dedicadas, tempo semafórico de travessia e infraestrutura cicloviária. |
| **Campanhas educativas** | Gravidade alta em pedestres jovens (11-17) e idosos (60+); volume alto em condutores homens (18-35). | Ações em escolas, centros comunitários e terminais, segmentadas por público. |
| **Governança de indicadores** | Subnotificação de óbitos (regra dos 30 dias) e maior gravidade em boletins "Não informado". | Janela de consolidação de 60 dias, melhoria dos formulários digitais e integração pós-ocorrência. O Simulador de Perfil de Risco apoia notas técnicas e audiências públicas. |
| **Confiabilidade técnica** | Atualização direta do portal de Dados Abertos, sem planilhas manuais. | *Quality Gates*, hash `SHA-256` e proteção contra encolhimento de histórico impedem que o painel exiba dados zerados ou corrompidos. |
 
## O painel executivo
 
O arquivo `app.py` consome os dados consolidados do **Neon PostgreSQL** e organiza a análise em cinco abas:
 
| Aba | Pergunta | Conteúdo |
| :--- | :--- | :--- |
| **Visão Geral** | O quê | KPIs com variação anual (YoY), tendência mensal de volume vs. gravidade, alerta da enchente de 2024 e proporção de óbitos no local vs. até 30 dias. |
| **Fatores de Risco** | Por quê | Comparação dos *Odds Ratios*, **Simulador de Perfil de Risco** (ex.: Moto + Noite + Atropelamento) e trilha de auditoria do modelo. |
| **Corredores Prioritários** | Onde | Alternância entre risco real (Empirical Bayes) e volume absoluto, mapa interativo e busca por qualquer logradouro. |
| **Horários de Ação** | Quando | Curva horária e mapas de calor (dia da semana x hora), separando volume de gravidade. |
| **Perfil das Vítimas** | Quem | Faixa etária, sexo e papel no trânsito (condutor, passageiro, pedestre) cruzados com gravidade e letalidade. |
 
## Arquitetura e automação
 
O pipeline roda via **GitHub Actions** (`main.py`), da ingestão dos CSVs públicos da EPTC até o banco analítico. Cada execução passa por validações de integridade:
 
- idempotência por hash `SHA-256`;
- snapshots históricos compactados;
- proteção contra arquivos truncados ou mudança de layout na fonte;
- travas de estabilidade estatística antes de atualizar o painel.
 
```text
Dados Abertos EPTC (CSV)
        │
        ▼
GitHub Actions / main.py (atualização agendada + validação de integridade)
        │
        ├── 1. Extração e snapshots    (src/extract.py)
        ├── 2. Padronização e carga    (src/transform.py -> src/load.py)
        ├── 3. Camada analítica Gold   (src/gold.py)
        └── 4. Modelos estatísticos    (src/model_empirical_bayes.py e src/fatores_risco_logit.py)
        │
        ▼
Neon PostgreSQL ──► Painel executivo interativo (Streamlit + Plotly)
```
 
## Estrutura do repositório
 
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
├── app.py                            # Painel executivo em Streamlit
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
 
**2. Configure a conexão com o PostgreSQL**
 
Crie um arquivo `.env` na raiz do projeto:
 
```env
DATABASE_URL=postgresql://usuario:senha@host/banco?sslmode=require
```
 
**3. Execute o pipeline e inicie o painel**
 
```bash
python main.py --forcar
streamlit run app.py
```
 
## Limitações e cuidados de interpretação
 
- Os resultados descrevem **associações**, não causalidade. Os *Odds Ratios* comparam as chances (odds) de um desfecho grave entre acidentes equivalentes, e não indicam diretamente a probabilidade de gravidade.
- O boletim de ocorrência não registra variáveis, como: velocidade nem alcoolemia, entre outros, que são fatores centrais para a gravidade e que ficam fora do modelo.
- Os indicadores mais recentes estão sujeitos a revisão até a consolidação hospitalar e do IML, motivo da janela de 60 dias.
- A análise espacial depende da qualidade do preenchimento do logradouro no boletim.
 
## Conecte-se Comigo

*Siga os links abaixo para saber mais sobre minha trajetória profissional e me contatar:*

<div> 
  <a href="mailto:miguel.gms31@gmail.com"><img src="https://img.shields.io/badge/-Gmail-%23333?style=for-the-badge&logo=gmail&logoColor=white" target="_blank"></a>
  <a href="https://www.linkedin.com/in/miguelgms31/" target="_blank"><img src="https://img.shields.io/badge/-LinkedIn-%230077B5?style=for-the-badge&logo=linkedin&logoColor=white" target="_blank"></a>
  <a href="http://lattes.cnpq.br/2943203054995050" target="_blank"><img src="https://img.shields.io/badge/-Lattes-%230077B5?style=for-the-badge&logo=google-scholar&logoColor=white" target="_blank"></a>
</div>
 
