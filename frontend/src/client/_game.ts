import type { components } from "./_contract";

type Schemas = components["schemas"];
export type Room = Schemas["RoomView"];
export type Player = Schemas["PlayerView"];
export type Settings = Schemas["Settings"];
export type Company = Settings["company"];
export type TimerRanges = Schemas["TimerRanges"];
export type ErrorCode = Schemas["ErrorCode"];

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
}

export type GameState =
  | { page: "connecting" }
  /** `notice` says why you're back here, if you didn't choose to be. */
  | { page: "home"; notice: string | null }
  | InRoom
  /** Another tab took over. */
  | { page: "elsewhere" };

const CLOSED_BY_OTHER_TAB = 4001;
const NOT_IN_ROOM = 4002;
const RETRY_AFTER = [500, 1000, 2000, 4000]; // Milliseconds. Stays at the last one

const NO_ANSWER: Refusal = {
  code: "NO_ANSWER",
  message: "Can't reach the game server. Check your internet and try again.",
};
const ROOM_GONE = "You're no longer in that room. It may have run out of time.";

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
    else this.#set({ page: "home", notice: null });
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

  /** Play in this tab, after another one took over. */
  takeOver(): void {
    this.#set({ page: "connecting" });
    this.#connect();
  }

  #set(state: GameState): void {
    this.#state = state;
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

  #hear(message: Schemas["ServerMessage"]): void {
    if (message.type === "state_sync") {
      this.#failures = 0;
      this.#room = message.room;
      this.#state = {
        page: "room",
        me: message.player_id,
        room: message.room,
        timerRanges: message.timer_ranges,
        minPlayers: message.min_players,
        clockOffset: message.server_time - Date.now() / 1000,
        online: true,
      };
      this.#show();
    } else if (message.type === "room_updated") {
      this.#room = message.room;
      this.#show();
    }
  }

  #lost(code: number): void {
    if (code === CLOSED_BY_OTHER_TAB) {
      this.#drop();
      this.#set({ page: "elsewhere" });
    } else if (code === NOT_IN_ROOM) {
      this.#goHome(this.#leaving ? null : ROOM_GONE);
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
