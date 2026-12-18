import { useEffect, useMemo, useState } from "react";
import type { Game, InRoom, MatchState, Phase } from "../client";
import type { Codes, Person } from "../editor";
import { Briefing } from "./_Briefing";
import { Coding } from "./_Coding";
import { Logo } from "./_Company";
import { Problem } from "./_parts";
import { Picture } from "./_Picture";
import { choosePictures } from "./_pictures";
import { Results } from "./_Results";
import { Standup } from "./_Standup";
import { clock } from "./_time";

/** Colours for other players' cursors, in the order they joined. */
const CURSOR_COLOURS = ["#FF8AD8", "#5CD6FF", "#FF9F1C", "#54FC81", "#FFE94A", "#FC5453"];

export const PHASE_NAMES: Record<Exclude<Phase, "lobby">, string> = {
  briefing: "Briefing",
  round_1: "Round 1",
  standup_1: "Standup 1",
  round_2: "Round 2",
  standup_2: "Standup 2",
  round_3: "Round 3",
  final_standup: "Final standup",
  repair: "Repair",
  system_tests: "System tests",
  early_final_vote: "Final vote",
  results: "Results",
};

/** What every match screen needs. */
export interface MatchProps {
  game: Game;
  codes: Codes;
  state: InRoom;
  match: MatchState;
  pictures: ReadonlyMap<string, string>;
  people: ReadonlyMap<string, Person>;
  /** The server's clock, in seconds. */
  now: number;
}

export function Match({ game, codes, state }: { game: Game; codes: Codes; state: InRoom }) {
  const { room, match } = state;
  const now = useNow(state.clockOffset);
  const pictures = useMemo(() => choosePictures(room.room_id, room.players), [room]);
  const people = useMemo(
    () =>
      new Map(
        room.players.map((player, i) => [
          player.player_id,
          { name: player.nickname, colour: CURSOR_COLOURS[i % CURSOR_COLOURS.length] ?? "#FFFFFF" },
        ]),
      ),
    [room.players],
  );
  if (!match) return null;
  const props: MatchProps = { game, codes, state, match, pictures, people, now };

  switch (match.phase) {
    case "briefing":
      return <Briefing {...props} />;
    case "standup_1":
    case "standup_2":
    case "final_standup":
    case "early_final_vote":
      // A new standup starts with nobody's card chosen
      return <Standup key={match.phase} {...props} />;
    case "round_1":
    case "round_2":
    case "round_3":
    case "repair":
      return <Coding {...props} />;
    case "system_tests":
    case "results":
      return <Results {...props} />;
  }
}

/** The server's clock, updated a few times a second. */
function useNow(clockOffset: number): number {
  const [now, setNow] = useState(() => Date.now() / 1000 + clockOffset);
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now() / 1000 + clockOffset), 250);
    return () => clearInterval(timer);
  }, [clockOffset]);
  return now;
}

/** Round, players and timer, across the top of every match screen. */
export function MatchTop({
  state,
  match,
  pictures,
  people,
  now,
  hideTimer,
}: MatchProps & { hideTimer?: boolean }) {
  const left = match.endsAt === null ? null : match.endsAt - now;
  const me = state.room.players.find((player) => player.player_id === state.me);
  return (
    <>
      {!state.online && <Problem>Connection lost. Reconnecting...</Problem>}
      {me?.status === "voted_out" && match.phase !== "results" && (
        <p className="banner label" role="status">
          You're out. You can watch, but not edit or vote.
        </p>
      )}
      <header className="top-bar match-top">
        <Logo company={match.company} />
        <div className="phase">
          <h1 className="label">{PHASE_NAMES[match.phase]}</h1>
          {AFTER_VOTE.includes(match.phase) && match.votedOut !== undefined && (
            <p role="status">
              {match.votedOut === null
                ? "Nobody was voted out"
                : `${people.get(match.votedOut)?.name ?? "Someone"} was voted out`}
            </p>
          )}
        </div>
        <ul className="players" aria-label="Players">
          {state.room.players.map(({ player_id, nickname, status }) => (
            <li key={player_id} className={status === "connected" ? undefined : "away"}>
              <Picture picture={pictures.get(player_id) ?? ""} />
              <span className="who">
                <span className="name" title={nickname}>
                  {nickname}
                </span>
                <span className="status label">{STATUS_WORDS[status] ?? ""}</span>
                {player_id === state.me && <span className="tag">You</span>}
              </span>
            </li>
          ))}
        </ul>
        {left !== null && !hideTimer && (
          <p
            className={`label timer${left <= 10 ? " last-seconds" : ""}`}
            aria-label={`Time left: ${clock(left)}`}
          >
            {clock(left)}
          </p>
        )}
      </header>
    </>
  );
}

/** When the top bar says what the last vote decided. */
const AFTER_VOTE: Phase[] = ["round_3", "repair", "system_tests"];

const STATUS_WORDS: Record<string, string> = {
  reconnecting: "Reconnecting...",
  removed: "Left",
  voted_out: "Out",
};
