-- Uma linha por imagem (599 pontos x 2 lados).
CREATE TABLE IF NOT EXISTS imagens (
    id           SERIAL PRIMARY KEY,
    arquivo      TEXT UNIQUE NOT NULL,   -- ex.: eixo_monumental_02_A.jpg
    zona         TEXT NOT NULL,          -- eixo_monumental | escala_gregaria | interior_superquadra | w3
    indice       INTEGER NOT NULL,       -- número do ponto dentro da zona
    lado         CHAR(1) NOT NULL,       -- A ou B
    pano_id      TEXT,
    data_captura TEXT
);

-- Uma linha por participante. Não guarda nome, e-mail nem IP.
CREATE TABLE IF NOT EXISTS participantes (
    user_id   UUID PRIMARY KEY,   -- gerado no navegador
    criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    consentiu BOOLEAN NOT NULL,
    maior_18  BOOLEAN NOT NULL
);

-- Uma linha por comparação respondida.
CREATE TABLE IF NOT EXISTS votos (
    id        SERIAL PRIMARY KEY,
    user_id   UUID NOT NULL REFERENCES participantes (user_id),
    img_esq   INTEGER NOT NULL REFERENCES imagens (id),
    img_dir   INTEGER NOT NULL REFERENCES imagens (id),
    dimensao  TEXT NOT NULL,
    escolha   TEXT NOT NULL CHECK (escolha IN ('esquerda', 'direita', 'iguais', 'nao_sei')),
    criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS votos_dimensao_idx ON votos (dimensao);
