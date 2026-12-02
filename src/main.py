from src.extract import executar_extracao
from src.transform import executar_transformacao
from src.load import executar_carga
from src.gold import build_gold
from src.model_empirical_bayes import executar_empirical_bayes


def executar_pipeline() -> None:
    print("Iniciando pipeline EPTC (Bronze -> Silver -> Gold -> Modelagem)")
    executar_extracao()
    executar_transformacao()
    executar_carga()
    build_gold()
    executar_empirical_bayes()
    print("Pipeline concluído com sucesso")


if __name__ == "__main__":
    executar_pipeline()