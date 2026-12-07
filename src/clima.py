import argparse
from datetime import date, datetime, timedelta
import logging
import time
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from sqlalchemy import Engine, create_engine, text
from urllib3.util.retry import Retry

from src.config import (
    CLIMA_ATRASO_DIAS,
    CLIMA_CELL_SELECTION,
    CLIMA_DATA_INICIO_PADRAO,
    CLIMA_MODELO,
    CLIMA_OVERLAP_DIAS,
    CLIMA_TIMEZONE,
    DATABASE_URL,
    OPEN_METEO_ARCHIVE_URL,
    PONTOS_CLIMA_POA,
)

logger = logging.getLogger(__name__)

HOURLY_VARS = (
    "precipitation",
    "temperature_2m",
    "wind_speed_10m",
    "is_day",
)
UPSERT_BATCH_SIZE = 5000

DDL_DIM_CLIMA = """
CREATE SCHEMA IF NOT EXISTS silver;

CREATE TABLE IF NOT EXISTS silver.dim_pontos_clima (
    ponto_id TEXT PRIMARY KEY,
    nome TEXT NOT NULL,
    regiao_fallback TEXT,
    lat_ref DOUBLE PRECISION NOT NULL,
    lon_ref DOUBLE PRECISION NOT NULL,
    lat_grade DOUBLE PRECISION,
    lon_grade DOUBLE PRECISION,
    modelo TEXT NOT NULL DEFAULT 'ecmwf_ifs',
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS silver.dim_clima_horario (
    ponto_id TEXT NOT NULL REFERENCES silver.dim_pontos_clima(ponto_id),
    data DATE NOT NULL,
    hora_int SMALLINT NOT NULL CHECK (hora_int BETWEEN 0 AND 23),
    precipitacao_mm REAL,
    precipitacao_3h_mm REAL,
    temperatura_c REAL,
    vento_kmh REAL,
    is_dia BOOLEAN,
    modelo TEXT NOT NULL DEFAULT 'ecmwf_ifs',
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (ponto_id, data, hora_int)
);

ALTER TABLE silver.dim_clima_horario DROP COLUMN IF EXISTS chuva_mm;

CREATE INDEX IF NOT EXISTS idx_dim_clima_horario_data_hora
    ON silver.dim_clima_horario (data, hora_int);
"""

UPSERT_PONTOS_SQL = text(
    """
    INSERT INTO silver.dim_pontos_clima (
        ponto_id, nome, regiao_fallback, lat_ref, lon_ref, lat_grade, lon_grade, modelo, atualizado_em
    )
    VALUES (
        :ponto_id, :nome, :regiao_fallback, :lat_ref, :lon_ref, :lat_grade, :lon_grade, :modelo, NOW()
    )
    ON CONFLICT (ponto_id) DO UPDATE SET
        nome = EXCLUDED.nome,
        regiao_fallback = EXCLUDED.regiao_fallback,
        lat_ref = EXCLUDED.lat_ref,
        lon_ref = EXCLUDED.lon_ref,
        lat_grade = COALESCE(EXCLUDED.lat_grade, silver.dim_pontos_clima.lat_grade),
        lon_grade = COALESCE(EXCLUDED.lon_grade, silver.dim_pontos_clima.lon_grade),
        modelo = EXCLUDED.modelo,
        atualizado_em = NOW();
    """
)

UPSERT_CLIMA_SQL = text(
    """
    INSERT INTO silver.dim_clima_horario (
        ponto_id, data, hora_int, precipitacao_mm, precipitacao_3h_mm,
        temperatura_c, vento_kmh, is_dia, modelo, atualizado_em
    )
    VALUES (
        :ponto_id, :data, :hora_int, :precipitacao_mm, :precipitacao_3h_mm,
        :temperatura_c, :vento_kmh, :is_dia, :modelo, NOW()
    )
    ON CONFLICT (ponto_id, data, hora_int) DO UPDATE SET
        precipitacao_mm = EXCLUDED.precipitacao_mm,
        precipitacao_3h_mm = EXCLUDED.precipitacao_3h_mm,
        temperatura_c = EXCLUDED.temperatura_c,
        vento_kmh = EXCLUDED.vento_kmh,
        is_dia = EXCLUDED.is_dia,
        modelo = EXCLUDED.modelo,
        atualizado_em = NOW();
    """
)


def _get_engine() -> Engine:
    if not DATABASE_URL:
        raise ValueError("Variável de ambiente DATABASE_URL não encontrada.")
    url = DATABASE_URL
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(url, pool_pre_ping=True, pool_recycle=300)


def _criar_sessao_http() -> requests.Session:
    retry = Retry(
        total=4,
        backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session = requests.Session()
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


def _hoje_brt() -> date:
    try:
        return datetime.now(ZoneInfo(CLIMA_TIMEZONE)).date()
    except Exception:
        return date.today()


def _parse_data_iso(valor: str | date) -> date:
    if isinstance(valor, date):
        return valor
    return datetime.strptime(str(valor).strip()[:10], "%Y-%m-%d").date()


def garantir_tabelas_clima(conn) -> None:
    """Garante a existência de silver.dim_pontos_clima e silver.dim_clima_horario."""
    conn.execute(text(DDL_DIM_CLIMA))
    pontos_payload = [
        {
            **p,
            "lat_grade": None,
            "lon_grade": None,
            "modelo": CLIMA_MODELO,
        }
        for p in PONTOS_CLIMA_POA
    ]
    conn.execute(UPSERT_PONTOS_SQL, pontos_payload)


def _obter_cobertura_atual(conn) -> dict[str, date]:
    rows = conn.execute(
        text(
            """
            SELECT ponto_id, MAX(data) AS max_data
            FROM silver.dim_clima_horario
            GROUP BY ponto_id;
            """
        )
    ).fetchall()
    return {str(r[0]): r[1] for r in rows if r[1] is not None}


def _gerar_blocos_anuais(inicio: date, fim: date) -> list[tuple[date, date]]:
    blocos: list[tuple[date, date]] = []
    atual = inicio
    while atual <= fim:
        fim_ano = date(atual.year, 12, 31)
        fim_bloco = min(fim_ano, fim)
        blocos.append((atual, fim_bloco))
        atual = fim_bloco + timedelta(days=1)
    return blocos


def _limpar_float(val, clamp_zero: bool = False) -> float | None:
    if val is None or pd.isna(val):
        return None
    f = float(val)
    if not np.isfinite(f):
        return None
    if clamp_zero and -0.1 <= f < 0.0:
        return 0.0
    return round(f, 3)


def _buscar_bloco_open_meteo(
    session: requests.Session,
    inicio: date,
    fim: date,
    modelo: str = CLIMA_MODELO,
    pontos: tuple[dict, ...] = PONTOS_CLIMA_POA,
) -> tuple[list[dict], list[dict]]:
    """
    Consulta todos os pontos espaciais em 1 requisição Open-Meteo Archive API.
    Busca 1 dia extra antes de `inicio` para calcular `precipitacao_3h_mm` sem quebra de fronteira.
    """
    fetch_inicio = inicio - timedelta(days=1)
    params = {
        "latitude": ",".join(f"{p['lat_ref']:.4f}" for p in pontos),
        "longitude": ",".join(f"{p['lon_ref']:.4f}" for p in pontos),
        "start_date": fetch_inicio.isoformat(),
        "end_date": fim.isoformat(),
        "hourly": ",".join(HOURLY_VARS),
        "models": modelo,
        "cell_selection": CLIMA_CELL_SELECTION,
        "timezone": CLIMA_TIMEZONE,
    }

    resp = session.get(OPEN_METEO_ARCHIVE_URL, params=params, timeout=60)
    resp.raise_for_status()
    payload = resp.json()

    if isinstance(payload, dict):
        if payload.get("error"):
            raise RuntimeError(f"Erro retornado pela Open-Meteo API: {payload.get('reason')}")
        blocos_resp = [payload]
    elif isinstance(payload, list):
        blocos_resp = payload
    else:
        raise ValueError(f"Formato de resposta inesperado da Open-Meteo API: {type(payload).__name__}")

    if len(blocos_resp) != len(pontos):
        raise RuntimeError(
            f"Open-Meteo retornou {len(blocos_resp)} localizações, mas eram esperadas {len(pontos)}."
        )

    pontos_atualizados: list[dict] = []
    registros_clima: list[dict] = []
    celulas_grade: set[tuple[float, float]] = set()

    for ponto, item in zip(pontos, blocos_resp):
        lat_grade = _limpar_float(item.get("latitude"))
        lon_grade = _limpar_float(item.get("longitude"))
        if lat_grade is not None and lon_grade is not None:
            celulas_grade.add((round(lat_grade, 3), round(lon_grade, 3)))

        pontos_atualizados.append(
            {
                **ponto,
                "lat_grade": lat_grade,
                "lon_grade": lon_grade,
                "modelo": modelo,
            }
        )

        hourly = item.get("hourly") or {}
        tempos = hourly.get("time") or []
        if not tempos:
            raise RuntimeError(
                f"Open-Meteo retornou série horária vazia para ponto '{ponto['ponto_id']}' ({inicio}..{fim})."
            )

        df_p = pd.DataFrame(
            {
                "ts": pd.to_datetime(tempos, errors="coerce"),
                "precipitacao_mm": pd.to_numeric(hourly.get("precipitation"), errors="coerce"),
                "temperatura_c": pd.to_numeric(hourly.get("temperature_2m"), errors="coerce"),
                "vento_kmh": pd.to_numeric(hourly.get("wind_speed_10m"), errors="coerce"),
                "is_dia": hourly.get("is_day"),
            }
        )
        df_p = df_p.dropna(subset=["ts"]).sort_values("ts").reset_index(drop=True)

        # Quality Gate de integridade física
        prec_valid = df_p["precipitacao_mm"].dropna()
        if prec_valid.empty:
            raise RuntimeError(
                f"Série de precipitação 100% nula para ponto '{ponto['ponto_id']}' "
                f"(modelo={modelo}, grade=({lat_grade}, {lon_grade}), janela={inicio}..{fim})."
            )
        if (prec_valid < -0.1).any():
            raise RuntimeError(
                f"Valores negativos inválidos em precipitação para ponto '{ponto['ponto_id']}'."
            )

        df_p["precipitacao_mm"] = df_p["precipitacao_mm"].clip(lower=0.0)
        df_p["precipitacao_3h_mm"] = df_p["precipitacao_mm"].rolling(3, min_periods=1).sum()

        df_p["data"] = df_p["ts"].dt.date
        df_p["hora_int"] = df_p["ts"].dt.hour.astype(int)

        # Descarta o dia de buffer anterior, horas ainda não consolidadas e eventuais duplicatas
        df_p = df_p[(df_p["data"] >= inicio) & (df_p["data"] <= fim) & df_p["precipitacao_mm"].notna()]
        df_p = df_p.drop_duplicates(subset=["data", "hora_int"], keep="last")

        for row in df_p.itertuples(index=False):
            is_dia_val = None if pd.isna(row.is_dia) else bool(int(row.is_dia))
            registros_clima.append(
                {
                    "ponto_id": ponto["ponto_id"],
                    "data": row.data,
                    "hora_int": int(row.hora_int),
                    "precipitacao_mm": _limpar_float(row.precipitacao_mm, clamp_zero=True),
                    "precipitacao_3h_mm": _limpar_float(row.precipitacao_3h_mm, clamp_zero=True),
                    "temperatura_c": _limpar_float(row.temperatura_c),
                    "vento_kmh": _limpar_float(row.vento_kmh, clamp_zero=True),
                    "is_dia": is_dia_val,
                    "modelo": modelo,
                }
            )

    if len(celulas_grade) < len(pontos):
        logger.warning(
            "Atenção espacial: %s pontos de referência mapearam para %s células distintas do modelo '%s' (%s).",
            len(pontos),
            len(celulas_grade),
            modelo,
            sorted(celulas_grade),
        )

    return pontos_atualizados, registros_clima


def _persistir_em_lotes(conn, pontos_atualizados: list[dict], registros_clima: list[dict]) -> None:
    if pontos_atualizados:
        conn.execute(UPSERT_PONTOS_SQL, pontos_atualizados)
    for idx in range(0, len(registros_clima), UPSERT_BATCH_SIZE):
        lote = registros_clima[idx : idx + UPSERT_BATCH_SIZE]
        conn.execute(UPSERT_CLIMA_SQL, lote)


def executar_carga_clima(
    data_inicio: str | date = CLIMA_DATA_INICIO_PADRAO,
    data_fim: str | date | None = None,
    modelo: str = CLIMA_MODELO,
    forcar: bool = False,
    engine: Engine | None = None,
) -> int:
    """
    Popula incrementalmente silver.dim_pontos_clima e silver.dim_clima_horario
    via Open-Meteo Archive API (ECMWF IFS ~9 km por padrão) para os 5 pontos de Porto Alegre.
    """
    dt_inicio_global = _parse_data_iso(data_inicio)
    dt_fim_alvo = (
        _parse_data_iso(data_fim)
        if data_fim is not None
        else _hoje_brt() - timedelta(days=CLIMA_ATRASO_DIAS)
    )
    if dt_fim_alvo < dt_inicio_global:
        logger.info("Janela climática vazia (%s > %s). Nada a carregar.", dt_inicio_global, dt_fim_alvo)
        return 0

    engine_local = engine is None
    if engine is None:
        engine = _get_engine()

    ids_esperados = {p["ponto_id"] for p in PONTOS_CLIMA_POA}

    try:
        with engine.begin() as conn:
            garantir_tabelas_clima(conn)
            cobertura = _obter_cobertura_atual(conn)

        if forcar or not ids_esperados.issubset(cobertura.keys()):
            dt_carga_ini = dt_inicio_global
        else:
            min_max_data = min(cobertura[pid] for pid in ids_esperados)
            if min_max_data >= dt_fim_alvo:
                logger.info(
                    "silver.dim_clima_horario já está atualizada até %s para todos os %s pontos. "
                    "Nenhuma requisição à Open-Meteo API necessária.",
                    min_max_data,
                    len(ids_esperados),
                )
                return 0
            dt_carga_ini = max(dt_inicio_global, min_max_data - timedelta(days=CLIMA_OVERLAP_DIAS))

        blocos = _gerar_blocos_anuais(dt_carga_ini, dt_fim_alvo)
        total_inseridos = 0
        session = _criar_sessao_http()

        try:
            for idx, (bloco_ini, bloco_fim) in enumerate(blocos):
                logger.info(
                    "Consultando Open-Meteo (%s) para %s pontos de POA: %s a %s...",
                    modelo,
                    len(PONTOS_CLIMA_POA),
                    bloco_ini,
                    bloco_fim,
                )
                pontos_att, registros = _buscar_bloco_open_meteo(
                    session=session,
                    inicio=bloco_ini,
                    fim=bloco_fim,
                    modelo=modelo,
                )
                with engine.begin() as conn:
                    _persistir_em_lotes(conn, pontos_att, registros)
                total_inseridos += len(registros)
                logger.info(
                    "Bloco %s..%s persistido: %s registros horários (%s pontos).",
                    bloco_ini,
                    bloco_fim,
                    f"{len(registros):,}",
                    len(pontos_att),
                )
                if idx < len(blocos) - 1:
                    time.sleep(0.5)
        finally:
            session.close()

        with engine.connect() as conn:
            total_banco = conn.execute(text("SELECT COUNT(*) FROM silver.dim_clima_horario;")).scalar()
            pontos_grade = conn.execute(
                text(
                    """
                    SELECT ponto_id, lat_grade, lon_grade
                    FROM silver.dim_pontos_clima
                    ORDER BY ponto_id;
                    """
                )
            ).fetchall()

        resumo_grade = ", ".join(f"{r[0]}=({r[1]}, {r[2]})" for r in pontos_grade)
        logger.info(
            "silver.dim_clima_horario atualizada: %s registros gravados (%s no total no banco) | Grade: %s",
            f"{total_inseridos:,}",
            f"{total_banco:,}",
            resumo_grade,
        )
        return total_inseridos
    finally:
        if engine_local:
            engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    parser = argparse.ArgumentParser(
        description="Carga incremental de precipitação e clima horário (Open-Meteo) para Porto Alegre."
    )
    parser.add_argument(
        "--inicio",
        type=str,
        default=CLIMA_DATA_INICIO_PADRAO,
        help=f"Data inicial YYYY-MM-DD (padrão: {CLIMA_DATA_INICIO_PADRAO}).",
    )
    parser.add_argument(
        "--fim",
        type=str,
        default=None,
        help=f"Data final YYYY-MM-DD (padrão: hoje - {CLIMA_ATRASO_DIAS} dias).",
    )
    parser.add_argument(
        "--modelo",
        type=str,
        default=CLIMA_MODELO,
        help=f"Modelo Open-Meteo Archive (padrão: {CLIMA_MODELO}; ex.: ecmwf_ifs, era5_seamless, best_match).",
    )
    parser.add_argument(
        "--forcar",
        action="store_true",
        help="Reconsulta e sobrescreve toda a janela mesmo que os dados já estejam no banco.",
    )
    args = parser.parse_args()
    executar_carga_clima(
        data_inicio=args.inicio,
        data_fim=args.fim,
        modelo=args.modelo,
        forcar=args.forcar,
    )
