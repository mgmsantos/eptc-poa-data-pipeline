import unicodedata
import pandas as pd
from src.config import BRONZE_DIR, SILVER_DIR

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

# Limites geográficos aproximados do município de Porto Alegre
LAT_MIN, LAT_MAX = -30.35, -29.90
LON_MIN, LON_MAX = -51.35, -50.95


# =============================================================================
# FUNÇÕES AUXILIARES INTERNAS
# =============================================================================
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
    """Remove acentos, espaços extras e descarta logradouros fora do padrão oficial."""
    def _normalizar(val):
        if pd.isna(val):
            return None
        txt = (
            unicodedata.normalize("NFKD", str(val))
            .encode("ascii", "ignore")
            .decode("ascii")
        )
        return " ".join(txt.upper().split())

    s = pd.Series(
        [_normalizar(v) for v in serie], index=serie.index, dtype="string"
    )
    primeiro_token = s.str.split().str[0]
    valido = s.notna() & primeiro_token.isin(PREFIXOS_OFICIAIS_EPTC)
    fallback = pd.NA if valor_invalido is None else valor_invalido
    return s.where(valido, fallback).astype("string")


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

    # Conversão de datas e proteção contra datas futuras (> data_extracao)
    if "data_extracao" in df.columns:
        df["data_extracao"] = pd.to_datetime(df["data_extracao"], errors="coerce")

    if "data" in df.columns:
        df["data"] = pd.to_datetime(df["data"], errors="coerce")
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


def _validar_qualidade(df: pd.DataFrame, nome_base: str, coluna_pk: str) -> None:
    if df.empty:
        raise ValueError(f"[{nome_base}] DataFrame vazio após transformação.")

    if "id_acidente" not in df.columns:
        raise ValueError(f"[{nome_base}] Coluna obrigatória 'id_acidente' ausente.")

    pct_nulos_id = df["id_acidente"].isna().mean()
    if pct_nulos_id > 0.05:
        raise ValueError(
            f"[{nome_base}] Excesso de nulos em 'id_acidente': {pct_nulos_id:.2%}"
        )

    if coluna_pk in df.columns and df[coluna_pk].duplicated().any():
        qtd_dup = int(df[coluna_pk].duplicated().sum())
        raise ValueError(
            f"[{nome_base}] Encontradas {qtd_dup} chaves duplicadas em '{coluna_pk}'."
        )


# =============================================================================
# TRANSFORMAÇÕES POR TABELA
# =============================================================================
def limpar_base_acidentes(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # 1. Padronizar nomes das colunas primeiro
    df.columns = df.columns.str.strip().str.lower()
    df = df.rename(columns=COLUNAS_ACIDENTES_RENAME)

    # 2. Regras comuns (logradouros, datas, hora, dia_semana, ID, predial, coordenadas, consórcio)
    df = _padronizar_base_comum(df)

    # 3. Flags binárias para booleano
    for col_flag in ["queda_arroio", "possui_vitima"]:
        if col_flag in df.columns:
            df[col_flag] = (
                _converter_para_int64(df[col_flag])
                .map({0: False, 1: True})
                .astype("boolean")
            )

    # 4. Padronização de categorias textuais
    for col_cat in ["tipo_acidente", "regiao", "turno"]:
        if col_cat in df.columns:
            df[col_cat] = _padronizar_categoria(df[col_cat], capitalizar=True)

    # 5. Reordenar colocando id_acidente na primeira posição
    colunas = ["id_acidente"] + [c for c in df.columns if c != "id_acidente"]
    df = df[colunas]

    _validar_qualidade(df, nome_base="acidentes", coluna_pk="id_acidente")
    return df


def limpar_base_vitimas(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # 1. Padronizar nomes das colunas primeiro
    df.columns = df.columns.str.strip().str.lower()
    df = df.rename(columns=COLUNAS_VITIMAS_RENAME)

    # 2. Regras comuns (logradouros, datas, hora, dia_semana, ID, predial, coordenadas, consórcio)
    df = _padronizar_base_comum(df)

    # 3. Tipagem específica e limpeza de idades impossíveis (< 0 ou > 120)
    if "id_vitima" in df.columns:
        df["id_vitima"] = _converter_para_int64(df["id_vitima"])

    if "idade" in df.columns:
        df["idade"] = _converter_para_int64(df["idade"])
        mask_idade_invalida = (df["idade"] < 0) | (df["idade"] > 120)
        df.loc[mask_idade_invalida, "idade"] = pd.NA

    # 4. Padronização de categorias textuais
    for col_cat in ["sexo", "papel_vitima", "regiao", "tipo_acidente", "periodo_dia"]:
        if col_cat in df.columns:
            df[col_cat] = _padronizar_categoria(df[col_cat], capitalizar=True)

    if "faixa_etaria" in df.columns:
        df["faixa_etaria"] = _padronizar_categoria(df["faixa_etaria"], capitalizar=False)

    # 5. Regra de negócio para tipo_veiculo (pedestre não está em veículo)
    if "tipo_veiculo" in df.columns:
        s_veic = df["tipo_veiculo"].astype("string").str.strip()
        mask_vazio = s_veic.isna() | s_veic.str.lower().isin(VALORES_NAO_INFORMADOS)
        s_veic = s_veic.str.lower().str.capitalize()

        if "papel_vitima" in df.columns:
            mask_pedestre = mask_vazio & (df["papel_vitima"] == "Pedestre")
            s_veic = s_veic.mask(mask_pedestre, "Não se aplica")
            mask_vazio = mask_vazio & ~mask_pedestre

        df["tipo_veiculo"] = s_veic.mask(mask_vazio, "Não informado")

    # 6. Reordenar colocando id_vitima e id_acidente no início
    inicio = [c for c in ["id_vitima", "id_acidente"] if c in df.columns]
    df = df[inicio + [c for c in df.columns if c not in inicio]]

    _validar_qualidade(df, nome_base="vitimas", coluna_pk="id_vitima")
    return df


# =============================================================================
# EXECUTOR DA CAMADA SILVER
# =============================================================================
def executar_transformacao() -> None:
    SILVER_DIR.mkdir(parents=True, exist_ok=True)

    print("Transformando base de acidentes...")
    df_acidentes_raw = pd.read_csv(
        BRONZE_DIR / "cat_acidentes.csv", sep=";", low_memory=False
    )
    df_acidentes_silver = limpar_base_acidentes(df_acidentes_raw)
    df_acidentes_silver.to_parquet(
        SILVER_DIR / "acidentes_silver.parquet", index=False
    )
    print(f"Acidentes Silver salvo: {len(df_acidentes_silver)} linhas.")

    print("Transformando base de vítimas...")
    df_vitimas_raw = pd.read_csv(
        BRONZE_DIR / "cat_vitimas.csv", sep=";", low_memory=False
    )
    df_vitimas_silver = limpar_base_vitimas(df_vitimas_raw)
    df_vitimas_silver.to_parquet(
        SILVER_DIR / "vitimas_silver.parquet", index=False
    )
    print(f"Vítimas Silver salvo: {len(df_vitimas_silver)} linhas.")


if __name__ == "__main__":
    executar_transformacao()