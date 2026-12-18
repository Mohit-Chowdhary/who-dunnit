import { expect, test, type Page } from "@playwright/test";
import { civilians, editorText, expectNoSpill, phase, startMatch, writeCode } from "./players";

const COMPANIES = ["geronimos", "mvideo", "blaute"];

/** Where everything on the page is, and any text that's too faint, in the colours it has now. */
const inspect = (page: Page) =>
  page.evaluate(() => {
    const numbers = (colour: string) => (colour.match(/[\d.]+/g) ?? []).map(Number);
    const light = (colour: string) => {
      const [r = 0, g = 0, b = 0] = numbers(colour).map((n) => {
        const part = n / 255;
        return part <= 0.04045 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4;
      });
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    const behind = (element: Element | null): string => {
      if (!element) return "rgb(255, 255, 255)";
      const colour = getComputedStyle(element).backgroundColor;
      return (numbers(colour)[3] ?? 1) === 0 ? behind(element.parentElement) : colour;
    };
    const boxes: string[] = [];
    const faint: string[] = [];
    for (const element of document.querySelectorAll(".app *")) {
      const { x, y, width, height } = element.getBoundingClientRect();
      // The countdown changes by itself
      if (!element.closest(".timer, .big-timer, .cm-editor"))
        boxes.push(
          `${element.tagName}.${element.className.toString()} ${x} ${y} ${width} ${height}`,
        );
      const words = [...element.childNodes]
        .filter((node) => node.nodeType === Node.TEXT_NODE)
        .map((node) => node.textContent?.trim())
        .join("");
      if (!words || !width || element.closest(".for-screen-readers, option")) continue;
      const style = getComputedStyle(element);
      const [a, b] = [light(style.color), light(behind(element))];
      const contrast = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
      const size = parseFloat(style.fontSize);
      const large = size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700);
      if (contrast < (large ? 3 : 4.5)) faint.push(`"${words}" ${contrast.toFixed(1)}`);
    }
    return { boxes, faint };
  });

/** The layout is the same in every company's colours, and all the text is readable. */
async function expectGoodThemes(page: Page) {
  const own = await page.locator(".app").getAttribute("data-company");
  const paint = (company: string | null) =>
    page
      .locator(".app")
      .evaluate((app, name) => app.setAttribute("data-company", name ?? ""), company);
  const layouts: string[][] = [];
  for (const company of COMPANIES) {
    await paint(company);
    const { boxes, faint } = await inspect(page);
    expect(faint, `faint text in ${company}`).toEqual([]);
    layouts.push(boxes);
  }
  await paint(own);
  expect(layouts[1]).toEqual(layouts[0]);
  expect(layouts[2]).toEqual(layouts[0]);
}

const EMOJI = /\p{Extended_Pictographic}/u;

for (const company of COMPANIES) {
  test(`sabotage, imwong and the PM at ${company}`, async ({ browser }) => {
    const shot = (page: Page, name: string) =>
      page.screenshot({ path: `test-results/themes/${company}-${name}.png` });
    const players = await startMatch(browser, {
      rounds: [20, 30, 50],
      standup: 10,
      repair: 5,
      company,
    });
    const [ann] = players as [Page];
    await ann.setViewportSize({ width: 1366, height: 768 });
    await expect(ann.locator(".pm-text")).not.toBeEmpty();
    const companyName = ann.locator(".company-name");
    await expect(companyName).toHaveText(new RegExp(`^${company}$`, "i"));
    expect(await companyName.evaluate((box) => box.scrollWidth <= box.clientWidth)).toBe(true);
    await expectGoodThemes(ann);
    await shot(ann, "1-briefing");

    await phase(ann, "Round 1");
    const good = await civilians(players);
    const imposter = players.find((page) => !good.includes(page)) as Page;
    const victim = good[0] as Page;
    for (const page of [imposter, victim]) await page.setViewportSize({ width: 1366, height: 768 });
    const notes = imposter.getByRole("tabpanel");
    await imposter.getByRole("tab", { name: "Private notes" }).click();
    await expect(notes).toContainText("Your next rule will be:");
    const peek = await notes.innerText();
    await shot(imposter, "2-next-rule");
    await imposter.getByRole("tab", { name: "Tests" }).click();

    // A joke pops up at a random moment while someone is typing, and nothing moves
    const editor = victim.locator(".code-window .editor");
    const before = await editor.boundingBox();
    await victim.locator(".code-window .cm-content").click();
    if (company === "blaute") {
      await expect(victim.locator(".pm-box")).toContainText(
        /IPO:|go public|bell-ringing|valuation/,
        { timeout: 22_000 },
      );
      await victim.keyboard.type("z");
      expect(await editorText(victim)).toContain("z");
      expect(await editor.boundingBox()).toEqual(before);
      await shot(victim, "3-joke");
    }

    // Everyone's new rule arrives with the PM, and the imposter's is the one they saw early
    await phase(ann, "Round 2");
    await expect(ann.locator(".pm-box")).toContainText("New rule:");
    const rule = await imposter.locator(".requirement-list li.new > span:nth-child(2)").innerText();
    expect(peek).toContain(rule);
    const round2 = victim.locator(".code-window .cm-content");
    await round2.click();
    await expect(victim.getByRole("button", { name: /Ask imwong/ })).toHaveCount(0);
    const ask = victim.getByRole("button", { name: /Ask imwong/ });
    await expect(ask).toBeVisible({ timeout: 20_000 });
    await expect(round2).toBeFocused();
    expect(await editor.boundingBox()).toEqual(before);
    await expectGoodThemes(victim);
    await shot(victim, "4-imwong-button");
    await victim.context().grantPermissions(["clipboard-read", "clipboard-write"]);
    await ask.click();
    await expect(victim.locator(".imwong-answer")).toBeVisible();
    await expect(ask).toHaveCount(0);
    await victim.getByRole("button", { name: "Copy" }).click();
    await expect(victim.getByRole("button", { name: "Copied" })).toBeVisible();
    expect(await victim.evaluate(() => navigator.clipboard.readText())).toContain("def ");
    await expectGoodThemes(victim);
    await shot(victim, "5-imwong-answer");
    await expectNoSpill(victim);
    await victim.setViewportSize({ width: 1366, height: 768 });

    await phase(ann, "Standup 2");
    await expect(ann.locator(".details .cm-content")).toBeVisible();
    await ann.getByRole("button", { name: "Skip", exact: true }).click();
    await expectGoodThemes(ann);
    await shot(ann, "6-standup");

    // The secret edit. The victim is typing, and nothing tells them
    await phase(imposter, "Round 3");
    await writeCode(victim, "def mine():\n    total = 1\n    return total\n");
    await expect(victim.locator(".save-status")).toHaveText("Saved");
    await imposter.getByRole("tab", { name: "Private notes" }).click();
    const name = (await victim
      .locator(".players li", { has: victim.getByText("You", { exact: true }) })
      .locator(".name")
      .innerText()) as string;
    await imposter.getByLabel("Player", { exact: true }).selectOption(name);
    await imposter.getByRole("button", { name: "Line 2: total = 1" }).click();
    await imposter.keyboard.press("End");
    await imposter.keyboard.type("0");
    await expectGoodThemes(imposter);
    await shot(imposter, "7-secret-edit");
    await expectNoSpill(imposter);
    const screen = () =>
      victim.evaluate(() =>
        [...document.querySelectorAll(".match-top .players, .doing header, .panel, .requirements")]
          .map((part) => part.outerHTML)
          .join(),
      );
    const seen = await screen();
    await victim.evaluate(() => {
      const status = document.querySelector(".save-status") as Element;
      const said: string[] = ((window as unknown as { said: string[] }).said = []);
      new MutationObserver(() => said.push(status.textContent)).observe(status, {
        childList: true,
        characterData: true,
        subtree: true,
      });
    });
    await imposter.keyboard.press("Enter");
    await expect(notes).toContainText("Line changed. Nobody was told.");
    await expect.poll(() => editorText(victim)).toContain("    total = 10");
    expect(await screen()).toBe(seen);
    expect(await victim.evaluate(() => (window as unknown as { said: string[] }).said)).toEqual([]);
    await expect(victim.locator(".code-window .cm-content")).toBeFocused();
    await shot(victim, "8-victim");

    // Everything is revealed at the end
    await phase(ann, "Final standup");
    await phase(ann, "Results");
    await ann.getByRole("button", { name: "Show them all" }).click();
    const reveal = ann.getByRole("region", { name: "The secret edit" });
    await expect(reveal).toContainText("Line 2");
    await expect(reveal).toContainText("total = 10");
    await expectGoodThemes(ann);
    await ann.screenshot({ path: `test-results/themes/${company}-9-results.png`, fullPage: true });
    for (const page of players) expect(await page.locator("body").innerText()).not.toMatch(EMOJI);
  });
}

test("the PM's box has room for the longest message", async ({ browser }) => {
  const [ann] = (await startMatch(browser, { round: 60 })) as [Page];
  await phase(ann, "Round 1");
  await ann.setViewportSize({ width: 1366, height: 768 });
  const fits = await ann.locator(".pm-box .scrolls").evaluate((box) => {
    const says = box.querySelector(".pm-says") as HTMLElement;
    // As long as the longest briefing, and the longest twist with a long rule
    const word = "pizza ";
    return [word.repeat(48), `${word.repeat(22)}\n${word.repeat(25)}`].map((text) => {
      says.textContent = text;
      return box.scrollHeight <= box.clientHeight;
    });
  });
  expect(fits).toEqual([true, true]);
});
