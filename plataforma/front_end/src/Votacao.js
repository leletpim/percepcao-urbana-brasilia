import { useCallback, useEffect, useRef, useState } from "react";
import { Alert, Button, ProgressBar } from "react-bootstrap";
import { API_URL, DIMENSOES, N_COMPARACOES } from "./config";

const CHAVES = Object.keys(DIMENSOES);

// Uma dimensão sorteada por par, como no Place Pulse.
const sortearDimensao = () => CHAVES[Math.floor(Math.random() * CHAVES.length)];

const urlImagem = (img) => `${process.env.PUBLIC_URL}/imagens/${img.arquivo}`;

// Pede um par ao back-end e já baixa as duas imagens, para a troca de tela ser imediata.
const buscarPar = (userId) => {
  const dimensao = sortearDimensao();
  return fetch(`${API_URL}/par?dimensao=${dimensao}&user_id=${userId}`)
    .then((r) => {
      if (!r.ok) throw new Error();
      return r.json();
    })
    .then((par) =>
      Promise.all(
        par.map(
          (img) =>
            new Promise((ok) => {
              const i = new Image();
              i.onload = i.onerror = ok;
              i.src = urlImagem(img);
            })
        )
      ).then(() => ({ dimensao, par }))
    );
};

// Grava o voto em segundo plano, com até 3 tentativas, sem segurar a próxima comparação.
const enviarVoto = (corpo, tentativa = 1) =>
  fetch(`${API_URL}/voto`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(corpo),
  })
    .then((r) => {
      if (!r.ok) throw new Error();
    })
    .catch(() => {
      if (tentativa < 3) {
        return new Promise((ok) => setTimeout(ok, 1000 * tentativa)).then(() => enviarVoto(corpo, tentativa + 1));
      }
      throw new Error("voto não enviado");
    });

function Votacao({ userId, onFim }) {
  const [atual, setAtual] = useState(null); // { dimensao, par }
  const [feitas, setFeitas] = useState(0);
  const [falhou, setFalhou] = useState(false);
  const [votosPerdidos, setVotosPerdidos] = useState(0);
  const proximo = useRef(null); // promessa do próximo par, já carregando

  const mostrarProximo = useCallback(() => {
    setAtual(null);
    setFalhou(false);
    const pedido = proximo.current || buscarPar(userId);
    proximo.current = buscarPar(userId); // já começa a carregar o seguinte
    pedido.then(setAtual).catch(() => {
      proximo.current = null;
      setFalhou(true);
    });
  }, [userId]);

  useEffect(mostrarProximo, [mostrarProximo]);

  const votar = (escolha) => {
    const { dimensao, par } = atual;
    enviarVoto({ user_id: userId, img_esq: par[0].id, img_dir: par[1].id, dimensao, escolha }).catch(() =>
      setVotosPerdidos((n) => n + 1)
    );
    if (feitas + 1 >= N_COMPARACOES) {
      onFim();
    } else {
      setFeitas(feitas + 1);
      mostrarProximo();
    }
  };

  const imagem = (img, lado) => (
    <button className="imagem" onClick={() => votar(lado)}>
      <img src={urlImagem(img)} alt={`Imagem da ${lado}`} />
    </button>
  );

  return (
    <div className="bloco">
      <ProgressBar now={(100 * feitas) / N_COMPARACOES} className="mb-3" />
      {falhou && (
        <Alert variant="danger">
          Não foi possível carregar. <Button size="sm" variant="link" onClick={mostrarProximo}>Tentar de novo</Button>
        </Alert>
      )}
      {votosPerdidos > 0 && (
        <Alert variant="warning">Algumas respostas não foram enviadas. Verifique a sua conexão.</Alert>
      )}
      {atual && (
        <>
          <h2 className="pergunta">{DIMENSOES[atual.dimensao]}</h2>
          <p className="dica">Clique na imagem que você escolher.</p>
          <div className="par">
            {imagem(atual.par[0], "esquerda")}
            {imagem(atual.par[1], "direita")}
          </div>
          <div className="opcoes">
            <Button variant="outline-secondary" onClick={() => votar("iguais")}>As duas são parecidas</Button>
            <Button variant="outline-secondary" onClick={() => votar("nao_sei")}>Não sei</Button>
          </div>
        </>
      )}
      {!atual && !falhou && <p>Carregando…</p>}
    </div>
  );
}

export default Votacao;
