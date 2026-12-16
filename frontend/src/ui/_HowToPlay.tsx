import { Window } from "./_parts";

// The words come from "How to play" in docs/05-screens.md, which lists what must stay secret here
const STEPS = [
  ["Code", "Everyone writes one small Python function. You only have a few minutes."],
  [
    "Talk",
    "After each round there's a standup. See how everyone did, and discuss it on your Discord call.",
  ],
  [
    "Vote",
    "From the second standup on, you can vote someone out. Choose carefully, because the game won't say if you were right.",
  ],
  ["Repeat", "There are three rounds. The PM promises the requirements are final."],
  [
    "Ship it",
    "At the end, everyone's code runs together. If enough of it works, the team wins. If not, the imposter wins, even if they were voted out.",
  ],
] as const;

export function HowToPlay() {
  return (
    <div className="how-to-play">
      <Window title="How to play">
        <p>
          You&apos;re all interns at a silly company, building one small system together. One of you
          is the imposter, and wants it to fail.
        </p>
        <ol className="steps">
          {STEPS.map(([name, words], i) => (
            <li key={name}>
              <h3>
                {i + 1}. {name}
              </h3>
              <p>{words}</p>
            </li>
          ))}
        </ol>
        <p>
          <strong>Before you start:</strong> you need 4 to 6 players, a computer each and a Discord
          call. Don&apos;t share your screen. If your tab closes, you have 2 minutes to come back.
        </p>
      </Window>
    </div>
  );
}
