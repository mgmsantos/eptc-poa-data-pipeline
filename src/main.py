from src.extract import executar_extracao
from src.transform import executar_transformacao
from src.load import executar_carga
from src.gold import build_gold

def executar_pipeline() -> None:
    print("Iniciando pipeline EPTC (Bronze -> Silver)")
    executar_extracao()
    executar_transformacao()
    executar_carga()
    build_gold()
    print("Pipeline concluído com sucesso")

if __name__ == "__main__":
    executar_pipeline()