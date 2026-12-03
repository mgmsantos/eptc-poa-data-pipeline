import logging
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from dotenv import load_dotenv
from sklearn.metrics import average_precision_score, roc_auc_score
from sqlalchemy import Engine, create_engine, text

logger = logging.getLogger(__name__)

# Parâmetros de segurança do Quality Gate
MIN_GRAVES_TIPO = 1
MIN_GRAVES_REGIAO = 1
MIN_GRAVES_ANO = 10
MIN_OCORRENCIAS_PATINETE = 50
MIN_ROC_AUC = 0.75
MAX_IC_SUP = 100.0


def _get_engine() -> Engine:
    load_dotenv()
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise ValueError("Variável de ambiente DATABASE_URL não encontrada.")
    if db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(db_url, pool_pre_ping=True)


def _parse_variavel(
    termo: str, ref_tipo: str, ref_regiao: str, ref_ano: int
) -> tuple[str, str]:
    mapa_direto = {
        "is_fim_de_semana": ("Temporal", "Fim de Semana (vs. Dia útil)"),
        "tem_moto": ("Modal", "Envolve Motocicleta"),
        "tem_bicicleta": ("Modal", "Envolve Bicicleta"),
        "tem_patinete": ("Modal", "Envolve Patinete"),
        "tem_carro": ("Modal", "Envolve Automóvel"),
        "tem_onibus": ("Modal", "Envolve Ônibus"),
        "tem_caminhao": ("Modal", "Envolve Caminhão"),
    }
    if termo in mapa_direto:
        return mapa_direto[termo]
    if "faixa_horaria_19h" in termo:
        cat = termo.split("[T.")[-1].rstrip("]")
        horas = {
            "Madrugada": "00h–05h",
            "Manhã": "06h–11h",
            "Noite": "19h–23h",
        }.get(cat, "")
        return ("Temporal", f"Turno: {cat} {horas} (vs. Tarde/Pico 12h–18h)")
    if "tipo_acidente" in termo:
        cat = termo.split("[T.")[-1].rstrip("]")
        return ("Tipo de Sinistro", f"Tipo: {cat} (vs. {ref_tipo})")
    if "regiao" in termo:
        cat = termo.split("[T.")[-1].rstrip("]")
        return ("Região", f"Região: {cat} (vs. {ref_regiao})")
    if "C(ano" in termo:
        cat = termo.split("[T.")[-1].rstrip("]")
        return ("Controle Anual", f"Ano: {cat} (vs. {ref_ano})")
    return ("Outros", termo)


def _validar_quality_gate(
    modelo, df_export: pd.DataFrame, roc_auc: float
) -> None:
    """Impede sobrescrever a tabela gold se o modelo apresentar instabilidade."""
    if not modelo.mle_retvals.get("converged", False):
        raise RuntimeError("Abortado: Regressão Logística não convergiu no MLE.")

    intercepto = float(modelo.params.get("Intercept", np.nan))
    if not np.isfinite(intercepto):
        raise RuntimeError("Abortado: Intercepto inválido (NaN/Inf) no MLE.")

    valores_criticos = df_export[["odds_ratio", "ic_inf", "ic_sup"]].to_numpy()
    if not np.all(np.isfinite(valores_criticos)) or np.any(valores_criticos <= 0):
        raise RuntimeError(
            "Abortado: Odds Ratios ou ICs contêm NaN, Inf ou valores <= 0 (possível separação no MLE)."
        )

    max_ic = float(df_export["ic_sup"].max())
    if max_ic > MAX_IC_SUP:
        raise RuntimeError(
            f"Abortado: IC superior anômalo detectado ({max_ic:.1f} > {MAX_IC_SUP})."
        )

    if roc_auc < MIN_ROC_AUC:
        raise RuntimeError(
            f"Abortado: ROC-AUC abaixo do piso de segurança ({roc_auc:.4f} < {MIN_ROC_AUC})."
        )


def _extrair_or_por_fator(df_export: pd.DataFrame, trecho: str) -> float | None:
    match = df_export[df_export["termo_modelo"].str.contains(trecho, regex=False)]
    if match.empty:
        return None
    return round(float(match.iloc[0]["odds_ratio"]), 4)


def executar_fatores_risco_logit(
    engine: Engine | None = None,
    janela_anos: int | None = None,
    registrar_historico: bool = True,
) -> pd.DataFrame:
    """Ajusta a Regressão Logística (corte 19h), valida o Quality Gate e persiste na camada gold.

    Args:
        engine: Engine SQLAlchemy compartilhada (opcional).
        janela_anos: Se informado (ex.: 5), limita a leitura aos últimos N anos consolidados.
        registrar_historico: Se True, faz append de 1 linha em gold.historico_metricas_logit.
    """
    engine_local = engine is None
    if engine is None:
        engine = _get_engine()

    filtro_janela = ""
    if janela_anos is not None:
        if not isinstance(janela_anos, int) or janela_anos <= 0:
            raise ValueError("janela_anos deve ser um inteiro positivo ou None.")
        filtro_janela = f"AND data_acidente >= CURRENT_DATE - INTERVAL '{janela_anos} years'"

    query = f"""
    SELECT
        target_grave_fatal,
        ano,
        hora_int,
        is_fim_de_semana,
        tipo_acidente,
        regiao,
        tem_carro,
        tem_moto,
        tem_bicicleta,
        tem_patinete,
        tem_onibus,
        tem_caminhao
    FROM gold.abt_acidentes
    WHERE NOT is_em_consolidacao
    {filtro_janela};
    """

    try:
        with engine.connect() as conn:
            df = pd.read_sql(query, conn)

        df = df.dropna(subset=["hora_int", "tipo_acidente", "regiao", "ano"]).copy()
        df["hora_int"] = df["hora_int"].astype(int)
        df["ano"] = df["ano"].astype(int)

        # Trava 1: Proteção contra separação completa no MLE em categóricas e virada de ano
        graves_por_tipo = df.groupby("tipo_acidente")["target_grave_fatal"].sum()
        tipos_invalidos = graves_por_tipo[graves_por_tipo < MIN_GRAVES_TIPO].index.tolist()
        if tipos_invalidos:
            logger.info("Removendo tipos com <%s grave(s): %s", MIN_GRAVES_TIPO, tipos_invalidos)
            df = df[~df["tipo_acidente"].isin(tipos_invalidos)].copy()

        graves_por_regiao = df.groupby("regiao")["target_grave_fatal"].sum()
        regioes_invalidas = graves_por_regiao[graves_por_regiao < MIN_GRAVES_REGIAO].index.tolist()
        if regioes_invalidas:
            logger.info("Removendo regiões com <%s grave(s): %s", MIN_GRAVES_REGIAO, regioes_invalidas)
            df = df[~df["regiao"].isin(regioes_invalidas)].copy()

        graves_por_ano = df.groupby("ano")["target_grave_fatal"].sum()
        anos_invalidos = graves_por_ano[graves_por_ano < MIN_GRAVES_ANO].index.tolist()
        if anos_invalidos:
            logger.info(
                "Removendo anos recém-iniciados com <%s graves: %s",
                MIN_GRAVES_ANO,
                anos_invalidos,
            )
            df = df[~df["ano"].isin(anos_invalidos)].copy()

        if df.empty or df["target_grave_fatal"].nunique() < 2:
            raise RuntimeError("Base insuficiente para ajuste da Regressão Logística.")

        # Corte oficial às 19h (mantém pico de congestionamento das 18h no bloco diurno)
        df["faixa_horaria_19h"] = pd.cut(
            df["hora_int"],
            bins=[-1, 5, 11, 18, 23],
            labels=["Madrugada", "Manhã", "Tarde_Pico", "Noite"],
        ).astype(str)

        ref_turno = "Tarde_Pico"
        ref_tipo = "Colisão" if "Colisão" in df["tipo_acidente"].unique() else df["tipo_acidente"].mode()[0]
        ref_regiao = "Centro" if "Centro" in df["regiao"].unique() else df["regiao"].mode()[0]
        ref_ano = int(df["ano"].min())
        ano_max = int(df["ano"].max())

        termos_modais = ["tem_moto", "tem_bicicleta", "tem_carro", "tem_onibus", "tem_caminhao"]
        if int(df["tem_patinete"].sum()) >= MIN_OCORRENCIAS_PATINETE:
            termos_modais.append("tem_patinete")

        termo_ano = (
            f" + C(ano, Treatment(reference={ref_ano}))"
            if df["ano"].nunique() > 1
            else ""
        )

        formula = (
            f"target_grave_fatal ~ C(faixa_horaria_19h, Treatment(reference='{ref_turno}')) + "
            "is_fim_de_semana + "
            + " + ".join(termos_modais)
            + f" + C(tipo_acidente, Treatment(reference='{ref_tipo}'))"
            + f" + C(regiao, Treatment(reference='{ref_regiao}'))"
            + termo_ano
        )

        modelo = smf.logit(formula=formula, data=df).fit(disp=False)

        probs = modelo.predict(df)
        roc_auc = float(roc_auc_score(df["target_grave_fatal"], probs))
        pr_auc = float(average_precision_score(df["target_grave_fatal"], probs))
        prevalencia = float(df["target_grave_fatal"].mean())
        agora = datetime.now(timezone.utc)

        params = modelo.params.drop(index="Intercept")
        conf = modelo.conf_int().drop(index="Intercept")
        pvals = modelo.pvalues.drop(index="Intercept")
        parsed = [_parse_variavel(idx, ref_tipo, ref_regiao, ref_ano) for idx in params.index]

        df_export = pd.DataFrame({
            "termo_modelo": params.index,
            "grupo": [p[0] for p in parsed],
            "fator": [p[1] for p in parsed],
            "beta": params.values,
            "odds_ratio": np.exp(params.values),
            "ic_inf": np.exp(conf[0].values),
            "ic_sup": np.exp(conf[1].values),
            "p_valor": pvals.values,
        })

        df_export["significativo"] = df_export["p_valor"] < 0.05
        df_export["efeito_pct"] = (df_export["odds_ratio"] - 1.0) * 100.0
        df_export["direcao"] = np.where(
            ~df_export["significativo"],
            "Neutro (não significativo)",
            np.where(df_export["odds_ratio"] > 1.0, "Aumenta risco", "Menor gravidade relativa"),
        )
        df_export["intercepto"] = float(modelo.params["Intercept"])
        df_export["ano_max"] = ano_max
        df_export["n_observacoes"] = int(modelo.nobs)
        df_export["prevalencia_alvo"] = round(prevalencia, 4)
        df_export["roc_auc"] = round(roc_auc, 4)
        df_export["pr_auc"] = round(pr_auc, 4)
        df_export["pseudo_r2"] = round(float(modelo.prsquared), 4)
        df_export["aic"] = round(float(modelo.aic), 1)
        df_export["atualizado_em"] = agora

        df_export = df_export.sort_values("odds_ratio", ascending=False).reset_index(drop=True)

        # Trava 2: Quality Gate antes de qualquer escrita no banco
        _validar_quality_gate(modelo, df_export, roc_auc)

        # Escrita atômica: se algo falhar, a tabela anterior permanece intacta
        with engine.begin() as conn:
            df_export.to_sql(
                name="fatores_risco_logit",
                con=conn,
                schema="gold",
                if_exists="replace",
                index=False,
            )

            if registrar_historico:
                df_hist = pd.DataFrame([{
                    "executado_em": agora,
                    "n_observacoes": int(modelo.nobs),
                    "prevalencia_alvo": round(prevalencia, 4),
                    "roc_auc": round(roc_auc, 4),
                    "pr_auc": round(pr_auc, 4),
                    "pseudo_r2": round(float(modelo.prsquared), 4),
                    "aic": round(float(modelo.aic), 1),
                    "or_atropelamento": _extrair_or_por_fator(df_export, "[T.Atropelamento]"),
                    "or_moto": _extrair_or_por_fator(df_export, "tem_moto"),
                    "or_noite": _extrair_or_por_fator(df_export, "[T.Noite]"),
                }])
                df_hist.to_sql(
                    name="historico_metricas_logit",
                    con=conn,
                    schema="gold",
                    if_exists="append",
                    index=False,
                )

            qtd = conn.execute(text("SELECT COUNT(*) FROM gold.fatores_risco_logit;")).scalar()

        logger.info(
            "gold.fatores_risco_logit atualizada (%s linhas | N=%s | ROC-AUC=%.4f | PR-AUC=%.4f).",
            qtd,
            int(modelo.nobs),
            roc_auc,
            pr_auc,
        )
        return df_export

    finally:
        if engine_local:
            engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    executar_fatores_risco_logit()