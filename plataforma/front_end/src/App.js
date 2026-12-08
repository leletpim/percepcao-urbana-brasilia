import { useState } from "react";
import { v4 as uuidv4 } from "uuid";
import Inicio from "./Inicio";
import Cadastro from "./Cadastro";
import Votacao from "./Votacao";
import Fim from "./Fim";
import { TITULO } from "./config";
import "./App.css";

function App() {
  const [tela, setTela] = useState("inicio");
  const [userId] = useState(uuidv4());

  return (
    <div className={`App container ${tela === "votacao" ? "tela-cheia" : ""}`}>
      <h1 className="titulo">{TITULO}</h1>
      {tela === "inicio" && <Inicio onContinuar={() => setTela("cadastro")} />}
      {tela === "cadastro" && (
        <Cadastro userId={userId} onPronto={() => setTela("votacao")} onRecusado={() => setTela("recusado")} />
      )}
      {tela === "votacao" && <Votacao userId={userId} onFim={() => setTela("fim")} />}
      {tela === "fim" && <Fim onContinuar={() => setTela("votacao")} />}
      {tela === "recusado" && <Fim recusado />}
    </div>
  );
}

export default App;
