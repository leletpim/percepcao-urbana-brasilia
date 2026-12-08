import os

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.environ.get("GOOGLE_STREET_VIEW_API_KEY")
if not API_KEY:
    raise SystemExit("GOOGLE_STREET_VIEW_API_KEY nao encontrada no .env")

# Praca dos Tres Poderes, Brasilia -- so como ponto de teste conhecido
LAT, LON = -15.7995, -47.8644

resp = requests.get(
    "https://maps.googleapis.com/maps/api/streetview/metadata",
    params={"location": f"{LAT},{LON}", "key": API_KEY},
    timeout=10,
)
data = resp.json()

print("HTTP status:", resp.status_code)
print("API status:", data.get("status"))
if data.get("status") == "OK":
    print("Panorama encontrado. Data da captura:", data.get("date"))
    print("Coordenadas retornadas:", data.get("location"))
else:
    print("Resposta completa:", data)
