# Melhorias a fazer

## Modelagem e Estatística

Validação temporal (out-of-time) e calibração: adicionar um notebook de benchmark treinando a Regressão Logística e um modelo de árvore (LightGBM) em 2021-2024 e testando em 2025-2026, medindo Brier Score e curva de calibração para comprovar empiricamente a aderência do simulador.

Modelo condicional no nível da vítima (silver.vitimas): ajustar uma segunda Regressão Logística restrita apenas a ocorrências com feridos (evitando data leakage) para isolar o risco de gravidade por faixa etária (60+, 18-25), sexo e papel (Pedestre, Condutor, Passageiro).

Trava de realismo no simulador: adicionar max_selections=2 (ou um aviso dinâmico de combinação rara) no seletor de veículos para impedir que usuários empilhem 5 ou 6 modais simultâneos e gerem extrapolações irreais.

## Análise Geoespacial e Enriquecimento de Dados

Detecção de pontos exatos (cruzamentos e clusters): complementar o ranking por logradouro inteiro com agrupamento por interseção (logradouro_1 + logradouro_2) ou clustering espacial (DBSCAN / grade hexagonal H3) para apontar exatamente em qual trecho da avenida instalar radares ou faixas elevadas.

Dados externos de clima e calendário: cruzar a data/hora dos boletins com séries horárias do INMET (chuva acumulada) e calendário de feriados de Porto Alegre para testar se a chuva eleva a severidade ou apenas o volume de colisões leves.

Normalização por extensão da via: cruzar com o OpenStreetMap para calcular acidentes graves por quilômetro de via, diferenciando corredores extensos (como a Protásio Alves) de trechos curtos hipercríticos.

## Produto, Engenharia e Observabilidade

Exportação executiva: incluir botão de download em CSV/Excel na tabela de Corredores Prioritários para que gestores levem a lista filtrada de vias em Prioridade Alta diretamente para reuniões de campo.

Filtros globais ou aviso de recorte por aba: permitir que o filtro de período da sidebar também atualize dinamicamente as abas Horários de Ação e Perfil das Vítimas (agregando por ano na camada gold), mantendo o histórico consolidado completo apenas nos modelos estatísticos.

Alertas de drift no pipeline: usar a tabela gold.historico_metricas_logit para registrar avisos automáticos caso o ROC-AUC caia ou o Odds Ratio de fatores críticos (Atropelamento, Motocicleta, Noite) varie além de um limiar entre atualizações mensais.