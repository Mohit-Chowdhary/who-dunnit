import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Game } from "./client";
import { Codes } from "./editor";
import { App } from "./ui";

const game = new Game();
const codes = new Codes(game);
void game.open();

const root = document.getElementById("root");
if (!root) throw new Error("index.html has no #root");
createRoot(root).render(
  <StrictMode>
    <App game={game} codes={codes} />
  </StrictMode>,
);
