import { expect, type Browser, type Page } from "@playwright/test";

/** A player with a browser profile of their own. */
export async function newPlayer(browser: Browser, name: string): Promise<Page> {
  const page = await (await browser.newContext()).newPage();
  await page.goto("/");
  await page.getByLabel("Your name").fill(name);
  return page;
}

/** In seconds. `rounds` sets each round, instead of all of them being the same. */
export interface Choices {
  round?: number;
  rounds?: [number, number, number];
  standup?: number;
  repair?: number;
  company?: string;
}

// One looks like HTML, to prove that names are shown as plain text
export const NAMES = ["Ann", "Bo", "<b>Cy</b>", "Di", "Ed", "Flo"];

/** Players in a started match, with short timers. The host is first. */
export async function startMatch(browser: Browser, choices: Choices, count = 4): Promise<Page[]> {
  const host = await newPlayer(browser, NAMES[0] ?? "");
  await host.getByRole("button", { name: "Create a room" }).click();
  await expect(host).toHaveURL(/\/lobby$/);
  const code = await host.locator(".code").innerText();
  const players = [host];
  for (const name of NAMES.slice(1, count)) {
    const page = await newPlayer(browser, name);
    await page.getByLabel("Room code").fill(code);
    await page.getByRole("button", { name: "Join" }).click();
    await expect(page).toHaveURL(/\/lobby$/);
    players.push(page);
  }
  const { round = 30, standup = 10, repair = 30, company = "geronimos" } = choices;
  const [round_1, round_2, round_3] = choices.rounds ?? [round, round, round];
  const settings = {
    round_1,
    round_2,
    round_3,
    standup_1: standup,
    standup_2: standup,
    final_standup: standup,
    repair,
    company,
  };
  const saved = await host.evaluate(async (body) => {
    const answer = await fetch("/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    return answer.ok;
  }, settings);
  expect(saved).toBe(true);
  await host.getByRole("button", { name: "Start" }).click();
  for (const page of players) await expect(page).toHaveURL(/\/game$/);
  return players;
}

/** Replace everything in the open editor. */
export async function writeCode(page: Page, code: string) {
  const editor = page.locator(".code-window .cm-content");
  await editor.click();
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.insertText(code);
}

/** The players whose private notes say they're civilians. */
export async function civilians(players: Page[]): Promise<Page[]> {
  const found: Page[] = [];
  for (const page of players) {
    await page.getByRole("tab", { name: "Private notes" }).click();
    const notes = await page.getByRole("tabpanel").innerText();
    await page.getByRole("tab", { name: "Tests" }).click();
    if (notes.includes("You're a civilian")) found.push(page);
  }
  return found;
}

export const editorText = (page: Page) =>
  page.locator(".code-window .cm-content").evaluate((box) => {
    // CodeMirror keeps each line in its own element
    return [...box.querySelectorAll(".cm-line")].map((line) => line.textContent).join("\n");
  });

export const phase = (page: Page, name: string) =>
  expect(page.locator(".match-top h1")).toHaveText(name, { timeout: 60_000 });

/** Nothing sticks out of the page sideways. */
export async function expectNoSpill(page: Page) {
  for (const width of [1366, 1000, 800, 600]) {
    await page.setViewportSize({ width, height: 650 });
    const [wide, room] = await page.evaluate(() => [
      document.documentElement.scrollWidth,
      document.documentElement.clientWidth,
    ]);
    expect(wide, `at ${width}px wide`).toBeLessThanOrEqual(room ?? 0);
  }
  await page.setViewportSize({ width: 1366, height: 650 });
}
