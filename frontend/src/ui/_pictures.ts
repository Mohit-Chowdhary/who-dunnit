import pictures from "./_pictures.json";

/** The 12 colours in docs/11-design-spec.md. A picture's characters are positions in this list. */
const COLOURS = [
  "#000000",
  "#FFFFFF",
  "#9AA0A6",
  "#FC5453",
  "#FF9F1C",
  "#FFE94A",
  "#54FC81",
  "#1E8C4A",
  "#5CD6FF",
  "#5454FF",
  "#FF8AD8",
  "#8A5A33",
];
const PICTURES = Object.values(pictures);
export const SIZE = 16;

/**
 * Everyone's picture, by player_id. Every browser works out the same ones, and no two players
 * share one. Players must be in the order they joined.
 */
export function choosePictures(
  roomId: string,
  players: readonly { player_id: string }[],
): Map<string, string> {
  const start = [...roomId].reduce((total, letter) => total * 31 + letter.charCodeAt(0), 0);
  const taken = new Set<number>();
  return new Map(
    players.map(({ player_id }) => {
      let choice = (start + Number(player_id.slice(1))) % PICTURES.length;
      while (taken.has(choice)) choice = (choice + 1) % PICTURES.length;
      taken.add(choice);
      return [player_id, PICTURES[choice] ?? ""];
    }),
  );
}

/** The colour of each pixel, row by row from the top left. */
export function pixels(picture: string): string[] {
  return [...picture].map((character) => COLOURS[parseInt(character, 16)] ?? "#000000");
}
