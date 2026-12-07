import argparse
import logging

import requests
from sqlalchemy import text

from src.clima import executar_carga_clima
from src.config import ALERT_WEBHOOK_URL
from src.extract import executar_extracao
from src.fatores_risco_logit import executar_fatores_risco_logit
from src.gold import build_gold, get_engine
from src.load import executar_carga
from src.model_empirical_bayes import executar_empirical_bayes
from src.transform import executar_transformacao

logger = logging.getLogger(__name__)


def _garantir_tabela_controle(conn) -> None:
    conn.execute(text("CREATE SCHEMA IF NOT EXISTS gold;"))
    conn.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS gold.pipeline_controle (
                chave TEXT PRIMARY KEY,
                hash_acidentes TEXT NOT NULL,
                hash_vitimas TEXT NOT NULL,
                atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );
            """
        )
    )


def _obter_ultimos_hashes() -> dict[str, str] | None:
    engine = get_engine()
    with engine.begin() as conn:
        _garantir_tabela_controle(conn)
        row = conn.execute(
            text(
                """
                SELECT hash_acidentes, hash_vitimas
                FROM gold.pipeline_controle
                WHERE chave = 'ultima_execucao_sucesso';
                """
            )
        ).fetchone()
    if not row:
        return None
    return {"acidentes": row[0], "vitimas": row[1]}


def _registrar_sucesso_controle(hashes: dict[str, str]) -> None:
    engine = get_engine()
    with engine.begin() as conn:
        _garantir_tabela_controle(conn)
        conn.execute(
            text(
                """
                INSERT INTO gold.pipeline_controle (chave, hash_acidentes, hash_vitimas, atualizado_em)
                VALUES ('ultima_execucao_sucesso', :h_acid, :h_vit, NOW())
                ON CONFLICT (chave) DO UPDATE SET
                    hash_acidentes = EXCLUDED.hash_acidentes,
                    hash_vitimas = EXCLUDED.hash_vitimas,
                    atualizado_em = NOW();
                """
            ),
            {"h_acid": hashes["acidentes"], "h_vit": hashes["vitimas"]},
        )


def _enviar_alerta_falha(etapa: str, erro: Exception) -> None:
    """Envia alerta para Discord ou Slack caso ALERT_WEBHOOK_URL esteja configurado."""
    if not ALERT_WEBHOOK_URL:
        return

    mensagem = (
        f"[ALERTA PIPELINE EPTC] Falha na etapa '{etapa}'.\n"
        f"Erro: {type(erro).__name__}: {erro}\n"
        f"Os dados anteriores no Neon foram preservados."
    )
    payload = (
        {"content": mensagem}
        if "discord.com" in ALERT_WEBHOOK_URL or "discordapp.com" in ALERT_WEBHOOK_URL
        else {"text": mensagem}
    )
    try:
        requests.post(ALERT_WEBHOOK_URL, json=payload, timeout=15).raise_for_status()
        logger.info("Alerta de falha enviado via webhook.")
    except Exception as exc_webhook:
        logger.warning(f"Não foi possível enviar alerta via webhook: {exc_webhook}")


def executar_pipeline(forcar: bool = False) -> None:
    logger.info("Iniciando pipeline EPTC (Bronze -> Silver -> Gold -> Modelagem)")
    etapa = "Extração (Bronze)"

    try:
        hashes_atuais = executar_extracao()

        if not forcar:
            hashes_anteriores = _obter_ultimos_hashes()
            if hashes_anteriores == hashes_atuais:
                logger.info(
                    "CSVs da EPTC idênticos à última execução concluída (SHA-256 igual). "
                    "Pulando carga, Gold e modelagem. Use --forcar para reprocessar."
                )
                return

        etapa = "Transformação (Silver)"
        executar_transformacao()

        etapa = "Carga PostgreSQL (Silver)"
        executar_carga()

        etapa = "Carga Clima Horário (Silver)"
        try:
            executar_carga_clima()
        except Exception as exc_clima:
            logger.warning(
                "Falha ao atualizar silver.dim_clima_horario via Open-Meteo (%s: %s). "
                "Prosseguindo com o histórico climático já armazenado no banco.",
                type(exc_clima).__name__,
                exc_clima,
            )

        etapa = "Construção da Camada Gold"
        build_gold()

        etapa = "Modelagem Empirical Bayes"
        executar_empirical_bayes()

        etapa = "Modelagem Regressão Logística"
        logger.info("Iniciando atualização de gold.fatores_risco_logit...")
        executar_fatores_risco_logit(
            janela_anos=None,
            registrar_historico=True,
        )

        # Só marca o hash como concluído depois que TODAS as etapas terminarem sem erro
        _registrar_sucesso_controle(hashes_atuais)
        logger.info("Pipeline concluído com sucesso.")
    except Exception as exc:
        logger.exception(f"Pipeline interrompido na etapa '{etapa}': {exc}")
        _enviar_alerta_falha(etapa, exc)
        raise


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    parser = argparse.ArgumentParser(description="Pipeline automatizado EPTC Porto Alegre")
    parser.add_argument(
        "--forcar",
        action="store_true",
        help="Reprocessa todas as etapas mesmo que os CSVs não tenham mudado.",
    )
    args = parser.parse_args()
    executar_pipeline(forcar=args.forcar)