import { useRef, useState, type KeyboardEvent } from "react";
import type { Game, Refusal } from "../client";
import { HowToPlay } from "./_HowToPlay";
import { Button, Problem, Window } from "./_parts";
import { PixelTitle } from "./_PixelTitle";

const LONGEST_NAME = 12;
const CODE_LENGTH = 6;
const SAVED_NAME = "nickname";

type Trouble = { beside: "name" | "create" | "join"; message: string };

export function Home({ game, notice }: { game: Game; notice: string | null }) {
  const [name, setName] = useState(() => (recall() ?? "").slice(0, LONGEST_NAME));
  const [code, setCode] = useState("");
  const [trouble, setTrouble] = useState<Trouble | null>(null);
  const [busy, setBusy] = useState(false);
  const nameBox = useRef<HTMLInputElement>(null);
  const codeBox = useRef<HTMLInputElement>(null);

  async function enter(how: "create" | "join") {
    if (busy) return;
    if (!name.trim()) {
      setTrouble({ beside: "name", message: "Type your name first." });
      nameBox.current?.focus();
      return;
    }
    if (how === "join" && code.length < CODE_LENGTH) {
      setTrouble({ beside: "join", message: `Room codes have ${CODE_LENGTH} characters.` });
      codeBox.current?.focus();
      return;
    }
    setBusy(true);
    setTrouble(null);
    remember(name.trim());
    const refusal = how === "create" ? await game.create(name) : await game.join(code, name);
    setBusy(false);
    if (!refusal) return;
    const found = explain(refusal, how);
    setTrouble(found);
    if (found.beside === "name") nameBox.current?.focus();
  }

  function onEnter(event: KeyboardEvent, how: "create" | "join") {
    if (event.key === "Enter") void enter(how);
  }

  function problemBeside(place: Trouble["beside"]) {
    return trouble?.beside === place ? (
      <Problem id={`${place}-problem`}>{trouble.message}</Problem>
    ) : null;
  }

  return (
    <main>
      <div className="hero">
        <PixelTitle text="Who Dunnit" />
        <Window title="Come in">
          <div className="stack">
            {notice && <Problem>{notice}</Problem>}
            <div className="split label">
              <label htmlFor="name">Your name</label>
              <span aria-hidden="true">
                {name.length}/{LONGEST_NAME}
              </span>
            </div>
            <input
              id="name"
              ref={nameBox}
              value={name}
              maxLength={LONGEST_NAME}
              autoComplete="off"
              spellCheck={false}
              aria-invalid={trouble?.beside === "name"}
              aria-describedby={trouble?.beside === "name" ? "name-problem" : undefined}
              onChange={(event) => setName(event.target.value)}
              // Someone who typed a code first wants to join, not make a new room
              onKeyDown={(event) => onEnter(event, code ? "join" : "create")}
            />
            {problemBeside("name")}
            <Button main disabled={busy} onClick={() => void enter("create")}>
              Create a room
            </Button>
            {problemBeside("create")}
            <p className="label or">or join a friend</p>
            <div className="split">
              <input
                ref={codeBox}
                aria-label="Room code"
                placeholder="Room code"
                value={code}
                autoComplete="off"
                spellCheck={false}
                aria-invalid={trouble?.beside === "join"}
                aria-describedby={trouble?.beside === "join" ? "join-problem" : undefined}
                onChange={(event) => setCode(tidyCode(event.target.value))}
                onKeyDown={(event) => onEnter(event, "join")}
              />
              <Button disabled={busy} onClick={() => void enter("join")}>
                Join
              </Button>
            </div>
            {problemBeside("join")}
          </div>
        </Window>
      </div>
      <HowToPlay />
    </main>
  );
}

function explain(refusal: Refusal, how: "create" | "join"): Trouble {
  if (refusal.code === "NAME_TAKEN") return { beside: "name", message: refusal.message };
  if (refusal.code === "BAD_INPUT") {
    return { beside: "name", message: "That name won't work. Try ordinary letters and numbers." };
  }
  return { beside: how, message: refusal.message };
}

function tidyCode(text: string): string {
  return text
    .toUpperCase()
    .replace(/[^A-Z0-9]/g, "")
    .slice(0, CODE_LENGTH);
}

// Some private windows block localStorage. Remembering the name is only a nicety.
function recall(): string | null {
  try {
    return localStorage.getItem(SAVED_NAME);
  } catch {
    return null;
  }
}

function remember(name: string) {
  try {
    localStorage.setItem(SAVED_NAME, name);
  } catch {
    // They'll type it again next time
  }
}
