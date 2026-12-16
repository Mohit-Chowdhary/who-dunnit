import { useEffect, useState } from "react";
import type { Game, InRoom, Refusal } from "../client";
import { HowToPlay } from "./_HowToPlay";
import { Button, Problem, Window } from "./_parts";
import { Picture } from "./_Picture";
import { choosePictures } from "./_pictures";
import { SettingsList } from "./_SettingsList";
import { clock } from "./_time";

const SEATS = 6;

type Trouble = { beside: "leave" | "settings" | "start"; message: string };

export function Lobby({ game, state }: { game: Game; state: InRoom }) {
  const { room, me, minPlayers, online } = state;
  const [trouble, setTrouble] = useState<Trouble | null>(null);
  const isHost = room.host === me;

  async function attempt(beside: Trouble["beside"], action: Promise<Refusal | null>) {
    setTrouble(null);
    const refusal = await action;
    if (refusal) setTrouble({ beside, message: refusal.message });
  }

  function problemBeside(place: Trouble["beside"]) {
    return trouble?.beside === place ? <Problem>{trouble.message}</Problem> : null;
  }

  const host = room.players.find((player) => player.player_id === room.host);
  const ready = room.players.filter((player) => player.status === "connected").length;
  const missing = minPlayers - ready;

  return (
    <main className="lobby">
      {!online && <Problem>Connection lost. Reconnecting...</Problem>}
      <div className="top-bar">
        <h1 className="label">Who Dunnit</h1>
        {room.expires_at !== null && (
          <TimeLeft endsAt={room.expires_at} clockOffset={state.clockOffset} />
        )}
        <Button onClick={() => void attempt("leave", game.leave())}>Leave</Button>
      </div>
      {problemBeside("leave")}

      <div className="two-windows">
        <Window title="Who's here">
          <RoomCode code={room.room_id} />
          <Seats state={state} />
        </Window>

        <Window title="Settings">
          <div className="stack">
            <SettingsList
              settings={room.settings}
              ranges={state.timerRanges}
              onChange={
                isHost
                  ? (changes) => void attempt("settings", game.changeSettings(changes))
                  : undefined
              }
            />
            {problemBeside("settings")}
            {isHost && (
              <Button
                main
                id="start"
                disabled={missing > 0 || !online}
                aria-describedby="readiness"
                onClick={() => void attempt("start", game.start())}
              >
                Start
              </Button>
            )}
            {problemBeside("start")}
            <p id="readiness" className="centre-text" role="status">
              {missing > 0
                ? `Waiting for ${missing} more ${missing === 1 ? "player" : "players"}`
                : isHost
                  ? `${ready} players are ready`
                  : `Waiting for ${host?.nickname ?? "the host"} to start`}
            </p>
          </div>
        </Window>
      </div>

      <HowToPlay />
    </main>
  );
}

function RoomCode({ code }: { code: string }) {
  const [result, setResult] = useState<"Copied" | "Couldn't copy" | null>(null);

  useEffect(() => {
    if (!result) return;
    const timer = setTimeout(() => setResult(null), 2000);
    return () => clearTimeout(timer);
  }, [result]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setResult("Copied");
    } catch {
      setResult("Couldn't copy");
    }
  }

  return (
    <div className="split room-code">
      <div>
        <p className="label">Room code</p>
        <p className="code">{code}</p>
      </div>
      <Button onClick={() => void copy()} aria-live="polite">
        {result ?? "Copy"}
      </Button>
    </div>
  );
}

function Seats({ state: { room, me } }: { state: InRoom }) {
  const pictures = choosePictures(room.room_id, room.players);
  const empty = Math.max(0, SEATS - room.players.length);
  return (
    <ul className="seats">
      {room.players.map(({ player_id, nickname, status }) => (
        <li key={player_id}>
          <Picture picture={pictures.get(player_id) ?? ""} />
          <div className="who">
            <p className="name" title={nickname}>
              {nickname}
            </p>
            <p className="tags">
              {player_id === room.host && <span className="tag">Host</span>}
              {player_id === me && <span className="tag">You</span>}
              {status === "reconnecting" && <span>Reconnecting...</span>}
            </p>
          </div>
        </li>
      ))}
      {Array.from({ length: empty }, (_, i) => (
        <li key={`empty-${i}`} className="empty label">
          Empty seat
        </li>
      ))}
    </ul>
  );
}

function TimeLeft({ endsAt, clockOffset }: { endsAt: number; clockOffset: number }) {
  const [now, setNow] = useState(() => Date.now() / 1000);
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now() / 1000), 500);
    return () => clearInterval(timer);
  }, []);
  return <p className="label">Room closes in {clock(endsAt - now - clockOffset)}</p>;
}
