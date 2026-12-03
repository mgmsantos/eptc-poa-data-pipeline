import logging

from src.extract import executar_extracao
from src.fatores_risco_logit import executar_fatores_risco_logit
from src.gold import build_gold
from src.load import executar_carga
from src.model_empirical_bayes import executar_empirical_bayes
from src.transform import executar_transformacao

logger = logging.getLogger(__name__)


def executar_pipeline() -> None:
    logger.info("Iniciando pipeline EPTC (Bronze -> Silver -> Gold -> Modelagem)")
    executar_extracao()
    executar_transformacao()
    executar_carga()
    build_gold()
    executar_empirical_bayes()

    logger.info("Iniciando atualização de gold.fatores_risco_logit...")
    executar_fatores_risco_logit(
        janela_anos=None,
        registrar_historico=True,
    )

    logger.info("Pipeline concluído com sucesso.")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    executar_pipeline()