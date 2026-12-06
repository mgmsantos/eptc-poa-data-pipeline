import argparse
from datetime import date, datetime
import logging
import time
import unicodedata

import requests
from requests.adapters import HTTPAdapter
from sqlalchemy import Engine, create_engine, text
from urllib3.util.retry import Retry

from src.config import (
    DATABASE_URL,
    FERIADOS_ANOS_PADRAO,
    FERIADOS_API_TOKEN,
    FERIADOS_API_URL,
    IBGE_PORTO_ALEGRE,
)

logger = logging.getLogger(__name__)

DDL_DIM_FERIADOS = """
CREATE SCHEMA IF NOT EXISTS silver;
CREATE TABLE IF NOT EXISTS silver.dim_feriados (
    data DATE PRIMARY KEY,
    ano INTEGER NOT NULL,
    nome TEXT NOT NULL,
    tipo TEXT NOT NULL,
    is_oficial BOOLEAN NOT NULL,
    ibge TEXT NOT NULL,
    fonte TEXT NOT NULL DEFAULT 'feriadosapi.com',
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""

PRIORIDADE_TIPO = {
    "NACIONAL": 1,
    "ESTADUAL": 2,
    "MUNICIPAL": 3,
    "FACULTATIVO": 4,
}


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
        total=3,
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


def _normalizar_tipo(valor: str | None) -> tuple[str, bool]:
    """Padroniza o tipo do feriado e identifica se é feriado oficial (não facultativo)."""
    if not valor:
        return "OUTRO", False
    limpo = (
        unicodedata.normalize("NFKD", str(valor))
        .encode("ascii", "ignore")
        .decode("ascii")
        .strip()
        .upper()
    )
    if "FACULTATIV" in limpo:
        return "FACULTATIVO", False
    if "NACIONAL" in limpo:
        return "NACIONAL", True
    if "ESTADUAL" in limpo:
        return "ESTADUAL", True
    if "MUNICIPAL" in limpo:
        return "MUNICIPAL", True
    return limpo, False


def _parse_data_feriado(valor: str) -> date:
    s = str(valor).strip()[:10]
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Formato de data inesperado na Feriados API: '{valor}'")


def _extrair_lista_itens(payload) -> list[dict]:
    """Suporta resposta como lista direta ou encapsulada em chave comum."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for chave in ("feriados", "data", "items", "results"):
            if isinstance(payload.get(chave), list):
                return payload[chave]
    raise ValueError(f"Estrutura de resposta inesperada da Feriados API: {type(payload).__name__}")


def _buscar_feriados_ano(
    session: requests.Session,
    ano: int,
    token: str,
    ibge: str = IBGE_PORTO_ALEGRE,
) -> list[dict]:
    url = FERIADOS_API_URL.format(ibge=ibge)
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }
    resp = session.get(url, params={"ano": ano}, headers=headers, timeout=30)
    if resp.status_code in (401, 403):
        raise PermissionError(
            f"Autenticação recusada pela Feriados API (HTTP {resp.status_code}). "
            "Verifique FERIADOS_API_TOKEN no arquivo .env."
        )
    resp.raise_for_status()

    itens = _extrair_lista_itens(resp.json())
    if not itens:
        raise ValueError(f"Feriados API retornou lista vazia para ano={ano}, ibge={ibge}.")

    # Deduplica datas iguais (ex.: sobreposição de feriado nacional e municipal)
    por_data: dict[date, dict] = {}
    for item in itens:
        dt = _parse_data_feriado(item["data"])
        nome = " ".join(str(item.get("nome", "Feriado")).strip().split())
        tipo, is_oficial = _normalizar_tipo(item.get("tipo"))
        ibge_item = str(item.get("ibge") or ibge).strip()

        if dt not in por_data:
            por_data[dt] = {
                "data": dt,
                "ano": dt.year,
                "nomes": [nome],
                "tipo": tipo,
                "is_oficial": is_oficial,
                "ibge": ibge_item,
            }
        else:
            atual = por_data[dt]
            if nome not in atual["nomes"]:
                atual["nomes"].append(nome)
            if PRIORIDADE_TIPO.get(tipo, 99) < PRIORIDADE_TIPO.get(atual["tipo"], 99):
                atual["tipo"] = tipo
            atual["is_oficial"] = atual["is_oficial"] or is_oficial

    registros = [
        {
            "data": reg["data"],
            "ano": reg["ano"],
            "nome": " / ".join(reg["nomes"]),
            "tipo": reg["tipo"],
            "is_oficial": reg["is_oficial"],
            "ibge": reg["ibge"],
            "fonte": "feriadosapi.com",
        }
        for reg in sorted(por_data.values(), key=lambda r: r["data"])
    ]
    return registros


def garantir_tabela_dim_feriados(conn) -> None:
    conn.execute(text(DDL_DIM_FERIADOS))


def _obter_anos_existentes(conn) -> set[int]:
    rows = conn.execute(text("SELECT DISTINCT ano FROM silver.dim_feriados;")).fetchall()
    return {int(r[0]) for r in rows}


def executar_carga_feriados(
    anos: list[int] | tuple[int, ...] = FERIADOS_ANOS_PADRAO,
    ibge: str = IBGE_PORTO_ALEGRE,
    forcar: bool = False,
    engine: Engine | None = None,
) -> int:
    """
    Popula silver.dim_feriados no Neon PostgreSQL consultando a Feriados API
    apenas para anos ainda ausentes no banco (zero requisições se já estiverem salvos).
    """
    anos_ordenados = sorted({int(a) for a in anos})
    engine_local = engine is None
    if engine is None:
        engine = _get_engine()

    try:
        with engine.begin() as conn:
            garantir_tabela_dim_feriados(conn)
            anos_existentes = _obter_anos_existentes(conn)

        anos_a_buscar = anos_ordenados if forcar else [a for a in anos_ordenados if a not in anos_existentes]

        if not anos_a_buscar:
            logger.info(
                "Feriados dos anos %s já estão armazenados em silver.dim_feriados. "
                "Nenhuma requisição à Feriados API necessária.",
                anos_ordenados,
            )
            return 0

        if not FERIADOS_API_TOKEN:
            raise ValueError(
                "Variável FERIADOS_API_TOKEN não encontrada no .env. "
                "Configure o token da feriadosapi.com para popular os anos faltantes: "
                f"{anos_a_buscar}"
            )

        todos_registros: list[dict] = []
        session = _criar_sessao_http()
        try:
            for idx, ano in enumerate(anos_a_buscar):
                logger.info("Consultando Feriados API para IBGE=%s, ano=%s...", ibge, ano)
                registros_ano = _buscar_feriados_ano(
                    session=session,
                    ano=ano,
                    token=FERIADOS_API_TOKEN,
                    ibge=ibge,
                )
                logger.info(
                    "Ano %s: %s datas recebidas (%s oficiais).",
                    ano,
                    len(registros_ano),
                    sum(1 for r in registros_ano if r["is_oficial"]),
                )
                todos_registros.extend(registros_ano)
                if idx < len(anos_a_buscar) - 1:
                    time.sleep(0.5)
        finally:
            session.close()

        upsert_sql = text(
            """
            INSERT INTO silver.dim_feriados (data, ano, nome, tipo, is_oficial, ibge, fonte, atualizado_em)
            VALUES (:data, :ano, :nome, :tipo, :is_oficial, :ibge, :fonte, NOW())
            ON CONFLICT (data) DO UPDATE SET
                ano = EXCLUDED.ano,
                nome = EXCLUDED.nome,
                tipo = EXCLUDED.tipo,
                is_oficial = EXCLUDED.is_oficial,
                ibge = EXCLUDED.ibge,
                fonte = EXCLUDED.fonte,
                atualizado_em = NOW();
            """
        )

        with engine.begin() as conn:
            garantir_tabela_dim_feriados(conn)
            conn.execute(upsert_sql, todos_registros)
            total_banco = conn.execute(text("SELECT COUNT(*) FROM silver.dim_feriados;")).scalar()

        logger.info(
            "silver.dim_feriados atualizada: %s registros inseridos/atualizados (%s no total no banco).",
            len(todos_registros),
            total_banco,
        )
        return len(todos_registros)
    finally:
        if engine_local:
            engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    parser = argparse.ArgumentParser(
        description="Carga única da dimensão silver.dim_feriados (Porto Alegre) via Feriados API."
    )
    parser.add_argument(
        "--anos",
        type=int,
        nargs="+",
        default=list(FERIADOS_ANOS_PADRAO),
        help="Anos a carregar (padrão: 2021 a 2026).",
    )
    parser.add_argument(
        "--forcar",
        action="store_true",
        help="Reconsulta a API e sobrescreve mesmo os anos já presentes no banco.",
    )
    args = parser.parse_args()
    executar_carga_feriados(anos=args.anos, forcar=args.forcar)
