import * as Y from "yjs";
import type { CodeMessage, Game, GameState, Task } from "../client";
import { clearBackups, readBackup, writeBackup } from "./_backup";

/** Where the text lives in each Yjs document. The server uses the same name. */
export const TEXT = "code";
/** Edits are sent this long after typing stops, in milliseconds. */
const SEND_AFTER = 300;
/** Cursor moves are sent at most this often, in milliseconds. */
const CURSOR_EVERY = 100;
/** Marks changes that came from the server, so they aren't sent back. */
const FROM_SERVER = "server";

export interface SaveStatus {
  saved: boolean;
  /** Why the server refused the code, if it did. */
  refused?: string;
}

export interface RemoteCursor {
  player: string;
  anchor: number;
  head: number;
}

interface Entry {
  doc: Y.Doc;
  /** The phase this copy belongs to. A new phase starts again from the server's copy. */
  phase: string;
  /** The task as the server last sent it. */
  view: Task;
  /** Which edits the server has, by Yjs client. */
  server: Map<number, number>;
  /** Changed since it was last sent. */
  dirty: boolean;
  /** Edits sent that the server hasn't answered yet. */
  sending: number;
  refused: string | null;
  timer: ReturnType<typeof setTimeout> | undefined;
  /** Other players' cursors, kept stable while the text changes. */
  cursors: Map<string, { anchor: Y.RelativePosition; head: Y.RelativePosition }>;
}

/**
 * The code of every task you can see, kept in step with the server. Edits save by themselves,
 * and the browser keeps a copy until the server has them.
 */
export class Codes {
  #game: Game;
  #entries = new Map<string, Entry>();
  #listeners = new Set<() => void>();
  #seen = new WeakSet<Task>();
  #room: string | null = null;
  #cleared: string | null = null;
  #cursorTimer: ReturnType<typeof setTimeout> | undefined;
  #nextCursor: { task: string; anchor: number; head: number } | null = null;
  #lastCursorAt = 0;

  constructor(game: Game) {
    this.#game = game;
    game.subscribe(() => this.#follow(game.current()));
    game.listenToCode((message) => this.#hear(message));
    if (typeof window !== "undefined") {
      // Send anything unsent before the tab closes or refreshes
      window.addEventListener("pagehide", () => this.#sendAll());
    }
    this.#follow(game.current());
  }

  readonly subscribe = (listener: () => void): (() => void) => {
    this.#listeners.add(listener);
    return () => this.#listeners.delete(listener);
  };

  /** The shared document for a task, or null if you can't see it. */
  doc(task: string): Y.Doc | null {
    return this.#entries.get(task)?.doc ?? null;
  }

  status(task: string): SaveStatus {
    const entry = this.#entries.get(task);
    if (!entry) return { saved: true };
    if (entry.refused) return { saved: false, refused: entry.refused };
    return { saved: !entry.dirty && entry.sending === 0 };
  }

  cursors(task: string): RemoteCursor[] {
    const entry = this.#entries.get(task);
    if (!entry) return [];
    const found: RemoteCursor[] = [];
    for (const [player, place] of entry.cursors) {
      const anchor = Y.createAbsolutePositionFromRelativePosition(place.anchor, entry.doc);
      const head = Y.createAbsolutePositionFromRelativePosition(place.head, entry.doc);
      if (anchor && head) found.push({ player, anchor: anchor.index, head: head.index });
    }
    return found;
  }

  /** Tell others where your cursor is in an opened task. */
  moveCursor(task: string, anchor: number, head: number): void {
    this.#nextCursor = { task, anchor, head };
    clearTimeout(this.#cursorTimer);
    const wait = Math.max(0, this.#lastCursorAt + CURSOR_EVERY - Date.now());
    this.#cursorTimer = setTimeout(() => this.#sendCursor(), wait);
  }

  #changed(): void {
    for (const listener of this.#listeners) listener();
  }

  /** Load any task the server has sent since last time, and forget finished ones. */
  #follow(state: GameState): void {
    const match = state.page === "room" ? state.match : null;
    const me =
      state.page === "room" ? state.room.players.find((p) => p.player_id === state.me) : null;
    // Nobody needs the browser's copy once you can't edit any more
    const finished = !match || match.result || me?.status === "voted_out";
    if (finished && this.#room && this.#cleared !== this.#room) {
      this.#cleared = this.#room;
      clearBackups();
    }
    if (state.page !== "room" || !match) {
      this.#room = null;
      if (this.#entries.size) {
        this.#entries.clear();
        this.#changed();
      }
      return;
    }
    this.#room = state.room.room_id;
    for (const task of [match.task, ...match.openedTasks]) {
      if (task && !this.#seen.has(task)) {
        this.#seen.add(task);
        this.#load(task, match.phase);
      }
    }
  }

  #load(view: Task, phase: string): void {
    const room = this.#room;
    const server = fromBase64(view.code);
    const old = this.#entries.get(view.name);
    let entry: Entry;
    if (old && view.editable && old.phase === phase) {
      // Same phase, so keep anything typed here that the server doesn't have yet
      Y.applyUpdate(old.doc, server, FROM_SERVER);
      entry = old;
      entry.view = view;
    } else {
      if (old) clearTimeout(old.timer);
      entry = this.#create(view, phase, server);
      this.#entries.set(view.name, entry);
    }
    entry.server = Y.decodeStateVector(Y.encodeStateVectorFromUpdate(server));
    entry.sending = 0;
    this.#changed();

    if (!view.editable || !room) return;
    const backup = readBackup(room, view.name);
    // A copy from an earlier phase is thrown away: nobody can add code after time is up
    if (backup && backup.phase === phase) Y.applyUpdate(entry.doc, backup.update, FROM_SERVER);
    this.#keep(entry);
    // Always send once, because deletions don't show up in the server's state vector
    entry.dirty = true;
    this.#sendSoon(entry, 0);
  }

  #create(view: Task, phase: string, server: Uint8Array): Entry {
    const doc = new Y.Doc();
    Y.applyUpdate(doc, server, FROM_SERVER);
    const entry: Entry = {
      doc,
      phase,
      view,
      server: new Map(),
      dirty: false,
      sending: 0,
      refused: null,
      timer: undefined,
      cursors: new Map(),
    };
    doc.on("update", (_: Uint8Array, origin: unknown) => {
      if (origin === FROM_SERVER || this.#entries.get(view.name) !== entry) return;
      entry.dirty = true;
      this.#keep(entry);
      this.#sendSoon(entry, SEND_AFTER);
      this.#changed();
    });
    return entry;
  }

  /** Keep a copy in the browser, in case the tab closes first. */
  #keep(entry: Entry): void {
    if (!this.#room || !entry.view.editable) return;
    const update = Y.encodeStateAsUpdate(entry.doc);
    writeBackup(this.#room, entry.view.name, { phase: entry.phase, update });
  }

  #sendSoon(entry: Entry, wait: number): void {
    clearTimeout(entry.timer);
    entry.timer = setTimeout(() => this.#send(entry), wait);
  }

  #send(entry: Entry): void {
    clearTimeout(entry.timer);
    if (!entry.dirty || !entry.view.editable) return;
    const update = Y.encodeStateAsUpdate(entry.doc, encodeStateVector(entry.server));
    const sent = this.#game.sendCode({
      type: "task_edit",
      task: entry.view.name,
      update: toBase64(update),
    });
    // If there's no connection, it's sent after reconnecting, when the server sends the task again
    if (!sent) return;
    entry.dirty = false;
    entry.sending++;
    this.#changed();
  }

  #sendAll(): void {
    for (const entry of this.#entries.values()) this.#send(entry);
  }

  #sendCursor(): void {
    const cursor = this.#nextCursor;
    if (!cursor) return;
    // Edits first, so the server and everyone else count positions in the same text
    const entry = this.#entries.get(cursor.task);
    if (entry) this.#send(entry);
    if (this.#game.sendCode({ type: "cursor", ...cursor })) {
      this.#nextCursor = null;
      this.#lastCursorAt = Date.now();
    }
  }

  #hear(message: CodeMessage): void {
    if (message.type === "error") {
      if (message.error !== "CODE_TOO_LONG") return;
      // Only edits are refused for this, and the server answers them in order
      const entry = [...this.#entries.values()].find((e) => e.sending > 0);
      if (!entry) return;
      entry.sending--;
      entry.refused = message.message;
      entry.dirty = true; // Sent again with the next change
      this.#changed();
      return;
    }
    const entry = this.#entries.get(message.task);
    if (message.type === "code_saved") {
      if (!entry) return;
      entry.sending = Math.max(0, entry.sending - 1);
      entry.server = Y.decodeStateVector(fromBase64(message.state));
      if (entry.sending === 0) entry.refused = null;
      // Something the server should have is missing, so send it again
      if (entry.sending === 0 && ahead(entry.doc, entry.server)) {
        entry.dirty = true;
        this.#sendSoon(entry, 0);
      }
      this.#changed();
    } else if (message.type === "task_edit") {
      if (!entry) return;
      const update = fromBase64(message.update);
      Y.applyUpdate(entry.doc, update, FROM_SERVER);
      const added = Y.decodeStateVector(Y.encodeStateVectorFromUpdate(update));
      for (const [client, clock] of added) {
        entry.server.set(client, Math.max(clock, entry.server.get(client) ?? 0));
      }
      this.#changed();
    } else if (message.type === "cursor") {
      // Each player has one cursor, so it leaves any other task
      for (const other of this.#entries.values()) other.cursors.delete(message.player_id);
      if (entry) {
        const text = entry.doc.getText(TEXT);
        entry.cursors.set(message.player_id, {
          anchor: Y.createRelativePositionFromTypeIndex(text, clamp(message.anchor, text.length)),
          head: Y.createRelativePositionFromTypeIndex(text, clamp(message.head, text.length)),
        });
      }
      this.#changed();
    }
  }
}

/** True if the document has edits beyond what the server has. */
function ahead(doc: Y.Doc, server: Map<number, number>): boolean {
  for (const [client, clock] of Y.decodeStateVector(Y.encodeStateVector(doc))) {
    if (clock > (server.get(client) ?? 0)) return true;
  }
  return false;
}

function encodeStateVector(vector: Map<number, number>): Uint8Array {
  // Yjs has no public way to encode a map, so write it the same way it does
  const bytes: number[] = [];
  const write = (value: number) => {
    let rest = value;
    while (rest > 0x7f) {
      bytes.push(0x80 | (rest & 0x7f));
      rest = Math.floor(rest / 128);
    }
    bytes.push(rest);
  };
  write(vector.size);
  for (const [client, clock] of vector) {
    write(client);
    write(clock);
  }
  return new Uint8Array(bytes);
}

const clamp = (value: number, most: number) => Math.max(0, Math.min(value, most));

function toBase64(bytes: Uint8Array): string {
  let text = "";
  for (const byte of bytes) text += String.fromCharCode(byte);
  return btoa(text);
}

function fromBase64(text: string): Uint8Array {
  return Uint8Array.from(atob(text), (character) => character.charCodeAt(0));
}
