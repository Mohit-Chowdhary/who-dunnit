import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Game } from "./client";
import { App } from "./ui";

const game = new Game();
void game.open();

const root = document.getElementById("root");
if (!root) throw new Error("index.html has no #root");
createRoot(root).render(
  <StrictMode>
    <App game={game} />
  </StrictMode>,
);
