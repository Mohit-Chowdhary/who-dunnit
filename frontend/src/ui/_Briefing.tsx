import { COMPANY_NAMES } from "./_Company";
import { MatchTop, type MatchProps } from "./_Match";
import { Window } from "./_parts";

/** Before round 1: what's happening, and your secret role. */
export function Briefing(props: MatchProps) {
  const { match } = props;
  return (
    <main className="match">
      <MatchTop {...props} />
      <div className="two-windows briefing">
        <Window title={`Welcome to ${COMPANY_NAMES[match.company]}`}>
          <div className="stack">
            {match.pm && <p className="pm-text">{match.pm.said.text}</p>}
            <p className="quiet">Your task appears when round 1 starts.</p>
          </div>
        </Window>
        <Window title="Only you can see this">
          <div className="stack">
            <RoleNotes role={match.role} />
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
      <p>
        Keep your own code looking believable. Your private notes will show your next rule early,
        and in round 3 they let you secretly change one line of someone's code.
      </p>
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
