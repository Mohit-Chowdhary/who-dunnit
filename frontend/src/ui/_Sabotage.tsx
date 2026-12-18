import { useEffect, useRef, useState } from "react";
import type { MatchProps } from "./_Match";
import { Button } from "./_parts";
import { clock } from "./_time";

const LONGEST_LINE = 80; // The server checks this too. See docs/01-game-design.md

/**
 * What only the imposter sees, inside Private notes. It's plain text and small controls like the
 * rest of that tab, so nobody glancing over can tell whose screen it is.
 */
export function ImposterNotes(props: MatchProps) {
  const { match, now } = props;
  if (match.secretEditUntil !== null && now < match.secretEditUntil) {
    return <SecretEdit {...props} left={match.secretEditUntil - now} />;
  }
  if (match.secretEditDone) return <p role="status">Line changed. Nobody was told.</p>;
  if (match.phase === "round_3") {
    return <p>Your secret edit is used, or its time has run out.</p>;
  }
  if (match.nextTwist === null) return null;
  return (
    <p>
      <strong>Your next rule will be:</strong> {match.nextTwist} Nobody else knows yet, so using it
      too soon looks suspicious.
    </p>
  );
}

function SecretEdit({ game, state, match, left }: MatchProps & { left: number }) {
  const { target } = match;
  const others = state.room.players.filter(
    ({ player_id, status }) =>
      player_id !== state.me && (status === "connected" || status === "reconnecting"),
  );
  return (
    <div className="stack secret-edit">
      <div className="secret-choice">
        <label htmlFor="secret-target">Player</label>
        <select
          id="secret-target"
          value={target?.player_id ?? ""}
          onChange={(event) => game.viewTarget(event.target.value)}
        >
          <option value="" disabled>
            Choose a player
          </option>
          {others.map(({ player_id, nickname }) => (
            <option key={player_id} value={player_id}>
              {nickname}
            </option>
          ))}
        </select>
        {target && <Button onClick={() => game.viewTarget(target.player_id)}>Look again</Button>}
        <p>Change one line, once. {clock(left)} left.</p>
      </div>
      {target && (
        <Lines
          key={target.player_id}
          code={target.code}
          onChange={(line, before, after) =>
            game.editSecretly(target.player_id, line, before, after)
          }
        />
      )}
    </div>
  );
}

/** Someone's code. Choosing a line turns it into a text box. */
function Lines({
  code,
  onChange,
}: {
  code: string;
  onChange: (line: number, before: string, after: string) => void;
}) {
  const [chosen, setChosen] = useState<{ line: number; before: string } | null>(null);
  return (
    <ol className="secret-lines" aria-label="Choose a line">
      {code.split("\n").map((text, i) => {
        const line = i + 1;
        // If they've typed on it since, what you chose isn't there any more
        const open = chosen?.line === line && chosen.before === text;
        return (
          <li key={line}>
            <span className="line-number" aria-hidden="true">
              {line}
            </span>
            {open ? (
              <NewLine
                line={line}
                before={text}
                onChange={(after) => onChange(line, text, after)}
              />
            ) : (
              <button
                type="button"
                aria-label={`Line ${line}: ${text.trim() || "empty"}`}
                onClick={() => setChosen({ line, before: text })}
              >
                {text || " "}
              </button>
            )}
          </li>
        );
      })}
    </ol>
  );
}

function NewLine({
  line,
  before,
  onChange,
}: {
  line: number;
  before: string;
  onChange: (after: string) => void;
}) {
  const [after, setAfter] = useState(before);
  const box = useRef<HTMLInputElement>(null);
  useEffect(() => box.current?.focus(), []);
  const tooLong = after.length > LONGEST_LINE;
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        if (!tooLong && after !== before) onChange(after);
      }}
    >
      <input
        ref={box}
        value={after}
        aria-label={`New line ${line}`}
        spellCheck={false}
        autoComplete="off"
        onChange={(event) => setAfter(event.target.value)}
      />
      {tooLong && (
        <span>
          {after.length}/{LONGEST_LINE}
        </span>
      )}
      <Button type="submit" disabled={tooLong || after === before}>
        Change
      </Button>
    </form>
  );
}
