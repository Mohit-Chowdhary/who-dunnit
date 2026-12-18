import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import type { ErrorCode, Game, GameState, InRoom, Refusal, Result } from "../client";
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
};

function show(state: GameState) {
  const game = { ...actions, current: () => state, subscribe: () => () => undefined };
  render(<App game={game as unknown as Game} codes={{} as Codes} />);
}
const home: GameState = { page: "home", notice: null };
const button = (name: string) => screen.getByRole<HTMLButtonElement>("button", { name });

beforeEach(() => {
  Object.defineProperty(document, "fonts", {
    configurable: true,
    value: { load: () => new Promise(() => undefined) },
  });
  HTMLCanvasElement.prototype.getContext = () => null;
  vi.stubGlobal("matchMedia", () => ({ matches: false }));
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

const results = (changes: Partial<Result>): InRoom => ({
  ...lobby,
  room: { ...lobby.room, phase: "results" },
  match: {
    phase: "results",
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
    result: {
      winner: "imposter",
      reason: "system_tests",
      imposter: "p2",
      orders: null,
      orders_to_win: 16,
      tasks: [],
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
