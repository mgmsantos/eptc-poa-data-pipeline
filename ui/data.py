import os

import numpy as np
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine

from ui.formatters import fmt_via


@st.cache_resource
def get_engine():
    load_dotenv()
    db_url = os.getenv("DATABASE_URL")
    if not db_url and "DATABASE_URL" in st.secrets:
        db_url = st.secrets["DATABASE_URL"]
    if not db_url:
        st.error("Variável DATABASE_URL não encontrada no .env ou em st.secrets.")
        st.stop()
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(
        db_url,
        pool_pre_ping=True,
        pool_recycle=300,
    )


def _read_sql_safe(sql: str, engine) -> pd.DataFrame:
    """Executa consulta em conexão limpa e garante rollback em caso de falha."""
    with engine.connect() as conn:
        try:
            return pd.read_sql(sql, conn)
        except Exception:
            conn.rollback()
            raise


@st.cache_data(ttl=900)
def load_gold_data():
    engine = get_engine()

    df_kpi = _read_sql_safe("SELECT * FROM gold.kpi_mensal ORDER BY mes;", engine)
    df_hora = _read_sql_safe("SELECT * FROM gold.risco_horario ORDER BY num_dia, hora_int;", engine)
    df_vias = _read_sql_safe("SELECT * FROM gold.ranking_vias;", engine)
    df_vit = _read_sql_safe("SELECT * FROM gold.perfil_vitimas;", engine)

    if "ano" in df_hora.columns:
        df_hora["ano"] = df_hora["ano"].astype(int)
    if "ano" in df_vit.columns:
        df_vit["ano"] = df_vit["ano"].astype(int)

    if "via" in df_vias.columns:
        df_vias["via_label"] = df_vias["via"].apply(fmt_via)

    try:
        df_eb = _read_sql_safe("SELECT * FROM gold.vias_risco_eb ORDER BY ranking_conservador;", engine)
        cols_geo = [c for c in ["via", "lat_media", "lon_media", "total_mortes"] if c in df_vias.columns]
        if "via" in cols_geo:
            df_eb = df_eb.merge(df_vias[cols_geo], left_on="logradouro_1", right_on="via", how="left")
            df_eb = df_eb.drop(columns=["via"])
        if "total_mortes" not in df_eb.columns:
            df_eb["total_mortes"] = 0
        df_eb["total_mortes"] = df_eb["total_mortes"].fillna(0).astype(int)

        df_eb["via_label"] = df_eb["logradouro_1"].apply(fmt_via)
        df_eb["risco_estimado_pct"] = df_eb["taxa_eb"] * 100.0
        df_eb["taxa_bruta_pct"] = df_eb["taxa_bruta"] * 100.0
        df_eb["piso_risco_pct"] = df_eb["ic_inf"] * 100.0
        df_eb["teto_risco_pct"] = df_eb["ic_sup"] * 100.0
        df_eb["media_cidade_pct"] = df_eb["media_prior"] * 100.0
        df_eb["fator_media"] = df_eb["taxa_eb"] / df_eb["media_prior"]
        df_eb["prioridade"] = df_eb["status_risco"].map(
            {
                "Crítico Confirmado": "Prioridade Alta",
                "Dentro da Média / Em Observação": "Monitoramento",
                "Abaixo da Média": "Baixa Severidade",
            }
        ).fillna("Monitoramento")
        df_eb["evidencia"] = np.select(
            [df_eb["peso_dados"] >= 0.75, df_eb["peso_dados"] >= 0.40],
            ["Alta", "Média"],
            default="Inicial",
        )
    except Exception:
        df_eb = pd.DataFrame()

    try:
        df_logit = _read_sql_safe("SELECT * FROM gold.fatores_risco_logit;", engine)
        if not df_logit.empty and "fator" in df_logit.columns:
            df_logit["fator"] = (
                df_logit["fator"]
                .astype(str)
                .str.replace("–", "-", regex=False)
                .str.replace("—", "-", regex=False)
            )
    except Exception:
        df_logit = pd.DataFrame()

    try:
        df_logit_hist = _read_sql_safe(
            "SELECT * FROM gold.historico_metricas_logit ORDER BY executado_em;",
            engine,
        )
        if not df_logit_hist.empty and "executado_em" in df_logit_hist.columns:
            df_logit_hist["executado_em"] = pd.to_datetime(df_logit_hist["executado_em"])
    except Exception:
        df_logit_hist = pd.DataFrame()

    try:
        df_logit_cov = _read_sql_safe(
            "SELECT termo_i, termo_j, cov FROM gold.fatores_risco_logit_cov;",
            engine,
        )
    except Exception:
        df_logit_cov = pd.DataFrame()

    try:
        df_eda = _read_sql_safe("SELECT * FROM gold.eda_dimensoes;", engine)
        if not df_eda.empty:
            df_eda["ano"] = df_eda["ano"].astype(int)
            df_eda["mes_num"] = df_eda["mes_num"].astype(int)
    except Exception:
        df_eda = pd.DataFrame()

    try:
        df_eda_clima = _read_sql_safe("SELECT * FROM gold.eda_clima;", engine)
        if not df_eda_clima.empty:
            df_eda_clima["ano"] = df_eda_clima["ano"].astype(int)
            df_eda_clima["mes_num"] = df_eda_clima["mes_num"].astype(int)
            df_eda_clima["ordem_clima"] = df_eda_clima["ordem_clima"].astype(int)
    except Exception:
        df_eda_clima = pd.DataFrame()

    df_kpi["mes"] = pd.to_datetime(df_kpi["mes"])
    df_kpi["ano"] = df_kpi["mes"].dt.year.astype(int)
    df_kpi["mes_num"] = df_kpi["mes"].dt.month.astype(int)
    return (
        df_kpi,
        df_hora,
        df_vias,
        df_vit,
        df_eb,
        df_logit,
        df_logit_hist,
        df_logit_cov,
        df_eda,
        df_eda_clima,
    )
