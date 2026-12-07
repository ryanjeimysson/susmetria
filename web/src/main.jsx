import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource/urbanist/400.css";
import "@fontsource/urbanist/500.css";
import "@fontsource/urbanist/600.css";
import "@fontsource/urbanist/700.css";
import "@fortawesome/fontawesome-free/css/all.min.css";
import { Dica } from "./graficos";
import { VisaoGeral, Perfis, Trajetorias, Oportunidades, Preditiva, Metodologia } from "./paginas";
import logo from "./logo.svg";
import "./estilo.css";

const PAGINAS = [
  ["visao", "fa-table-cells-large", "Visão Geral", VisaoGeral],
  ["perfis", "fa-users", "Perfis de Vulnerabilidade", Perfis],
  ["trajetorias", "fa-route", "Trajetórias Assistenciais", Trajetorias],
  ["mapa", "fa-map", "Mapa de Oportunidades", Oportunidades],
  ["preditiva", "fa-brain", "Inteligência Preditiva", Preditiva],
  ["metodologia", "fa-book-open", "Metodologia", Metodologia],
];

const rota = () => location.hash.replace("#/", "") || "visao";

function App() {
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState(false);
  const [pagina, setPagina] = useState(rota);
  const [filtro, setFiltro] = useState("todos");
  const [recolhido, setRecolhido] = useState(() => innerWidth < 900);

  useEffect(() => {
    fetch("/api/dados")
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then(setDados)
      .catch(() => setErro(true));
    const mudar = () => {
      setPagina(rota());
      scrollTo(0, 0);
      if (innerWidth < 900) setRecolhido(true);
    };
    addEventListener("hashchange", mudar);
    return () => removeEventListener("hashchange", mudar);
  }, []);

  const atual = PAGINAS.find((p) => p[0] === pagina) ?? PAGINAS[0];
  const Pagina = atual[3];
  const item = ([id, icone, nome]) => (
    <a key={id} href={`#/${id}`} className={atual[0] === id ? "ativo" : ""}>
      <i className={`fa-solid ${icone}`} />{nome}
    </a>
  );

  return (
    <div className={recolhido ? "app recolhido" : "app"}>
      <nav className="lado">
        <img className="logo" src={logo} alt="Susmetria" />
        <p>Análises</p>
        {PAGINAS.slice(0, 5).map(item)}
        <p>Referência</p>
        {item(PAGINAS[5])}
        <footer><b>Equipe Susmetria</b><small>Pesquisa em Saúde Pública</small></footer>
      </nav>

      <Dica />
      <div className="corpo">
        <header>
          <button onClick={() => setRecolhido(!recolhido)} aria-label="Mostrar ou esconder o menu"><i className="fa-solid fa-table-columns" /></button>
          <span>Plataforma de inteligência em saúde pública</span>
          <small className="fonte-topo">Fonte: Nexus Cardiometabólico · Precision Data, versão 2026.11</small>
        </header>
        <main key={atual[0]}>
          {erro ? <p className="aviso">Não foi possível carregar os dados da API.</p>
            : !dados ? <p className="aviso">Carregando…</p>
            : <Pagina dados={dados} filtro={filtro} setFiltro={setFiltro} />}
          <footer className="fonte">
            <b>Fonte dos dados:</b> Nexus Cardiometabólico — Study a thon Dasa Brasil 2026, Precision Data, versão 2026.11, sob Termos de Uso de Dados v1.0.
            Totais agregados; grupos com menos de 10 pessoas ocultados. Oliveira JCB, Sarmento TTR, Rocha DMUP, et al. Pharmacoepidemiol Drug Saf. 2026;35(6):e70391.
            doi:10.1002/pds.70391
          </footer>
        </main>
      </div>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
