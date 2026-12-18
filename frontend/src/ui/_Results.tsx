import { useEffect, useState } from "react";
import type { Refusal, Result } from "../client";
import { FailedIcon, PassedIcon } from "./_icons";
import { MatchTop, type MatchProps } from "./_Match";
import { Button, Problem, Window } from "./_parts";
import { Picture } from "./_Picture";
import { PixelTitle } from "./_PixelTitle";

const ORDER_EVERY = 250; // Milliseconds between orders appearing

/** The system tests running, then their orders one by one, the winner and the reveal. */
export function Results(props: MatchProps) {
  const { result } = props.match;
  return (
    <main className="match results">
      <MatchTop {...props} />
      {result ? <Ending {...props} result={result} /> : <Testing />}
    </main>
  );
}

function Testing() {
  return (
    <div className="centred-inside">
      <Window title="Testing the finished system">
        <p role="status">Everyone's code is running together. The results are on their way...</p>
      </Window>
    </div>
  );
}

function Ending({ game, state, people, pictures, result }: MatchProps & { result: Result }) {
  const orders = result.orders ?? [];
  const [shown, showAll] = useOneByOne(orders.length);
  const [refusal, setRefusal] = useState<Refusal | null>(null);
  const finished = shown >= orders.length;
  const nameOf = (id: string) => people.get(id)?.name ?? "Someone";

  return (
    <>
      {orders.length > 0 && (
        <Window title="Customer orders">
          <ol className="orders">
            {orders.map((passed, i) => (
              <li key={i} className={i < shown ? (passed ? "passed" : "failed") : "waiting"}>
                <span className="label">{i + 1}</span>
                {i < shown && (
                  <span className="label verdict">
                    {passed ? <PassedIcon /> : <FailedIcon />} {passed ? "Passed" : "Failed"}
                  </span>
                )}
              </li>
            ))}
          </ol>
          {!finished && (
            <div className="centre-text">
              <Button onClick={showAll}>Show them all</Button>
            </div>
          )}
        </Window>
      )}

      {finished && (
        <>
          <div className="winner">
            <PixelTitle text={result.winner === "imposter" ? "Imposters win" : "Shipped it!"} />
            <p role="status">{explain(result)}</p>
            <p className="pm-text">
              <span className="tag">The PM</span> {result.ending}
            </p>
            <Button main onClick={() => void game.leave().then(setRefusal)}>
              Leave
            </Button>
            {refusal && <Problem>{refusal.message}</Problem>}
          </div>
          <div className="reveal">
            <Window title="The imposter was">
              <div className="imposter">
                <Picture picture={pictures.get(result.imposter) ?? ""} />
                <div className="card-words">
                  <p className="name">{nameOf(result.imposter)}</p>
                  {result.imposter === state.me && (
                    <p className="tags">
                      <span className="tag">You</span>
                    </p>
                  )}
                </div>
              </div>
            </Window>
            <SecretEditReveal result={result} nameOf={nameOf} />
            {result.tasks.length > 0 && (
              <Window title="Everything the PM asked for">
                <ul className="finished-tasks">
                  {result.tasks.map(({ task, player_id, requirements }) => (
                    <li key={task}>
                      <Picture picture={pictures.get(player_id) ?? ""} />
                      <div className="card-words">
                        <h3>
                          {nameOf(player_id)}: {task}.py
                        </h3>
                        <ol>
                          {requirements.map((line) => (
                            <li key={line}>{line}</li>
                          ))}
                        </ol>
                      </div>
                    </li>
                  ))}
                </ul>
              </Window>
            )}
          </div>
        </>
      )}
    </>
  );
}

function SecretEditReveal({
  result: { secret_edit: edit },
  nameOf,
}: {
  result: Result;
  nameOf: (id: string) => string;
}) {
  return (
    <Window title="The secret edit">
      {edit ? (
        <div className="stack">
          <p>
            Line {edit.line} of {nameOf(edit.player_id)}'s {edit.task}.py was changed.
          </p>
          <div>
            <p className="label">Before</p>
            <pre className="printed">{edit.old_text || "(empty line)"}</pre>
          </div>
          <div>
            <p className="label">After</p>
            <pre className="printed">{edit.new_text || "(empty line)"}</pre>
          </div>
        </div>
      ) : (
        <p>The imposter never used it.</p>
      )}
    </Window>
  );
}

/** Why the match ended like this. */
function explain({ winner, reason, orders, orders_to_win }: Result): string {
  switch (reason) {
    case "system_tests": {
      const passed = orders?.filter(Boolean).length ?? 0;
      return `${passed} of ${orders?.length ?? 0} orders passed. The team needed ${orders_to_win}.`;
    }
    case "early_vote":
      return winner === "civilians"
        ? "The imposter was voted out in the early final vote."
        : "The imposter wasn't voted out in the early final vote.";
    case "imposter_left":
      return "The imposter left the match.";
    case "too_few_players":
      return "Too few players were left to finish the project.";
  }
}

/** Counts up to `total`. People who asked for less movement see everything at once. */
function useOneByOne(total: number): [number, () => void] {
  const [shown, setShown] = useState(() =>
    window.matchMedia("(prefers-reduced-motion: reduce)").matches ? total : 0,
  );
  useEffect(() => {
    if (shown >= total) return;
    const timer = setTimeout(() => setShown(shown + 1), ORDER_EVERY);
    return () => clearTimeout(timer);
  }, [shown, total]);
  return [shown, () => setShown(total)];
}
