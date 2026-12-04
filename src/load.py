import logging

import pandas as pd
from sqlalchemy import create_engine, text

from src.config import DATABASE_URL, SILVER_DIR

logger = logging.getLogger(__name__)

# Bloqueia carga caso o novo arquivo tenha menos de 95% das linhas já salvas no banco
MIN_RATIO_VOLUME = 0.95


def criar_engine():
    if not DATABASE_URL:
        raise ValueError("Variável DATABASE_URL não encontrada no arquivo .env")
    url = DATABASE_URL
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(url, pool_pre_ping=True, pool_recycle=300)


def _validar_nao_encolhimento(
    conn,
    nome_tabela: str,
    qtd_nova: int,
    min_ratio: float = MIN_RATIO_VOLUME,
) -> None:
    """Impede sobrescrever o histórico do banco com uma extração parcial."""
    tabela_qualificada = f"silver.{nome_tabela}"
    existe = conn.execute(
        text("SELECT to_regclass(:tabela);"),
        {"tabela": tabela_qualificada},
    ).scalar()

    if existe is None:
        return

    qtd_atual = conn.execute(
        text(f"SELECT COUNT(*) FROM {tabela_qualificada};")
    ).scalar() or 0

    if qtd_atual == 0:
        return

    minimo_aceito = int(qtd_atual * min_ratio)
    if qtd_nova < minimo_aceito:
        raise ValueError(
            f"[{tabela_qualificada}] Encolhimento abrupto detectado: "
            f"nova carga tem {qtd_nova:,} linhas vs. {qtd_atual:,} no banco "
            f"(mínimo aceito: {minimo_aceito:,} / {min_ratio:.0%}). "
            f"Carga abortada para preservar o histórico."
        )


def carregar_parquet_para_postgres(
    conn,
    nome_arquivo: str,
    nome_tabela: str,
    permitir_encolhimento: bool = False,
) -> None:
    caminho = SILVER_DIR / nome_arquivo
    df = pd.read_parquet(caminho)

    if not permitir_encolhimento:
        _validar_nao_encolhimento(conn, nome_tabela=nome_tabela, qtd_nova=len(df))

    logger.info(f"Carregando {len(df):,} linhas em silver.{nome_tabela}...")
    df.to_sql(
        name=nome_tabela,
        con=conn,
        schema="silver",
        if_exists="replace",
        index=False,
        chunksize=1000,
        method="multi",
    )
    logger.info(f"Tabela silver.{nome_tabela} carregada com sucesso.")


def executar_carga(permitir_encolhimento: bool = False) -> None:
    engine = criar_engine()
    # Transação única: se qualquer checagem ou carga falhar, tudo sofre rollback
    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS silver;"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS gold;"))

        carregar_parquet_para_postgres(
            conn,
            "acidentes_silver.parquet",
            "acidentes",
            permitir_encolhimento=permitir_encolhimento,
        )
        carregar_parquet_para_postgres(
            conn,
            "vitimas_silver.parquet",
            "vitimas",
            permitir_encolhimento=permitir_encolhimento,
        )


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    executar_carga()