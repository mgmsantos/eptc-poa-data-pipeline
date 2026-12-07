import logging

from sqlalchemy import create_engine, text

from src.clima import garantir_tabelas_clima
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
                a.latitude,
                a.longitude,
                a.valido_para_mapa,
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
        ),
        com_ponto_clima AS (
            SELECT
                b.id_acidente,
                b.data_acidente,
                b.ano,
                b.mes,
                b.dia_semana,
                b.hora_int,
                b.tipo_acidente,
                b.regiao,
                b.logradouro_1,
                b.tem_carro,
                b.tem_moto,
                b.tem_bicicleta,
                b.tem_patinete,
                b.tem_onibus,
                b.tem_caminhao,
                b.target_grave_fatal,
                b.is_enchente_2024,
                b.is_em_consolidacao,
                b.is_feriado,
                COALESCE(p_geo.ponto_id, p_reg.ponto_id) AS ponto_clima_id,
                CASE
                    WHEN p_geo.ponto_id IS NOT NULL THEN 'coordenada'
                    WHEN p_reg.ponto_id IS NOT NULL THEN 'regiao'
                    ELSE 'nao_associado'
                END AS metodo_join_clima
            FROM base b
            LEFT JOIN LATERAL (
                SELECT p.ponto_id
                FROM silver.dim_pontos_clima p
                WHERE b.valido_para_mapa = TRUE
                  AND b.latitude IS NOT NULL
                  AND b.longitude IS NOT NULL
                ORDER BY
                    POWER(b.latitude - p.lat_ref, 2)
                    + POWER((b.longitude - p.lon_ref) * 0.866, 2)
                LIMIT 1
            ) p_geo ON TRUE
            LEFT JOIN silver.dim_pontos_clima p_reg
                ON p_reg.regiao_fallback = b.regiao
        )
        SELECT
            b.*,
            CASE
                WHEN b.hora_int IS NULL THEN NULL
                WHEN b.hora_int >= 19 OR b.hora_int <= 5 THEN 1
                ELSE 0
            END AS is_noturno,
            (b.dia_semana IN (0, 6))::int AS is_fim_de_semana,
            (b.tem_moto = 1 OR b.tem_bicicleta = 1 OR b.tem_patinete = 1)::int AS tem_veiculo_vulneravel,
            c.precipitacao_mm,
            c.precipitacao_3h_mm,
            c.temperatura_c,
            c.vento_kmh,
            c.is_dia,
            NOW() AS atualizado_em
        FROM com_ponto_clima b
        LEFT JOIN silver.dim_clima_horario c
            ON c.ponto_id = b.ponto_clima_id
           AND c.data = b.data_acidente
           AND c.hora_int = b.hora_int;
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

    # 7. Dimensão climática horária pré-agregada para a lente Clima & Precipitação da Visão Geral
    "eda_clima": """
        DROP TABLE IF EXISTS gold.eda_clima;
        CREATE TABLE gold.eda_clima AS
        WITH bounds AS (
            SELECT
                MIN(data)::date AS dt_min,
                MAX(data)::date AS dt_max,
                DATE_TRUNC('month', MAX(data))::date AS ultimo_mes
            FROM silver.acidentes
            WHERE data IS NOT NULL
        ),
        clima_cidade AS (
            SELECT
                c.data,
                c.hora_int,
                AVG(c.precipitacao_mm)::real AS precipitacao_mm,
                AVG(c.precipitacao_3h_mm)::real AS precipitacao_3h_mm
            FROM silver.dim_clima_horario c
            CROSS JOIN bounds b
            WHERE c.data BETWEEN b.dt_min AND b.dt_max
              AND c.precipitacao_mm IS NOT NULL
            GROUP BY 1, 2
        ),
        acidentes_hora AS (
            SELECT
                a.data::date AS data,
                SPLIT_PART(a.hora::text, ':', 1)::int AS hora_int,
                COUNT(*)::int AS total_acidentes,
                SUM(CASE WHEN COALESCE(a.feridos_graves, 0) > 0 OR COALESCE(a.fatais, 0) > 0 THEN 1 ELSE 0 END)::int AS graves_fatais,
                COALESCE(SUM(a.fatais), 0)::int AS total_mortes,
                SUM(CASE WHEN COALESCE(a.moto, 0) > 0 THEN 1 ELSE 0 END)::int AS com_moto,
                SUM(CASE WHEN COALESCE(a.bicicleta, 0) > 0 THEN 1 ELSE 0 END)::int AS com_bicicleta,
                SUM(CASE WHEN COALESCE(a.tipo_acidente, '') = 'Atropelamento' THEN 1 ELSE 0 END)::int AS atropelamentos
            FROM silver.acidentes a
            WHERE a.data IS NOT NULL
              AND a.hora IS NOT NULL
              AND a.hora::text ~ '^[0-9]{2}:'
            GROUP BY 1, 2
        ),
        classificado AS (
            SELECT
                EXTRACT(YEAR FROM c.data)::int AS ano,
                EXTRACT(MONTH FROM c.data)::int AS mes_num,
                (DATE_TRUNC('month', c.data)::date >= (b.ultimo_mes - INTERVAL '1 month')::date) AS is_em_consolidacao,
                (DATE_TRUNC('month', c.data)::date IN ('2024-05-01', '2024-06-01')) AS is_enchente_2024,
                CASE
                    WHEN c.precipitacao_mm >= 5.0 THEN 4
                    WHEN c.precipitacao_mm >= 2.0 THEN 3
                    WHEN c.precipitacao_mm >= 0.2 OR COALESCE(c.precipitacao_3h_mm, 0) >= 1.0 THEN 2
                    ELSE 1
                END AS ordem_clima,
                CASE
                    WHEN c.precipitacao_mm >= 5.0 THEN 'Chuva forte (≥ 5 mm/h)'
                    WHEN c.precipitacao_mm >= 2.0 THEN 'Chuva moderada (2-5 mm/h)'
                    WHEN c.precipitacao_mm >= 0.2 OR COALESCE(c.precipitacao_3h_mm, 0) >= 1.0 THEN 'Pista molhada / Fraca'
                    ELSE 'Seco'
                END AS condicao_clima,
                COALESCE(a.total_acidentes, 0)::int AS total_acidentes,
                COALESCE(a.graves_fatais, 0)::int AS graves_fatais,
                COALESCE(a.total_mortes, 0)::int AS total_mortes,
                COALESCE(a.com_moto, 0)::int AS com_moto,
                COALESCE(a.com_bicicleta, 0)::int AS com_bicicleta,
                COALESCE(a.atropelamentos, 0)::int AS atropelamentos
            FROM clima_cidade c
            CROSS JOIN bounds b
            LEFT JOIN acidentes_hora a
                ON a.data = c.data
               AND a.hora_int = c.hora_int
        )
        SELECT
            ano,
            mes_num,
            is_em_consolidacao,
            is_enchente_2024,
            ordem_clima,
            condicao_clima,
            COUNT(*)::int AS horas_clima,
            SUM(total_acidentes)::int AS total_acidentes,
            SUM(graves_fatais)::int AS graves_fatais,
            SUM(total_mortes)::int AS total_mortes,
            SUM(com_moto)::int AS com_moto,
            SUM(com_bicicleta)::int AS com_bicicleta,
            SUM(atropelamentos)::int AS atropelamentos,
            NOW() AS atualizado_em
        FROM classificado
        GROUP BY 1, 2, 3, 4, 5, 6
        ORDER BY 1, 2, 5;
    """,
}


def build_gold():
    engine = get_engine()
    logger.info("Iniciando construção da Camada Gold no Neon PostgreSQL...")

    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS gold;"))
        garantir_tabela_dim_feriados(conn)
        garantir_tabelas_clima(conn)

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

        clima_stats = conn.execute(
            text(
                """
                SELECT
                    COUNT(*) AS total,
                    COUNT(precipitacao_mm) AS com_clima,
                    SUM(CASE WHEN precipitacao_mm IS NOT NULL AND metodo_join_clima = 'coordenada' THEN 1 ELSE 0 END) AS por_coord,
                    SUM(CASE WHEN precipitacao_mm IS NOT NULL AND metodo_join_clima = 'regiao' THEN 1 ELSE 0 END) AS por_regiao
                FROM gold.abt_acidentes;
                """
            )
        ).mappings().fetchone()
        if not clima_stats or clima_stats["com_clima"] == 0:
            logger.warning(
                "gold.abt_acidentes sem dados climáticos (precipitacao_mm IS NULL). "
                "Execute 'python -m src.clima' para popular silver.dim_clima_horario."
            )
        else:
            pct_clima = 100.0 * clima_stats["com_clima"] / max(clima_stats["total"], 1)
            logger.info(
                "gold.abt_acidentes -> %s/%s sinistros com clima horário (%.1f%% | coord=%s, regiao=%s).",
                f"{clima_stats['com_clima']:,}",
                f"{clima_stats['total']:,}",
                pct_clima,
                f"{clima_stats['por_coord']:,}",
                f"{clima_stats['por_regiao']:,}",
            )

    logger.info("Camada Gold atualizada com sucesso!")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    build_gold()