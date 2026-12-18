import { useState, type KeyboardEvent, type ReactNode } from "react";
import type { Task, TestRun } from "../client";
import { Editor, useSaveStatus, type Codes } from "../editor";
import { RoleNotes } from "./_Briefing";
import { FailedIcon, LockIcon, PassedIcon, RunIcon } from "./_icons";
import { AskImwong, ImwongNotes } from "./_Imwong";
import { MatchTop, type MatchProps } from "./_Match";
import { Button, Problem } from "./_parts";
import { Picture } from "./_Picture";
import { PmBox } from "./_Pm";
import { ImposterNotes } from "./_Sabotage";

/** Rounds and repair: requirements on the left, code and tests on the right. */
export function Coding(props: MatchProps) {
  const { game, codes, state, match, people, pictures, now } = props;
  const me = state.room.players.find((player) => player.player_id === state.me);
  const out = me?.status === "voted_out";
  const timeUp = match.endsAt !== null && now >= match.endsAt;

  // In repair, only opened tasks can be changed, so only they are shown
  const tasks = [
    ...(match.task && match.phase !== "repair" ? [match.task] : []),
    ...match.openedTasks,
  ];
  const [chosen, setChosen] = useState<string | null>(null);
  const task = tasks.find((t) => t.name === chosen) ?? tasks[0];
  const [panel, setPanel] = useState<PanelName>("tests");

  if (!task) {
    return (
      <main className="match">
        <MatchTop {...props} />
        <p className="centre-text label">Waiting for the tasks...</p>
      </main>
    );
  }
  const editable = task.editable && !timeUp && !out;
  const opened = task !== match.task;
  const owner = match.owners[task.name];
  const { imwong } = match;
  const panels: PanelName[] = ["tests", "notes", ...(imwong.unlocked ? ["imwong" as const] : [])];
  const refused = state.refusal && panelFor(state.refusal.about) === panel ? state.refusal : null;

  return (
    <main className="match coding">
      <MatchTop {...props} />
      <div className="coding-columns">
        <div className="reading">
          <Panel title="What to build" className="requirements">
            {opened && (
              <p className="opened-note">
                {owner ? `${people.get(owner)?.name ?? "Someone"}'s task` : "An opened task"}.{" "}
                {out ? "You can only watch." : "Everyone can edit it together."}
              </p>
            )}
            <Requirements task={task} round={match.phase} />
          </Panel>
          <PmBox match={match} />
        </div>

        <div className="doing">
          <section className="window code-window" aria-label="Code">
            <header className="tab-bar">
              <div role="tablist" aria-label="Tasks" className="tabs">
                {tasks.map((t) => {
                  const who = t === match.task ? null : match.owners[t.name];
                  return (
                    <button
                      key={t.name}
                      type="button"
                      role="tab"
                      onKeyDown={arrowKeys}
                      aria-selected={t === task}
                      tabIndex={t === task ? 0 : -1}
                      onClick={() => setChosen(t.name)}
                    >
                      {who && <Picture picture={pictures.get(who) ?? ""} />}
                      <span className="file-name">{t.name}.py</span>
                    </button>
                  );
                })}
              </div>
              <SaveStatus codes={codes} task={task.name} editable={editable} />
            </header>
            <SaveProblem codes={codes} task={task.name} />
            <Editor
              key={task.name}
              codes={codes}
              task={task.name}
              editable={editable}
              shared={opened}
              people={people}
              label={`Code for ${task.name}`}
            />
          </section>

          <section className="window test-window" aria-label="Tests and notes">
            <header className="tab-bar">
              <div role="tablist" aria-label="Tests and notes" className="tabs">
                {panels.map((name) => (
                  <button
                    key={name}
                    type="button"
                    role="tab"
                    onKeyDown={arrowKeys}
                    id={`${name}-tab`}
                    aria-controls={`${name}-panel`}
                    aria-selected={name === panel}
                    tabIndex={name === panel ? 0 : -1}
                    onClick={() => setPanel(name)}
                  >
                    {PANELS[name]}
                  </button>
                ))}
              </div>
              {editable && (imwong.canAsk || imwong.asking) && (
                <AskImwong
                  asking={imwong.asking}
                  onAsk={() => {
                    setPanel("imwong");
                    game.askImwong(task.name);
                  }}
                />
              )}
              <Button
                main
                disabled={!editable || match.tests?.running === true}
                onClick={() => {
                  setPanel("tests");
                  game.runTests(task.name);
                }}
                aria-describedby={editable ? undefined : "why-no-run"}
              >
                <RunIcon /> {match.tests?.running ? "Running..." : "Run"}
              </Button>
            </header>
            <div
              key={panel}
              className="panel"
              role="tabpanel"
              id={`${panel}-panel`}
              aria-labelledby={`${panel}-tab`}
            >
              {refused && <Problem>{refused.message}</Problem>}
              {panel === "tests" && (
                <>
                  {!editable && (
                    <p id="why-no-run" className="quiet">
                      {out
                        ? "You're out, so you can only watch."
                        : timeUp
                          ? "Time is up. Your code is being tested."
                          : "You can't change this task now."}
                    </p>
                  )}
                  <Tests task={task} run={match.tests?.task === task.name ? match.tests : null} />
                </>
              )}
              {panel === "notes" && (
                <>
                  {match.role === "imposter" && !out && <ImposterNotes {...props} />}
                  <RoleNotes role={match.role} />
                </>
              )}
              {panel === "imwong" && <ImwongNotes imwong={imwong} />}
            </div>
          </section>
        </div>
      </div>
    </main>
  );
}

type PanelName = "tests" | "notes" | "imwong";
const PANELS: Record<PanelName, string> = {
  tests: "Tests",
  notes: "Private notes",
  imwong: "imwong",
};

/** Where to show a refusal, so it's beside whatever caused it. */
function panelFor(about: NonNullable<MatchProps["state"]["refusal"]>["about"]): PanelName {
  if (about === "secret_edit") return "notes";
  return about === "imwong" ? "imwong" : "tests";
}

function Panel({
  title,
  className,
  children,
}: {
  title: string;
  className: string;
  children: ReactNode;
}) {
  return (
    <section className={`window ${className}`} aria-label={title}>
      <header>
        <h2>{title}</h2>
      </header>
      <div className="inside scrolls">{children}</div>
    </section>
  );
}

/** Each task's requirements as last seen, and in the phase before, to find new ones. */
const remembered = new Map<string, { phase: string; now: string[]; before: string[] | null }>();

function newRequirements(task: Task, phase: string): Set<string> {
  const memory = remembered.get(task.name);
  const before = !memory ? null : memory.phase === phase ? memory.before : memory.now;
  remembered.set(task.name, { phase, now: task.requirements, before });
  if (before) return new Set(task.requirements.filter((line) => !before.includes(line)));
  // Unknown, such as after a refresh, so mark the last one, from round 2 on
  const last = task.requirements.at(-1);
  return new Set(phase !== "round_1" && last ? [last] : []);
}

function Requirements({ task, round }: { task: Task; round: string }) {
  const fresh = newRequirements(task, round);
  return (
    <ol className="requirement-list">
      {task.requirements.map((line, i) => (
        <li key={line} className={fresh.has(line) ? "new" : undefined}>
          <span className="number label">{i + 1}.</span>
          <span>{line}</span>
          {fresh.has(line) && <span className="tag">New</span>}
        </li>
      ))}
    </ol>
  );
}

function SaveStatus({ codes, task, editable }: { codes: Codes; task: string; editable: boolean }) {
  const status = useSaveStatus(codes, task);
  return (
    <p className="save-status label" role="status">
      {!editable ? (
        <>
          <LockIcon /> Locked
        </>
      ) : status.saved ? (
        "Saved"
      ) : (
        "Saving..."
      )}
    </p>
  );
}

function SaveProblem({ codes, task }: { codes: Codes; task: string }) {
  const status = useSaveStatus(codes, task);
  return status.refused ? <Problem>{status.refused} Make it shorter to save it.</Problem> : null;
}

function Tests({ task, run }: { task: Task; run: TestRun | null }) {
  const results = run && !run.running ? run.results : null;
  return (
    <div className="stack">
      <ul className="tests">
        {task.tests.map((test, i) => {
          const result = results?.[i];
          return (
            <li key={test.call}>
              <p>
                <code>{test.call}</code> should give <code>{test.answer}</code>
              </p>
              {result && (
                <p className={`outcome ${result.passed ? "passed" : "failed"}`}>
                  {result.passed ? <PassedIcon /> : <FailedIcon />}
                  <span className="label">{result.passed ? "Passed" : "Failed"}</span>
                  {!result.passed && (
                    <span>
                      {result.error ? (
                        <>
                          Error: <code>{result.error}</code>
                        </>
                      ) : (
                        <>
                          Gave <code>{result.returned}</code>
                        </>
                      )}
                    </span>
                  )}
                </p>
              )}
            </li>
          );
        })}
      </ul>
      {run && !run.running && run.printed && (
        <div>
          <p className="label">Printed</p>
          <pre className="printed">{run.printed}</pre>
        </div>
      )}
    </div>
  );
}

/** Left and right arrows move between tabs, as people expect. */
function arrowKeys(event: KeyboardEvent<HTMLButtonElement>) {
  if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
  const list = event.currentTarget.closest('[role="tablist"]');
  const tabs = [...(list?.querySelectorAll<HTMLButtonElement>('[role="tab"]') ?? [])];
  const at = tabs.indexOf(document.activeElement as HTMLButtonElement);
  const next = tabs[(at + (event.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
  next?.focus();
  next?.click();
}
