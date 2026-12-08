import { Button } from "react-bootstrap";

function Fim({ recusado, onContinuar }) {
  if (recusado) {
    return (
      <div className="bloco">
        <p>Esta pesquisa é apenas para pessoas com 18 anos ou mais. Obrigada pelo interesse!</p>
      </div>
    );
  }
  return (
    <div className="bloco">
      <p>Obrigada pela participação! Suas respostas foram registradas.</p>
      <p>Se quiser, você pode continuar respondendo. Cada comparação a mais ajuda a pesquisa.</p>
      <Button onClick={onContinuar}>Responder mais comparações</Button>
    </div>
  );
}

export default Fim;
