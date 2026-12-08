from pathlib import Path

import contextily as cx
import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
MANIFEST = BASE / "outputs" / "amostragem_piloto" / "manifest_amostragem.csv"
OUT = BASE / "outputs" / "amostragem_piloto" / "mapa_zonas.png"

CORES = {
    "eixo_monumental": "#a8461f",
    "escala_gregaria": "#2c6e8e",
    "interior_superquadra": "#3d6b3d",
    "w3": "#8a6d1f",
}
NOMES = {
    "eixo_monumental": "Eixo Monumental",
    "escala_gregaria": "Escala gregária",
    "interior_superquadra": "Interior de superquadra",
    "w3": "W3",
}


def main():
    df = pd.read_csv(MANIFEST)
    gdf = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lon, df.lat), crs="EPSG:4326")
    gdf = gdf.to_crs(epsg=3857)  # projecao web mercator, exigida pelo contextily

    fig, ax = plt.subplots(figsize=(9, 9))
    for zona, cor in CORES.items():
        sub = gdf[gdf["zona"] == zona]
        sub.plot(ax=ax, color=cor, markersize=45, edgecolor="white", linewidth=0.6,
                  label=NOMES[zona], zorder=3)

    cx.add_basemap(ax, source=cx.providers.Esri.WorldGrayCanvas, zoom=14)
    ax.set_axis_off()
    ax.legend(loc="lower left", frameon=True, fontsize=11, title="Zona morfológica")
    ax.set_title("Amostragem piloto — 80 pontos, 4 zonas morfológicas do Plano Piloto",
                  fontsize=13, pad=12)

    fig.tight_layout()
    fig.savefig(OUT, dpi=200, bbox_inches="tight")
    print(f"Mapa salvo em: {OUT}")


if __name__ == "__main__":
    main()
