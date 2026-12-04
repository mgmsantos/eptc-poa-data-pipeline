from datetime import datetime, timezone
import logging

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import betaln
from scipy.stats import beta as beta_dist
from sqlalchemy import Engine, create_engine, text

from src.config import DATABASE_URL

logger = logging.getLogger(__name__)

COL_DATA = "data_acidente"

# Parâmetros de segurança do Quality Gate
MIN_VIAS_AVALIADAS = 100
MEDIA_PRIOR_MIN = 0.01
MEDIA_PRIOR_MAX = 0.30
FORCA_PRIOR_MIN = 0.5
FORCA_PRIOR_MAX = 10_000.0
LOG_PARAM_BOUNDS = [(-10.0, 12.0), (-10.0, 12.0)]


def _get_engine() -> Engine:
    if not DATABASE_URL:
        raise ValueError("Variável de ambiente DATABASE_URL não encontrada.")
    url = DATABASE_URL
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(url, pool_pre_ping=True, pool_recycle=300)


def _validar_quality_gate(
    vias: pd.DataFrame,
    alpha_0: float,
    beta_0: float,
    media_prior: float,
    forca_prior: float,
) -> None:
    """Impede sobrescrever gold.vias_risco_eb em caso de anomalia estatística ou de dados."""
    if len(vias) < MIN_VIAS_AVALIADAS:
        raise RuntimeError(
            f"Abortado: apenas {len(vias)} vias avaliadas (mínimo exigido: {MIN_VIAS_AVALIADAS})."
        )

    if vias["logradouro_1"].duplicated().any():
        raise RuntimeError("Abortado: logradouros duplicados detectados no ranking EB.")

    if not (np.isfinite(alpha_0) and np.isfinite(beta_0) and alpha_0 > 0 and beta_0 > 0):
        raise RuntimeError(
            f"Abortado: hiperparâmetros Beta inválidos (alpha_0={alpha_0}, beta_0={beta_0})."
        )

    if not (MEDIA_PRIOR_MIN <= media_prior <= MEDIA_PRIOR_MAX):
        raise RuntimeError(
            f"Abortado: média prior fora da faixa plausível "
            f"({media_prior:.2%}; esperado: {MEDIA_PRIOR_MIN:.0%} a {MEDIA_PRIOR_MAX:.0%})."
        )

    if not (FORCA_PRIOR_MIN <= forca_prior <= FORCA_PRIOR_MAX):
        raise RuntimeError(
            f"Abortado: força da prior degenerada (alpha_0 + beta_0 = {forca_prior:.2f})."
        )

    cols_prob = ["taxa_bruta", "taxa_eb", "ic_inf", "ic_sup", "peso_dados"]
    vals = vias[cols_prob].to_numpy(dtype=float)
    if not np.all(np.isfinite(vals)) or np.any(vals < 0.0) or np.any(vals > 1.0):
        raise RuntimeError(
            "Abortado: probabilidades ou intervalos contêm NaN, Inf ou valores fora de [0, 1]."
        )

    tol = 1e-9
    ordem_valida = (
        (vias["ic_inf"] <= vias["taxa_eb"] + tol)
        & (vias["taxa_eb"] <= vias["ic_sup"] + tol)
    ).all()
    if not ordem_valida:
        raise RuntimeError("Abortado: violação de consistência (ic_inf <= taxa_eb <= ic_sup).")


def calcular_ranking_eb(df_abt: pd.DataFrame) -> pd.DataFrame:
    df = df_abt[
        (~df_abt["is_em_consolidacao"].astype(bool))
        & df_abt["logradouro_1"].notna()
        & (df_abt["logradouro_1"] != "Não informado")
    ].copy()
    df[COL_DATA] = pd.to_datetime(df[COL_DATA], errors="coerce")
    df = df.dropna(subset=[COL_DATA, "target_grave_fatal"]).copy()

    if df.empty or df["target_grave_fatal"].nunique() < 2:
        raise RuntimeError("Base consolidada insuficiente para ajuste do Empirical Bayes.")

    vias = df.groupby("logradouro_1", as_index=False).agg(
        n_sinistros=("id_acidente", "count"),
        k_graves_fatais=("target_grave_fatal", "sum"),
    )
    vias["n_sinistros"] = vias["n_sinistros"].astype(int)
    vias["k_graves_fatais"] = vias["k_graves_fatais"].astype(int)

    if ((vias["k_graves_fatais"] < 0) | (vias["k_graves_fatais"] > vias["n_sinistros"])).any():
        raise RuntimeError("Abortado: contagem k_graves_fatais inconsistente com n_sinistros.")

    k_arr = vias["k_graves_fatais"].to_numpy(dtype=float)
    n_arr = vias["n_sinistros"].to_numpy(dtype=float)
    vias["taxa_bruta"] = k_arr / n_arr

    def neg_log_likelihood(params, k, n):
        a = float(np.exp(params[0]))
        b = float(np.exp(params[1]))
        val = -float(np.mean(betaln(k + a, n - k + b) - betaln(a, b)))
        return val if np.isfinite(val) else 1e12

    res = minimize(
        neg_log_likelihood,
        x0=[np.log(2.0), np.log(28.0)],
        args=(k_arr, n_arr),
        method="L-BFGS-B",
        bounds=LOG_PARAM_BOUNDS,
    )
    if not res.success:
        raise RuntimeError(f"MLE Empirical Bayes não convergiu: {res.message}")

    alpha_0, beta_0 = float(np.exp(res.x[0])), float(np.exp(res.x[1]))
    media_prior = alpha_0 / (alpha_0 + beta_0)
    forca_prior = alpha_0 + beta_0

    a_post = alpha_0 + k_arr
    b_post = beta_0 + (n_arr - k_arr)

    vias["taxa_eb"] = a_post / (a_post + b_post)
    vias["ic_inf"] = beta_dist.ppf(0.025, a_post, b_post)
    vias["ic_sup"] = beta_dist.ppf(0.975, a_post, b_post)
    vias["peso_dados"] = n_arr / (n_arr + forca_prior)
    vias["media_prior"] = media_prior
    vias["forca_prior"] = forca_prior
    vias["data_inicio"] = df[COL_DATA].min().date()
    vias["data_fim"] = df[COL_DATA].max().date()
    vias["status_risco"] = np.select(
        [vias["ic_inf"] > media_prior, vias["ic_sup"] < media_prior],
        ["Crítico Confirmado", "Abaixo da Média"],
        default="Dentro da Média / Em Observação",
    )

    # Ordenação determinística em caso de empate em ic_inf
    vias = (
        vias.sort_values(
            by=["ic_inf", "taxa_eb", "n_sinistros", "logradouro_1"],
            ascending=[False, False, False, True],
        )
        .reset_index(drop=True)
    )
    vias["ranking_conservador"] = vias.index + 1
    vias["atualizado_em"] = datetime.now(timezone.utc)

    _validar_quality_gate(vias, alpha_0, beta_0, media_prior, forca_prior)
    return vias


def executar_empirical_bayes(engine: Engine | None = None) -> pd.DataFrame:
    """Ajusta o modelo Empirical Bayes (Beta-Binomial), valida o Quality Gate e persiste na Gold."""
    logger.info("Calculando ranking Empirical Bayes (gold.vias_risco_eb)...")
    engine_local = engine is None
    if engine is None:
        engine = _get_engine()

    query = f"""
    SELECT
        id_acidente,
        {COL_DATA},
        logradouro_1,
        target_grave_fatal,
        is_em_consolidacao
    FROM gold.abt_acidentes
    WHERE NOT is_em_consolidacao
      AND logradouro_1 IS NOT NULL
      AND logradouro_1 <> 'Não informado';
    """

    try:
        with engine.connect() as conn:
            df_abt = pd.read_sql(query, conn)

        df_eb = calcular_ranking_eb(df_abt)

        # Escrita transacional: em caso de falha, a tabela anterior é preservada
        with engine.begin() as conn:
            df_eb.to_sql(
                name="vias_risco_eb",
                con=conn,
                schema="gold",
                if_exists="replace",
                index=False,
            )
            qtd = conn.execute(text("SELECT COUNT(*) FROM gold.vias_risco_eb;")).scalar()

        media_pct = float(df_eb["media_prior"].iloc[0]) * 100.0
        forca = float(df_eb["forca_prior"].iloc[0])
        n_crit = int((df_eb["status_risco"] == "Crítico Confirmado").sum())

        logger.info(
            "gold.vias_risco_eb atualizada (%s vias | Prior=%.2f%% | Força=%.1f | Críticas=%s).",
            qtd,
            media_pct,
            forca,
            n_crit,
        )
        return df_eb
    finally:
        if engine_local:
            engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    executar_empirical_bayes()