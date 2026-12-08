import csv
import filecmp
import os
import shutil
import sys
from pathlib import Path

import psycopg2
from psycopg2.extras import execute_values

AQUI = Path(__file__).resolve().parent

sys.path.insert(0, str(AQUI / "back_end"))
from app import carregar_env_local  # noqa: E402

carregar_env_local()
PROJETO = AQUI.parent
AMOSTRA = PROJETO / "outputs" / "amostragem_piloto"
DESTINO_IMAGENS = AQUI / "front_end" / "public" / "imagens"


def main():
    with open(AMOSTRA / "manifest_imagens.csv", encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))

    DESTINO_IMAGENS.mkdir(parents=True, exist_ok=True)
    faltando = []
    copiadas = 0
    for l in linhas:
        origem = AMOSTRA / "imagens" / l["arquivo"]
        if not origem.exists():
            faltando.append(l["arquivo"])
            continue
        destino = DESTINO_IMAGENS / l["arquivo"]
        # copia se não existe ou se mudou (substituições mantêm o mesmo nome de arquivo)
        if not destino.exists() or not filecmp.cmp(origem, destino, shallow=False):
            shutil.copy2(origem, destino)
            copiadas += 1
    if faltando:
        raise SystemExit(f"Imagens do manifesto que não estão na pasta: {faltando}")
    no_manifesto = {l["arquivo"] for l in linhas}
    sobrando = [p for p in DESTINO_IMAGENS.glob("*.jpg") if p.name not in no_manifesto]
    for p in sobrando:  # pontos que saíram da amostra
        p.unlink()
    print(f"{copiadas} imagens novas ou alteradas copiadas; {len(sobrando)} removidas do site")

    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    with conn, conn.cursor() as cur:
        # cria as tabelas se ainda não existirem
        cur.execute((AQUI / "sql" / "schema_brasilia.sql").read_text(encoding="utf-8"))
        execute_values(
            cur,
            """INSERT INTO imagens (arquivo, zona, indice, lado, pano_id, data_captura)
               VALUES %s ON CONFLICT (arquivo) DO UPDATE
               SET pano_id = EXCLUDED.pano_id, data_captura = EXCLUDED.data_captura""",
            [(l["arquivo"], l["zona"], int(l["indice"]), l["lado"], l["pano_id"] or None, l["data_captura"])
             for l in linhas],
        )
        # pontos que saíram da amostra. Remove do sorteio (se ainda não tiverem votos)
        cur.execute(
            """DELETE FROM imagens i WHERE NOT (arquivo = ANY(%s))
               AND NOT EXISTS (SELECT 1 FROM votos v WHERE v.img_esq = i.id OR v.img_dir = i.id)
               RETURNING arquivo""",
            (sorted(no_manifesto),),
        )
        removidas = [r[0] for r in cur.fetchall()]
        if removidas:
            print(f"removidas do banco: {removidas}")
        cur.execute("SELECT count(*) FROM imagens WHERE NOT (arquivo = ANY(%s))", (sorted(no_manifesto),))
        if cur.fetchone()[0]:
            print("ATENÇÃO: há imagens fora da amostra que já têm votos e continuam no banco")
        cur.execute("SELECT zona, count(*) FROM imagens GROUP BY zona ORDER BY zona")
        for zona, n in cur.fetchall():
            print(f"{zona}: {n} imagens no banco")
    conn.close()
    print(f"{len(linhas)} imagens no manifesto, copiadas para {DESTINO_IMAGENS}")


if __name__ == "__main__":
    main()
