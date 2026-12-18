import type { components } from "./_contract";

type Schemas = components["schemas"];
export type Room = Schemas["RoomView"];
export type Player = Schemas["PlayerView"];
export type Settings = Schemas["Settings"];
export type Company = Settings["company"];
export type TimerRanges = Schemas["TimerRanges"];
export type ErrorCode = Schemas["ErrorCode"];
export type Phase = Room["phase"];
export type Role = Schemas["MatchView"]["role"];
export type Task = Schemas["TaskView"];
export type TestOutcome = Schemas["TestOutcome"];
export type TaskScore = Schemas["TaskScore"];
export type Result = Schemas["ResultView"];
export type PmSaid = Schemas["PmSaid"];
/** Another player's private code, as the imposter last saw it. */
export type TargetCode = Omit<Schemas["TargetCode"], "type">;
/** Messages about code, which the editor handles. */
export type CodeMessage =
  Schemas["TaskEdited"] | Schemas["CodeSaved"] | Schemas["CursorMoved"] | Schemas["ErrorMessage"];
/** What the editor sends about code. */
export type CodeAction = Schemas["TaskEdit"] | Schemas["Cursor"];

/** The last time you ran a task's visible tests. */
export type TestRun =
  | { task: string; running: true }
  | { task: string; running: false; results: TestOutcome[]; printed: string };

/** Everything you know about the match. */
export interface MatchState {
  phase: Exclude<Phase, "lobby">;
  /** In the server's clock, in seconds. Null if the phase has no timer. */
  endsAt: number | null;
  company: Schemas["MatchView"]["company"];
  role: Role;
  /** Your own task while it's private. Null before round 1, and once it's opened. */
  task: Task | null;
  openedTasks: Task[];
  /** Only at standups. */
  scores: TaskScore[] | null;
  /** Whose task is whose, as far as you've been told. */
  owners: Record<string, string>;
  /** Undefined if you haven't voted in this standup. Null means you skipped. */
  myVote: string | null | undefined;
  /** Who the last vote put out. Undefined until a vote has finished. */
  votedOut: string | null | undefined;
  tests: TestRun | null;
  result: Result | null;
  /** The last thing the PM said. `phase` is null if it was before this page loaded. */
  pm: { said: PmSaid; phase: Phase | null } | null;
  /** A passing joke from the PM in this round. */
  callout: string | null;
  imwong: Imwong;
  /** Imposter only: the next rule for your own task. */
  nextTwist: string | null;
  /** Imposter only: when the secret edit closes, in the server's clock. Null if you can't use it. */
  secretEditUntil: number | null;
  /** Imposter only: your secret edit has just worked. */
  secretEditDone: boolean;
  /** Imposter only. */
  target: TargetCode | null;
}

export interface Imwong extends Omit<Schemas["ImwongView"], "can_ask"> {
  canAsk: boolean;
  /** You've asked, and the answer is on its way. */
  asking: boolean;
}

/** Things you can ask for in a match that the server may refuse. */
type Asked = "vote" | "tests" | "imwong" | "secret_edit";

/** Why an action didn't work. `message` can be shown to the player. */
export interface Refusal {
  code: ErrorCode | "NO_ANSWER";
  message: string;
}

export interface InRoom {
  page: "room";
  me: string;
  room: Room;
  timerRanges: TimerRanges;
  minPlayers: number;
  /** Add this to the browser's clock, in seconds, to get the server's. */
  clockOffset: number;
  /** False while the live connection is down. It reconnects by itself. */
  online: boolean;
  /** Null in the lobby. */
  match: MatchState | null;
  /** Something you did in the match that the server refused, and what it was about. */
  refusal: (Refusal & { about: Asked | null }) | null;
}

export type GameState =
  | { page: "connecting" }
  /** `notice` says why you're back here, if you didn't choose to be. */
  | { page: "home"; notice: string | null }
  | InRoom
  /** Another tab took over. */
  | { page: "elsewhere" };

const STANDUPS: Phase[] = ["standup_1", "standup_2", "final_standup", "early_final_vote"];
const CODING: Phase[] = ["round_1", "round_2", "round_3", "repair"];
const CLOSED_BY_OTHER_TAB = 4001;
const NOT_IN_ROOM = 4002;
const RETRY_AFTER = [500, 1000, 2000, 4000]; // Milliseconds. Stays at the last one

const NO_ANSWER: Refusal = {
  code: "NO_ANSWER",
  message: "Can't reach the game server. Check your internet and try again.",
};
const ROOM_GONE = "You're no longer in that room. It may have run out of time.";
const REMOVED =
  "You're no longer in that match. Anyone who is away for more than 2 minutes is removed.";
const PLAYING = "playing"; // Where the browser remembers that it's in the middle of a match

/** The player's connection to the game server: what's happening now, and what they can do. */
export class Game {
  #state: GameState = { page: "connecting" };
  #listeners = new Set<() => void>();
  #socket: WebSocket | null = null;
  #retry: ReturnType<typeof setTimeout> | undefined;
  #failures = 0;
  #leaving = false;
  /** The room as the server last described it. */
  #room: Room | null = null;
  /** Settings the host has picked that the server hasn't confirmed yet. */
  #picked: Partial<Settings> = {};
  #saving: Promise<unknown> = Promise.resolve();
  #unsaved = 0;
  /** What your vote was before the last one you sent in this phase, in case it's refused. */
  #voteBefore: { target: string | null | undefined } | null = null;
  /** What you last asked for, until the server answers. */
  #asked: Asked | null = null;
  #codeListeners = new Set<(message: CodeMessage) => void>();

  readonly subscribe = (listener: () => void): (() => void) => {
    this.#listeners.add(listener);
    return () => this.#listeners.delete(listener);
  };

  readonly current = (): GameState => this.#state;

  /** Find out whether this browser already has a seat, and return to it. */
  async open(): Promise<void> {
    const answer = await this.#ask<Schemas["MeResponse"]>("GET", "/me");
    if ("refusal" in answer) this.#later(() => void this.open());
    else if (answer.body.seat) this.#connect();
    else {
      const removed = localStorage.getItem(PLAYING) !== null;
      localStorage.removeItem(PLAYING);
      this.#set({ page: "home", notice: removed ? REMOVED : null });
    }
  }

  async create(nickname: string): Promise<Refusal | null> {
    return this.#enter("/create", { nickname } satisfies Schemas["CreateRequest"]);
  }

  async join(room_id: string, nickname: string): Promise<Refusal | null> {
    return this.#enter("/join", { room_id, nickname } satisfies Schemas["JoinRequest"]);
  }

  async leave(): Promise<Refusal | null> {
    this.#leaving = true;
    const refusal = await this.#do("/leave");
    this.#leaving = false;
    if (refusal && refusal.code !== "NOT_IN_ROOM") return refusal;
    this.#goHome(null);
    return null;
  }

  /** Change some settings. They show straight away, and go back if the server refuses. */
  async changeSettings(changes: Partial<Settings>): Promise<Refusal | null> {
    this.#picked = { ...this.#picked, ...changes };
    this.#unsaved++;
    this.#show();
    // One at a time, because each request sends every setting
    const saved = this.#saving.then(() => this.#saveSettings());
    this.#saving = saved;
    const refusal = await saved;
    this.#unsaved--;
    if (refusal || this.#unsaved === 0) {
      this.#picked = {};
      this.#show();
    }
    return refusal;
  }

  start(): Promise<Refusal | null> {
    return this.#do("/start");
  }

  /** Vote someone out, or skip with null. You can change it until the standup ends. */
  vote(target: string | null): void {
    const before = this.#state.page === "room" ? this.#state.match?.myVote : undefined;
    if (!this.#send({ type: "vote", target })) return;
    this.#voteBefore = { target: before };
    this.#asked = "vote";
    this.#changeMatch({ myVote: target }, { refusal: null });
  }

  runTests(task: string): void {
    if (this.#request("tests", { type: "run_tests", task })) {
      this.#changeMatch({ tests: { task, running: true } });
    }
  }

  /** Ask imwong about a task you can edit. */
  askImwong(task: string): void {
    const imwong = this.#state.page === "room" ? this.#state.match?.imwong : undefined;
    if (imwong && this.#request("imwong", { type: "ask_imwong", task })) {
      this.#changeMatch({ imwong: { ...imwong, asking: true } });
    }
  }

  /** Imposter only: look at a player's private code. Look again to see newer code. */
  viewTarget(target: string): void {
    this.#request("secret_edit", { type: "view_target", target });
  }

  /** Imposter only: replace one line, counted from 1, of a player's private code. Works once. */
  editSecretly(target: string, line: number, old_text: string, new_text: string): void {
    this.#request("secret_edit", { type: "secret_edit", target, line, old_text, new_text });
  }

  /** Hear about code: edits by others, saves, cursors and refusals. */
  listenToCode(listener: (message: CodeMessage) => void): () => void {
    this.#codeListeners.add(listener);
    return () => this.#codeListeners.delete(listener);
  }

  /** Send an edit or cursor. False if there's no connection right now. */
  sendCode(action: CodeAction): boolean {
    return this.#send(action);
  }

  /** Play in this tab, after another one took over. */
  takeOver(): void {
    this.#set({ page: "connecting" });
    this.#connect();
  }

  #set(state: GameState): void {
    this.#state = state;
    // So that if this tab closes for too long, coming back can say what happened
    if (state.page === "room" && state.match && state.match.phase !== "results") {
      localStorage.setItem(PLAYING, "yes");
    } else if (state.page === "room" || state.page === "home") {
      localStorage.removeItem(PLAYING);
    }
    for (const listener of this.#listeners) listener();
  }

  #goHome(notice: string | null): void {
    this.#drop();
    this.#room = null;
    this.#picked = {};
    this.#set({ page: "home", notice });
  }

  /** Show the room as the server last described it, plus anything the host has just picked. */
  #show(changes: Partial<InRoom> = {}): void {
    const room = this.#room;
    if (this.#state.page !== "room" || !room) return;
    const settings = { ...room.settings, ...this.#picked };
    this.#set({ ...this.#state, ...changes, room: { ...room, settings } });
  }

  async #saveSettings(): Promise<Refusal | null> {
    if (!this.#room) return null;
    const wanted: Settings = { ...this.#room.settings, ...this.#picked };
    const answer = await this.#ask<Settings>("POST", "/settings", wanted);
    if ("refusal" in answer) return answer.refusal;
    if (this.#room) this.#room = { ...this.#room, settings: answer.body };
    return null;
  }

  async #enter(path: string, body: object): Promise<Refusal | null> {
    const refusal = await this.#do(path, body);
    // Another tab already took a seat, so show that room instead of an error they can't fix
    if (refusal && refusal.code !== "ALREADY_IN_ROOM") return refusal;
    this.#set({ page: "connecting" });
    this.#connect();
    return null;
  }

  async #do(path: string, body?: object): Promise<Refusal | null> {
    const answer = await this.#ask("POST", path, body);
    return "refusal" in answer ? answer.refusal : null;
  }

  async #ask<T>(
    method: "GET" | "POST",
    path: string,
    body?: object,
  ): Promise<{ body: T } | { refusal: Refusal }> {
    try {
      const response = await fetch(path, {
        method,
        headers: body ? { "Content-Type": "application/json" } : {},
        body: body ? JSON.stringify(body) : undefined,
      });
      const answer: unknown = await response.json();
      if (response.ok) return { body: answer as T };
      const { error, message } = answer as Schemas["ErrorResponse"];
      return { refusal: error && message ? { code: error, message } : NO_ANSWER };
    } catch {
      return { refusal: NO_ANSWER };
    }
  }

  #connect(): void {
    this.#drop();
    const scheme = location.protocol === "https:" ? "wss" : "ws";
    const socket = new WebSocket(`${scheme}://${location.host}/ws`);
    this.#socket = socket;
    socket.onmessage = ({ data }) => {
      if (socket === this.#socket) this.#hear(JSON.parse(String(data)) as Schemas["ServerMessage"]);
    };
    socket.onclose = ({ code }) => {
      if (socket === this.#socket) this.#lost(code);
    };
  }

  /** Stop using the current connection, and cancel any plan to make another. */
  #drop(): void {
    clearTimeout(this.#retry);
    const socket = this.#socket;
    this.#socket = null;
    socket?.close();
  }

  #send(message: Schemas["PlayerMessage"]): boolean {
    const socket = this.#socket;
    if (!socket || socket.readyState !== WebSocket.OPEN) return false;
    socket.send(JSON.stringify(message));
    return true;
  }

  /** Send something the server may refuse, and stop showing the last refusal. */
  #request(about: Asked, message: Schemas["PlayerMessage"]): boolean {
    if (!this.#send(message)) return false;
    this.#asked = about;
    this.#show({ refusal: null });
    return true;
  }

  #changeMatch(changes: Partial<MatchState>, others: Partial<InRoom> = {}): void {
    if (this.#state.page !== "room" || !this.#state.match) return;
    this.#show({ ...others, match: { ...this.#state.match, ...changes } });
  }

  #tellCode(message: CodeMessage): void {
    for (const listener of this.#codeListeners) listener(message);
  }

  #hear(message: Schemas["ServerMessage"]): void {
    const state = this.#state.page === "room" ? this.#state : null;
    const match = state?.match;
    switch (message.type) {
      case "state_sync": {
        this.#failures = 0;
        this.#room = message.room;
        const view = message.match;
        this.#state = {
          page: "room",
          me: message.player_id,
          room: message.room,
          timerRanges: message.timer_ranges,
          minPlayers: message.min_players,
          clockOffset: message.server_time - Date.now() / 1000,
          online: true,
          refusal: null,
          match: view && {
            phase: view.phase,
            endsAt: view.ends_at,
            company: view.company,
            role: view.role,
            task: view.task,
            openedTasks: view.opened_tasks,
            scores: view.standup?.scores ?? null,
            owners: ownersFrom(match?.owners ?? {}, view.standup?.scores, view.result),
            myVote: view.my_vote ? view.my_vote.target : undefined,
            // Keep what you saw before reconnecting, because the server doesn't send it again
            votedOut: match?.votedOut,
            tests: match?.tests && match.phase === view.phase ? match.tests : null,
            result: view.result,
            pm: view.pm && {
              said: view.pm,
              phase: match?.pm?.said.text === view.pm.text ? match.pm.phase : null,
            },
            callout: match?.phase === view.phase ? match.callout : null,
            imwong: {
              unlocked: view.imwong.unlocked,
              canAsk: view.imwong.can_ask,
              answer: view.imwong.answer,
              asking: false,
            },
            nextTwist: view.next_twist,
            secretEditUntil: view.secret_edit_until,
            secretEditDone: match?.phase === view.phase && match.secretEditDone,
            target: view.secret_edit_until === null ? null : (match?.target ?? null),
          },
        };
        this.#asked = null;
        this.#show();
        return;
      }
      case "room_updated":
        this.#room = message.room;
        this.#show();
        // The match has started. Reconnecting is how to get everything you may now see
        if (message.room.phase !== "lobby" && state && !match) this.#connect();
        return;
      case "player_status":
        if (this.#room) {
          const players = this.#room.players.map((player) =>
            player.player_id === message.player_id ? { ...player, status: message.status } : player,
          );
          this.#room = { ...this.#room, players };
          this.#show();
        }
        return;
      case "error":
        this.#tellCode(message);
        if (message.error !== "CODE_TOO_LONG") {
          // The last edits before time ran out can be refused after a standup has started
          if (match && STANDUPS.includes(match.phase) && !this.#voteBefore) return;
          const about = this.#asked;
          const refusal = { code: message.error, message: message.message, about };
          this.#asked = null;
          if (!match) {
            this.#show({ refusal });
            return;
          }
          // A refused test run isn't running any more, and a refused vote doesn't count
          const stopped = match.tests?.running && (about === "tests" || about === null);
          const tests = stopped ? null : match.tests;
          const myVote = this.#voteBefore ? this.#voteBefore.target : match.myVote;
          const imwong = { ...match.imwong, asking: false };
          this.#changeMatch({ tests, myVote, imwong }, { refusal });
          // They typed on that line, so show what it says now
          if (message.error === "LINE_CHANGED" && match.target) {
            this.#send({ type: "view_target", target: match.target.player_id });
          }
        }
        return;
      case "task_edit":
      case "code_saved":
      case "cursor":
        this.#tellCode(message);
        return;
    }
    if (!match) return;
    switch (message.type) {
      case "phase_changed": {
        const same = message.phase === match.phase;
        if (!same) {
          this.#voteBefore = null;
          this.#asked = null;
        }
        const coding = CODING.includes(message.phase);
        this.#room = this.#room && { ...this.#room, phase: message.phase };
        this.#changeMatch(
          same
            ? { endsAt: message.ends_at }
            : {
                phase: message.phase,
                endsAt: message.ends_at,
                myVote: undefined,
                tests: null,
                scores: null,
                callout: null,
                // One answer from imwong each round, and the last answer stays
                imwong: { ...match.imwong, canAsk: match.imwong.unlocked && coding, asking: false },
                // Each round sends its own
                nextTwist: coding ? null : match.nextTwist,
                secretEditUntil: null,
                secretEditDone: false,
                target: null,
              },
          same ? {} : { refusal: null },
        );
        return;
      }
      case "your_role":
        this.#changeMatch({ role: message.role });
        return;
      case "your_task":
        this.#changeMatch({ task: message.task });
        return;
      case "task_opened": {
        const opened = message.task;
        const others = match.openedTasks.filter((task) => task.name !== opened.name);
        this.#changeMatch({
          openedTasks: [...others, opened],
          task: match.task?.name === opened.name ? null : match.task,
        });
        return;
      }
      case "pm_message":
        this.#changeMatch(
          message.callout
            ? { callout: message.said.text }
            : { pm: { said: message.said, phase: match.phase } },
        );
        return;
      case "imwong_unlocked":
        this.#changeMatch({ imwong: { ...match.imwong, unlocked: true, canAsk: true } });
        return;
      case "imwong_answer":
        this.#answered("imwong");
        this.#changeMatch({
          imwong: { unlocked: true, canAsk: false, asking: false, answer: message.answer },
        });
        return;
      case "twist_peek":
        this.#changeMatch({ nextTwist: message.rule });
        return;
      case "secret_edit_tools": {
        const done = message.until === null;
        if (done) this.#answered("secret_edit");
        this.#changeMatch({ secretEditUntil: message.until, secretEditDone: done, target: null });
        return;
      }
      case "target_code": {
        this.#answered("secret_edit");
        const { player_id, task, code } = message;
        this.#changeMatch({ target: { player_id, task, code } });
        return;
      }
      case "test_result":
        this.#answered("tests");
        this.#changeMatch({
          tests: {
            task: message.task,
            running: false,
            results: message.results,
            printed: message.printed,
          },
        });
        return;
      case "standup_data":
        this.#changeMatch({
          scores: message.standup.scores,
          owners: ownersFrom(match.owners, message.standup.scores, null),
        });
        return;
      case "vote_result":
        this.#changeMatch({ votedOut: message.out });
        return;
      case "game_over":
        this.#changeMatch({
          result: message.result,
          owners: ownersFrom(match.owners, null, message.result),
        });
        return;
    }
  }

  #answered(about: Asked): void {
    if (this.#asked === about) this.#asked = null;
  }

  #lost(code: number): void {
    if (code === CLOSED_BY_OTHER_TAB) {
      this.#drop();
      this.#set({ page: "elsewhere" });
    } else if (code === NOT_IN_ROOM) {
      const match = this.#state.page === "room" ? this.#state.match : null;
      const removed = match && match.phase !== "results";
      this.#goHome(this.#leaving ? null : removed ? REMOVED : ROOM_GONE);
    } else {
      this.#show({ online: false });
      this.#later(() => this.#connect());
    }
  }

  #later(action: () => void): void {
    const wait = RETRY_AFTER[Math.min(this.#failures, RETRY_AFTER.length - 1)];
    this.#failures++;
    clearTimeout(this.#retry);
    this.#retry = setTimeout(action, wait);
  }
}

function ownersFrom(
  known: Record<string, string>,
  scores: TaskScore[] | null | undefined,
  result: Result | null,
): Record<string, string> {
  const owners = { ...known };
  for (const { task, player_id } of [...(scores ?? []), ...(result?.tasks ?? [])]) {
    owners[task] = player_id;
  }
  return owners;
}
