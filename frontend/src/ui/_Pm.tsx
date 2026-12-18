import { useEffect, useState } from "react";
import type { MatchState } from "../client";

const CALLOUT_LASTS = 12_000; // Milliseconds before a passing joke goes away

/**
 * The PM's own space while coding. Its size never changes, so messages can't move the code. The
 * PM never says the same thing twice, so the words tell a new message from an old one.
 */
export function PmBox({ match }: { match: MatchState }) {
  const callout = usePassing(match.callout);
  const said = match.pm?.said;
  return (
    <section className="window pm-box" aria-label="From the PM">
      <header>
        <h2>From the PM</h2>
      </header>
      <div className="scrolls" role="status">
        {callout !== null ? (
          <p key={callout} className="pm-says flash">
            {callout}
          </p>
        ) : said ? (
          <div key={said.text} className="pm-says flash">
            <p>{said.text}</p>
            {said.rule !== null && (
              <p>
                <strong>New rule: {said.rule}</strong>
              </p>
            )}
          </div>
        ) : (
          <p className="pm-says quiet">Nothing from the PM yet.</p>
        )}
      </div>
    </section>
  );
}

/** The PM's comment at a standup. Only there if they said something at this one. */
export function PmComment({ match }: { match: MatchState }) {
  const { pm } = match;
  // After a refresh nobody knows when it was said, and an old message would make no sense here
  if (pm?.phase !== match.phase) return null;
  return (
    <p className="notice pm-comment" role="status">
      <span className="tag">The PM</span> <span>{pm.said.text}</span>
    </p>
  );
}

/** The joke, until it has been up long enough. */
function usePassing(callout: string | null): string | null {
  const [finished, setFinished] = useState<string | null>(null);
  useEffect(() => {
    if (callout === null) return;
    const timer = setTimeout(() => setFinished(callout), CALLOUT_LASTS);
    return () => clearTimeout(timer);
  }, [callout]);
  return callout === finished ? null : callout;
}
