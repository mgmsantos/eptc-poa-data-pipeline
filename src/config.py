from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
BRONZE_DIR = BASE_DIR / "data" / "bronze"
BRONZE_HISTORY_DIR = BRONZE_DIR / "historico"
SILVER_DIR = BASE_DIR / "data" / "silver"

# URLs API (Dados Abertos EPTC - Porto Alegre)
URL_ACIDENTES = (
    "https://dadosabertos.poa.br/dataset/d6cfbe48-ee1f-450f-87f5-9426f6a09328/"
    "resource/b56f8123-716a-4893-9348-23945f1ea1b9/download/cat_acidentes.csv"
)
URL_VITIMAS = (
    "https://dadosabertos.poa.br/dataset/ddc7c320-d52a-469f-831a-921b30feb48c/"
    "resource/a46aaaca-8cc1-4082-aa78-ce9f859e2df5/download/cat_vitimas.csv"
)

DATABASE_URL = os.getenv("DATABASE_URL")

# Opcional: URL de webhook do Discord ou Slack para alertas de falha na orquestração
ALERT_WEBHOOK_URL = os.getenv("ALERT_WEBHOOK_URL")

# Feriados API (feriadosapi.com) - Porto Alegre (IBGE 4314902)
FERIADOS_API_URL = "https://feriadosapi.com/api/v1/feriados/cidade/{ibge}"
IBGE_PORTO_ALEGRE = "4314902"
FERIADOS_ANOS_PADRAO = tuple(range(2021, 2027))
FERIADOS_API_TOKEN = os.getenv("FERIADOS_API_TOKEN")

# Open-Meteo Archive API (ECMWF IFS ~9 km nativo desde 2017) - Grade espacial de Porto Alegre
OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
CLIMA_MODELO = "ecmwf_ifs"
CLIMA_CELL_SELECTION = "nearest"
CLIMA_TIMEZONE = "America/Sao_Paulo"
CLIMA_DATA_INICIO_PADRAO = "2021-01-01"
CLIMA_ATRASO_DIAS = 3
CLIMA_OVERLAP_DIAS = 7

# 5 pontos de referência cobrindo as 4 regiões da EPTC + Extremo Sul em células distintas (~9 km)
PONTOS_CLIMA_POA = (
    {
        "ponto_id": "centro",
        "nome": "Centro",
        "regiao_fallback": "Centro",
        "lat_ref": -30.03,
        "lon_ref": -51.20,
    },
    {
        "ponto_id": "norte",
        "nome": "Zona Norte",
        "regiao_fallback": "Norte",
        "lat_ref": -30.00,
        "lon_ref": -51.12,
    },
    {
        "ponto_id": "leste",
        "nome": "Zona Leste",
        "regiao_fallback": "Leste",
        "lat_ref": -30.08,
        "lon_ref": -51.10,
    },
    {
        "ponto_id": "sul",
        "nome": "Zona Sul",
        "regiao_fallback": "Sul",
        "lat_ref": -30.11,
        "lon_ref": -51.20,
    },
    {
        "ponto_id": "extremo_sul",
        "nome": "Extremo Sul",
        "regiao_fallback": None,
        "lat_ref": -30.20,
        "lon_ref": -51.12,
    },
)
