from datetime import datetime
import gzip
import hashlib
import logging
import os
from pathlib import Path
import shutil

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.config import (
    BRONZE_DIR,
    BRONZE_HISTORY_DIR,
    URL_ACIDENTES,
    URL_VITIMAS,
)

logger = logging.getLogger(__name__)

# Contrato mínimo esperado nos CSVs brutos da EPTC antes de aceitar o arquivo
COLUNAS_RAW_ACIDENTES = {"idacidente", "data", "tipo_acid", "feridos_gr", "fatais"}
COLUNAS_RAW_VITIMAS = {"id", "idacidente", "fx_et", "sexo", "sit_vitima"}

MIN_LINHAS_RAW = 10_000
MAX_SNAPSHOTS_POR_ARQUIVO = 12


def _criar_sessao_http() -> requests.Session:
    """Sessão HTTP com retry automático para instabilidades temporárias do portal."""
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


def _calcular_sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _ler_cabecalho_seguro(caminho: Path) -> set[str]:
    """Lê apenas o cabeçalho do CSV com fallback de encoding (UTF-8 -> Latin-1)."""
    for enc in ("utf-8-sig", "latin-1"):
        try:
            df_header = pd.read_csv(caminho, sep=";", nrows=0, encoding=enc)
            return {c.strip().lower() for c in df_header.columns}
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Não foi possível decodificar o cabeçalho de {caminho.name}.")


def _validar_csv_bruto(
    caminho_tmp: Path,
    colunas_esperadas: set[str],
    min_linhas: int = MIN_LINHAS_RAW,
) -> int:
    """Valida integridade básica do CSV bruto antes de substituir a Bronze atual."""
    if not caminho_tmp.exists() or caminho_tmp.stat().st_size == 0:
        raise ValueError(f"Arquivo baixado está vazio: {caminho_tmp.name}")

    # Bloqueia páginas HTML de erro devolvidas com HTTP 200
    with caminho_tmp.open("rb") as f:
        amostra = f.read(256).lstrip().lower()
    if amostra.startswith(b"<!doctype html") or amostra.startswith(b"<html"):
        raise ValueError(
            f"O endpoint retornou HTML em vez de CSV para {caminho_tmp.name}."
        )

    colunas_arquivo = _ler_cabecalho_seguro(caminho_tmp)
    faltantes = colunas_esperadas - colunas_arquivo
    if faltantes:
        raise ValueError(
            f"Layout bruto alterado em {caminho_tmp.name}. "
            f"Colunas ausentes: {sorted(faltantes)}"
        )

    with caminho_tmp.open("rb") as f:
        total_linhas = sum(1 for _ in f) - 1

    if total_linhas < min_linhas:
        raise ValueError(
            f"Arquivo bruto truncado em {caminho_tmp.name} "
            f"({total_linhas:,} linhas; mínimo esperado: {min_linhas:,})."
        )

    return total_linhas


def _salvar_snapshot(caminho_origem: Path, nome_base: str, ts: str) -> Path:
    """Salva cópia histórica compactada (.csv.gz) e aplica política de retenção."""
    BRONZE_HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    destino_gz = BRONZE_HISTORY_DIR / f"{ts}_{nome_base}.gz"

    with caminho_origem.open("rb") as f_in, gzip.open(destino_gz, "wb") as f_out:
        shutil.copyfileobj(f_in, f_out)

    snapshots = sorted(BRONZE_HISTORY_DIR.glob(f"*_{nome_base}.gz"))
    for antigo in snapshots[:-MAX_SNAPSHOTS_POR_ARQUIVO]:
        antigo.unlink(missing_ok=True)

    return destino_gz


def _baixar_para_temporario(
    session: requests.Session,
    url: str,
    caminho_tmp: Path,
) -> str:
    """Baixa arquivo em streaming para um caminho temporário e retorna seu SHA-256."""
    caminho_tmp.parent.mkdir(parents=True, exist_ok=True)
    logger.info(f"Baixando {caminho_tmp.name}...")
    h = hashlib.sha256()

    with session.get(url, timeout=300, stream=True) as resposta:
        resposta.raise_for_status()
        with caminho_tmp.open("wb") as f:
            for chunk in resposta.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
                    h.update(chunk)

    return h.hexdigest()


def executar_extracao() -> dict[str, str]:
    """
    Baixa e valida ambos os CSVs antes de atualizar a camada Bronze.
    Retorna um dicionário com o SHA-256 de cada arquivo baixado.
    """
    alvos = [
        ("acidentes", URL_ACIDENTES, BRONZE_DIR / "cat_acidentes.csv", COLUNAS_RAW_ACIDENTES),
        ("vitimas", URL_VITIMAS, BRONZE_DIR / "cat_vitimas.csv", COLUNAS_RAW_VITIMAS),
    ]
    temporarios: list[tuple[str, Path, Path, int, str]] = []
    hashes: dict[str, str] = {}

    session = _criar_sessao_http()
    try:
        # 1. Baixa e valida todos os arquivos antes de modificar a Bronze oficial
        for chave, url, destino, colunas_esperadas in alvos:
            caminho_tmp = destino.with_suffix(".tmp.csv")
            sha256 = _baixar_para_temporario(session, url, caminho_tmp)
            total_linhas = _validar_csv_bruto(
                caminho_tmp,
                colunas_esperadas=colunas_esperadas,
                min_linhas=MIN_LINHAS_RAW,
            )
            temporarios.append((chave, caminho_tmp, destino, total_linhas, sha256))
            hashes[chave] = sha256

        # 2. Só após ambos passarem na validação: gera snapshots (se mudou) e promove
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        for _, caminho_tmp, destino, total_linhas, sha256 in temporarios:
            hash_anterior = _calcular_sha256(destino) if destino.exists() else None
            if hash_anterior == sha256:
                caminho_tmp.unlink(missing_ok=True)
                logger.info(
                    f"Bronze inalterada: {destino.name} ({total_linhas:,} linhas, mesmo SHA-256)."
                )
            else:
                snapshot = _salvar_snapshot(caminho_tmp, destino.name, ts)
                os.replace(caminho_tmp, destino)
                logger.info(
                    f"Bronze atualizada: {destino.name} ({total_linhas:,} linhas) | "
                    f"Snapshot: {snapshot.name}"
                )

        return hashes
    except Exception:
        for _, _, destino, _ in alvos:
            destino.with_suffix(".tmp.csv").unlink(missing_ok=True)
        logger.error(
            "Falha na extração da Bronze. Arquivos brutos anteriores mantidos intactos."
        )
        raise
    finally:
        session.close()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    executar_extracao()