import type { Imwong } from "../client";
import { CodeView } from "../editor";
import { ImwongIcon } from "./_icons";
import { Button, CopyButton } from "./_parts";

/** Winks from beside the tabs while imwong has an answer for you. */
export function AskImwong({ onAsk, asking }: { onAsk: () => void; asking: boolean }) {
  return (
    <Button
      className="ask-imwong"
      aria-label="Ask imwong. Stuck? Try me"
      title="One answer each round, for the task you have open"
      disabled={asking}
      onClick={onAsk}
    >
      <ImwongIcon winks={!asking} />{" "}
      <span className="words">{asking ? "Thinking..." : "stuck?? try me"}</span>
    </Button>
  );
}

/** imwong's side of the conversation. */
export function ImwongNotes({ imwong }: { imwong: Imwong }) {
  const { answer, asking, canAsk } = imwong;
  if (asking) return <p role="status">imwong is thinking very hard...</p>;
  return (
    <>
      {answer ? (
        <div className="imwong-answer">
          <div className="split">
            <p role="status">
              <span className="file-name">{answer.task}.py</span>: {answer.message}
            </p>
            <CopyButton text={answer.code} />
          </div>
          <CodeView code={answer.code} label={`imwong's code for ${answer.task}`} />
        </div>
      ) : (
        <p>imwong can write your function for you.</p>
      )}
      <p className="quiet">
        {canAsk
          ? "You get one answer each round, for the task you have open."
          : "That's all from imwong for now."}
      </p>
    </>
  );
}
