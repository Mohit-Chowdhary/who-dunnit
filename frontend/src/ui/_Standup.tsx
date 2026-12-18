import { useState } from "react";
import type { Player, TaskScore } from "../client";
import { CodeView } from "../editor";
import { MatchTop, type MatchProps } from "./_Match";
import { Button, Problem } from "./_parts";
import { Picture } from "./_Picture";
import { PmComment } from "./_Pm";
import { clock } from "./_time";

const LAST_CHANCE = 10; // Seconds left when the timer turns red

/** Every standup, and the early final vote: how everyone did, their code, and the vote. */
export function Standup(props: MatchProps) {
  const { game, state, match, pictures, now } = props;
  const { players } = state.room;
  const scores = match.scores ?? [];
  const voting = match.phase !== "standup_1";
  const early = match.phase === "early_final_vote";
  const left = match.endsAt === null ? 0 : Math.max(0, match.endsAt - now);
  const amOut = players.find((player) => player.player_id === state.me)?.status === "voted_out";
  const canVote = voting && !amOut && state.online && left > 0;

  const [chosen, setChosen] = useState<string | null>(null);
  const shown = scores.find((score) => score.player_id === chosen) ?? scores[0];
  const nameOf = (id: string) => players.find((p) => p.player_id === id)?.nickname ?? "Someone";

  return (
    <main className="match standup">
      <MatchTop {...props} hideTimer />
      <BigTimer phase={match.phase} left={left} total={lengthOf(props)} voting={voting && !amOut} />
      <PmComment match={match} />
      {early && (
        <p className="notice">
          Too many players have left to finish the project. This vote decides the match: if the
          imposter isn't voted out, they win.
        </p>
      )}
      {state.refusal && <Problem>{state.refusal.message}</Problem>}

      <ul className="cards" aria-label={voting ? "Vote" : "Scores"}>
        {players.map((player) => (
          <PlayerCard
            key={player.player_id}
            player={player}
            picture={pictures.get(player.player_id) ?? ""}
            score={scores.find((score) => score.player_id === player.player_id)}
            isMe={player.player_id === state.me}
            shown={shown?.player_id === player.player_id}
            onShow={() => setChosen(player.player_id)}
            mine={match.myVote === player.player_id}
            vote={
              voting && !amOut && player.player_id !== state.me && isActive(player)
                ? { allowed: canVote, send: () => game.vote(player.player_id) }
                : null
            }
          />
        ))}
        {voting && !amOut && (
          <li className={`card${match.myVote === null ? " mine" : ""}`}>
            <div className="card-words">
              <p className="name">Skip</p>
              <p>Vote for nobody</p>
            </div>
            <VoteButton
              label="Skip"
              who="Skip"
              mine={match.myVote === null}
              allowed={canVote}
              onVote={() => game.vote(null)}
            />
          </li>
        )}
      </ul>

      {shown && <Details score={shown} name={nameOf(shown.player_id)} />}
    </main>
  );
}

const isActive = ({ status }: Player) => status === "connected" || status === "reconnecting";

/** How long this standup lasts in total. An early final vote uses the final standup's length. */
function lengthOf({ state, match }: MatchProps): number {
  const { standup_1, standup_2, final_standup } = state.room.settings;
  if (match.phase === "standup_1") return standup_1;
  return match.phase === "standup_2" ? standup_2 : final_standup;
}

function BigTimer({
  phase,
  left,
  total,
  voting,
}: {
  phase: string;
  left: number;
  total: number;
  voting: boolean;
}) {
  const hurry = left <= LAST_CHANCE;
  let words = voting ? "Vote for the imposter" : "Talk about how it went";
  if (hurry) words = voting ? "Last chance to vote" : "Nearly time to code";
  if (hurry && !voting && phase !== "standup_1") words = "The vote is nearly over";
  if (left <= 0) words = "Time is up";
  return (
    <div className={`big-timer${hurry ? " last-seconds" : ""}`}>
      <p className="label" role="status">
        {words}
      </p>
      <p className="digits" role="timer" aria-label={`Time left: ${clock(left)}`}>
        {clock(left)}
      </p>
      <div className="bar" aria-hidden="true">
        <div style={{ width: `${Math.min(100, (left / total) * 100)}%` }} />
      </div>
    </div>
  );
}

function PlayerCard({
  player,
  picture,
  score,
  isMe,
  shown,
  onShow,
  mine,
  vote,
}: {
  player: Player;
  picture: string;
  score: TaskScore | undefined;
  isMe: boolean;
  shown: boolean;
  onShow: () => void;
  mine: boolean;
  /** Null if they can't be voted for, or you can't vote. */
  vote: { allowed: boolean; send: () => void } | null;
}) {
  const { nickname, status } = player;
  const about = (
    <>
      <Picture picture={picture} />
      <span className="card-words">
        <span className="name" title={nickname}>
          {nickname}
        </span>
        {score && (
          <span className="score">
            {score.passed}/{score.total} tests
          </span>
        )}
        <span className="tags">
          {isMe && <span className="tag">You</span>}
          {status === "voted_out" && <span className="tag">Out</span>}
          {status === "removed" && <span className="tag">Left</span>}
          {status === "reconnecting" && <span>Reconnecting...</span>}
        </span>
      </span>
    </>
  );
  return (
    <li className={`card${mine ? " mine" : ""}${shown ? " shown" : ""}`}>
      {score ? (
        <button
          type="button"
          className="about"
          aria-pressed={shown}
          aria-label={`Show ${nickname}'s task, ${score.passed} of ${score.total} tests passed`}
          onClick={onShow}
        >
          {about}
        </button>
      ) : (
        <div className="about">{about}</div>
      )}
      {vote && (
        <VoteButton
          label="Vote"
          who={`Vote for ${nickname}`}
          mine={mine}
          allowed={vote.allowed}
          onVote={vote.send}
        />
      )}
    </li>
  );
}

function VoteButton({
  label,
  who,
  mine,
  allowed,
  onVote,
}: {
  label: string;
  who: string;
  mine: boolean;
  allowed: boolean;
  onVote: () => void;
}) {
  return (
    <Button
      aria-pressed={mine}
      aria-label={mine ? `Your vote: ${who}` : who}
      disabled={!allowed}
      onClick={onVote}
    >
      {mine ? "Your vote" : label}
    </Button>
  );
}

/** One player's requirements, and their code once standups show it. */
function Details({ score, name }: { score: TaskScore; name: string }) {
  const title = `${name}'s task`;
  return (
    <div className={score.code === null ? "details" : "details with-code"}>
      <section className="window" aria-label={title}>
        <header>
          <h2 className="exact">{title}</h2>
        </header>
        <div className="inside">
          <ol className="requirement-list">
            {score.requirements.map((line, i) => (
              <li key={line}>
                <span className="number label">{i + 1}.</span>
                <span>{line}</span>
              </li>
            ))}
          </ol>
        </div>
      </section>
      {score.code !== null && (
        <section className="window" aria-label={`${name}'s code`}>
          <header>
            <h2 className="exact">{score.task}.py</h2>
          </header>
          <CodeView code={score.code} label={`${name}'s code`} />
        </section>
      )}
    </div>
  );
}
