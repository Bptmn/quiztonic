import { useEffect, useEffectEvent, useRef } from "react";
import type { Question } from "../api/types";
import { CitationBox } from "../components/Citation";
import { Segmented, TagButtons } from "../components/Segmented";
import { LEVEL, letter } from "../lib/format";
import { FELT, QUESTION_TAGS, VERDICTS, claimedVerdicts, toggle, type QuestionReview } from "../lib/review";
import { isRight, type Answer, type Session } from "../lib/session";

interface QuizProps {
  session: Session;
  reviewMode: boolean;
  /** The public demo opens the quotes after each answer: they are the product's proof. */
  demo?: boolean;
  onChoose: (questionId: string, chosen: number[]) => void;
  onCheck: (questionId: string) => void;
  onGo: (pos: number) => void;
  onFinish: () => void;
  onReview: (questionId: string, patch: Partial<QuestionReview>) => void;
}

function typingTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  if (target.isContentEditable || target instanceof HTMLTextAreaElement || target instanceof HTMLSelectElement) return true;
  return target instanceof HTMLInputElement && !["radio", "checkbox", "button"].includes(target.type);
}

export function Quiz({ session, reviewMode, demo = false, onChoose, onCheck, onGo, onFinish, onReview }: QuizProps) {
  const questions = session.result.quiz.questions;
  const index = session.order[session.pos] ?? 0;
  const question = questions[index]!;
  const answer = session.answers[question.id]!;
  const last = session.pos + 1 >= session.order.length;
  const next = () => (last ? onFinish() : onGo(session.pos + 1));

  // Keys: a letter (or its number) picks an option, Enter checks then moves on, the arrows move.
  const onKey = useEffectEvent((event: KeyboardEvent) => {
    if (event.altKey || event.ctrlKey || event.metaKey || typingTarget(event.target)) return;
    const target = event.target as HTMLElement | null;
    const pick = "abcdef".indexOf(event.key.toLowerCase());
    const digit = "123456".indexOf(event.key);
    const option = pick >= 0 ? pick : digit;
    if (option >= 0 && option < question.options.length && !answer.checked) {
      event.preventDefault();
      const chosen =
        question.type !== "multiple"
          ? [option]
          : answer.chosen.includes(option)
            ? answer.chosen.filter((i) => i !== option)
            : [...answer.chosen, option].sort((a, b) => a - b);
      onChoose(question.id, chosen);
    } else if (event.key === "Enter" && !target?.closest("button, a, summary")) {
      event.preventDefault();
      if (answer.checked) next();
      else onCheck(question.id);
    } else if ((event.key === "ArrowRight" || event.key === "ArrowLeft") && !(target instanceof HTMLInputElement)) {
      event.preventDefault();
      if (event.key === "ArrowRight") next();
      else onGo(session.pos - 1);
    }
  });
  useEffect(() => {
    const listener = (event: KeyboardEvent) => onKey(event);
    window.addEventListener("keydown", listener);
    return () => window.removeEventListener("keydown", listener);
  }, []);

  return (
    <div className="quiz">
      <div className="quiz-top">
        <span aria-live="polite">
          Card {session.pos + 1} of {session.order.length}
        </span>
        <div className="dots" aria-hidden="true">
          {session.order.map((i, pos) => {
            const q = questions[i]!;
            const state = session.answers[q.id];
            const kind = pos === session.pos ? "now" : !state?.checked ? "" : isRight(q, state) ? "right" : "wrong";
            return <span key={q.id} className={kind} />;
          })}
        </div>
        <button type="button" className="link-btn" onClick={onFinish}>
          See results
        </button>
      </div>
      <QuestionCard
        key={`${question.id}-${session.pos}`}
        question={question}
        answer={answer}
        lang={session.result.quiz.language}
        reviewMode={reviewMode}
        openQuotes={reviewMode || demo}
        quoteFrom={demo ? "the article" : undefined}
        review={session.review?.questions[question.id] ?? null}
        saved={session.saved}
        first={session.pos === 0}
        last={last}
        onChoose={(chosen) => onChoose(question.id, chosen)}
        onCheck={() => onCheck(question.id)}
        onPrev={() => onGo(session.pos - 1)}
        onNext={next}
        onReview={(patch) => onReview(question.id, patch)}
      />
      <p className="keys-hint">
        Keyboard: <kbd>A</kbd>–<kbd>{letter(question.options.length - 1)}</kbd> to pick, <kbd>Enter</kbd> to check and go on,{" "}
        <kbd>←</kbd> <kbd>→</kbd> to move between cards.
      </p>
    </div>
  );
}

interface CardProps {
  question: Question;
  answer: Answer;
  lang: string;
  reviewMode: boolean;
  /** Quotes shown open once checked: in review mode, and on the demo. */
  openQuotes: boolean;
  /** What the quotes come from, when not the player's own document. */
  quoteFrom?: string;
  review: QuestionReview | null;
  saved: boolean;
  first: boolean;
  last: boolean;
  onChoose: (chosen: number[]) => void;
  onCheck: () => void;
  onPrev: () => void;
  onNext: () => void;
  onReview: (patch: Partial<QuestionReview>) => void;
}

export function QuestionCard(props: CardProps) {
  const { question, answer, lang, reviewMode, openQuotes, quoteFrom, review, saved, first, last, onChoose, onCheck, onPrev, onNext, onReview } = props;
  const multiple = question.type === "multiple";
  const correct = new Set(question.correct_indices);
  const checked = answer.checked;
  const right = isRight(question, answer);
  const stem = useRef<HTMLHeadingElement>(null);
  const nextButton = useRef<HTMLButtonElement>(null);
  const claimed = claimedVerdicts(question);
  const wasChecked = useRef(checked);

  useEffect(() => {
    stem.current?.focus({ preventScroll: true });
  }, []);
  useEffect(() => {
    if (checked && !wasChecked.current) nextButton.current?.focus();
    wasChecked.current = checked;
  }, [checked]);

  function choose(i: number, on: boolean) {
    if (multiple) onChoose(on ? [...answer.chosen, i].sort((a, b) => a - b) : answer.chosen.filter((x) => x !== i));
    else onChoose([i]);
  }

  const verdict = !checked ? null : answer.chosen.length === 0 ? ["pill", "Answer shown"] : right ? ["pill pill-ok", "Correct!"] : ["pill pill-bad", "Not quite"];

  return (
    <article className={review?.skipped ? "sheet card skipped" : "sheet card"} data-id={question.id}>
      <div className="card-tags">
        {/* In review mode the level stays hidden until checked, so as not to colour the felt difficulty. */}
        {!reviewMode || checked ? <span className="pill pill-level">{LEVEL[question.difficulty] ?? question.difficulty}</span> : null}
        <span className="pill">{multiple ? "Pick all that apply" : "Pick one"}</span>
        {verdict ? (
          <span className={verdict[0]} role="status">
            {verdict[1]}
          </span>
        ) : null}
      </div>
      <h1 ref={stem} className="stem" lang={lang} tabIndex={-1}>
        {question.stem}
      </h1>
      <ul className="opts" aria-label="Options">
        {question.options.map((text, i) => {
          const chosen = answer.chosen.includes(i);
          const kind = !checked ? "" : correct.has(i) ? (chosen ? "right" : "missed") : chosen ? "wrong" : "idle";
          const mark = { "": "", right: "✓ Right", missed: multiple && answer.chosen.length ? "✓ Also right, missed" : "✓ Right answer", wrong: "✕ Not this one", idle: "" }[kind];
          const changed = review !== null && review.verdicts[i] !== claimed[i];
          return (
            <li key={i} className={changed ? "changed" : undefined}>
              <label className={checked ? `opt locked ${kind}` : "opt"}>
                <input
                  type={multiple ? "checkbox" : "radio"}
                  name={question.id}
                  value={i}
                  checked={chosen}
                  disabled={checked}
                  onChange={(event) => choose(i, event.target.checked)}
                />
                <span className="letter" aria-hidden="true">
                  {letter(i)}
                </span>
                <span className="opt-text" lang={lang}>
                  {text}
                </span>
                <span className="opt-mark">{mark}</span>
              </label>
              {reviewMode && checked && review ? (
                <div className="verdicts">
                  {changed ? <span className="changed-mark">changed</span> : null}
                  <span className="muted">Your verdict on {letter(i)}:</span>
                  <Segmented
                    label={`Your verdict on option ${letter(i)}`}
                    choices={VERDICTS}
                    value={review.verdicts[i] ?? null}
                    disabled={saved}
                    onChange={(value) => {
                      if (!value) return;
                      const verdicts = [...review.verdicts];
                      verdicts[i] = value;
                      onReview({ verdicts });
                    }}
                  />
                </div>
              ) : null}
            </li>
          );
        })}
      </ul>
      {checked ? (
        <div className="answer">
          {/* The proof stays folded behind a button; review mode opens it, since judging a question means reading its quotes, and the demo, to show it. */}
          <details className="proof" open={openQuotes}>
            <summary className="btn">
              <span className="when-closed">See the quotes</span>
              <span className="when-open">Hide the quotes</span>
            </summary>
            <div className="proof-body">
              {question.citations.map((citation) => (
                <CitationBox key={`${citation.passage_id}-${citation.char_start}`} citation={citation} lang={lang} from={quoteFrom} />
              ))}
              <p className="explanation" lang={lang}>
                <strong>Why? </strong>
                {question.explanation}
              </p>
            </div>
          </details>
          {reviewMode && review ? (
            <div className="review">
              <div className="review-line">
                <h3>Felt difficulty</h3>
                <Segmented label="Felt difficulty" choices={FELT} value={review.felt} allowNone disabled={saved} onChange={(felt) => onReview({ felt })} />
              </div>
              <div className="review-block">
                <h3>Flaws</h3>
                <TagButtons
                  label="Flaws of this question"
                  choices={QUESTION_TAGS}
                  selected={review.tags}
                  disabled={saved}
                  onToggle={(value, on) => onReview({ tags: toggle(review.tags, value, on) })}
                />
              </div>
              <textarea
                className="comment"
                placeholder="Comment (optional)"
                aria-label={`Comment on question ${question.id}`}
                value={review.comment}
                disabled={saved}
                onChange={(event) => onReview({ comment: event.target.value })}
              />
              <label className="check">
                <input type="checkbox" checked={review.skipped} disabled={saved} onChange={(event) => onReview({ skipped: event.target.checked })} />
                Do not count this question (not reviewed)
              </label>
            </div>
          ) : null}
        </div>
      ) : null}
      <div className="card-nav">
        <button type="button" className="btn" disabled={first} onClick={onPrev}>
          Previous
        </button>
        <div className="right-side">
          {checked ? (
            <button ref={nextButton} type="button" className="btn btn-primary" onClick={onNext}>
              {last ? "See my results" : "Next card"}
            </button>
          ) : (
            <button type="button" className="btn btn-primary" onClick={onCheck}>
              Check
            </button>
          )}
        </div>
      </div>
    </article>
  );
}
