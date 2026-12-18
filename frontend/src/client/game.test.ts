import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { Game, type Room } from ".";

class FakeSocket {
  static all: FakeSocket[] = [];
  static get last(): FakeSocket {
    const socket = FakeSocket.all.at(-1);
    if (!socket) throw new Error("Nothing connected");
    return socket;
  }
  onmessage: ((event: { data: string }) => void) | null = null;
  onclose: ((event: { code: number }) => void) | null = null;
  static readonly OPEN = 1;
  readyState = 1;
  close = vi.fn();
  send = vi.fn();
  constructor(readonly url: string) {
    FakeSocket.all.push(this);
  }
  hear(message: object) {
    this.onmessage?.({ data: JSON.stringify(message) });
  }
}

const room: Room = {
  room_id: "ABCDEF",
  phase: "lobby",
  host: "p1",
  players: [{ player_id: "p1", nickname: "Ann", status: "connected" }],
  settings: {
    round_1: 240,
    standup_1: 90,
    round_2: 240,
    standup_2: 150,
    round_3: 240,
    final_standup: 90,
    repair: 180,
    company: "random",
  },
  expires_at: 2000,
};
const sync = {
  type: "state_sync",
  server_time: 1000,
  player_id: "p1",
  room,
  timer_ranges: {
    round: { low: 120, high: 600 },
    standup: { low: 30, high: 300 },
    repair: { low: 60, high: 300 },
  },
  min_players: 4,
};

let answers: Record<string, () => Promise<Response>>;
const reply = (body: object, status = 200) => Promise.resolve(Response.json(body, { status }));
const refuse = (error: string, message: string) => reply({ error, message }, 409);

beforeEach(() => {
  vi.useFakeTimers();
  FakeSocket.all = [];
  answers = { "/me": () => reply({ seat: { player_id: "p1", room } }) };
  vi.stubGlobal("WebSocket", FakeSocket);
  vi.stubGlobal(
    "fetch",
    vi.fn((path: string) => answers[path]?.() ?? Promise.reject(new Error("offline"))),
  );
});

afterEach(() => {
  localStorage.clear();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

async function inRoom(): Promise<Game> {
  const game = new Game();
  await game.open();
  FakeSocket.last.hear(sync);
  return game;
}

function settingsOf(game: Game) {
  const state = game.current();
  if (state.page !== "room") throw new Error("Not in a room");
  return state.room.settings;
}

test("without a seat you start at home", async () => {
  answers["/me"] = () => reply({ seat: null });
  const game = new Game();
  await game.open();
  expect(game.current()).toEqual({ page: "home", notice: null });
  expect(FakeSocket.all).toHaveLength(0);
});

test("with a seat you return to your room", async () => {
  const game = await inRoom();
  expect(game.current()).toMatchObject({ page: "room", me: "p1", online: true, room });
});

test("opening keeps trying while the server is down", async () => {
  const back = answers["/me"];
  delete answers["/me"];
  const game = new Game();
  await game.open();
  expect(game.current().page).toBe("connecting");
  answers["/me"] = back as () => Promise<Response>;
  await vi.advanceTimersByTimeAsync(500);
  FakeSocket.last.hear(sync);
  expect(game.current().page).toBe("room");
});

test("a lost connection reconnects by itself and keeps showing the room", async () => {
  const game = await inRoom();
  FakeSocket.last.onclose?.({ code: 1006 });
  expect(game.current()).toMatchObject({ page: "room", online: false });
  await vi.advanceTimersByTimeAsync(500);
  expect(FakeSocket.all).toHaveLength(2);
  FakeSocket.last.hear(sync);
  expect(game.current()).toMatchObject({ page: "room", online: true });
});

test("another tab taking over stops this one until you ask for it back", async () => {
  const game = await inRoom();
  FakeSocket.last.onclose?.({ code: 4001 });
  await vi.advanceTimersByTimeAsync(60_000);
  expect(game.current().page).toBe("elsewhere");
  expect(FakeSocket.all).toHaveLength(1);
  game.takeOver();
  FakeSocket.last.hear(sync);
  expect(game.current().page).toBe("room");
});

test("losing your room sends you home and says why", async () => {
  const game = await inRoom();
  FakeSocket.last.onclose?.({ code: 4002 });
  expect(game.current()).toMatchObject({ page: "home", notice: expect.stringMatching(/room/) });
});

test("leaving needs no explanation, even if the server closes the connection first", async () => {
  const game = await inRoom();
  answers["/leave"] = () => {
    FakeSocket.last.onclose?.({ code: 4002 });
    return reply({ success: true });
  };
  expect(await game.leave()).toBeNull();
  expect(game.current()).toEqual({ page: "home", notice: null });
});

test("joining connects, and a refusal is passed on", async () => {
  answers["/me"] = () => reply({ seat: null });
  answers["/join"] = () => refuse("ROOM_FULL", "This room already has 6 players.");
  const game = new Game();
  await game.open();
  expect(await game.join("ABCDEF", "Ann")).toEqual({
    code: "ROOM_FULL",
    message: "This room already has 6 players.",
  });
  expect(game.current().page).toBe("home");

  answers["/join"] = () => reply({ player_id: "p1", room });
  expect(await game.join("ABCDEF", "Ann")).toBeNull();
  FakeSocket.last.hear(sync);
  expect(game.current().page).toBe("room");
});

test("if another tab already has a seat, joining shows that room", async () => {
  answers["/join"] = () => refuse("ALREADY_IN_ROOM", "Leave your current room first.");
  const game = new Game();
  expect(await game.join("ABCDEF", "Ann")).toBeNull();
  expect(FakeSocket.all).toHaveLength(1);
});

test.each([
  ["no answer", () => Promise.reject(new Error("offline"))],
  ["a web page instead of an answer", () => Promise.resolve(new Response("<h1>Bad gateway</h1>"))],
  ["an unexpected error", () => reply({ detail: "Not Found" }, 404)],
])("%s gives a message people can understand", async (_, answer) => {
  answers["/create"] = answer;
  expect(await new Game().create("Ann")).toMatchObject({
    code: "NO_ANSWER",
    message: expect.stringMatching(/Can't reach/),
  });
});

test("picked settings show at once, and quick changes don't undo each other", async () => {
  const game = await inRoom();
  const sent: object[] = [];
  vi.mocked(fetch).mockImplementation((_, options) => {
    const body = JSON.parse(String(options?.body)) as object;
    sent.push(body);
    return reply(body);
  });
  const first = game.changeSettings({ repair: 60 });
  const second = game.changeSettings({ company: "blaute" });
  expect(settingsOf(game)).toMatchObject({ repair: 60, company: "blaute" });
  FakeSocket.last.hear({ type: "room_updated", room }); // Old news, sent before the changes
  expect(settingsOf(game)).toMatchObject({ repair: 60, company: "blaute" });
  await Promise.all([first, second]);
  expect(sent.at(-1)).toEqual({ ...room.settings, repair: 60, company: "blaute" });
  expect(settingsOf(game)).toEqual({ ...room.settings, repair: 60, company: "blaute" });
});

test("refused settings go back to what they were", async () => {
  const game = await inRoom();
  answers["/settings"] = () => refuse("BAD_INPUT", "A timer is outside its allowed range.");
  expect(await game.changeSettings({ repair: 1 })).toMatchObject({ code: "BAD_INPUT" });
  expect(settingsOf(game)).toEqual(room.settings);
});

const task = {
  name: "deliver",
  requirements: ["Deliver it."],
  starter_code: "",
  tests: [],
  code: "",
  editable: true,
};
const started = {
  ...sync,
  room: { ...room, phase: "standup_2" },
  match: {
    phase: "standup_2",
    ends_at: 1100,
    company: "geronimos",
    role: "civilian",
    task,
    opened_tasks: [],
    standup: { scores: [] },
    my_vote: null,
    result: null,
  },
};

async function inMatch(): Promise<Game> {
  const game = await inRoom();
  FakeSocket.last.hear(started);
  return game;
}

function matchOf(game: Game) {
  const state = game.current();
  if (state.page !== "room" || !state.match) throw new Error("Not in a match");
  return state.match;
}

test("when the match starts, the browser asks for everything it may now see", async () => {
  await inRoom();
  FakeSocket.last.hear({ type: "room_updated", room: { ...room, phase: "briefing" } });
  expect(FakeSocket.all).toHaveLength(2);
});

test("a refused vote goes back to the one before", async () => {
  const game = await inMatch();
  expect(matchOf(game).myVote).toBeUndefined();
  game.vote(null);
  game.vote("p2");
  expect(FakeSocket.last.send).toHaveBeenLastCalledWith('{"type":"vote","target":"p2"}');
  expect(matchOf(game).myVote).toBe("p2");
  FakeSocket.last.hear({ type: "error", error: "BAD_INPUT", message: "No." });
  expect(matchOf(game).myVote).toBeNull();
  expect(game.current()).toMatchObject({ refusal: { message: "No." } });
});

test("a late edit being refused doesn't show on the standup", async () => {
  const game = await inMatch();
  FakeSocket.last.hear({ type: "error", error: "NOT_NOW", message: "Too late." });
  expect(game.current()).toMatchObject({ refusal: null });
});

test("a new phase forgets the vote, but the same phase with a new end doesn't", async () => {
  const game = await inMatch();
  game.vote("p2");
  FakeSocket.last.hear({ type: "phase_changed", phase: "standup_2", ends_at: 1050 });
  expect(matchOf(game)).toMatchObject({ endsAt: 1050, myVote: "p2" });
  FakeSocket.last.hear({ type: "phase_changed", phase: "round_3", ends_at: 1400 });
  expect(matchOf(game)).toMatchObject({ phase: "round_3", myVote: undefined, scores: null });
});

test("your own task stops being private once it's opened", async () => {
  const game = await inMatch();
  FakeSocket.last.hear({ type: "task_opened", task });
  FakeSocket.last.hear({ type: "task_opened", task }); // Sent again each round
  expect(matchOf(game).task).toBeNull();
  expect(matchOf(game).openedTasks).toHaveLength(1);
});

test("coming back too late says why you're not in the match", async () => {
  await inMatch();
  answers["/me"] = () => reply({ seat: null });
  const later = new Game();
  await later.open();
  expect(later.current()).toMatchObject({ notice: expect.stringMatching(/more than 2 minutes/) });
  const again = new Game();
  await again.open();
  expect(again.current()).toEqual({ page: "home", notice: null });
});
