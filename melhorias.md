# Melhorias a fazer

## Modelagem e Estatística

- **Modelo condicional no nível da vítima (`silver.vitimas`):** ajustar uma segunda Regressão Logística restrita apenas a ocorrências com feridos (evitando *data leakage*) para isolar o risco de gravidade por faixa etária (60+, 18–25), sexo e papel (Pedestre, Condutor, Passageiro).

## Análise Geoespacial e Enriquecimento de Dados

- **Detecção de pontos exatos (cruzamentos e clusters):** complementar o ranking por logradouro inteiro com agrupamento por interseção (`logradouro_1` + `logradouro_2`) ou clustering espacial (DBSCAN / grade hexagonal H3) para apontar exatamente em qual trecho da avenida instalar radares ou faixas elevadas.
- **Normalização por extensão da via:** cruzar com o OpenStreetMap para calcular acidentes graves por quilômetro de via, diferenciando corredores extensos (como a Protásio Alves) de trechos curtos hipercríticos.

## Produto, Engenharia e Observabilidade

- **Exportação executiva:** incluir botão de download em CSV/Excel na tabela de Corredores Prioritários para que gestores levem a lista filtrada de vias em Prioridade Alta diretamente para reuniões de campo.
- **Alertas de drift no pipeline:** usar a tabela `gold.historico_metricas_logit` para registrar avisos automáticos (e disparo via webhook) caso o `ROC-AUC` caia ou o *Odds Ratio* de fatores críticos (`Atropelamento`, `Motocicleta`, `Noite`) varie além de um limiar entre atualizações mensais.
