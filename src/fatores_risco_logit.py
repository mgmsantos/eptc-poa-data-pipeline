import logging
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from sklearn.metrics import average_precision_score, roc_auc_score
from sqlalchemy import Engine, create_engine, text

from src.config import DATABASE_URL

logger = logging.getLogger(__name__)

# Parâmetros de segurança do Quality Gate
MIN_OBS_CATEGORIA = 30
MIN_GRAVES_TIPO = 1
MIN_GRAVES_REGIAO = 1
MIN_GRAVES_ANO = 10
MIN_OCORRENCIAS_PATINETE = 50
MIN_CLUSTERS_LOGRADOURO = 100
MIN_ROC_AUC = 0.75
MAX_IC_SUP = 100.0


def _get_engine() -> Engine:
    if not DATABASE_URL:
        raise ValueError("Variável de ambiente DATABASE_URL não encontrada.")
    url = DATABASE_URL
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(url, pool_pre_ping=True, pool_recycle=300)


def _parse_variavel(
    termo: str, ref_tipo: str, ref_regiao: str, ref_ano: int
) -> tuple[str, str]:
    mapa_direto = {
        "is_fim_de_semana": ("Temporal", "Fim de Semana (vs. Dia útil)"),
        "is_feriado": ("Temporal", "Feriado (vs. Dia comum)"),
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
            "Madrugada": "00h-05h",
            "Manhã": "06h-11h",
            "Noite": "19h-23h",
        }.get(cat, "")
        return ("Temporal", f"Turno: {cat} {horas} (vs. Tarde/Pico 12h-18h)")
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


def _preparar_categorica(
    df: pd.DataFrame,
    coluna: str,
    ref_preferida: str,
    min_obs: int,
    min_graves: int,
) -> pd.DataFrame:
    """Agrupa categorias raras/instáveis em 'Outros' e remove separação perfeita no MLE."""
    df = df.copy()
    stats = df.groupby(coluna)["target_grave_fatal"].agg(total="size", graves="sum")
    stats["nao_graves"] = stats["total"] - stats["graves"]

    instaveis = set(
        stats[
            (stats["total"] < min_obs)
            | (stats["graves"] < min_graves)
            | (stats["nao_graves"] < 1)
        ].index
    ) - {ref_preferida, "Outros"}

    if instaveis:
        logger.info(
            "Agrupando categorias raras/instáveis em '%s' para 'Outros': %s",
            coluna,
            sorted(instaveis),
        )
        df[coluna] = df[coluna].where(~df[coluna].isin(instaveis), "Outros")

    # Checagem final: se 'Outros' ou outra categoria residual ainda tiver separação completa, remove
    stats_pos = df.groupby(coluna)["target_grave_fatal"].agg(total="size", graves="sum")
    stats_pos["nao_graves"] = stats_pos["total"] - stats_pos["graves"]
    invalidas = stats_pos[
        (stats_pos["graves"] < min_graves) | (stats_pos["nao_graves"] < 1)
    ].index.tolist()

    if invalidas:
        logger.warning(
            "Removendo categorias em '%s' sem variância de desfecho após agrupamento: %s",
            coluna,
            invalidas,
        )
        df = df[~df[coluna].isin(invalidas)].copy()

    return df


def _modal_valido_para_modelo(
    df: pd.DataFrame, col: str, min_ocorrencias: int
) -> bool:
    """Garante volume mínimo e presença dos dois desfechos (0 e 1) na flag modal."""
    ativos = df[df[col] == 1]
    if len(ativos) < min_ocorrencias:
        return False
    graves = int(ativos["target_grave_fatal"].sum())
    nao_graves = len(ativos) - graves
    return graves >= 1 and nao_graves >= 1


def _calcular_ame_discreto(modelo) -> pd.DataFrame:
    """
    Calcula o Efeito Marginal Médio (AME) por diferença discreta finita (Average Discrete Change),
    seu IC 95% via Método Delta com matriz de covariância clusterizada, e a Fração Atribuível
    Populacional (PAF — método contrafactual de Greenland & Drescher).
    """
    X = np.asarray(modelo.model.exog, dtype=float)
    names = list(modelo.model.exog_names)
    beta = np.asarray(modelo.params.loc[names], dtype=float)
    V = np.asarray(modelo.cov_params().loc[names, names], dtype=float)
    n_obs = len(X)
    z_95 = 1.959963984540054

    p_obs = 1.0 / (1.0 + np.exp(-np.clip(X @ beta, -30.0, 30.0)))
    e_obs = float(np.sum(p_obs))

    # Agrupa índices de dummies pertencentes à mesma variável categórica Patsy
    grupos_cat: dict[str, list[int]] = {}
    for idx, name in enumerate(names):
        if "[T." in name:
            prefixo = name.split("[T.")[0]
            grupos_cat.setdefault(prefixo, []).append(idx)

    rows = []
    for idx, name in enumerate(names):
        if name == "Intercept":
            continue

        if "[T." in name:
            cols_alteradas = grupos_cat[name.split("[T.")[0]]
        else:
            cols_alteradas = [idx]

        # Cenário contrafactual 0 (referência) e 1 (categoria/fator ativo) para AME
        X0 = X.copy()
        X0[:, cols_alteradas] = 0.0
        X1 = X0.copy()
        X1[:, idx] = 1.0

        p0 = 1.0 / (1.0 + np.exp(-np.clip(X0 @ beta, -30.0, 30.0)))
        p1 = 1.0 / (1.0 + np.exp(-np.clip(X1 @ beta, -30.0, 30.0)))

        ame = float(np.mean(p1 - p0))
        w0 = p0 * (1.0 - p0)
        w1 = p1 * (1.0 - p1)
        grad = (w1 @ X1 - w0 @ X0) / n_obs
        var_ame = float(grad @ V @ grad)
        se_ame = float(np.sqrt(max(var_ame, 0.0)))

        # PAF (Greenland & Drescher): desliga apenas o fator nos sinistros expostos
        X_paf0 = X.copy()
        X_paf0[:, idx] = 0.0
        p_paf0 = 1.0 / (1.0 + np.exp(-np.clip(X_paf0 @ beta, -30.0, 30.0)))
        casos_atrib = e_obs - float(np.sum(p_paf0))
        paf_pct = (100.0 * casos_atrib / e_obs) if e_obs > 0 else 0.0
        prev_fator_pct = 100.0 * float(np.mean(X[:, idx] == 1.0))

        rows.append({
            "termo_modelo": name,
            "ame_pp": ame * 100.0,
            "ame_se_pp": se_ame * 100.0,
            "ame_ic_inf_pp": (ame - z_95 * se_ame) * 100.0,
            "ame_ic_sup_pp": (ame + z_95 * se_ame) * 100.0,
            "prevalencia_fator_pct": prev_fator_pct,
            "paf_pct": paf_pct,
            "casos_atribuiveis": casos_atrib,
        })

    return pd.DataFrame(rows)


def _exportar_matriz_cov(modelo, agora: datetime) -> pd.DataFrame:
    """Converte a matriz de covariância clusterizada (K x K) em tabela relacional enxuta."""
    cov_df = modelo.cov_params()
    names = list(cov_df.index)
    mat = cov_df.to_numpy(dtype=float)
    if not np.all(np.isfinite(mat)) or np.any(np.diag(mat) <= 0):
        raise RuntimeError("Abortado: matriz de covariância clusterizada contém valores inválidos.")

    rows = [
        {"termo_i": names[i], "termo_j": names[j], "cov": float(mat[i, j]), "atualizado_em": agora}
        for i in range(len(names))
        for j in range(len(names))
    ]
    return pd.DataFrame(rows)


def _validar_quality_gate(
    modelo, df_export: pd.DataFrame, roc_auc: float, n_clusters: int
) -> None:
    """Impede sobrescrever a tabela gold se o modelo apresentar instabilidade."""
    if not modelo.mle_retvals.get("converged", False):
        raise RuntimeError("Abortado: Regressão Logística não convergiu no MLE.")

    if n_clusters < MIN_CLUSTERS_LOGRADOURO:
        raise RuntimeError(
            f"Abortado: número de clusters de logradouro abaixo do mínimo "
            f"({n_clusters} < {MIN_CLUSTERS_LOGRADOURO})."
        )

    intercepto = float(modelo.params.get("Intercept", np.nan))
    if not np.isfinite(intercepto):
        raise RuntimeError("Abortado: Intercepto inválido (NaN/Inf) no MLE.")

    valores_criticos = df_export[["odds_ratio", "ic_inf", "ic_sup"]].to_numpy()
    if not np.all(np.isfinite(valores_criticos)) or np.any(valores_criticos <= 0):
        raise RuntimeError(
            "Abortado: Odds Ratios ou ICs contêm NaN, Inf ou valores <= 0 (possível separação no MLE)."
        )

    vals_ame = df_export[["ame_pp", "ame_ic_inf_pp", "ame_ic_sup_pp", "paf_pct", "prevalencia_fator_pct"]].to_numpy(dtype=float)
    if not np.all(np.isfinite(vals_ame)):
        raise RuntimeError("Abortado: AME, PAF ou seus intervalos de confiança contêm NaN ou Inf.")
    if not (
        (df_export["ame_ic_inf_pp"] <= df_export["ame_pp"] + 1e-9)
        & (df_export["ame_pp"] <= df_export["ame_ic_sup_pp"] + 1e-9)
    ).all():
        raise RuntimeError("Abortado: violação de consistência nos ICs do AME.")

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


def _valores_iguais(a, b) -> bool:
    a_na = a is None or pd.isna(a)
    b_na = b is None or pd.isna(b)
    if a_na and b_na:
        return True
    if a_na or b_na:
        return False
    return float(a) == float(b)


def _metricas_iguais_ao_ultimo_historico(conn, df_hist: pd.DataFrame) -> bool:
    """Evita linhas duplicadas em gold.historico_metricas_logit em reexecuções iguais."""
    existe = conn.execute(
        text("SELECT to_regclass('gold.historico_metricas_logit');")
    ).scalar()
    if existe is None:
        return False

    ultimo = conn.execute(
        text(
            """
            SELECT
                n_observacoes,
                roc_auc,
                pr_auc,
                or_atropelamento,
                or_moto,
                or_noite
            FROM gold.historico_metricas_logit
            ORDER BY executado_em DESC
            LIMIT 1;
            """
        )
    ).mappings().fetchone()

    if not ultimo:
        return False

    atual = df_hist.iloc[0]
    campos = (
        "n_observacoes",
        "roc_auc",
        "pr_auc",
        "or_atropelamento",
        "or_moto",
        "or_noite",
    )
    return all(_valores_iguais(ultimo[c], atual[c]) for c in campos)


def executar_fatores_risco_logit(
    engine: Engine | None = None,
    janela_anos: int | None = None,
    registrar_historico: bool = True,
) -> pd.DataFrame:
    """Ajusta a Regressão Logística (corte 19h), valida o Quality Gate e persiste na camada gold.

    Args:
        engine: Engine SQLAlchemy compartilhada (opcional).
        janela_anos: Se informado (ex.: 5), limita a leitura aos últimos N anos consolidados.
        registrar_historico: Se True, faz append de 1 linha em gold.historico_metricas_logit
            quando houver alteração nas métricas em relação à execução anterior.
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
        id_acidente,
        target_grave_fatal,
        ano,
        hora_int,
        is_fim_de_semana,
        is_feriado,
        tipo_acidente,
        regiao,
        logradouro_1,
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

        # Trava 1: Proteção contra separação completa e categorias raras no MLE
        df = _preparar_categorica(
            df,
            coluna="tipo_acidente",
            ref_preferida="Colisão",
            min_obs=MIN_OBS_CATEGORIA,
            min_graves=MIN_GRAVES_TIPO,
        )
        df = _preparar_categorica(
            df,
            coluna="regiao",
            ref_preferida="Centro",
            min_obs=MIN_OBS_CATEGORIA,
            min_graves=MIN_GRAVES_REGIAO,
        )

        stats_ano = df.groupby("ano")["target_grave_fatal"].agg(total="size", graves="sum")
        stats_ano["nao_graves"] = stats_ano["total"] - stats_ano["graves"]
        anos_invalidos = stats_ano[
            (stats_ano["graves"] < MIN_GRAVES_ANO) | (stats_ano["nao_graves"] < 1)
        ].index.tolist()
        if anos_invalidos:
            logger.info(
                "Removendo anos recém-iniciados com <%s graves ou sem variância: %s",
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
        ref_tipo = (
            "Colisão"
            if "Colisão" in df["tipo_acidente"].unique()
            else str(df["tipo_acidente"].mode()[0])
        )
        ref_regiao = (
            "Centro"
            if "Centro" in df["regiao"].unique()
            else str(df["regiao"].mode()[0])
        )
        ref_ano = int(df["ano"].min())
        ano_max = int(df["ano"].max())

        candidatos_modais = [
            ("tem_moto", MIN_OBS_CATEGORIA),
            ("tem_bicicleta", MIN_OBS_CATEGORIA),
            ("tem_carro", MIN_OBS_CATEGORIA),
            ("tem_onibus", MIN_OBS_CATEGORIA),
            ("tem_caminhao", MIN_OBS_CATEGORIA),
            ("tem_patinete", MIN_OCORRENCIAS_PATINETE),
        ]
        termos_modais = [
            col for col, min_occ in candidatos_modais
            if _modal_valido_para_modelo(df, col, min_occ)
        ]
        if not termos_modais:
            raise RuntimeError("Nenhuma variável modal válida para ajuste da Regressão Logística.")

        termo_feriado = ""
        if "is_feriado" in df.columns and _modal_valido_para_modelo(
            df, "is_feriado", MIN_OBS_CATEGORIA
        ):
            termo_feriado = " + is_feriado"
        else:
            logger.warning(
                "Variável 'is_feriado' omitida do modelo (volume insuficiente ou sem variância; "
                "verifique se silver.dim_feriados foi populada com 'python -m src.feriados')."
            )

        termo_ano = (
            f" + C(ano, Treatment(reference={ref_ano}))"
            if df["ano"].nunique() > 1
            else ""
        )

        formula = (
            f"target_grave_fatal ~ C(faixa_horaria_19h, Treatment(reference='{ref_turno}')) + "
            "is_fim_de_semana"
            + termo_feriado
            + " + "
            + " + ".join(termos_modais)
            + f" + C(tipo_acidente, Treatment(reference='{ref_tipo}'))"
            + f" + C(regiao, Treatment(reference='{ref_regiao}'))"
            + termo_ano
        )

        # Cluster por logradouro_1 (registros 'Não informado' recebem cluster individual
        # para evitar correlacionar artificialmente ruas desconhecidas diferentes)
        log_serie = df["logradouro_1"].fillna("Não informado").astype(str).str.strip()
        df["cluster_via"] = np.where(
            (log_serie == "") | (log_serie == "Não informado"),
            "NI_" + df["id_acidente"].astype(str),
            log_serie,
        )
        n_clusters = int(df["cluster_via"].nunique())

        modelo = smf.logit(formula=formula, data=df).fit(
            disp=False,
            cov_type="cluster",
            cov_kwds={"groups": df["cluster_via"]},
        )

        probs = modelo.predict(df)
        roc_auc = float(roc_auc_score(df["target_grave_fatal"], probs))
        pr_auc = float(average_precision_score(df["target_grave_fatal"], probs))
        prevalencia = float(df["target_grave_fatal"].mean())
        agora = datetime.now(timezone.utc)

        params = modelo.params.drop(index="Intercept")
        conf = modelo.conf_int().drop(index="Intercept")
        pvals = modelo.pvalues.drop(index="Intercept")
        parsed = [_parse_variavel(idx, ref_tipo, ref_regiao, ref_ano) for idx in params.index]

        df_ame = _calcular_ame_discreto(modelo)
        df_cov_export = _exportar_matriz_cov(modelo, agora)

        df_export = pd.DataFrame({
            "termo_modelo": params.index,
            "grupo": [p[0] for p in parsed],
            "fator": [p[1] for p in parsed],
            "beta": params.values,
            "odds_ratio": np.exp(params.values),
            "ic_inf": np.exp(conf[0].values),
            "ic_sup": np.exp(conf[1].values),
            "p_valor": pvals.values,
        }).merge(df_ame, on="termo_modelo", how="left")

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
        df_export["n_clusters"] = n_clusters
        df_export["tipo_erro_padrao"] = "cluster_logradouro"
        df_export["prevalencia_alvo"] = round(prevalencia, 4)
        df_export["roc_auc"] = round(roc_auc, 4)
        df_export["pr_auc"] = round(pr_auc, 4)
        df_export["pseudo_r2"] = round(float(modelo.prsquared), 4)
        df_export["aic"] = round(float(modelo.aic), 1)
        df_export["atualizado_em"] = agora

        df_export = df_export.sort_values("odds_ratio", ascending=False).reset_index(drop=True)

        # Trava 2: Quality Gate antes de qualquer escrita no banco
        _validar_quality_gate(modelo, df_export, roc_auc, n_clusters=n_clusters)

        # Escrita atômica: se algo falhar, a tabela anterior permanece intacta
        with engine.begin() as conn:
            df_export.to_sql(
                name="fatores_risco_logit",
                con=conn,
                schema="gold",
                if_exists="replace",
                index=False,
            )
            df_cov_export.to_sql(
                name="fatores_risco_logit_cov",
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
                if _metricas_iguais_ao_ultimo_historico(conn, df_hist):
                    logger.info(
                        "Métricas idênticas ao último registro em gold.historico_metricas_logit; append ignorado."
                    )
                else:
                    df_hist.to_sql(
                        name="historico_metricas_logit",
                        con=conn,
                        schema="gold",
                        if_exists="append",
                        index=False,
                    )

            qtd = conn.execute(text("SELECT COUNT(*) FROM gold.fatores_risco_logit;")).scalar()

        logger.info(
            "gold.fatores_risco_logit atualizada (%s linhas | N=%s | Clusters=%s | ROC-AUC=%.4f | PR-AUC=%.4f).",
            qtd,
            int(modelo.nobs),
            n_clusters,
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