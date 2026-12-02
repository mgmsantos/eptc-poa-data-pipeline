import os
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from scipy.optimize import minimize
from scipy.special import betaln
from scipy.stats import beta as beta_dist
from sqlalchemy import create_engine

COL_DATA = "data_acidente"


def _get_engine():
    load_dotenv()
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise ValueError("Variável DATABASE_URL não encontrada.")
    if db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(db_url)


def calcular_ranking_eb(df_abt: pd.DataFrame) -> pd.DataFrame:
    df = df_abt[
        (~df_abt["is_em_consolidacao"]) & (df_abt["logradouro_1"] != "Não informado")
    ].copy()
    df[COL_DATA] = pd.to_datetime(df[COL_DATA], errors="coerce")

    vias = df.groupby("logradouro_1", as_index=False).agg(
        n_sinistros=("id_acidente", "count"),
        k_graves_fatais=("target_grave_fatal", "sum"),
    )
    vias["taxa_bruta"] = vias["k_graves_fatais"] / vias["n_sinistros"]

    def neg_log_likelihood(params, k, n):
        a, b = np.exp(params[0]), np.exp(params[1])
        return -np.mean(betaln(k + a, n - k + b) - betaln(a, b))

    res = minimize(
        neg_log_likelihood,
        x0=[np.log(2.0), np.log(28.0)],
        args=(vias["k_graves_fatais"].values, vias["n_sinistros"].values),
        method="L-BFGS-B",
    )
    if not res.success:
        raise RuntimeError(f"MLE Empirical Bayes não convergiu: {res.message}")

    alpha_0, beta_0 = np.exp(res.x)
    media_prior = alpha_0 / (alpha_0 + beta_0)
    forca_prior = alpha_0 + beta_0

    a_post = alpha_0 + vias["k_graves_fatais"]
    b_post = beta_0 + (vias["n_sinistros"] - vias["k_graves_fatais"])

    vias["taxa_eb"] = a_post / (a_post + b_post)
    vias["ic_inf"] = beta_dist.ppf(0.025, a_post, b_post)
    vias["ic_sup"] = beta_dist.ppf(0.975, a_post, b_post)
    vias["peso_dados"] = vias["n_sinistros"] / (vias["n_sinistros"] + forca_prior)
    vias["media_prior"] = media_prior
    vias["forca_prior"] = forca_prior
    vias["data_inicio"] = df[COL_DATA].min().date()
    vias["data_fim"] = df[COL_DATA].max().date()
    vias["status_risco"] = np.select(
        [vias["ic_inf"] > media_prior, vias["ic_sup"] < media_prior],
        ["Crítico Confirmado", "Abaixo da Média"],
        default="Dentro da Média / Em Observação",
    )

    vias = vias.sort_values("ic_inf", ascending=False).reset_index(drop=True)
    vias["ranking_conservador"] = vias.index + 1
    return vias


def executar_empirical_bayes() -> None:
    print("Calculando ranking Empirical Bayes (gold.vias_risco_eb)...")
    engine = _get_engine()

    query = f"""
    SELECT id_acidente, {COL_DATA}, logradouro_1, target_grave_fatal, is_em_consolidacao
    FROM gold.abt_acidentes
    WHERE is_em_consolidacao = FALSE
      AND logradouro_1 <> 'Não informado'
    """
    df_abt = pd.read_sql(query, engine)
    df_eb = calcular_ranking_eb(df_abt)

    df_eb.to_sql("vias_risco_eb", engine, schema="gold", if_exists="replace", index=False)
    print(f"gold.vias_risco_eb atualizada com {len(df_eb):,} vias.".replace(",", "."))