import logging
import os
from pathlib import Path
import unicodedata

import pandas as pd

from src.config import BRONZE_DIR, SILVER_DIR

logger = logging.getLogger(__name__)

# =============================================================================
# DICIONÁRIOS DE PADRONIZAÇÃO (ALINHADOS AOS DICIONÁRIOS OFICIAIS DA EPTC)
# =============================================================================
COLUNAS_COMUNS_RENAME = {
    "idacidente": "id_acidente",
    "log1": "logradouro_1",
    "log2": "logradouro_2",
    "predial1": "numero_predial",
    "tipo_acid": "tipo_acidente",
    "auto": "carro_passeio",
    "onibus_urb": "onibus_urbano",
    "onibus_met": "onibus_metropolitano",
    "onibus_int": "onibus_interurbano",
    "outro": "outro_veiculo",
}

COLUNAS_ACIDENTES_RENAME = {
    **COLUNAS_COMUNS_RENAME,
    "queda_arr": "queda_arroio",
    "feridos_gr": "feridos_graves",
    "morte_post": "mortes_posteriores",
    "noite_dia": "turno",
    "cont_vit": "possui_vitima",
}

COLUNAS_VITIMAS_RENAME = {
    **COLUNAS_COMUNS_RENAME,
    "id": "id_vitima",
    "sit_vitima": "papel_vitima",
    "periododia": "periodo_dia",
    "fx_et": "faixa_etaria",
    "tipo_veic": "tipo_veiculo",
}

# Colunas exigidas na saída da Silver para evitar quebras silenciosas na Gold
COLUNAS_OBRIGATORIAS_ACIDENTES = {
    "id_acidente",
    "data",
    "hora",
    "tipo_acidente",
    "regiao",
    "logradouro_1",
    "possui_vitima",
    "feridos_graves",
    "mortes",
    "mortes_posteriores",
    "fatais",
    "carro_passeio",
    "moto",
    "bicicleta",
    "patinete",
    "onibus_urbano",
    "caminhao",
}

COLUNAS_OBRIGATORIAS_VITIMAS = {
    "id_vitima",
    "id_acidente",
    "faixa_etaria",
    "sexo",
    "papel_vitima",
    "tipo_veiculo",
}

COLUNAS_NUMERICAS_ACIDENTES = [
    "feridos",
    "feridos_graves",
    "mortes",
    "mortes_posteriores",
    "fatais",
    "carro_passeio",
    "moto",
    "bicicleta",
    "patinete",
    "onibus_urbano",
    "onibus_metropolitano",
    "onibus_interurbano",
    "caminhao",
    "taxi",
    "lotacao",
    "outro_veiculo",
]

MIN_LINHAS_ACIDENTES = 10_000
MIN_LINHAS_VITIMAS = 10_000
MAX_PCT_NULOS_CRITICOS = 0.05
MAX_PCT_LOGRADOURO_INVALIDO = 0.05
MIN_VIAS_DISTINTAS = 500
TAXA_GRAVE_FATAL_MIN = 0.01
TAXA_GRAVE_FATAL_MAX = 0.30
MIN_MATCH_JOIN_VITIMAS = 0.95

DIAS_SEMANA_PT = {
    0: "Segunda-feira",
    1: "Terça-feira",
    2: "Quarta-feira",
    3: "Quinta-feira",
    4: "Sexta-feira",
    5: "Sábado",
    6: "Domingo",
}

VALORES_NAO_INFORMADOS = {
    "nan",
    "none",
    "null",
    "",
    "ni",
    "nao informado",
    "não informado",
    "naoinformado",
    "nao cadastrado",
    "não cadastrado",
}

# Prefixos oficiais de logradouro utilizados no cadastro da EPTC (Porto Alegre)
PREFIXOS_OFICIAIS_EPTC = {
    "AV", "R", "ESTR", "LG", "PCA", "TRAV", "TUN", "BC", "AL", "VDT", "AC",
    "VA", "VE", "PSG", "PSN", "CA", "DIR", "TRVS", "LE", "TERM", "VIA",
    "JAR", "ESP", "TREV", "PT", "EST", "PRQ", "RP", "AS", "RTL",
}

# Mapeamento defensivo caso a fonte passe a enviar prefixos por extenso ou abreviados
MAPA_PREFIXOS_LOGRADOURO = {
    "AVENIDA": "AV",
    "RUA": "R",
    "ESTRADA": "ESTR",
    "PRACA": "PCA",
    "TRAVESSA": "TRAV",
    "LARGO": "LG",
    "BECO": "BC",
    "ALAMEDA": "AL",
    "VIADUTO": "VDT",
    "TUNEL": "TUN",
    "ACESSO": "AC",
    "PARQUE": "PRQ",
    "TERMINAL": "TERM",
    "PASSAGEM": "PSG",
    "PASSARELA": "PSN",
    "TREVO": "TREV",
    "PONTE": "PT",
    "ROTULA": "RTL",
}

# Limites geográficos aproximados do município de Porto Alegre
LAT_MIN, LAT_MAX = -30.35, -29.90
LON_MIN, LON_MAX = -51.35, -50.95


# =============================================================================
# FUNÇÕES AUXILIARES INTERNAS
# =============================================================================
def _ler_csv_seguro(caminho: Path) -> pd.DataFrame:
    """Lê CSV com fallback de encoding (UTF-8 -> Latin-1) sem corromper acentos."""
    for enc in ("utf-8-sig", "latin-1"):
        try:
            df = pd.read_csv(caminho, sep=";", low_memory=False, encoding=enc)
            if enc != "utf-8-sig":
                logger.warning(f"Arquivo {caminho.name} lido com fallback de encoding: {enc}")
            return df
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Não foi possível decodificar o CSV: {caminho}")


def _parse_data_segura(serie: pd.Series, estrito: bool = True) -> pd.Series:
    """
    Faz parse explícito de datas (YYYY-MM-DD ou DD/MM/YYYY) evitando inversão
    silenciosa de dia e mês pelo Pandas.
    """
    s = serie.astype("string").str.strip()
    s_data = s.str.slice(0, 10)
    amostra = s_data.dropna()
    amostra = amostra[amostra != ""]

    if amostra.empty:
        return pd.to_datetime(s_data, errors="coerce")

    taxa_iso = float(amostra.str.match(r"^\d{4}-\d{2}-\d{2}$").mean())
    taxa_br = float(amostra.str.match(r"^\d{2}/\d{2}/\d{4}$").mean())

    if taxa_iso >= 0.90:
        return pd.to_datetime(s_data, format="%Y-%m-%d", errors="coerce")
    if taxa_br >= 0.90:
        return pd.to_datetime(s_data, format="%d/%m/%Y", errors="coerce")

    if estrito:
        raise ValueError(
            f"Formato de data inesperado ou misto (ISO: {taxa_iso:.1%}, BR: {taxa_br:.1%}). "
            f"Exemplos: {amostra.head(3).tolist()}"
        )

    return pd.to_datetime(s_data, errors="coerce", dayfirst=True)


def _converter_para_int64(serie: pd.Series) -> pd.Series:
    return pd.to_numeric(
        serie.astype("string").str.replace(",", ".", regex=False).str.strip(),
        errors="coerce",
    ).astype("Int64")


def _padronizar_categoria(serie: pd.Series, capitalizar: bool = True) -> pd.Series:
    s = serie.astype("string").str.strip()
    mask_nulo = s.isna() | s.str.lower().isin(VALORES_NAO_INFORMADOS)
    if capitalizar:
        s = s.str.lower().str.capitalize()
    return s.mask(mask_nulo, "Não informado")


def _padronizar_logradouro(
    serie: pd.Series, valor_invalido: str | None = "Não informado"
) -> pd.Series:
    """Remove acentos, normaliza prefixo oficial e descarta logradouros inválidos."""
    def _normalizar(val):
        if pd.isna(val):
            return None
        txt = (
            unicodedata.normalize("NFKD", str(val))
            .encode("ascii", "ignore")
            .decode("ascii")
        )
        tokens = txt.upper().split()
        if len(tokens) < 2:
            return None
        prefixo = tokens[0].rstrip(".")
        prefixo = MAPA_PREFIXOS_LOGRADOURO.get(prefixo, prefixo)
        if prefixo not in PREFIXOS_OFICIAIS_EPTC:
            return None
        return " ".join([prefixo, *tokens[1:]])

    s = pd.Series(
        [_normalizar(v) for v in serie], index=serie.index, dtype="string"
    )
    fallback = pd.NA if valor_invalido is None else valor_invalido
    return s.fillna(fallback).astype("string")


def _padronizar_base_comum(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Remove espaços invisíveis em todas as colunas de texto
    colunas_texto = df.select_dtypes(include=["object", "string"]).columns
    for col in colunas_texto:
        df[col] = df[col].astype("string").str.strip()

    # Padronização de logradouros (logradouro_2 mantém NA quando não é cruzamento)
    if "logradouro_1" in df.columns:
        df["logradouro_1"] = _padronizar_logradouro(
            df["logradouro_1"], valor_invalido="Não informado"
        )

    if "logradouro_2" in df.columns:
        df["logradouro_2"] = _padronizar_logradouro(
            df["logradouro_2"], valor_invalido=None
        )
        if "logradouro_1" in df.columns:
            mask_dup_log = (
                df["logradouro_2"].notna()
                & (df["logradouro_2"] == df["logradouro_1"])
            )
            df.loc[mask_dup_log, "logradouro_2"] = pd.NA

    # Conversão explícita de datas e proteção contra datas futuras (> data_extracao)
    if "data_extracao" in df.columns:
        df["data_extracao"] = _parse_data_segura(df["data_extracao"], estrito=False)

    if "data" in df.columns:
        df["data"] = _parse_data_segura(df["data"], estrito=True)
        if "data_extracao" in df.columns:
            mask_futura = df["data"] > df["data_extracao"].dt.normalize()
            df.loc[mask_futura, "data"] = pd.NaT

        df["dia_semana"] = df["data"].dt.dayofweek.map(DIAS_SEMANA_PT).astype("string")

    if "dia_sem" in df.columns:
        df = df.drop(columns=["dia_sem"])

    # Hora limpa no formato HH:MM
    if "hora" in df.columns:
        df["hora"] = df["hora"].str.slice(0, 5)

    # Identificador do acidente e número predial (0 -> nulo)
    if "id_acidente" in df.columns:
        df["id_acidente"] = _converter_para_int64(df["id_acidente"])

    if "numero_predial" in df.columns:
        df["numero_predial"] = _converter_para_int64(df["numero_predial"])
        df.loc[df["numero_predial"] == 0, "numero_predial"] = pd.NA

    # Validação geográfica (não nulo + dentro da área de Porto Alegre)
    if {"latitude", "longitude"}.issubset(df.columns):
        df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
        df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
        df["valido_para_mapa"] = (
            df["latitude"].between(LAT_MIN, LAT_MAX)
            & df["longitude"].between(LON_MIN, LON_MAX)
        )

    # Consórcio (nulo indica que não houve ônibus urbano envolvido)
    if "consorcio" in df.columns:
        df["consorcio"] = df["consorcio"].fillna("Não se aplica")

    return df


def _validar_qualidade(
    df: pd.DataFrame,
    nome_base: str,
    coluna_pk: str,
    min_linhas: int = 10_000,
    colunas_obrigatorias: set[str] | None = None,
    max_pct_nulos: float = MAX_PCT_NULOS_CRITICOS,
) -> None:
    if df.empty:
        raise ValueError(f"[{nome_base}] DataFrame vazio após transformação.")

    if len(df) < min_linhas:
        raise ValueError(
            f"[{nome_base}] Volume abaixo do esperado: {len(df):,} linhas "
            f"(mínimo: {min_linhas:,})."
        )

    if colunas_obrigatorias:
        faltantes = colunas_obrigatorias - set(df.columns)
        if faltantes:
            raise ValueError(
                f"[{nome_base}] Colunas obrigatórias ausentes: {sorted(faltantes)}"
            )

    for col_id in {coluna_pk, "id_acidente"}:
        if col_id not in df.columns:
            raise ValueError(f"[{nome_base}] Coluna obrigatória '{col_id}' ausente.")
        pct_nulos = float(df[col_id].isna().mean())
        if pct_nulos > max_pct_nulos:
            raise ValueError(
                f"[{nome_base}] Excesso de nulos em '{col_id}': {pct_nulos:.2%} "
                f"(limite: {max_pct_nulos:.2%})."
            )

    if "data" in df.columns:
        pct_nulos_data = float(df["data"].isna().mean())
        if pct_nulos_data > max_pct_nulos:
            raise ValueError(
                f"[{nome_base}] Excesso de nulos em 'data': {pct_nulos_data:.2%} "
                f"(limite: {max_pct_nulos:.2%})."
            )

    if df[coluna_pk].dropna().duplicated().any():
        qtd_dup = int(df[coluna_pk].dropna().duplicated().sum())
        raise ValueError(
            f"[{nome_base}] Encontradas {qtd_dup} chaves duplicadas em '{coluna_pk}'."
        )


def _validar_metricas_acidentes(
    df: pd.DataFrame,
    max_pct_nulos: float = MAX_PCT_NULOS_CRITICOS,
) -> None:
    """Bloqueia corrupção silenciosa nas colunas de severidade (zeradas ou não numéricas)."""
    for col in ("feridos_graves", "fatais"):
        pct_nulos = float(df[col].isna().mean())
        if pct_nulos > max_pct_nulos:
            raise ValueError(
                f"[acidentes] Excesso de nulos em '{col}': {pct_nulos:.2%} "
                f"(limite: {max_pct_nulos:.2%}). Possível mudança de formato na origem."
            )

        soma = int(df[col].fillna(0).sum())
        if soma <= 0:
            raise ValueError(
                f"[acidentes] Soma de '{col}' é zero. Possível corrupção silenciosa dos dados."
            )

    graves_ou_fatais = (df["feridos_graves"].fillna(0) > 0) | (df["fatais"].fillna(0) > 0)
    taxa_grave_fatal = float(graves_ou_fatais.mean())
    if not (TAXA_GRAVE_FATAL_MIN <= taxa_grave_fatal <= TAXA_GRAVE_FATAL_MAX):
        raise ValueError(
            f"[acidentes] Taxa de graves/fatais fora da faixa plausível: "
            f"{taxa_grave_fatal:.2%} (esperado: {TAXA_GRAVE_FATAL_MIN:.0%} a {TAXA_GRAVE_FATAL_MAX:.0%})."
        )

    # Quality Gate de logradouro_1 (protege ranking Empirical Bayes e clusters do Logit)
    log_invalido = df["logradouro_1"].isna() | (df["logradouro_1"] == "Não informado")
    pct_log_invalido = float(log_invalido.mean())
    vias_distintas = int(df.loc[~log_invalido, "logradouro_1"].nunique())
    logger.info(
        f"[acidentes] Qualidade logradouro_1: {1.0 - pct_log_invalido:.2%} válidos "
        f"| {vias_distintas:,} vias distintas."
    )
    if pct_log_invalido > MAX_PCT_LOGRADOURO_INVALIDO:
        raise ValueError(
            f"[acidentes] Excesso de logradouros inválidos/'Não informado': "
            f"{pct_log_invalido:.2%} (limite: {MAX_PCT_LOGRADOURO_INVALIDO:.2%}). "
            f"Possível mudança de padrão de prefixo na fonte."
        )
    if vias_distintas < MIN_VIAS_DISTINTAS:
        raise ValueError(
            f"[acidentes] Cardinalidade anormalmente baixa em 'logradouro_1': "
            f"{vias_distintas:,} vias distintas (mínimo: {MIN_VIAS_DISTINTAS:,})."
        )


def _validar_integridade_referencial(
    df_acidentes: pd.DataFrame,
    df_vitimas: pd.DataFrame,
    min_match: float = MIN_MATCH_JOIN_VITIMAS,
) -> None:
    """Garante que o JOIN vitimas -> acidentes na Gold não perca registros silenciosamente."""
    ids_acidentes = set(df_acidentes["id_acidente"].dropna().unique())
    ids_vitimas = df_vitimas["id_acidente"].dropna()

    if ids_vitimas.empty:
        raise ValueError("[integridade] Nenhum 'id_acidente' válido encontrado em vítimas.")

    taxa_match = float(ids_vitimas.isin(ids_acidentes).mean())
    logger.info(f"Integridade referencial (vitimas -> acidentes): {taxa_match:.2%}")

    if taxa_match < min_match:
        raise ValueError(
            f"[integridade] Apenas {taxa_match:.2%} dos 'id_acidente' de vítimas existem "
            f"em acidentes (mínimo exigido: {min_match:.0%}). "
            f"Possível dessincronização entre os CSVs da EPTC."
        )


# =============================================================================
# TRANSFORMAÇÕES POR TABELA
# =============================================================================
def limpar_base_acidentes(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df.columns = df.columns.str.strip().str.lower()
    df = df.rename(columns=COLUNAS_ACIDENTES_RENAME)

    df = _padronizar_base_comum(df)

    for col_num in COLUNAS_NUMERICAS_ACIDENTES:
        if col_num in df.columns:
            df[col_num] = _converter_para_int64(df[col_num])

    for col_flag in ["queda_arroio", "possui_vitima"]:
        if col_flag in df.columns:
            df[col_flag] = (
                _converter_para_int64(df[col_flag])
                .map({0: False, 1: True})
                .astype("boolean")
            )

    for col_cat in ["tipo_acidente", "regiao", "turno"]:
        if col_cat in df.columns:
            df[col_cat] = _padronizar_categoria(df[col_cat], capitalizar=True)

    colunas = ["id_acidente"] + [c for c in df.columns if c != "id_acidente"]
    df = df[colunas]

    _validar_qualidade(
        df,
        nome_base="acidentes",
        coluna_pk="id_acidente",
        min_linhas=MIN_LINHAS_ACIDENTES,
        colunas_obrigatorias=COLUNAS_OBRIGATORIAS_ACIDENTES,
    )
    _validar_metricas_acidentes(df)
    return df


def limpar_base_vitimas(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df.columns = df.columns.str.strip().str.lower()
    df = df.rename(columns=COLUNAS_VITIMAS_RENAME)

    df = _padronizar_base_comum(df)

    if "id_vitima" in df.columns:
        df["id_vitima"] = _converter_para_int64(df["id_vitima"])

    if "idade" in df.columns:
        df["idade"] = _converter_para_int64(df["idade"])
        mask_idade_invalida = (df["idade"] < 0) | (df["idade"] > 120)
        df.loc[mask_idade_invalida, "idade"] = pd.NA

    for col_cat in ["sexo", "papel_vitima", "regiao", "tipo_acidente", "periodo_dia"]:
        if col_cat in df.columns:
            df[col_cat] = _padronizar_categoria(df[col_cat], capitalizar=True)

    if "faixa_etaria" in df.columns:
        df["faixa_etaria"] = _padronizar_categoria(df["faixa_etaria"], capitalizar=False)

    if "tipo_veiculo" in df.columns:
        s_veic = df["tipo_veiculo"].astype("string").str.strip()
        mask_vazio = s_veic.isna() | s_veic.str.lower().isin(VALORES_NAO_INFORMADOS)
        s_veic = s_veic.str.lower().str.capitalize()

        if "papel_vitima" in df.columns:
            mask_pedestre = mask_vazio & (df["papel_vitima"] == "Pedestre")
            s_veic = s_veic.mask(mask_pedestre, "Não se aplica")
            mask_vazio = mask_vazio & ~mask_pedestre

        df["tipo_veiculo"] = s_veic.mask(mask_vazio, "Não informado")

    inicio = [c for c in ["id_vitima", "id_acidente"] if c in df.columns]
    df = df[inicio + [c for c in df.columns if c not in inicio]]

    _validar_qualidade(
        df,
        nome_base="vitimas",
        coluna_pk="id_vitima",
        min_linhas=MIN_LINHAS_VITIMAS,
        colunas_obrigatorias=COLUNAS_OBRIGATORIAS_VITIMAS,
    )
    return df


# =============================================================================
# EXECUTOR DA CAMADA SILVER (ESCRITA ATÔMICA EM LOTE)
# =============================================================================
def executar_transformacao() -> None:
    SILVER_DIR.mkdir(parents=True, exist_ok=True)

    logger.info("Transformando e validando base de acidentes...")
    df_acidentes_raw = _ler_csv_seguro(BRONZE_DIR / "cat_acidentes.csv")
    df_acidentes_silver = limpar_base_acidentes(df_acidentes_raw)

    logger.info("Transformando e validando base de vítimas...")
    df_vitimas_raw = _ler_csv_seguro(BRONZE_DIR / "cat_vitimas.csv")
    df_vitimas_silver = limpar_base_vitimas(df_vitimas_raw)

    # Validação cruzada entre as duas tabelas antes de gravar
    _validar_integridade_referencial(df_acidentes_silver, df_vitimas_silver)

    dest_acidentes = SILVER_DIR / "acidentes_silver.parquet"
    dest_vitimas = SILVER_DIR / "vitimas_silver.parquet"
    tmp_acidentes = dest_acidentes.with_suffix(".tmp.parquet")
    tmp_vitimas = dest_vitimas.with_suffix(".tmp.parquet")

    try:
        df_acidentes_silver.to_parquet(tmp_acidentes, index=False)
        df_vitimas_silver.to_parquet(tmp_vitimas, index=False)
        os.replace(tmp_acidentes, dest_acidentes)
        os.replace(tmp_vitimas, dest_vitimas)
    except Exception:
        tmp_acidentes.unlink(missing_ok=True)
        tmp_vitimas.unlink(missing_ok=True)
        raise

    logger.info(f"Acidentes Silver salvo: {len(df_acidentes_silver):,} linhas.")
    logger.info(f"Vítimas Silver salvo: {len(df_vitimas_silver):,} linhas.")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    executar_transformacao()