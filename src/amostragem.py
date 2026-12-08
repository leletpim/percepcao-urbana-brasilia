import csv
import os
import random
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.environ.get("GOOGLE_STREET_VIEW_API_KEY")
if not API_KEY:
    raise SystemExit("GOOGLE_STREET_VIEW_API_KEY nao encontrada no .env")

METADATA_URL = "https://maps.googleapis.com/maps/api/streetview/metadata"
IMAGE_URL = "https://maps.googleapis.com/maps/api/streetview"

SIZE = "640x640"
FOV = 90
PITCH = 0
N_POR_ZONA = 150
MAX_TENTATIVAS_POR_ZONA = N_POR_ZONA * 10  # limite contra loop infinito; 30-45% dos candidatos sao rejeitados

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs" / "amostragem_piloto"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

random.seed(42)  # reprodutibilidade -- mesma amostra a cada execucao com cache limpo

# --- Zona 1: Eixo Monumental -------------------------------------------
TRES_PODERES = (-15.8012, -47.8613)
TORRE_TV = (-15.7907, -47.8930)
EIXO_S1_CAMINHO = [
    (-15.80089, -47.86375), (-15.79958, -47.86785), (-15.79866, -47.87079),
    (-15.79798, -47.87296), (-15.79712, -47.87574), (-15.79556, -47.88061),
    (-15.79461, -47.88418), (-15.79376, -47.88723), (-15.79278, -47.89105),
    (-15.79214, -47.89340),
]
EIXO_N1_CAMINHO = [
    (-15.79933, -47.86190), (-15.79787, -47.86659), (-15.79698, -47.86944),
    (-15.79613, -47.87215), (-15.79532, -47.87471), (-15.79433, -47.87787),
    (-15.79349, -47.88051), (-15.79279, -47.88254), (-15.79187, -47.88501),
    (-15.79094, -47.88754), (-15.78998, -47.89010), (-15.78924, -47.89213),
]

# --- Zona 2: Escala gregaria (bboxes confirmados individualmente) ------
SETORES_GREGARIA = {
    "SBS": (-15.810, -15.790, -47.893, -47.873),
    "SBN": (-15.7902, -15.7867, -47.8801, -47.8741),
    "SCS": (-15.800, -15.794, -47.894, -47.885),
    "SCN": (-15.790, -15.786, -47.892, -47.882),
    "SHS": (-15.797, -15.792, -47.895, -47.886),
    "SHN": (-15.791, -15.788, -47.892, -47.884),
    "SDS": (-15.7967, -15.7954, -47.8856, -47.8851),
    "SDN": (-15.799, -15.795, -47.888, -47.883),  # assumido por simetria (nao confirmado no OSM)
}

# --- Zona 3: Interior de superquadra (SQS/SQN 100-300, geocodificados) -
import json

with open(Path(__file__).resolve().parent.parent / "outputs" / "superquadras_geocodificadas.json", encoding="utf-8") as f:
    SUPERQUADRAS = {nome: tuple(coord) for nome, coord in json.load(f).items()}


# --- Zona 4: W3 --------------------------------------------------------
# Caminho real da W3 no OSM; W3 Sul ordenada do centro para o extremo sul:
W3_SUL_CAMINHO = [
    (-15.8044, -47.8970),  # altura da SQS 304
    (-15.8056, -47.8992),  # altura da SQS 304 (segmento vizinho)
    (-15.8115, -47.9051),  # altura da SQS 308
    (-15.8127, -47.9067),  # altura da SQS 108
    (-15.8275, -47.9273),  # altura da SQS 316
    (-15.8311, -47.9302),  # altura da SQS 316 (segmento vizinho)
]
# W3 Norte ordenado do centro da cidade (sul) para o extremo norte:
W3_NORTE_CAMINHO = [
    (-15.7764, -47.8882),  # altura da SQN 304
    (-15.7637, -47.8909),  # altura da SQN 308
    (-15.7375, -47.8993),  # altura da SQN 316
]


def interpolar(p1, p2, n):
    return [
        (p1[0] + (p2[0] - p1[0]) * i / (n - 1), p1[1] + (p2[1] - p1[1]) * i / (n - 1))
        for i in range(n)
    ]


def jitter_bbox(bbox):
    lat_min, lat_max, lon_min, lon_max = bbox
    return (random.uniform(lat_min, lat_max), random.uniform(lon_min, lon_max))


def ponto_ao_longo_do_caminho(pontos_ancora, t):
    """Interpola um ponto (lat, lon, heading) ao longo de um caminho definido por varios pontos-ancora reais, em t in [0,1] proporcional ao comprimento acumulado do caminho (nao por indice de segmento -- assim trechos maiores recebem mais pontos que trechos curtos)."""
    import math

    comprimentos = []
    dist_total = 0.0
    for i in range(len(pontos_ancora) - 1):
        p1, p2 = pontos_ancora[i], pontos_ancora[i + 1]
        d = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        comprimentos.append(d)
        dist_total += d

    alvo = t * dist_total
    acumulado = 0.0
    for i, d in enumerate(comprimentos):
        if acumulado + d >= alvo or i == len(comprimentos) - 1:
            t_local = (alvo - acumulado) / d if d > 0 else 0.0
            p1, p2 = pontos_ancora[i], pontos_ancora[i + 1]
            lat = p1[0] + (p2[0] - p1[0]) * t_local
            lon = p1[1] + (p2[1] - p1[1]) * t_local
            heading = round((90 + math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))) % 360)
            return lat, lon, heading
        acumulado += d

    lat, lon = pontos_ancora[-1]
    return lat, lon, 0



def amostrar_trecho(pontos_ancora, zona, n_segmentos, indice_base, segmentos=None, evitar=None, panos_usados=None,
                    alargar_segmento=1.0):
    """Amostra n_segmentos pontos estratificados ao longo de um caminho real (pontos_ancora), com jitter pequeno (~15m) para nao repetir sempre o mesmo ponto sem sair da via."""
    tentativas_por_segmento = MAX_TENTATIVAS_POR_ZONA // n_segmentos
    jitter_local_graus = 0.00015  # ~15m -- fica em cima da via, so' varia levemente
    raio_evitar_graus = 0.0004

    segmentos_a_rodar = (
        [s - indice_base for s in segmentos if indice_base <= s < indice_base + n_segmentos]
        if segmentos is not None
        else range(n_segmentos)
    )
    evitar = evitar or {}
    panos_usados = panos_usados if panos_usados is not None else set()

    aceitos = []
    for seg in segmentos_a_rodar:
        indice = indice_base + seg
        reserva_usuario = None
        aceito_oficial = False
        pt_evitar = evitar.get(indice)

        for _ in range(tentativas_por_segmento):
            t = (seg + 0.5 + (random.random() - 0.5) * alargar_segmento) / n_segmentos
            t = min(max(t, 0.0), 1.0)  # nao sair das pontas do caminho
            lat, lon, heading = ponto_ao_longo_do_caminho(pontos_ancora, t)
            lat += random.uniform(-jitter_local_graus, jitter_local_graus)
            lon += random.uniform(-jitter_local_graus, jitter_local_graus)

            if pt_evitar and abs(lat - pt_evitar[0]) < raio_evitar_graus and abs(lon - pt_evitar[1]) < raio_evitar_graus:
                continue

            meta = checar_metadata(lat, lon, heading)
            if meta.get("status") != "OK":
                continue
            if meta.get("pano_id") in panos_usados:
                continue

            copyright_ = meta.get("copyright", "")
            eh_usuario = "google" not in copyright_.lower()
            candidato = {
                "zona": zona,
                "indice": indice,
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "heading": heading,
                "data_captura": meta.get("date", ""),
                "copyright": copyright_,
                "foto_usuario": eh_usuario,
                "pano_id": meta.get("pano_id"),
            }

            if not eh_usuario:
                aceitos.append(candidato)
                panos_usados.add(candidato["pano_id"])
                aceito_oficial = True
                print(f"[{zona}] indice {indice}: oficial ({lat:.4f},{lon:.4f})")
                break
            elif reserva_usuario is None:
                reserva_usuario = candidato

        if not aceito_oficial:
            if reserva_usuario is not None:
                print(f"[{zona}] indice {indice}: SEM oficial -- usando foto de usuario "
                      f"como reserva ({reserva_usuario['copyright']})")
                aceitos.append(reserva_usuario)
                panos_usados.add(reserva_usuario["pano_id"])
            else:
                print(f"[{zona}] indice {indice}: NENHUM candidato encontrado")

    return aceitos

def amostrar_eixo_vias(segmentos=None, evitar=None, panos_usados=None, alargar_segmento=1.0):
    n = N_POR_ZONA // 2
    panos = set(panos_usados or ())
    return (amostrar_trecho(EIXO_S1_CAMINHO, "eixo_monumental", n, 1, segmentos, evitar, panos_usados=panos,
                            alargar_segmento=alargar_segmento)
            + amostrar_trecho(EIXO_N1_CAMINHO, "eixo_monumental", n, n + 1, segmentos, evitar, panos_usados=panos,
                              alargar_segmento=alargar_segmento))

def amostrar_w3(segmentos=None, evitar=None, panos_usados=None, alargar_segmento=1.0):
    """Amostrador dedicado da W3: metade dos pontos (1-10) ao longo do caminho real de W3 Sul, metade (11-20) ao longo de W3 Norte."""
    n_cada_lado = N_POR_ZONA // 2
    panos = set(panos_usados or ())

    aceitos = []
    aceitos += amostrar_trecho(W3_SUL_CAMINHO, "w3", n_cada_lado, indice_base=1,
                                segmentos=segmentos, evitar=evitar, panos_usados=panos,
                                alargar_segmento=alargar_segmento)
    aceitos += amostrar_trecho(W3_NORTE_CAMINHO, "w3", n_cada_lado, indice_base=n_cada_lado + 1,
                                segmentos=segmentos, evitar=evitar, panos_usados=panos,
                                alargar_segmento=alargar_segmento)
    return aceitos


def gerar_candidatos_gregaria():
    setores = list(SETORES_GREGARIA.keys())
    i = 0
    while True:  # gera sob demanda -- o loop de aceite para em N_POR_ZONA ou MAX_TENTATIVAS
        setor = setores[i % len(setores)]
        lat, lon = jitter_bbox(SETORES_GREGARIA[setor])
        yield lat, lon, random.choice([0, 45, 90, 135])
        i += 1


QUADRAS_LISTA = list(SUPERQUADRAS.items())  # 89 quadras, cicladas para chegar em N_POR_ZONA pontos


def substituir_gregaria(segmentos, evitar, panos_usados=None, tentativas=40, alargar_segmento=1.0):
    """Substituicao de pontos da escala gregaria (a amostragem original usa o gerador generico, que nao trabalha por indice)."""
    panos_usados = panos_usados if panos_usados is not None else set()
    jitter_evitar = 0.0004
    aceitos = []
    for indice in segmentos:
        lat0, lon0 = evitar[indice]
        contem = [s for s, (la1, la2, lo1, lo2) in SETORES_GREGARIA.items() if la1 <= lat0 <= la2 and lo1 <= lon0 <= lo2]
        setor = min(contem, key=lambda s: (SETORES_GREGARIA[s][1] - SETORES_GREGARIA[s][0])
                    * (SETORES_GREGARIA[s][3] - SETORES_GREGARIA[s][2])) if contem else random.choice(list(SETORES_GREGARIA))
        outros = [s for s in SETORES_GREGARIA if s != setor] if alargar_segmento > 1 else []
        sorteios = [setor] * tentativas + [random.choice(outros) for _ in range(tentativas)] if outros else [setor] * tentativas
        for setor_da_vez in sorteios:
            lat, lon = jitter_bbox(SETORES_GREGARIA[setor_da_vez])
            if abs(lat - lat0) < jitter_evitar and abs(lon - lon0) < jitter_evitar:
                continue
            heading = random.choice([0, 45, 90, 135])
            meta = checar_metadata(lat, lon, heading)
            if meta.get("status") != "OK" or meta.get("pano_id") in panos_usados:
                continue
            copyright_ = meta.get("copyright", "")
            if "google" not in copyright_.lower():
                continue
            panos_usados.add(meta.get("pano_id"))
            aceitos.append({
                "zona": "escala_gregaria", "indice": indice, "lat": round(lat, 6), "lon": round(lon, 6),
                "heading": heading, "data_captura": meta.get("date", ""), "copyright": copyright_,
                "foto_usuario": False, "pano_id": meta.get("pano_id"),
            })
            print(f"[escala_gregaria] indice {indice} ({setor_da_vez}): oficial ({lat:.4f},{lon:.4f})")
            break
        else:
            print(f"[escala_gregaria] indice {indice} ({setor}): NENHUM candidato encontrado")
    return aceitos


def amostrar_superquadra(segmentos=None, evitar=None, panos_usados=None):
    """Amostrador dedicado."""
    jitter_local_graus = 0.0008  # ~90m
    tentativas = 10
    raio_evitar_graus = 0.0004
    evitar = evitar or {}
    panos_usados = panos_usados if panos_usados is not None else set()

    indices_a_rodar = segmentos if segmentos is not None else list(range(1, N_POR_ZONA + 1))

    aceitos = []
    for indice in indices_a_rodar:
        nome, (lat0, lon0) = QUADRAS_LISTA[(indice - 1) % len(QUADRAS_LISTA)]
        pt_evitar = evitar.get(indice)
        aceito_oficial = False
        reserva_usuario = None

        for _ in range(tentativas):
            lat = lat0 + random.uniform(-jitter_local_graus, jitter_local_graus)
            lon = lon0 + random.uniform(-jitter_local_graus, jitter_local_graus)

            if pt_evitar and abs(lat - pt_evitar[0]) < raio_evitar_graus and abs(lon - pt_evitar[1]) < raio_evitar_graus:
                continue

            heading = random.choice([0, 90, 180, 270])
            meta = checar_metadata(lat, lon, heading)
            if meta.get("status") != "OK" or meta.get("pano_id") in panos_usados:
                continue

            copyright_ = meta.get("copyright", "")
            eh_usuario = "google" not in copyright_.lower()
            candidato = {
                "zona": "interior_superquadra",
                "indice": indice,
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "heading": heading,
                "data_captura": meta.get("date", ""),
                "copyright": copyright_,
                "foto_usuario": eh_usuario,
                "pano_id": meta.get("pano_id"),
            }
            if not eh_usuario:
                aceitos.append(candidato)
                panos_usados.add(candidato["pano_id"])
                aceito_oficial = True
                print(f"[interior_superquadra] indice {indice} ({nome}): oficial ({lat:.4f},{lon:.4f})")
                break
            elif reserva_usuario is None:
                reserva_usuario = candidato

        if aceito_oficial:
            continue  # ja' resolvido, proximo indice

        # fallback 1: tenta uma quadra "distante" na lista (jitter proprio dela)
        indice_vizinho = (indice - 1 + len(QUADRAS_LISTA) // 2) % len(QUADRAS_LISTA)
        nome_r, (lat_r0, lon_r0) = QUADRAS_LISTA[indice_vizinho]
        lat_r = lat_r0 + random.uniform(-jitter_local_graus, jitter_local_graus)
        lon_r = lon_r0 + random.uniform(-jitter_local_graus, jitter_local_graus)
        heading = random.choice([0, 90, 180, 270])
        meta = checar_metadata(lat_r, lon_r, heading)
        if (meta.get("status") == "OK" and "google" in meta.get("copyright", "").lower()
                and meta.get("pano_id") not in panos_usados):
            print(f"[interior_superquadra] indice {indice} ({nome}): sem opcao oficial na quadra -- "
                  f"trocando para {nome_r}")
            panos_usados.add(meta.get("pano_id"))
            aceitos.append({
                "zona": "interior_superquadra", "indice": indice,
                "lat": round(lat_r, 6), "lon": round(lon_r, 6), "heading": heading,
                "data_captura": meta.get("date", ""), "copyright": meta.get("copyright", ""),
                "foto_usuario": False, "pano_id": meta.get("pano_id"),
            })
            continue  # resolvido via quadra vizinha, proximo indice

        # fallback 2: nenhuma opcao oficial (nem na quadra nem na vizinha) -- usa reserva de usuario, se houver
        if reserva_usuario is not None:
            print(f"[interior_superquadra] indice {indice} ({nome}): SEM oficial -- "
                  f"usando foto de usuario como reserva ({reserva_usuario['copyright']})")
            aceitos.append(reserva_usuario)
        else:
            print(f"[interior_superquadra] indice {indice} ({nome}): NENHUM candidato encontrado")

    return aceitos


GERADORES = {
    "escala_gregaria": gerar_candidatos_gregaria,
}

# Eixo e W3 tem amostrador proprio (caminho real + estratificacao).
SAMPLERS_ESPECIAIS = {
    "eixo_monumental": amostrar_eixo_vias,
    "w3": amostrar_w3,
    "interior_superquadra": amostrar_superquadra,
}

TODAS_AS_ZONAS = list(SAMPLERS_ESPECIAIS.keys()) + list(GERADORES.keys())

# Usado so' por substituir_pontos: a gregaria tem uma funcao propria de substituicao.
SUBSTITUIDORES = {**SAMPLERS_ESPECIAIS, "escala_gregaria": substituir_gregaria}


def checar_metadata(lat, lon, heading):
    resp = requests.get(
        METADATA_URL, params={"location": f"{lat},{lon}", "heading": heading, "key": API_KEY}, timeout=10
    )
    return resp.json()


def baixar_imagem(lat, lon, heading, destino: Path):
    resp = requests.get(
        IMAGE_URL,
        params={"location": f"{lat},{lon}", "size": SIZE, "fov": FOV, "pitch": PITCH, "heading": heading, "key": API_KEY},
        timeout=15,
    )
    resp.raise_for_status()
    destino.write_bytes(resp.content)


def amostrar_zona(zona, gerador_fn):
    aceitos = []
    tentativas = 0
    for lat, lon, heading in gerador_fn():
        if len(aceitos) >= N_POR_ZONA or tentativas >= MAX_TENTATIVAS_POR_ZONA:
            break
        tentativas += 1

        meta = checar_metadata(lat, lon, heading)
        if meta.get("status") != "OK":
            print(f"[{zona}] sem cobertura em ({lat:.4f},{lon:.4f}) -- descartado")
            continue

        copyright_ = meta.get("copyright", "")
        eh_usuario = "google" not in copyright_.lower()
        if eh_usuario:
            print(f"[{zona}] foto de usuario em ({lat:.4f},{lon:.4f}) ({copyright_}) -- descartado")
            continue

        aceitos.append(
            {
                "zona": zona,
                "indice": len(aceitos) + 1,
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "heading": heading,
                "data_captura": meta.get("date", ""),
                "copyright": copyright_,
                "foto_usuario": eh_usuario,
            }
        )
        print(f"[{zona}] {len(aceitos)}/{N_POR_ZONA} aceito ({lat:.4f},{lon:.4f}) copyright={copyright_}")

    if len(aceitos) < N_POR_ZONA:
        print(f"[{zona}] ATENCAO: só {len(aceitos)}/{N_POR_ZONA} pontos encontrados com cobertura.")
    return aceitos


def substituir_pontos(zona, indices, **kwargs):
    """Reamostra so' os indices dados dentro de uma zona, evitando repetir o mesmo panorama que ja foi descartado na revisao manual."""
    manifest_path = OUTPUT_DIR / "manifest_amostragem.csv"
    with open(manifest_path, encoding="utf-8") as f:
        pontos = list(csv.DictReader(f))

    evitar = {
        int(p["indice"]): (float(p["lat"]), float(p["lon"]))
        for p in pontos
        if p["zona"] == zona and int(p["indice"]) in indices
    }

    # Bloqueia os panoramas ja usados na zona, inclusive os descartados.
    panos_usados = set()
    for p in pontos:
        if p["zona"] != zona:
            continue
        pano = p.get("pano_id") or checar_metadata(float(p["lat"]), float(p["lon"]), int(p["heading"])).get("pano_id")
        if pano:
            panos_usados.add(pano)
    kwargs["panos_usados"] = panos_usados

    novos = SUBSTITUIDORES[zona](segmentos=indices, evitar=evitar, **kwargs)
    novos_por_indice = {n["indice"]: n for n in novos}

    pontos_atualizados = []
    indices_substituidos = set()
    for p in pontos:
        if p["zona"] == zona and int(p["indice"]) in novos_por_indice:
            pontos_atualizados.append(novos_por_indice[int(p["indice"])])
            indices_substituidos.add(int(p["indice"]))
        else:
            pontos_atualizados.append(p)

    # indices que nao existiam no manifesto (ex: "NENHUM candidato encontrado"
    # na execucao original) precisam ser adicionados, nao so substituidos
    for idx, novo in novos_por_indice.items():
        if idx not in indices_substituidos:
            pontos_atualizados.append(novo)

    with open(manifest_path, "w", newline="", encoding="utf-8") as f:
        campos = ["zona", "indice", "lat", "lon", "heading", "data_captura", "copyright", "foto_usuario", "pano_id"]
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(pontos_atualizados)

    print(f"\nSubstituidos {len(novos)}/{len(indices)} pontos em '{zona}': {sorted(novos_por_indice.keys())}")
    faltando = set(indices) - set(novos_por_indice.keys())
    if faltando:
        print(f"ATENCAO: nao foi possivel substituir os indices {sorted(faltando)}")
    print(f"Manifesto atualizado: {manifest_path}")


def main():
    import sys

    if len(sys.argv) >= 4 and sys.argv[1] == "substituir":
        zona = sys.argv[2]
        indices = [int(i) for i in sys.argv[3].split(",")]
        kwargs = {}
        if len(sys.argv) >= 5:
            kwargs["alargar_segmento"] = float(sys.argv[4])
        substituir_pontos(zona, indices, **kwargs)
        return

    manifest_path = OUTPUT_DIR / "manifest_amostragem.csv"
    zonas_pedidas = sys.argv[1:] or TODAS_AS_ZONAS

    # preserva pontos de zonas ja aceitas e nao pedidas nesta execucao
    pontos_existentes = []
    if manifest_path.exists():
        with open(manifest_path, encoding="utf-8") as f:
            pontos_existentes = list(csv.DictReader(f))
    pontos_preservados = [p for p in pontos_existentes if p["zona"] not in zonas_pedidas]

    novos_pontos = []
    for zona in zonas_pedidas:
        if zona in SAMPLERS_ESPECIAIS:
            novos_pontos.extend(SAMPLERS_ESPECIAIS[zona]())
        else:
            novos_pontos.extend(amostrar_zona(zona, GERADORES[zona]))

    todos_os_pontos = pontos_preservados + novos_pontos

    with open(manifest_path, "w", newline="", encoding="utf-8") as f:
        campos = ["zona", "indice", "lat", "lon", "heading", "data_captura", "copyright", "foto_usuario", "pano_id"]
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(todos_os_pontos)

    print(f"\nZonas recalculadas nesta execucao: {zonas_pedidas}")
    print(f"Total de pontos no manifesto: {len(todos_os_pontos)}")
    print(f"Manifesto salvo em: {manifest_path}")


if __name__ == "__main__":
    main()
