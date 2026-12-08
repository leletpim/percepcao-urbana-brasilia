import json
import time
from pathlib import Path

import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "handoff-brasilia-pesquisa-academica/1.0"
PAUSA_ENTRE_CONSULTAS = 1.2  # segundos -- respeita o limite de uso do Nominatim

SERIES = [100, 200, 300]
NUMEROS = range(2, 17)  # gera 102..116
ALAS = ["SQS", "SQN"]

OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "superquadras_geocodificadas.json"


def geocodificar(query: str):
    resp = requests.get(
        NOMINATIM_URL,
        params={"q": query, "format": "json", "limit": 1},
        headers={"User-Agent": USER_AGENT},
        timeout=10,
    )
    dados = resp.json()
    return dados[0] if dados else None


def main():
    resultados = {}
    descartados = []

    for ala in ALAS:
        for serie in SERIES:
            for n in NUMEROS:
                numero = serie + n
                nome = f"{ala}{numero}"
                query = f"{ala} {numero}, Brasilia"

                r = geocodificar(query)
                time.sleep(PAUSA_ENTRE_CONSULTAS)

                if r is None:
                    print(f"[{nome}] sem resultado -- provavelmente essa quadra nao existe")
                    continue

                tipo = r.get("type", "")
                if tipo != "neighbourhood":
                    print(f"[{nome}] descartado (tipo='{tipo}', esperado 'neighbourhood'): "
                          f"{r.get('display_name', '')[:70]}")
                    descartados.append(nome)
                    continue

                lat, lon = float(r["lat"]), float(r["lon"])
                resultados[nome] = [round(lat, 6), round(lon, 6)]
                print(f"[{nome}] OK ({lat:.4f}, {lon:.4f})")

    print(f"\nTotal confirmado: {len(resultados)} quadras")
    print(f"Descartadas (tipo inesperado, conferir manualmente se quiser): {descartados}")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)
    print(f"\nSalvo em: {OUT_PATH}")


if __name__ == "__main__":
    main()
