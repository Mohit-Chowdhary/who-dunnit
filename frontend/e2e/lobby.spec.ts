import { expect, test, type Browser, type Page } from "@playwright/test";

/** A player with a browser profile of their own. */
async function newPlayer(browser: Browser, name: string): Promise<Page> {
  const page = await (await browser.newContext()).newPage();
  await page.goto("/");
  await page.getByLabel("Your name").fill(name);
  return page;
}

async function createRoom(page: Page): Promise<string> {
  await page.getByRole("button", { name: "Create a room" }).click();
  await expect(page).toHaveURL(/\/lobby$/);
  return page.locator(".code").innerText();
}

async function join(page: Page, code: string) {
  await page.getByLabel("Room code").fill(code);
  await page.getByRole("button", { name: "Join" }).click();
}

const names = (page: Page) => page.locator(".name").allInnerTexts();

/** What each picture looks like, as drawn on the screen. */
const drawings = (page: Page) =>
  page
    .locator("canvas.picture")
    .evaluateAll((all) => all.map((canvas) => (canvas as HTMLCanvasElement).toDataURL()));

/** Anything wider than its box, or sticking out of the window it's in. */
const spills = (page: Page) =>
  page.evaluate(() => {
    const found: string[] = [];
    if (document.documentElement.scrollWidth > document.documentElement.clientWidth)
      found.push("the page scrolls sideways");
    for (const box of document.querySelectorAll(".window, .top-bar, .seats li, .steps li")) {
      const right = box.getBoundingClientRect().right;
      for (const inner of box.querySelectorAll("*")) {
        if (inner.closest(".for-screen-readers")) continue;
        if (inner.getBoundingClientRect().right > right + 0.5)
          found.push(`${inner.tagName}.${inner.getAttribute("class")} "${inner.textContent}"`);
      }
    }
    return found;
  });

test("six browsers meet in a room, a seventh can't, and the host starts", async ({ browser }) => {
  const host = await newPlayer(browser, "Player1");
  const code = await createRoom(host);
  const players = [host];
  for (let i = 2; i <= 6; i++) {
    const page = await newPlayer(browser, `Player${i}`);
    await join(page, code);
    await expect(page).toHaveURL(/\/lobby$/);
    players.push(page);
  }

  const everyone = [1, 2, 3, 4, 5, 6].map((i) => `Player${i}`);
  const hostSees = await drawings(host);
  expect(new Set(hostSees).size).toBe(6);
  for (const page of players) {
    await expect.poll(() => names(page)).toEqual(everyone);
    expect(await drawings(page)).toEqual(hostSees);
    await expect(page.getByLabel("Room code")).toHaveCount(0);
  }

  const seventh = await newPlayer(browser, "Player7");
  await join(seventh, code);
  await expect(seventh.getByRole("alert")).toHaveText("This room already has 6 players.");

  // Only the host can change settings, and everyone sees it live
  const guest = players[1] as Page;
  await expect(guest.getByRole("combobox")).toHaveCount(0);
  await expect(guest.getByRole("slider")).toHaveCount(0);
  await expect(guest.getByRole("button", { name: "Start" })).toHaveCount(0);
  await host.getByLabel("Company").selectOption("mvideo");
  const repair = host.getByLabel("Repair");
  const box = (await repair.boundingBox()) as { x: number; y: number; width: number };
  await repair.hover();
  await host.mouse.down();
  await host.mouse.move(box.x + box.width + 50, box.y + 10, { steps: 8 });
  await expect(host.locator("output").last()).toHaveText("5 min"); // As far as it goes
  await expect(guest.locator("dl.settings dd").last()).toHaveText("3 min"); // Not saved yet
  await host.mouse.up();
  await expect(guest.locator("dl.settings dd").last()).toHaveText("5 min");
  await repair.press("ArrowLeft");
  await expect(guest.locator("dl.settings")).toContainText("mvideo");
  await expect(guest.locator("dl.settings dd").last()).toHaveText("4 min 55 sec");

  await host.getByRole("button", { name: "Start" }).click();
  for (const page of players) await expect(page).toHaveURL(/\/game$/);
  await guest.reload();
  await expect(guest).toHaveURL(/\/game$/);

  const late = await newPlayer(browser, "Late");
  await join(late, code);
  await expect(late.getByRole("alert")).toHaveText("The match has already started.");
});

test("refreshing, leaving and other tabs", async ({ browser }) => {
  const host = await newPlayer(browser, "Ann");
  const code = await createRoom(host);
  await host.reload();
  await expect(host.locator(".code")).toHaveText(code);
  await host.goto("/"); // Already in a room, so never shown the code box
  await expect(host).toHaveURL(/\/lobby$/);
  await expect(host.getByLabel("Room code")).toHaveCount(0);

  const guest = await newPlayer(browser, "ann");
  await join(guest, code);
  await expect(guest.getByRole("alert")).toContainText("already has that nickname");
  await expect(guest.getByLabel("Your name")).toBeFocused();
  await guest.getByLabel("Your name").fill("Bo");
  await guest.waitForTimeout(2100); // Joining is allowed once every 2 seconds
  await join(guest, code);
  await expect(guest.locator(".name")).toHaveCount(2);

  const secondTab = await host.context().newPage();
  await secondTab.goto("/");
  await expect(secondTab.locator(".code")).toHaveText(code);
  await host.getByRole("button", { name: "Play in this tab" }).click();
  await expect(host.locator(".code")).toHaveText(code);
  await expect(secondTab.getByRole("button", { name: "Play in this tab" })).toBeVisible();

  await host.getByRole("button", { name: "Leave" }).click();
  await expect(host.getByLabel("Your name")).toHaveValue("Ann");
  await expect(host.getByRole("alert")).toHaveCount(0);
  await expect(guest.getByLabel("Company")).toBeEnabled(); // Bo is the host now
  await expect(guest.getByText("Waiting for 3 more players")).toBeVisible();

  const stranger = await newPlayer(browser, "Cy");
  await join(stranger, "ZZZZZZ");
  await expect(stranger.getByRole("alert")).toContainText("No room has that code");
});

test("everything works with only a keyboard", async ({ browser }) => {
  const page = await (await browser.newContext()).newPage();
  await page.goto("/");
  await expect(page.getByLabel("Your name")).toBeVisible();
  await page.keyboard.press("Tab");
  await page.keyboard.type("Keys");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/lobby$/);

  const reached: string[] = [];
  for (let i = 0; i < 10; i++) {
    await page.keyboard.press("Tab");
    reached.push(
      await page.evaluate(() => {
        const now = document.activeElement as HTMLElement;
        return getComputedStyle(now).outlineStyle === "none"
          ? "no outline"
          : now.id || now.innerText;
      }),
    );
  }
  expect(reached.map((text) => text.toLowerCase())).toEqual([
    ...["leave", "copy", "company", "round_1", "standup_1"],
    ...["round_2", "standup_2", "round_3", "final_standup", "repair"],
  ]);
  await page.getByRole("button", { name: "Leave" }).focus();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/$/);
});

test("nothing spills out of its box at any supported width", async ({ browser }) => {
  const host = await newPlayer(browser, "WWWWWWWWWWWW");
  await createRoom(host);
  const guestHome = await newPlayer(browser, "MMMMMMMMMMMM");
  for (const page of [host, guestHome]) {
    await page.setViewportSize({ width: 1366, height: 650 });
    await expect(page.getByRole("heading", { name: "How to play" })).toBeInViewport({ ratio: 1 });
  }
  for (const width of [1920, 1366, 1000, 999, 800, 768, 600]) {
    for (const page of [host, guestHome]) {
      await page.setViewportSize({ width, height: 650 });
      await page.evaluate(() => document.fonts.ready);
      expect(await spills(page), `${page.url()} at ${width}px`).toEqual([]);
    }
  }
  await host.setViewportSize({ width: 390, height: 800 });
  await expect(host.getByText("Please open it on a computer")).toBeVisible();
  await expect(host.locator(".code")).toBeHidden();
});
