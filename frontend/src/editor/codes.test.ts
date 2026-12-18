import { afterEach, beforeEach, expect, test, vi } from "vitest";
import * as Y from "yjs";
import type { CodeAction, CodeMessage, Game, GameState } from "../client";
import { Codes } from ".";

const encode = (bytes: Uint8Array) => btoa(String.fromCharCode(...bytes));
const decode = (text: string) => Uint8Array.from(atob(text), (c) => c.charCodeAt(0));

/** A server with one task, which keeps the edits it's sent unless `refuses` is set. */
class FakeServer {
  readonly doc = new Y.Doc();
  refuses: "silently" | "too long" | null = null;
  #state: GameState = { page: "connecting" };
  #listeners: (() => void)[] = [];
  #hear: (message: CodeMessage) => void = () => undefined;

  constructor() {
    this.doc.getText("code").insert(0, "start");
  }
  get text() {
    return this.doc.getText("code").toJSON();
  }
  /** A new page, as after a refresh. */
  open(phase: string, editable = true): Codes {
    this.#listeners = [];
    const codes = new Codes({
      current: () => this.#state,
      subscribe: (listener: () => void) => this.#listeners.push(listener),
      listenToCode: (listener: (message: CodeMessage) => void) => (this.#hear = listener),
      sendCode: (action: CodeAction) => this.#receive(action),
    } as unknown as Game);
    this.sync(phase, editable);
    return codes;
  }
  sync(phase: string, editable = true) {
    const task = { name: "deliver", editable, code: encode(Y.encodeStateAsUpdate(this.doc)) };
    this.#state = {
      page: "room",
      me: "p1",
      room: { room_id: "ABCDEF", players: [{ player_id: "p1", status: "connected" }] },
      match: { phase, task, openedTasks: [], result: null },
    } as unknown as GameState;
    for (const listener of this.#listeners) listener();
  }
  say(message: CodeMessage) {
    this.#hear(message);
  }
  /** Real answers never arrive while the browser is still sending. */
  #answer(message: CodeMessage) {
    setTimeout(() => this.say(message), 10);
  }
  #receive(action: CodeAction): boolean {
    if (action.type !== "task_edit" || this.refuses === "silently") return true;
    if (this.refuses === "too long") {
      this.#answer({ type: "error", error: "CODE_TOO_LONG", message: "Too long." });
      return true;
    }
    Y.applyUpdate(this.doc, decode(action.update));
    const state = encode(Y.encodeStateVector(this.doc));
    this.#answer({ type: "code_saved", task: "deliver", state });
    return true;
  }
}

const textOf = (codes: Codes) => codes.doc("deliver")?.getText("code");

let server: FakeServer;
beforeEach(() => {
  vi.useFakeTimers();
  server = new FakeServer();
});
afterEach(() => {
  vi.useRealTimers();
  localStorage.clear();
});

test("typing is saved soon after", () => {
  const codes = server.open("round_1");
  vi.runAllTimers();
  textOf(codes)?.insert(0, "re");
  expect(codes.status("deliver")).toEqual({ saved: false });
  vi.advanceTimersByTime(500);
  expect(server.text).toBe("restart");
  expect(codes.status("deliver")).toEqual({ saved: true });
});

test("unsent typing and deleting come back after a refresh in the same round", () => {
  const codes = server.open("round_1");
  vi.runAllTimers();
  server.refuses = "silently";
  textOf(codes)?.insert(5, "ed");
  textOf(codes)?.delete(0, 1);
  vi.runAllTimers();
  server.refuses = null;
  const after = server.open("round_1");
  expect(textOf(after)?.toJSON()).toBe("tarted");
  vi.runAllTimers();
  expect(server.text).toBe("tarted");
});

test.each([
  ["in the next round", "round_2", true],
  ["once it's locked", "round_1", false],
])("unsent typing never comes back %s", (_, phase, editable) => {
  const codes = server.open("round_1");
  vi.runAllTimers();
  server.refuses = "silently";
  textOf(codes)?.insert(0, "late ");
  vi.runAllTimers();
  server.refuses = null;
  expect(textOf(server.open(phase, editable))?.toJSON()).toBe("start");
  vi.runAllTimers();
  expect(server.text).toBe("start");
});

test("a page left open also drops unsent typing when a new round starts", () => {
  const codes = server.open("round_1");
  vi.runAllTimers();
  server.refuses = "silently";
  textOf(codes)?.insert(0, "late ");
  vi.runAllTimers();
  server.refuses = null;
  server.sync("round_2");
  vi.runAllTimers();
  expect(textOf(codes)?.toJSON()).toBe("start");
  expect(server.text).toBe("start");
});

test("code that's too long says so, and saves once it's shorter", () => {
  const codes = server.open("round_1");
  vi.runAllTimers();
  server.refuses = "too long";
  textOf(codes)?.insert(0, "long ");
  vi.runAllTimers();
  expect(codes.status("deliver")).toEqual({ saved: false, refused: "Too long." });
  server.refuses = null;
  textOf(codes)?.delete(0, 5);
  vi.runAllTimers();
  expect(codes.status("deliver")).toEqual({ saved: true });
  expect(server.text).toBe("start");
});

test("other cursors stay on the same letter while the text changes", () => {
  const codes = server.open("round_1");
  vi.runAllTimers();
  server.say({ type: "cursor", task: "deliver", player_id: "p2", anchor: 2, head: 2 });
  textOf(codes)?.insert(0, "re");
  expect(codes.cursors("deliver")).toEqual([{ player: "p2", anchor: 4, head: 4 }]);
});
