import logging

from sqlalchemy import create_engine, text

from src.config import DATABASE_URL
from src.feriados import garantir_tabela_dim_feriados

logger = logging.getLogger(__name__)


def get_engine():
    if not DATABASE_URL:
        raise ValueError("Variável de ambiente DATABASE_URL não encontrada.")
    url = DATABASE_URL
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(url, pool_pre_ping=True, pool_recycle=300)


GOLD_QUERIES = {
    # 1. Série mensal para o Dashboard (com detecção dinâmica de consolidação)
    "kpi_mensal": """
        DROP TABLE IF EXISTS gold.kpi_mensal;
        CREATE TABLE gold.kpi_mensal AS
        WITH max_dt AS (
            SELECT DATE_TRUNC('month', MAX(data))::date AS ultimo_mes
            FROM silver.acidentes
            WHERE data IS NOT NULL
        )
        SELECT
            DATE_TRUNC('month', a.data)::date AS mes,
            COUNT(*) AS total_acidentes,
            SUM(CASE WHEN a.possui_vitima = TRUE THEN 1 ELSE 0 END) AS com_vitima,
            SUM(
                CASE
                    WHEN COALESCE(a.possui_vitima, FALSE) = FALSE
                     AND COALESCE(a.feridos_graves, 0) = 0
                     AND COALESCE(a.fatais, 0) = 0
                    THEN 1 ELSE 0
                END
            ) AS danos_materiais,
            SUM(
                CASE
                    WHEN a.possui_vitima = TRUE
                     AND COALESCE(a.feridos_graves, 0) = 0
                     AND COALESCE(a.fatais, 0) = 0
                    THEN 1 ELSE 0
                END
            ) AS feridos_leves_acidentes,
            SUM(
                CASE
                    WHEN COALESCE(a.feridos_graves, 0) > 0
                     AND COALESCE(a.fatais, 0) = 0
                    THEN 1 ELSE 0
                END
            ) AS graves_nao_fatais,
            SUM(CASE WHEN COALESCE(a.fatais, 0) > 0 THEN 1 ELSE 0 END) AS acidentes_fatais,
            SUM(CASE WHEN a.feridos_graves > 0 OR a.fatais > 0 THEN 1 ELSE 0 END) AS graves_fatais,
            ROUND(
                100.0 * AVG(CASE WHEN a.feridos_graves > 0 OR a.fatais > 0 THEN 1 ELSE 0 END),
                2
            ) AS pct_grave_fatal,
            COALESCE(SUM(a.mortes), 0)::int AS mortes_local,
            COALESCE(SUM(a.mortes_posteriores), 0)::int AS mortes_posteriores,
            COALESCE(SUM(a.fatais), 0)::int AS total_mortes,
            (DATE_TRUNC('month', a.data)::date IN ('2024-05-01', '2024-06-01')) AS is_enchente_2024,
            (DATE_TRUNC('month', a.data)::date >= (m.ultimo_mes - INTERVAL '1 month')::date) AS is_em_consolidacao,
            NOW() AS atualizado_em
        FROM silver.acidentes a
        CROSS JOIN max_dt m
        WHERE a.data IS NOT NULL
        GROUP BY 1, m.ultimo_mes
        ORDER BY 1;
    """,

    # 2. Matriz Ano × Dia da Semana × Hora para o Heatmap (base consolidada, sem últimos 60d)
    "risco_horario": """
        DROP TABLE IF EXISTS gold.risco_horario;
        CREATE TABLE gold.risco_horario AS
        WITH max_dt AS (
            SELECT MAX(data)::date AS data_max
            FROM silver.acidentes
            WHERE data IS NOT NULL
        )
        SELECT
            EXTRACT(YEAR FROM a.data)::int AS ano,
            EXTRACT(DOW FROM a.data)::int AS num_dia,
            CASE EXTRACT(DOW FROM a.data)::int
                WHEN 0 THEN 'Dom'
                WHEN 1 THEN 'Seg'
                WHEN 2 THEN 'Ter'
                WHEN 3 THEN 'Qua'
                WHEN 4 THEN 'Qui'
                WHEN 5 THEN 'Sex'
                WHEN 6 THEN 'Sab'
            END AS dia_semana,
            SPLIT_PART(a.hora::text, ':', 1)::int AS hora_int,
            (
                SPLIT_PART(a.hora::text, ':', 1)::int >= 19
                OR SPLIT_PART(a.hora::text, ':', 1)::int <= 5
            ) AS is_noturno,
            COUNT(*) AS total_acidentes,
            SUM(CASE WHEN a.feridos_graves > 0 OR a.fatais > 0 THEN 1 ELSE 0 END) AS graves_fatais,
            ROUND(
                100.0 * AVG(CASE WHEN a.feridos_graves > 0 OR a.fatais > 0 THEN 1 ELSE 0 END),
                2
            ) AS pct_grave_fatal,
            COALESCE(SUM(a.fatais), 0)::int AS total_mortes,
            NOW() AS atualizado_em
        FROM silver.acidentes a
        CROSS JOIN max_dt m
        WHERE a.data IS NOT NULL
          AND a.data::date <= (m.data_max - INTERVAL '60 days')::date
          AND a.hora IS NOT NULL
          AND a.hora::text ~ '^[0-9]{2}:'
        GROUP BY 1, 2, 3, 4, 5
        ORDER BY 1, 2, 4;
    """,

    # 3. Ranking de vias críticas (base consolidada, sem últimos 60d, com centroide para mapa)
    "ranking_vias": """
        DROP TABLE IF EXISTS gold.ranking_vias;
        CREATE TABLE gold.ranking_vias AS
        WITH max_dt AS (
            SELECT MAX(data)::date AS data_max
            FROM silver.acidentes
            WHERE data IS NOT NULL
        )
        SELECT
            a.logradouro_1 AS via,
            COUNT(*) AS total_acidentes,
            SUM(CASE WHEN a.feridos_graves > 0 OR a.fatais > 0 THEN 1 ELSE 0 END) AS graves_fatais,
            ROUND(
                100.0 * AVG(CASE WHEN a.feridos_graves > 0 OR a.fatais > 0 THEN 1 ELSE 0 END),
                2
            ) AS pct_grave_fatal,
            COALESCE(SUM(a.fatais), 0)::int AS total_mortes,
            AVG(CASE WHEN a.valido_para_mapa = TRUE THEN a.latitude END) AS lat_media,
            AVG(CASE WHEN a.valido_para_mapa = TRUE THEN a.longitude END) AS lon_media,
            NOW() AS atualizado_em
        FROM silver.acidentes a
        CROSS JOIN max_dt m
        WHERE a.data IS NOT NULL
          AND a.data::date <= (m.data_max - INTERVAL '60 days')::date
          AND a.logradouro_1 IS NOT NULL
          AND a.logradouro_1 <> 'Não informado'
        GROUP BY a.logradouro_1
        ORDER BY graves_fatais DESC;
    """,

    # 4. Perfil demográfico das vítimas por ano (JOIN pré-agregado, sem últimos 60d)
    "perfil_vitimas": """
        DROP TABLE IF EXISTS gold.perfil_vitimas;
        CREATE TABLE gold.perfil_vitimas AS
        WITH max_dt AS (
            SELECT MAX(data)::date AS data_max
            FROM silver.acidentes
            WHERE data IS NOT NULL
        )
        SELECT
            EXTRACT(YEAR FROM a.data)::int AS ano,
            v.faixa_etaria,
            v.sexo,
            v.papel_vitima,
            v.tipo_veiculo,
            COUNT(*) AS total_vitimas,
            SUM(CASE WHEN a.feridos_graves > 0 OR a.fatais > 0 THEN 1 ELSE 0 END) AS em_acidente_grave_fatal,
            SUM(CASE WHEN a.fatais > 0 THEN 1 ELSE 0 END) AS em_acidente_fatal,
            ROUND(
                100.0 * AVG(CASE WHEN a.feridos_graves > 0 OR a.fatais > 0 THEN 1 ELSE 0 END),
                2
            ) AS pct_grave_fatal,
            NOW() AS atualizado_em
        FROM silver.vitimas v
        INNER JOIN silver.acidentes a
            ON v.id_acidente = a.id_acidente
        CROSS JOIN max_dt m
        WHERE a.data IS NOT NULL
          AND a.data::date <= (m.data_max - INTERVAL '60 days')::date
          AND v.faixa_etaria IS NOT NULL
          AND v.faixa_etaria <> 'Não informado'
        GROUP BY 1, 2, 3, 4, 5
        ORDER BY 1, 2, 3, 4;
    """,

    # 5. ABT (Analytical Base Table) para modelagem - 100% livre de data leakage
    "abt_acidentes": """
        DROP TABLE IF EXISTS gold.abt_acidentes;
        CREATE TABLE gold.abt_acidentes AS
        WITH max_dt AS (
            SELECT MAX(data)::date AS data_max
            FROM silver.acidentes
            WHERE data IS NOT NULL
        ),
        base AS (
            SELECT
                a.id_acidente,
                a.data::date AS data_acidente,
                EXTRACT(YEAR FROM a.data)::int AS ano,
                EXTRACT(MONTH FROM a.data)::int AS mes,
                EXTRACT(DOW FROM a.data)::int AS dia_semana,
                CASE
                    WHEN a.hora IS NOT NULL AND a.hora::text ~ '^[0-9]{2}:'
                    THEN SPLIT_PART(a.hora::text, ':', 1)::int
                    ELSE NULL
                END AS hora_int,
                COALESCE(NULLIF(a.tipo_acidente, ''), 'Não informado') AS tipo_acidente,
                COALESCE(NULLIF(a.regiao, ''), 'Não informado') AS regiao,
                COALESCE(NULLIF(a.logradouro_1, ''), 'Não informado') AS logradouro_1,
                (COALESCE(a.carro_passeio, 0) > 0)::int AS tem_carro,
                (COALESCE(a.moto, 0) > 0)::int AS tem_moto,
                (COALESCE(a.bicicleta, 0) > 0)::int AS tem_bicicleta,
                (COALESCE(a.patinete, 0) > 0)::int AS tem_patinete,
                (COALESCE(a.onibus_urbano, 0) > 0)::int AS tem_onibus,
                (COALESCE(a.caminhao, 0) > 0)::int AS tem_caminhao,
                CASE
                    WHEN a.feridos_graves > 0 OR a.fatais > 0 THEN 1
                    ELSE 0
                END AS target_grave_fatal,
                (DATE_TRUNC('month', a.data)::date IN ('2024-05-01', '2024-06-01')) AS is_enchente_2024,
                (a.data::date > (m.data_max - INTERVAL '60 days')::date) AS is_em_consolidacao,
                (f.data IS NOT NULL)::int AS is_feriado
            FROM silver.acidentes a
            CROSS JOIN max_dt m
            LEFT JOIN silver.dim_feriados f
                ON a.data::date = f.data
               AND f.is_oficial = TRUE
            WHERE a.data IS NOT NULL
        )
        SELECT
            *,
            CASE
                WHEN hora_int IS NULL THEN NULL
                WHEN hora_int >= 19 OR hora_int <= 5 THEN 1
                ELSE 0
            END AS is_noturno,
            (dia_semana IN (0, 6))::int AS is_fim_de_semana,
            (tem_moto = 1 OR tem_bicicleta = 1 OR tem_patinete = 1)::int AS tem_veiculo_vulneravel,
            NOW() AS atualizado_em
        FROM base;
    """,

    # 6. Dimensões pré-agregadas para o Raio-X Exploratório (EDA) da Visão Geral
    "eda_dimensoes": """
        DROP TABLE IF EXISTS gold.eda_dimensoes;
        CREATE TABLE gold.eda_dimensoes AS
        WITH max_dt AS (
            SELECT DATE_TRUNC('month', MAX(data))::date AS ultimo_mes
            FROM silver.acidentes
            WHERE data IS NOT NULL
        ),
        base AS (
            SELECT
                EXTRACT(YEAR FROM a.data)::int AS ano,
                EXTRACT(MONTH FROM a.data)::int AS mes_num,
                (DATE_TRUNC('month', a.data)::date >= (m.ultimo_mes - INTERVAL '1 month')::date) AS is_em_consolidacao,
                COALESCE(NULLIF(a.tipo_acidente, ''), 'Não informado') AS tipo_acidente,
                COALESCE(NULLIF(a.regiao, ''), 'Não informado') AS regiao,
                (a.possui_vitima = TRUE) AS com_vitima,
                (COALESCE(a.feridos_graves, 0) > 0 OR COALESCE(a.fatais, 0) > 0) AS is_grave_fatal,
                (COALESCE(a.fatais, 0) > 0) AS is_fatal,
                COALESCE(a.fatais, 0)::int AS total_mortes,
                (COALESCE(a.carro_passeio, 0) > 0) AS tem_carro,
                (COALESCE(a.moto, 0) > 0) AS tem_moto,
                (COALESCE(a.onibus_urbano, 0) > 0
                    OR COALESCE(a.onibus_metropolitano, 0) > 0
                    OR COALESCE(a.onibus_interurbano, 0) > 0) AS tem_onibus,
                (COALESCE(a.caminhao, 0) > 0) AS tem_caminhao,
                (COALESCE(a.bicicleta, 0) > 0) AS tem_bicicleta,
                (COALESCE(a.patinete, 0) > 0) AS tem_patinete
            FROM silver.acidentes a
            CROSS JOIN max_dt m
            WHERE a.data IS NOT NULL
        ),
        por_tipo AS (
            SELECT
                ano,
                mes_num,
                is_em_consolidacao,
                'tipo_acidente'::text AS dimensao,
                tipo_acidente AS categoria,
                COUNT(*) AS total_acidentes,
                SUM(CASE WHEN com_vitima THEN 1 ELSE 0 END) AS com_vitima,
                SUM(CASE WHEN is_grave_fatal THEN 1 ELSE 0 END) AS graves_fatais,
                SUM(CASE WHEN is_fatal THEN 1 ELSE 0 END) AS acidentes_fatais,
                SUM(total_mortes)::int AS total_mortes
            FROM base
            GROUP BY 1, 2, 3, 4, 5
        ),
        por_regiao AS (
            SELECT
                ano,
                mes_num,
                is_em_consolidacao,
                'regiao'::text AS dimensao,
                regiao AS categoria,
                COUNT(*) AS total_acidentes,
                SUM(CASE WHEN com_vitima THEN 1 ELSE 0 END) AS com_vitima,
                SUM(CASE WHEN is_grave_fatal THEN 1 ELSE 0 END) AS graves_fatais,
                SUM(CASE WHEN is_fatal THEN 1 ELSE 0 END) AS acidentes_fatais,
                SUM(total_mortes)::int AS total_mortes
            FROM base
            WHERE regiao <> 'Não informado'
            GROUP BY 1, 2, 3, 4, 5
        ),
        por_modal AS (
            SELECT
                b.ano,
                b.mes_num,
                b.is_em_consolidacao,
                'modal'::text AS dimensao,
                v.modal AS categoria,
                COUNT(*) AS total_acidentes,
                SUM(CASE WHEN b.com_vitima THEN 1 ELSE 0 END) AS com_vitima,
                SUM(CASE WHEN b.is_grave_fatal THEN 1 ELSE 0 END) AS graves_fatais,
                SUM(CASE WHEN b.is_fatal THEN 1 ELSE 0 END) AS acidentes_fatais,
                SUM(b.total_mortes)::int AS total_mortes
            FROM base b
            CROSS JOIN LATERAL (
                VALUES
                    ('Automóvel', b.tem_carro),
                    ('Motocicleta', b.tem_moto),
                    ('Ônibus', b.tem_onibus),
                    ('Caminhão', b.tem_caminhao),
                    ('Bicicleta', b.tem_bicicleta),
                    ('Patinete', b.tem_patinete)
            ) AS v(modal, presente)
            WHERE v.presente = TRUE
            GROUP BY 1, 2, 3, 4, 5
        )
        SELECT *, NOW() AS atualizado_em FROM por_tipo
        UNION ALL
        SELECT *, NOW() AS atualizado_em FROM por_regiao
        UNION ALL
        SELECT *, NOW() AS atualizado_em FROM por_modal;
    """,
}


def build_gold():
    engine = get_engine()
    logger.info("Iniciando construção da Camada Gold no Neon PostgreSQL...")

    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS gold;"))
        garantir_tabela_dim_feriados(conn)

        for nome_tabela, sql in GOLD_QUERIES.items():
            logger.info(f"Recriando gold.{nome_tabela}...")
            conn.execute(text(sql))

        for nome_tabela in GOLD_QUERIES:
            count = conn.execute(
                text(f"SELECT COUNT(*) FROM gold.{nome_tabela};")
            ).scalar()
            logger.info(f"gold.{nome_tabela} pronta -> {count:,} linhas")

        qtd_feriados = conn.execute(
            text("SELECT COALESCE(SUM(is_feriado), 0) FROM gold.abt_acidentes;")
        ).scalar()
        if qtd_feriados == 0:
            logger.warning(
                "gold.abt_acidentes sem ocorrências marcadas como feriado (is_feriado=1). "
                "Execute 'python -m src.feriados' para popular silver.dim_feriados."
            )
        else:
            logger.info(f"gold.abt_acidentes -> {qtd_feriados:,} sinistros em dias de feriado.")

    logger.info("Camada Gold atualizada com sucesso!")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    build_gold()