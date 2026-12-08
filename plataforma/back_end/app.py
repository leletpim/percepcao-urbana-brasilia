import os
import random
import uuid
from contextlib import contextmanager

import flask
import psycopg2
from flask import jsonify, request
from flask_cors import CORS

def carregar_env_local():
    """Localmente, lê DATABASE_URL de back_end/.env (ignorado pelo git), se a variável não tiver sido definida no terminal."""
    caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(caminho):
        with open(caminho, encoding="utf-8") as f:
            for linha in f:
                chave, _, valor = linha.strip().partition("=")
                if chave and valor and not chave.startswith("#"):
                    os.environ.setdefault(chave.strip(), valor.strip().strip('"'))


carregar_env_local()

def origens_permitidas():
    """Lê ORIGEM_FRONT tolerando pequenas diferenças de digitação: espaços, barra no fim e falta do https://."""
    valor = os.getenv("ORIGEM_FRONT", "").strip()
    if not valor:
        return "*"
    origens = []
    for o in valor.split(","):
        o = o.strip().rstrip("/")
        if o and not o.startswith(("http://", "https://")):
            o = "https://" + o
        if o:
            origens.append(o)
    return origens


app = flask.Flask(__name__)
CORS(app, resources={r"/*": {"origins": origens_permitidas()}})

# Precisa bater com as chaves de front_end/src/config.js
DIMENSOES = {
    "safer", "livelier", "wealthier", "more_beautiful", "more_boring", "more_depressing",
    "abrigo", "caminhabilidade",
}
ESCOLHAS = {"esquerda", "direita", "iguais", "nao_sei"}


@contextmanager
def cursor():
    """Uma conexão por requisição: no plano gratuito, o servidor e o banco "dormem" quando ficam parados, e uma conexão global cairia."""
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        with conn, conn.cursor() as cur:
            yield cur
    finally:
        conn.close()


def erro(mensagem):
    return jsonify({"erro": mensagem}), 400


@app.route("/saude")
def saude():
    return jsonify({"ok": True})


@app.route("/participante", methods=["POST"])
def participante():
    d = request.get_json(force=True)
    if not d.get("consentiu") or not d.get("maior_18"):
        return erro("participação exige consentimento e 18 anos ou mais")

    with cursor() as cur:
        cur.execute(
            """INSERT INTO participantes (user_id, consentiu, maior_18)
               VALUES (%s, %s, %s)
               ON CONFLICT (user_id) DO NOTHING""",
            (d["user_id"], True, True),
        )
    return jsonify({"ok": True})


# Quantas vezes cada imagem já apareceu em votos de uma dimensão (como esquerda ou direita).
CONTAGEM_POR_IMAGEM = """
    WITH usos AS (
        SELECT img_esq AS id FROM votos WHERE dimensao = %(dimensao)s
        UNION ALL
        SELECT img_dir FROM votos WHERE dimensao = %(dimensao)s
    )
    SELECT i.id, i.arquivo, i.zona, i.indice, count(u.id) AS n
    FROM imagens i LEFT JOIN usos u ON u.id = i.id
    GROUP BY i.id
"""


def uuid_ou_none(valor):
    try:
        return str(uuid.UUID(valor))
    except (TypeError, ValueError):
        return None


def sortear_par(cur, dimensao, user_id):
    """Sorteia o par: imagens menos vistas na dimensão, sem repetir par para a pessoa nem juntar os lados de um ponto, com o lado da tela sorteado."""
    params = {"dimensao": dimensao, "user_id": uuid_ou_none(user_id)}

    cur.execute(f"""{CONTAGEM_POR_IMAGEM} ORDER BY n, random() LIMIT 1""", params)
    a = cur.fetchone()

    params.update({"a": a[0], "zona": a[2], "indice": a[3]})
    cur.execute(
        f"""WITH c AS ({CONTAGEM_POR_IMAGEM})
            SELECT id, arquivo, zona, indice, n FROM c
            WHERE NOT (c.zona = %(zona)s AND c.indice = %(indice)s)
              AND NOT EXISTS (
                  SELECT 1 FROM votos v
                  WHERE v.user_id = %(user_id)s
                    AND ((v.img_esq = %(a)s AND v.img_dir = c.id) OR (v.img_dir = %(a)s AND v.img_esq = c.id))
              )
            ORDER BY n, random() LIMIT 1""",
        params,
    )
    b = cur.fetchone()

    par = [{"id": a[0], "arquivo": a[1]}, {"id": b[0], "arquivo": b[1]}]
    random.shuffle(par)
    return par


@app.route("/par")
def par():
    dimensao = request.args.get("dimensao")
    if dimensao not in DIMENSOES:
        return erro("dimensão inválida")
    with cursor() as cur:
        return jsonify(sortear_par(cur, dimensao, request.args.get("user_id")))


@app.route("/voto", methods=["POST"])
def voto():
    d = request.get_json(force=True)
    if d.get("dimensao") not in DIMENSOES:
        return erro("dimensão inválida")
    if d.get("escolha") not in ESCOLHAS:
        return erro("escolha inválida")
    with cursor() as cur:
        cur.execute(
            """INSERT INTO votos (user_id, img_esq, img_dir, dimensao, escolha)
               VALUES (%s, %s, %s, %s, %s)""",
            (d["user_id"], d["img_esq"], d["img_dir"], d["dimensao"], d["escolha"]),
        )
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=True)
