import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import { expect, test, type Browser, type Page } from "@playwright/test";

/** A player with a browser profile of their own. */
async function newPlayer(browser: Browser, name: string): Promise<Page> {
  const page = await (await browser.newContext()).newPage();
  await page.goto("/");
  await page.getByLabel("Your name").fill(name);
  return page;
}

type Timers = Partial<Record<"round" | "standup" | "repair", number>>;

// One looks like HTML, to prove that names are shown as plain text
const NAMES = ["Ann", "Bo", "<b>Cy</b>", "Di", "Ed", "Flo"];

/** Players in a started match, with short timers. The host is first. */
async function startMatch(browser: Browser, timers: Timers, count = 4): Promise<Page[]> {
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
  const { round = 30, standup = 10, repair = 30 } = timers;
  const settings = {
    round_1: round,
    round_2: round,
    round_3: round,
    standup_1: standup,
    standup_2: standup,
    final_standup: standup,
    repair,
    company: "geronimos",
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
async function writeCode(page: Page, code: string) {
  const editor = page.locator(".code-window .cm-content");
  await editor.click();
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.insertText(code);
}

/** From now on, edits never reach the server, as if the connection dropped them. */
const loseEdits = (page: Page) =>
  page.evaluate(() => {
    const send = WebSocket.prototype.send;
    WebSocket.prototype.send = function (data) {
      if (typeof data === "string" && data.includes("task_edit")) return;
      send.call(this, data);
    };
  });

async function typeAtEnd(page: Page, text: string) {
  await page.locator(".code-window .cm-content").click();
  await page.keyboard.press("ControlOrMeta+End");
  await page.keyboard.type(text);
}

/** The players whose private notes say they're civilians. */
async function civilians(players: Page[]): Promise<Page[]> {
  const found: Page[] = [];
  for (const page of players) {
    await page.getByRole("tab", { name: "Private notes" }).click();
    const notes = await page.getByRole("tabpanel").innerText();
    await page.getByRole("tab", { name: "Tests" }).click();
    if (notes.includes("You're a civilian")) found.push(page);
  }
  return found;
}

const editorText = (page: Page) =>
  page.locator(".code-window .cm-content").evaluate((box) => {
    // CodeMirror keeps each line in its own element
    return [...box.querySelectorAll(".cm-line")].map((line) => line.textContent).join("\n");
  });

test("the coding screen, with an opened task", async ({ browser }) => {
  const players = await startMatch(browser, { round: 600 }, 5);
  const [ann, bo] = players as [Page, Page];
  await expect(ann.locator(".match-top h1")).toHaveText("Round 1", { timeout: 15_000 });
  await ann.setViewportSize({ width: 1366, height: 768 });
  const name = (await ann.locator(".file-name").first().innerText()).replace(".py", "");
  await writeCode(ann, `def ${name}(*args):\n    print("hello")\n    return 0\n`);
  await expect(ann.locator(".save-status")).toHaveText("Saved");
  await ann.getByRole("button", { name: "Run" }).click();
  await expect(ann.locator(".outcome").first()).toBeVisible({ timeout: 30_000 });
  await ann.screenshot({ path: "test-results/coding.png" });
  expect(await editorText(ann)).toContain("hello");

  // A civilian other than Ann and Bo leaves for good, so their task opens for everyone.
  // Removing the imposter would end the match
  const leaver = (await civilians(players.slice(2)))[0] as Page;
  await leaver.context().close();
  for (const page of [ann, bo]) {
    await expect(page.getByRole("tab")).toHaveCount(4, { timeout: 20_000 }); // 2 tasks, 2 notes
    await page.locator(".code-window [role=tab]").nth(1).click();
    await expect(page.locator(".opened-note")).toContainText(
      "An opened task. Everyone can edit it",
    );
  }
  await bo.locator(".code-window .cm-line").nth(1).click();
  await bo.keyboard.type("# Bo was here");
  await expect(ann.locator(".remote-name")).toHaveText("Bo");
  await expect(ann.locator(".code-window .cm-content")).toContainText("# Bo was here");
  await ann.locator(".code-window .cm-line").nth(2).click();
  await expect(bo.locator(".remote-name")).toHaveText("Ann");
  await ann.screenshot({ path: "test-results/opened-task.png" });
  await ann.getByRole("tab", { name: "Private notes" }).click();
  await ann.screenshot({ path: "test-results/notes.png" });
  await ann.setViewportSize({ width: 800, height: 650 });
  await ann.getByRole("tab", { name: "Tests" }).click();
  await ann.screenshot({ path: "test-results/narrow.png" });
});

test("refreshing keeps code, but never brings back code after time is up", async ({ browser }) => {
  const players = await startMatch(browser, { round: 35, standup: 10 });
  const [ann] = players as [Page];
  await expect(ann.locator(".match-top h1")).toHaveText("Round 1", { timeout: 15_000 });
  const timer = () => ann.locator(".timer").innerText();

  // An edit made just before the refresh survives it
  await writeCode(ann, "def first():\n    return 1\n");
  await ann.keyboard.type("# typed just before the refresh");
  await ann.reload();
  await expect(ann.locator(".code-window .cm-content")).toContainText("just before the refresh");
  await expect(ann.locator(".save-status")).toHaveText("Saved");

  // The timer matches the server after a refresh
  const before = await timer();
  await ann.reload();
  await expect(ann.locator(".timer")).toBeVisible();
  const after = await timer();
  const seconds = (time: string) => Number(time.slice(0, 2)) * 60 + Number(time.slice(3));
  expect(Math.abs(seconds(before) - seconds(after))).toBeLessThanOrEqual(3);

  // An edit that never reached the server comes back from the browser's own copy
  await loseEdits(ann);
  await typeAtEnd(ann, "# only in the browser");
  await ann.reload();
  await expect(ann.locator(".code-window .cm-content")).toContainText("only in the browser");
  await expect(ann.locator(".save-status")).toHaveText("Saved");

  // But not once the round has ended
  await loseEdits(ann);
  await typeAtEnd(ann, "# never sent");
  await expect(ann.locator(".save-status")).toHaveText("Saving...");

  // Time runs out, so the editor locks, and the next phase uses only the server's copy
  await expect(ann.locator(".save-status")).toHaveText("Locked", { timeout: 40_000 });
  await expect(ann.locator(".match-top h1")).toHaveText("Standup 1", { timeout: 40_000 });
  await ann.reload();
  await expect(ann.locator(".match-top h1")).toHaveText("Round 2", { timeout: 40_000 });
  await expect(ann.locator(".code-window .cm-content")).toContainText("just before the refresh");
  await expect(ann.locator(".code-window .cm-content")).toContainText("only in the browser");
  await expect(ann.locator(".code-window .cm-content")).not.toContainText("never sent");
});

const phase = (page: Page, name: string) =>
  expect(page.locator(".match-top h1")).toHaveText(name, { timeout: 60_000 });

/** Nothing sticks out of the page sideways. */
async function expectNoSpill(page: Page) {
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

test("standups, voting, and being voted out", async ({ browser }) => {
  const players = await startMatch(browser, { round: 12, standup: 30, repair: 12 }, 6);
  const [ann, bo, cy, di, ed] = players as [Page, Page, Page, Page, Page, Page];
  await ann.screenshot({ path: "test-results/briefing.png" });
  await phase(ann, "Round 1");
  await writeCode(cy, "# <b>not bold</b>\nprint('hi')\n");

  // Standup 1 has scores and requirements, but no code or votes
  await phase(ann, "Standup 1");
  await expect(ann.locator(".card .score")).toHaveText(Array(6).fill(/^\d+\/10 tests$/));
  await expect(ann.getByRole("button", { name: /^Vote/ })).toHaveCount(0);
  await expect(ann.locator(".details .editor")).toHaveCount(0);
  await ann.screenshot({ path: "test-results/standup-1.png" });

  // The coding screen still fits 12 lines of code on a small laptop
  await phase(ann, "Round 2");
  const height = await ann.locator(".code-window .cm-scroller").evaluate((e) => e.clientHeight);
  expect(height).toBeGreaterThanOrEqual(12 * 25.5 + 8);

  // Standup 2 shows code, as plain text
  await phase(ann, "Standup 2");
  await ann.getByRole("button", { name: "Show <b>Cy</b>'s task" }).click();
  await expect(ann.locator(".details .cm-content")).toContainText("# <b>not bold</b>");
  await expect(ann.getByRole("button", { name: "Vote for Ann" })).toHaveCount(0);

  // A vote can be changed, and survives a refresh
  await ann.getByRole("button", { name: "Skip", exact: true }).click();
  await expect(ann.getByRole("button", { name: "Your vote: Skip" })).toBeVisible();
  await ann.getByRole("button", { name: "Vote for <b>Cy</b>" }).focus();
  await ann.keyboard.press("Enter");
  const mine = ann.getByRole("button", { name: "Your vote: Vote for <b>Cy</b>" });
  await expect(mine).toHaveText("Your vote");
  await expect(ann.getByText("Your vote")).toHaveCount(1);
  const tops = await ann
    .locator(".card")
    .evaluateAll((all) => all.map((card) => Math.round(card.getBoundingClientRect().top)));
  expect(new Set(tops).size).toBe(1); // All in one row, so the code below can be seen
  await ann.reload();
  await expect(mine).toBeVisible();
  await ann.screenshot({ path: "test-results/standup-2.png" });
  await expectNoSpill(ann);
  for (const page of [bo, di, ed])
    await page.getByRole("button", { name: "Vote for <b>Cy</b>" }).click();
  await expect(bo.locator(".big-timer")).toContainText("Last chance to vote", { timeout: 30_000 });
  await bo.screenshot({ path: "test-results/last-chance.png" });

  // Cy can now only watch opened tasks, and everyone else can edit Cy's
  await phase(cy, "Round 3");
  await expect(cy.locator(".banner")).toContainText("You're out");
  await expect(cy.locator(".save-status")).toHaveText("Locked");
  await expect(cy.locator(".code-window [role=tab]")).toHaveCount(1);
  await cy.screenshot({ path: "test-results/voted-out.png" });
  await expect(ann.locator(".phase")).toContainText("<b>Cy</b> was voted out");
  await ann.locator(".code-window [role=tab]").nth(1).click();
  await expect(ann.locator(".opened-note")).toContainText("<b>Cy</b>'s task");
  await typeAtEnd(ann, "# fixed by Ann");
  await expect(cy.locator(".code-window .cm-content")).toContainText("# fixed by Ann");

  // Nobody can vote for Cy, and Cy can't vote
  await phase(cy, "Final standup");
  await expect(cy.getByRole("button", { name: /^(Vote|Skip)/ })).toHaveCount(0);
  await expect(bo.getByRole("button", { name: /^Vote for/ })).toHaveCount(4);

  // Repair only has opened tasks
  await phase(ann, "Repair");
  await expect(ann.locator(".phase")).toContainText("Nobody was voted out");
  await expect(ann.locator(".code-window [role=tab]")).toHaveCount(1);
  await expect(ann.locator(".save-status")).toHaveText("Saved");
  await phase(ann, "Results");
  await ann.getByRole("button", { name: "Show them all" }).click();
  await expect(ann.getByRole("heading", { name: "Imposters win" })).toBeVisible();
  await ann.screenshot({ path: "test-results/results-lost.png", fullPage: true });
});

test("an early final vote, after someone leaves in round 1", async ({ browser }) => {
  const players = await startMatch(browser, { round: 60, standup: 15 });
  for (const page of players) await phase(page, "Round 1");
  const leaver = (await civilians(players))[0] as Page;
  const [one, two] = players.filter((page) => page !== leaver) as [Page, Page];
  const gone = leaver.context();
  await leaver.goto("about:blank"); // Closes their connection, but they can still come back
  await expect(one.locator(".match-top")).toContainText("Reconnecting...");
  await phase(one, "Final vote");
  await expect(one.locator(".notice")).toContainText("This vote decides the match");
  await expect(one.locator(".card .score")).toHaveCount(4);
  await expect(one.locator(".details .editor")).toHaveCount(0);
  await expect(one.getByRole("button", { name: /^Vote for/ })).toHaveCount(2);
  await one.getByRole("button", { name: "Skip", exact: true }).click();
  await two.screenshot({ path: "test-results/early-final-vote.png" });

  // Whoever left is told why, and can go on to another room
  const back = await gone.newPage();
  await back.goto("/");
  await expect(back.getByRole("alert")).toContainText("away for more than 2 minutes");
  await expect(back.getByRole("button", { name: "Create a room" })).toBeVisible();
  await phase(one, "Results");
});

const python = resolve(
  process.platform === "win32" ? "..\\.venv\\Scripts\\python" : "../.venv/bin/python",
);

/** Perfect code for the open task, written from what's on the screen. */
async function perfect(page: Page, starter: string): Promise<string> {
  const task = (await page.locator(".code-window [aria-selected=true]").innerText())
    .trim()
    .replace(".py", "");
  const rules = await page
    .locator(".requirement-list li")
    .evaluateAll((all) => all.map((line) => line.children[1]?.textContent));
  const program =
    "import json, sys; sys.path.insert(0, sys.argv[1]); " +
    "from perfect_code import perfect_code; print(perfect_code(*json.loads(sys.argv[2])))";
  const folder = resolve("../backend/tests");
  return execFileSync(python, ["-c", program, folder, JSON.stringify([task, starter, rules])], {
    encoding: "utf-8",
  }).replaceAll("\r", "");
}

test("four players finish a whole match and ship it", async ({ browser }) => {
  const players = await startMatch(browser, { round: 25, standup: 12, repair: 30 });
  const [ann, bo, cy, di] = players as [Page, Page, Page, Page];
  const starters = new Map<Page, string>();
  for (const round of ["Round 1", "Round 2"]) {
    await phase(ann, round);
    for (const page of players) {
      if (!starters.has(page)) {
        await expect(page.locator(".code-window .cm-content")).toContainText("def ");
        starters.set(page, await editorText(page));
      }
      await writeCode(page, await perfect(page, starters.get(page) ?? ""));
      await expect(page.locator(".save-status")).toHaveText("Saved");
    }
    await ann.getByRole("button", { name: "Run" }).click();
    await expect(ann.locator(".outcome .label")).toHaveText(["Passed", "Passed"]);
  }

  // Cy is voted out, so the others finish Cy's task
  await phase(ann, "Standup 2");
  for (const page of [ann, bo, di])
    await page.getByRole("button", { name: "Vote for <b>Cy</b>" }).click();
  await phase(ann, "Round 3");
  for (const page of [ann, bo, di]) {
    await writeCode(page, await perfect(page, starters.get(page) ?? ""));
    await expect(page.locator(".save-status")).toHaveText("Saved");
  }
  await phase(bo, "Repair");
  await writeCode(bo, await perfect(bo, starters.get(cy) ?? ""));
  await expect(bo.locator(".save-status")).toHaveText("Saved");

  await phase(ann, "Results");
  await expect(ann.locator(".orders li")).toHaveCount(20);
  await ann.screenshot({ path: "test-results/results-orders.png" });
  await expect(ann.getByRole("heading", { name: "Shipped it!" })).toBeVisible();
  await expect(ann.locator(".winner")).toContainText("20 of 20 orders passed");
  await expect(ann.locator(".orders .verdict")).toHaveText(Array(20).fill("Passed"));
  await expect(ann.locator(".finished-tasks > li")).toHaveCount(4);
  await ann.screenshot({ path: "test-results/results.png", fullPage: true });
  await expectNoSpill(ann);

  // Voted-out players see the same ending, and a refresh brings it back
  await cy.reload();
  await expect(cy.getByRole("heading", { name: "Shipped it!" })).toBeVisible({ timeout: 15_000 });
  await cy.getByRole("button", { name: "Leave" }).click();
  await expect(cy.getByRole("button", { name: "Create a room" })).toBeVisible();
  await expect(cy.getByRole("alert")).toHaveCount(0);
  const kept = await ann.evaluate(() => Object.keys(localStorage));
  expect(kept.filter((name) => name.startsWith("code/"))).toEqual([]);
});

test("a match works with only a keyboard, and through a lost connection", async ({ browser }) => {
  const players = await startMatch(browser, { round: 60, standup: 10 });
  const [ann] = players as [Page];
  await phase(ann, "Round 1");
  const focused = () =>
    ann.evaluate(() => {
      const now = document.activeElement as HTMLElement;
      return now.innerText.trim().toLowerCase();
    });
  // The task's tab, then the code. Tab indents, so Escape comes first to leave
  await ann.keyboard.press("Tab");
  expect(await focused()).toMatch(/\.py$/);
  await ann.keyboard.press("Tab");
  await ann.keyboard.press("ControlOrMeta+End");
  await ann.keyboard.press("Tab");
  await ann.keyboard.type("x = 1");
  expect(await editorText(ann)).toMatch(/\n {4}x = 1$/);
  await ann.waitForTimeout(500); // Straight after typing, Escape closes suggestions instead
  await ann.keyboard.press("Escape");
  await ann.keyboard.press("Tab");
  expect(await focused()).toBe("tests");
  await ann.keyboard.press("ArrowRight");
  await expect(ann.getByRole("tabpanel")).toContainText("You're");
  await ann.keyboard.press("Tab");
  expect(await focused()).toBe("run");

  // Typing carries on while disconnected, and is saved after reconnecting
  await ann.context().setOffline(true);
  await ann.evaluate(() => {
    const send = WebSocket.prototype.send;
    WebSocket.prototype.send = function (data) {
      WebSocket.prototype.send = send;
      void data;
      this.close(); // The next thing sent finds the connection dead
    };
  });
  await typeAtEnd(ann, "  # typed offline");
  await expect(ann.getByText("Connection lost. Reconnecting...")).toBeVisible();
  await ann.context().setOffline(false);
  await expect(ann.getByText("Connection lost. Reconnecting...")).toBeHidden({ timeout: 10_000 });
  await expect(ann.locator(".save-status")).toHaveText("Saved");
  await ann.reload();
  await expect(ann.locator(".code-window .cm-content")).toContainText("x = 1  # typed offline");

  await ann.setViewportSize({ width: 390, height: 800 });
  await expect(ann.getByText("Please open it on a computer")).toBeVisible();
  await expect(ann.locator(".match")).toBeHidden();
});
