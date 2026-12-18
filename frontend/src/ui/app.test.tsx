import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import type { ErrorCode, Game, GameState, InRoom, MatchState, Refusal, Result } from "../client";
import type { Codes } from "../editor";
import { App } from ".";

const lobby: InRoom = {
  page: "room",
  me: "p1",
  online: true,
  match: null,
  refusal: null,
  minPlayers: 4,
  clockOffset: 0,
  timerRanges: {
    round: { low: 120, high: 600 },
    standup: { low: 30, high: 300 },
    repair: { low: 60, high: 300 },
  },
  room: {
    room_id: "K7WQ3P",
    phase: "lobby",
    host: "p1",
    players: ["Ann", "Bo", "Cy", "Di"].map((nickname, i) => ({
      player_id: `p${i + 1}`,
      nickname,
      status: "connected",
    })),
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
    expires_at: Date.now() / 1000 + 600,
  },
};

const actions = {
  create: vi.fn<Game["create"]>(),
  join: vi.fn<Game["join"]>(),
  leave: vi.fn<Game["leave"]>(),
  start: vi.fn<Game["start"]>(),
  changeSettings: vi.fn<Game["changeSettings"]>(),
  takeOver: vi.fn<Game["takeOver"]>(),
  askImwong: vi.fn<Game["askImwong"]>(),
  viewTarget: vi.fn<Game["viewTarget"]>(),
  editSecretly: vi.fn<Game["editSecretly"]>(),
};

function show(state: GameState) {
  const game = { ...actions, current: () => state, subscribe: () => () => undefined };
  const codes = {
    subscribe: () => () => undefined,
    doc: () => null,
    status: () => ({ saved: true }),
    cursors: () => [],
  };
  return render(<App game={game as unknown as Game} codes={codes as unknown as Codes} />);
}
const home: GameState = { page: "home", notice: null };
const button = (name: string) => screen.getByRole<HTMLButtonElement>("button", { name });

beforeEach(() => {
  Object.defineProperty(document, "fonts", {
    configurable: true,
    value: { load: () => new Promise(() => undefined) },
  });
  HTMLCanvasElement.prototype.getContext = () => null;
  vi.stubGlobal("matchMedia", () => ({
    matches: false,
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
    addListener: () => undefined,
    removeListener: () => undefined,
  }));
  for (const action of Object.values(actions)) action.mockReset().mockResolvedValue(null as never);
});
afterEach(() => {
  cleanup();
  localStorage.clear();
});

const REFUSALS: Record<ErrorCode, string> = {
  ROOM_NOT_FOUND: "No room has that code.",
  ROOM_FULL: "This room already has 6 players.",
  NAME_TAKEN: "Someone in this room already has that nickname.",
  ALREADY_IN_ROOM: "Leave your current room first.",
  NOT_IN_ROOM: "You're not in a room.",
  MATCH_STARTED: "The match has already started.",
  NOT_HOST: "Only the host can do that.",
  BAD_PLAYER_COUNT: "You need at least 4 connected players.",
  TOO_FAST: "Wait a moment before trying again.",
  BAD_INPUT: "Pick a nickname of 1 to 16 characters.",
  WRONG_SITE: "That request came from another website.",
  NOT_NOW: "Code can't be changed or tested right now.",
  CODE_TOO_LONG: "Code can be at most 8 KB.",
  LINE_CHANGED: "That line has just been changed.",
};

test.each(Object.entries(REFUSALS))("joining shows a message for %s", async (code, message) => {
  actions.join.mockResolvedValue({ code, message } as Refusal);
  show(home);
  await userEvent.type(screen.getByLabelText("Your name"), "Ann");
  await userEvent.type(screen.getByLabelText("Room code"), "k7w q3p");
  await userEvent.click(button("Join"));
  expect(actions.join).toHaveBeenCalledWith("K7WQ3P", "Ann");
  const shown = code === "BAD_INPUT" ? /That name won't work/ : message;
  expect(screen.getByRole("alert").textContent).toMatch(shown);
});

test.each(Object.entries(REFUSALS))("the lobby shows a message for %s", async (code, message) => {
  actions.start.mockResolvedValue({ code, message } as Refusal);
  show(lobby);
  await userEvent.click(button("Start"));
  expect(screen.getByRole("alert").textContent).toContain(message);
});

test("a missing name or a short code is caught before asking the server", async () => {
  show(home);
  await userEvent.click(button("Create a room"));
  expect(screen.getByRole("alert").textContent).toMatch(/name first/);
  await userEvent.type(screen.getByLabelText("Your name"), "Ann");
  await userEvent.type(screen.getByLabelText("Room code"), "K7{Enter}");
  expect(screen.getByRole("alert").textContent).toMatch(/6 characters/);
  expect(actions.create).not.toHaveBeenCalled();
  expect(actions.join).not.toHaveBeenCalled();
});

test("names stop at 12 characters and are remembered", async () => {
  show(home);
  await userEvent.type(screen.getByLabelText("Your name"), "Bartholomew the Third{Enter}");
  expect(actions.create).toHaveBeenCalledWith("Bartholomew ");
  cleanup();
  show(home);
  expect(screen.getByLabelText<HTMLInputElement>("Your name").value).toBe("Bartholomew");
});

test("the host can change settings and start", async () => {
  show(lobby);
  await userEvent.selectOptions(screen.getByLabelText("Company"), "mvideo");
  expect(actions.changeSettings).toHaveBeenLastCalledWith({ company: "mvideo" });
  expect(button("Start").disabled).toBe(false);
});

test("a slider shows the time while dragging, and saves once when let go", () => {
  show(lobby);
  const slider = screen.getByLabelText<HTMLInputElement>("Standup 2");
  for (const value of ["155", "170", "185"]) fireEvent.input(slider, { target: { value } });
  screen.getByText("3 min 5 sec");
  expect(actions.changeSettings).not.toHaveBeenCalled();
  fireEvent(slider, new Event("change", { bubbles: true }));
  expect(actions.changeSettings.mock.calls).toEqual([[{ standup_2: 185 }]]);
});

test("everyone else can only look", () => {
  show({ ...lobby, me: "p2" });
  expect(screen.queryByRole("combobox")).toBeNull();
  expect(screen.queryByRole("slider")).toBeNull();
  expect(screen.queryByRole("button", { name: "Start" })).toBeNull();
  screen.getByText("2 min 30 sec");
  screen.getByText("Waiting for Ann to start");
});

test("start waits for 4 connected players", () => {
  const players = lobby.room.players.map((player, i) =>
    i === 3 ? { ...player, status: "reconnecting" as const } : player,
  );
  show({ ...lobby, room: { ...lobby.room, players } });
  expect(button("Start").disabled).toBe(true);
  screen.getByText("Waiting for 1 more player");
});

test.each([
  ["home page", home],
  ["lobby", lobby],
])("how to play on the %s keeps the game's secrets", (_, state) => {
  show(state);
  const words = screen.getByRole("region", { name: "How to play" }).textContent;
  expect(words).not.toMatch(/imwong|chatbot|\bAI\b|secret|edit|hidden|twist/i);
});

const quietMatch: MatchState = {
  phase: "round_3",
  endsAt: null,
  company: "geronimos",
  role: "civilian",
  task: null,
  openedTasks: [],
  scores: null,
  owners: {},
  myVote: undefined,
  votedOut: undefined,
  tests: null,
  result: null,
  pm: null,
  callout: null,
  imwong: { unlocked: false, canAsk: false, asking: false, answer: null },
  nextTwist: null,
  secretEditUntil: null,
  secretEditDone: false,
  target: null,
};

const results = (changes: Partial<Result>): InRoom => ({
  ...lobby,
  room: { ...lobby.room, phase: "results" },
  match: {
    ...quietMatch,
    phase: "results",
    result: {
      winner: "imposter",
      reason: "system_tests",
      imposter: "p2",
      orders: null,
      orders_to_win: 16,
      tasks: [],
      secret_edit: null,
      ending: "Our flower has wilted.",
      ...changes,
    },
  },
});

test.each([
  ["imposter", "early_vote", "Imposters win", "wasn't voted out"],
  ["civilians", "early_vote", "Shipped it!", "was voted out"],
  ["civilians", "imposter_left", "Shipped it!", "The imposter left"],
  ["imposter", "too_few_players", "Imposters win", "Too few players"],
] as const)("results: %s win by %s", (winner, reason, headline, why) => {
  show(results({ winner, reason }));
  expect(screen.getByRole("heading", { name: headline })).toBeTruthy();
  expect(screen.getByText(new RegExp(why))).toBeTruthy();
});

test("orders appear one at a time, and the winner only after them", () => {
  vi.useFakeTimers();
  show(results({ orders: [true, false, true] }));
  expect(screen.queryByText("Passed")).toBeNull();
  act(() => void vi.advanceTimersByTime(250));
  expect(screen.getAllByText("Passed")).toHaveLength(1);
  expect(screen.queryByRole("heading", { name: "Imposters win" })).toBeNull();
  for (let i = 0; i < 2; i++) act(() => void vi.advanceTimersByTime(250));
  expect(screen.getByText("Failed")).toBeTruthy();
  expect(screen.getByRole("heading", { name: "Imposters win" })).toBeTruthy();
  expect(screen.getByText("2 of 3 orders passed. The team needed 16.")).toBeTruthy();
  vi.useRealTimers();
});

const coding = (changes: Partial<MatchState> = {}, room: Partial<InRoom> = {}): InRoom => ({
  ...lobby,
  ...room,
  room: { ...lobby.room, phase: "round_3" },
  match: {
    ...quietMatch,
    endsAt: Date.now() / 1000 + 200,
    task: {
      name: "deliver",
      requirements: ["Deliver it."],
      starter_code: "",
      tests: [],
      code: "",
      editable: true,
    },
    ...changes,
  },
});
const openNotes = () => userEvent.click(screen.getByRole("tab", { name: "Private notes" }));
const tools = (changes: Partial<MatchState> = {}) =>
  coding({ role: "imposter", secretEditUntil: Date.now() / 1000 + 90, ...changes });

test("the results reveal the secret edit and the PM's ending", () => {
  const edit = { player_id: "p3", task: "deliver", line: 4, old_text: "x += 1", new_text: "" };
  show(results({ secret_edit: edit, ending: "First.\nSecond." }));
  expect(screen.getByText(/First\.\s+Second\./)).toBeTruthy();
  const reveal = screen.getByRole("region", { name: "The secret edit" });
  expect(reveal.textContent).toContain("Line 4 of Cy's deliver.py");
  expect(reveal.textContent).toContain("x += 1");
  expect(reveal.textContent).toContain("(empty line)");
});

test("until the private notes are opened, the imposter's screen is the same as anyone's", () => {
  const html = (state: InRoom) => {
    const { container } = show(state);
    const seen = container.innerHTML;
    cleanup();
    return seen;
  };
  const civilian = html(coding());
  expect(html(tools())).toBe(civilian);
  expect(html(coding({ role: "imposter", nextTwist: "Add 2." }))).toBe(civilian);
});

test("the imposter sees their next rule in the private notes", async () => {
  show(coding({ phase: "round_2", role: "imposter", nextTwist: "Add 2 on Mondays." }));
  expect(screen.queryByText(/Mondays/)).toBeNull();
  await openNotes();
  expect(screen.getByRole("tabpanel").textContent).toContain("Add 2 on Mondays.");
});

test("the secret edit: choose a player, choose a line, type the replacement", async () => {
  const room: InRoom = tools();
  const players = lobby.room.players.map((player, i) =>
    i === 3 ? { ...player, status: "voted_out" as const } : player,
  );
  show({ ...room, room: { ...room.room, players } });
  await openNotes();
  const names = [...screen.getByLabelText<HTMLSelectElement>("Player").options].map((o) => o.text);
  expect(names).toEqual(["Choose a player", "Bo", "Cy"]); // Not yourself, or anyone who's out
  await userEvent.selectOptions(screen.getByLabelText("Player"), "Bo");
  expect(actions.viewTarget).toHaveBeenCalledWith("p2");
  cleanup();

  show(tools({ target: { player_id: "p2", task: "price", code: "def price():\n    return 1\n" } }));
  await openNotes();
  await userEvent.click(button("Line 2: return 1"));
  const box = screen.getByLabelText<HTMLInputElement>("New line 2");
  expect(box.value).toBe("    return 1"); // Keeps the indentation
  expect(document.activeElement).toBe(box);
  expect(button("Change").disabled).toBe(true);
  await userEvent.type(box, "x".repeat(80));
  expect(button("Change").disabled).toBe(true); // Too long
  fireEvent.change(box, { target: { value: "    return 2" } });
  await userEvent.click(button("Change"));
  expect(actions.editSecretly).toHaveBeenCalledWith("p2", 2, "    return 1", "    return 2");
});

test.each([
  ["once its time is up", tools({ secretEditUntil: Date.now() / 1000 - 1 })],
  ["for a civilian", coding()],
])("there is no secret edit %s", async (_, state) => {
  show(state);
  await openNotes();
  expect(screen.queryByLabelText("Player")).toBeNull();
});

test("a secret edit's refusal only shows in the private notes", async () => {
  const refusal = { code: "LINE_CHANGED", message: "It changed.", about: "secret_edit" } as const;
  show({ ...tools(), refusal });
  expect(screen.queryByRole("alert")).toBeNull();
  await openNotes();
  expect(screen.getByRole("alert").textContent).toBe("It changed.");
});

test("imwong appears once unlocked, and its code can be copied", async () => {
  show(coding());
  expect(screen.queryByRole("button", { name: /imwong/ })).toBeNull();
  expect(screen.queryByRole("tab", { name: "imwong" })).toBeNull();
  cleanup();

  const imwong = { unlocked: true, canAsk: true, asking: false, answer: null };
  show(coding({ imwong }));
  await userEvent.click(button("Ask imwong. Stuck? Try me"));
  expect(actions.askImwong).toHaveBeenCalledWith("deliver");
  cleanup();

  const copied = vi.fn(() => Promise.resolve());
  const answer = { task: "deliver", message: "Copy, paste, promotion.", code: "print(1)" };
  show(coding({ imwong: { ...imwong, canAsk: false, answer } }));
  Object.defineProperty(navigator, "clipboard", {
    configurable: true,
    value: { writeText: copied },
  });
  expect(screen.queryByRole("button", { name: /Ask imwong/ })).toBeNull();
  await userEvent.click(screen.getByRole("tab", { name: "imwong" }));
  expect(screen.getByText(/Copy, paste, promotion/)).toBeTruthy();
  await userEvent.click(button("Copy"));
  expect(copied).toHaveBeenCalledWith("print(1)");
  await screen.findByRole("button", { name: "Copied" });
});

test("a PM joke passes, then their last message comes back", () => {
  vi.useFakeTimers();
  show(
    coding({
      pm: { said: { text: "Surprise!", rule: "Add 1." }, phase: "round_3" },
      callout: "IPO: I Prompt Only.",
    }),
  );
  const box = screen.getByRole("region", { name: "From the PM" });
  expect(box.textContent).toContain("I Prompt Only");
  act(() => void vi.advanceTimersByTime(12_000));
  expect(box.textContent).not.toContain("I Prompt Only");
  expect(box.textContent).toContain("New rule: Add 1.");
  vi.useRealTimers();
});

test.each([
  ["a comment from this standup", "standup_2", null, true],
  ["nothing old", "round_2", null, false],
  ["nothing that may be old after a refresh", null, null, false],
] as const)("standups show %s", (_, phase, rule, shown) => {
  const pm = { said: { text: "Is it meant to do that?", rule }, phase };
  show(coding({ phase: "standup_2", scores: [], pm }));
  expect(screen.queryByText("Is it meant to do that?") !== null).toBe(shown);
});
