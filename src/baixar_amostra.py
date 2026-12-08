import csv
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.environ.get("GOOGLE_STREET_VIEW_API_KEY")
if not API_KEY:
    raise SystemExit("GOOGLE_STREET_VIEW_API_KEY nao encontrada no .env")

IMAGE_URL = "https://maps.googleapis.com/maps/api/streetview"
SIZE = "640x640"
FOV = 90
PITCH = 0

BASE_DIR = Path(__file__).resolve().parent.parent
MANIFEST_IN = BASE_DIR / "outputs" / "amostragem_piloto" / "manifest_amostragem.csv"
IMG_DIR = BASE_DIR / "outputs" / "amostragem_piloto" / "imagens"
MANIFEST_OUT = BASE_DIR / "outputs" / "amostragem_piloto" / "manifest_imagens.csv"
IMG_DIR.mkdir(parents=True, exist_ok=True)


def baixar_imagem(lat, lon, heading, destino: Path, tentativas=4):
    """Tenta ate 4x com espera crescente -- erros transitorios (500 do Google, reset de conexao) sao esperados numa sequencia de ~1200 requisicoes e nao devem derrubar a execucao inteira."""
    for tentativa in range(1, tentativas + 1):
        try:
            resp = requests.get(
                IMAGE_URL,
                params={"location": f"{lat},{lon}", "size": SIZE, "fov": FOV, "pitch": PITCH, "heading": heading, "key": API_KEY},
                timeout=15,
            )
            resp.raise_for_status()
            destino.write_bytes(resp.content)
            return True
        except requests.exceptions.RequestException as e:
            print(f"  [ERRO tentativa {tentativa}/{tentativas}] {destino.name}: {e}")
            if tentativa < tentativas:
                time.sleep(3 * tentativa)
    return False


def main():
    with open(MANIFEST_IN, encoding="utf-8") as f:
        pontos = list(csv.DictReader(f))

    linhas_saida = []
    falhas = []
    for p in pontos:
        zona = p["zona"]
        indice = int(p["indice"])
        lat, lon = float(p["lat"]), float(p["lon"])
        heading_a = int(p["heading"])
        heading_b = (heading_a + 180) % 360

        for lado, heading in [("A", heading_a), ("B", heading_b)]:
            nome_arquivo = f"{zona}_{indice:02d}_{lado}.jpg"
            destino = IMG_DIR / nome_arquivo

            if destino.exists():
                print(f"[JA EXISTE] {nome_arquivo}")
            elif baixar_imagem(lat, lon, heading, destino):
                print(f"[OK] {nome_arquivo}")
            else:
                print(f"[FALHOU] {nome_arquivo} -- pulado apos todas as tentativas")
                falhas.append(nome_arquivo)
                continue  # nao inclui no manifesto final -- arquivo nao existe

            linhas_saida.append({
                **p,
                "lado": lado,
                "heading_usado": heading,
                "arquivo": nome_arquivo,
            })

    with open(MANIFEST_OUT, "w", newline="", encoding="utf-8") as f:
        campos = list(linhas_saida[0].keys())
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(linhas_saida)

    print(f"\nTotal de imagens: {len(linhas_saida)}")
    print(f"Imagens em: {IMG_DIR}")
    print(f"Manifesto final: {MANIFEST_OUT}")
    if falhas:
        print(f"\nATENCAO: {len(falhas)} imagem(ns) falharam mesmo com retry -- rode o script de novo para tentar so essas: {falhas}")


if __name__ == "__main__":
    main()
