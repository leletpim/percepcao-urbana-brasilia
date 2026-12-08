import { useState } from "react";
import { Button, Form } from "react-bootstrap";
import { APRESENTACAO, TCLE } from "./config";

function Inicio({ onContinuar }) {
  const [concordou, setConcordou] = useState(false);

  return (
    <div className="bloco">
      <p className="apresentacao">{APRESENTACAO}</p>
      <div className="tcle">{TCLE}</div>
      <Form.Check
        id="concordo"
        type="checkbox"
        label="Li o termo acima e concordo em participar."
        checked={concordou}
        onChange={(e) => setConcordou(e.target.checked)}
      />
      <Button className="mt-3" disabled={!concordou} onClick={onContinuar}>
        Começar
      </Button>
    </div>
  );
}

export default Inicio;
