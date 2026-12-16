import "@fontsource/comic-neue/400.css";
import "@fontsource/comic-neue/700.css";
import "@fontsource/silkscreen/400.css";
import "@fontsource/tinos/700.css";
import "./_styles.css";
import { useEffect, useSyncExternalStore } from "react";
import type { Game, GameState } from "../client";
import { Home } from "./_Home";
import { Lobby } from "./_Lobby";
import { Button, Window } from "./_parts";

export function App({ game }: { game: Game }) {
  const state = useSyncExternalStore(game.subscribe, game.current);
  const path = pathFor(state);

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
      <div className="app">
        <Page game={game} state={state} />
      </div>
    </>
  );
}

function pathFor(state: GameState): string | null {
  if (state.page === "home") return "/";
  if (state.page === "room") return state.room.phase === "lobby" ? "/lobby" : "/game";
  return null;
}

function Page({ game, state }: { game: Game; state: GameState }) {
  switch (state.page) {
    case "connecting":
      return (
        <main className="centred">
          <p className="label" role="status">
            Connecting...
          </p>
        </main>
      );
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
      return (
        <main className="centred">
          <Window title="Match started">
            <p>The match has started. Its screens arrive in ticket 06.</p>
          </Window>
        </main>
      );
  }
}
