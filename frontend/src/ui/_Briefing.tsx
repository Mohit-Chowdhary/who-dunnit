import { MatchTop, type MatchProps } from "./_Match";
import { Window } from "./_parts";

/** Before round 1: what's happening, and your secret role. */
export function Briefing(props: MatchProps) {
  return (
    <main className="match">
      <MatchTop {...props} />
      <div className="two-windows briefing">
        <Window title="Welcome, interns">
          <div className="stack">
            <p>
              You're building one small system together. Each of you writes one function for it.
            </p>
            <p>Your task appears when round 1 starts.</p>
          </div>
        </Window>
        <Window title="Only you can see this">
          <div className="stack">
            <RoleNotes role={props.match.role} />
            <p>Don't share your screen.</p>
          </div>
        </Window>
      </div>
    </main>
  );
}

/** Your role, and a reminder of what to do. Both versions look alike, so they give nothing away. */
export function RoleNotes({ role }: { role: MatchProps["match"]["role"] }) {
  return role === "imposter" ? (
    <>
      <p>
        <strong>You're the imposter.</strong> Make the finished system fail without getting caught.
      </p>
      <p>Keep your own code looking believable. If too many orders fail at the end, you win.</p>
    </>
  ) : (
    <>
      <p>
        <strong>You're a civilian.</strong> Write your function so the team's system works.
      </p>
      <p>Watch everyone's scores and code at the standups, and vote out the imposter.</p>
    </>
  );
}
