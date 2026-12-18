import "@fontsource/comic-neue/400.css";
import "@fontsource/comic-neue/700.css";
import "@fontsource/silkscreen/400.css";
import "@fontsource/tinos/700.css";
import "./_styles.css";
import { useEffect, useSyncExternalStore } from "react";
import type { Game, GameState } from "../client";
import type { Codes } from "../editor";
import { Home } from "./_Home";
import { Lobby } from "./_Lobby";
import { Match } from "./_Match";
import { Button, Window } from "./_parts";

export function App({ game, codes }: { game: Game; codes: Codes }) {
  const state = useSyncExternalStore(game.subscribe, game.current);
  const path = pathFor(state);
  // Company colours are only for the match. Everything else is neutral
  const company = state.page === "room" ? state.match?.company : undefined;

  // The server decides which page you belong on, so the address follows it
  useEffect(() => {
    if (path && location.pathname !== path) history.replaceState(null, "", path);
  }, [path]);

  return (
    <>
      <div className="too-small">
        <Window title="Bigger screen needed">
          <p>Who Dunnit needs a keyboard and some space. Please open it on a computer.</p>
        </Window>
      </div>
      <div className="app" data-company={company}>
        <Page game={game} codes={codes} state={state} />
      </div>
    </>
  );
}

function pathFor(state: GameState): string | null {
  if (state.page === "home") return "/";
  if (state.page === "room") return state.room.phase === "lobby" ? "/lobby" : "/game";
  return null;
}

function Page({ game, codes, state }: { game: Game; codes: Codes; state: GameState }) {
  switch (state.page) {
    case "connecting":
      return <Connecting />;
    case "elsewhere":
      return (
        <main className="centred">
          <Window title="Open in another tab">
            <div className="stack">
              <p>You opened Who Dunnit somewhere else, so this tab has stopped.</p>
              <Button main onClick={() => game.takeOver()}>
                Play in this tab
              </Button>
            </div>
          </Window>
        </main>
      );
    case "home":
      return <Home game={game} notice={state.notice} />;
    case "room":
      if (state.room.phase === "lobby") return <Lobby game={game} state={state} />;
      if (!state.match) return <Connecting />;
      return <Match game={game} codes={codes} state={state} />;
  }
}

function Connecting() {
  return (
    <main className="centred">
      <p className="label" role="status">
        Connecting...
      </p>
    </main>
  );
}
