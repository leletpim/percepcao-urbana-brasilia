import { useState } from "react";
import { Alert, Button, Form } from "react-bootstrap";
import { API_URL } from "./config";

function Cadastro({ userId, onPronto, onRecusado }) {
  const [maior18, setMaior18] = useState(null);
  const [enviando, setEnviando] = useState(false);
  const [falhou, setFalhou] = useState(false);

  const enviar = () => {
    if (!maior18) {
      onRecusado();
      return;
    }
    setEnviando(true);
    setFalhou(false);
    fetch(`${API_URL}/participante`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: userId, consentiu: true, maior_18: true }),
    })
      .then((r) => {
        if (!r.ok) throw new Error();
        onPronto();
      })
      .catch(() => {
        setFalhou(true);
        setEnviando(false);
      });
  };

  return (
    <div className="bloco">
      <Form.Group>
        <Form.Label>Você tem 18 anos ou mais?</Form.Label>
        <div>
          <Form.Check inline type="radio" id="maior18-sim" name="maior18" label="Sim"
            checked={maior18 === true} onChange={() => setMaior18(true)} />
          <Form.Check inline type="radio" id="maior18-nao" name="maior18" label="Não"
            checked={maior18 === false} onChange={() => setMaior18(false)} />
        </div>
      </Form.Group>

      {falhou && <Alert variant="danger">Não foi possível enviar. Verifique a conexão e tente de novo.</Alert>}
      <Button disabled={maior18 === null || enviando} onClick={enviar}>
        Continuar
      </Button>
    </div>
  );
}

export default Cadastro;
