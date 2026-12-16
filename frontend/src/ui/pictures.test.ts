import { expect, test } from "vitest";
import pictures from "./_pictures.json";
import { choosePictures } from "./_pictures";

const players = (...numbers: number[]) => numbers.map((n) => ({ player_id: `p${n}` }));

test("there are 12 different pictures, each 16x16 in 12 colours", () => {
  const all = Object.values(pictures);
  expect(new Set(all).size).toBe(12);
  for (const picture of all) expect(picture).toMatch(/^[0-9ab]{256}$/);
});

test.each([
  ["a full room", players(1, 2, 3, 4, 5, 6)],
  ["a room where people came and went", players(1, 13, 25, 2, 14, 26)],
])("nobody shares a picture in %s", (_, everyone) => {
  for (const room of ["ABCDEF", "999999", "K7WQ3P"]) {
    const chosen = choosePictures(room, everyone);
    expect(new Set(chosen.values()).size).toBe(6);
    expect([...chosen.values()]).not.toContain("");
  }
});

test("nobody's picture changes when someone else joins or leaves", () => {
  const before = choosePictures("K7WQ3P", players(1, 2, 3));
  const after = choosePictures("K7WQ3P", players(1, 3, 4));
  expect(after.get("p1")).toBe(before.get("p1"));
  expect(after.get("p3")).toBe(before.get("p3"));
});
