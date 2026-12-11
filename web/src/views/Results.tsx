import { useEffect, useMemo, useRef, useState } from "react";
import type { Question, QuizResult } from "../api/types";
import { TagButtons } from "../components/Segmented";
import { LEVEL, LEVELS, letter, plural, reportNotes, whereText } from "../lib/format";
import { QUIZ_TAGS, progressText, sha256Hex, toggle } from "../lib/review";
import { isRight, type Session } from "../lib/session";

interface Props {
  session: Session;
  reviewMode: boolean;
  /** The public demo: no trace id, which means nothing to a visitor. */
  demo?: boolean;
  onReplay: (indices: number[]) => void;
  onRetake: () => void;
  onNewDocument: () => void;
  onOpenCard: (index: number) => void;
  review: ReviewPanelProps | null;
}

function scoreTitle(ratio: number): string {
  if (ratio === 1) return "Perfect round!";
  if (ratio >= 0.7) return "Nice round!";
  if (ratio >= 0.4) return "Good start!";
  return "Let's look again";
}

export function Results({ session, reviewMode, demo = false, onReplay, onRetake, onNewDocument, onOpenCard, review }: Props) {
  const questions = session.result.quiz.questions;
  const right = questions.filter((q) => isRight(q, session.answers[q.id])).length;
  const ratio = questions.length ? right / questions.length : 0;
  const misses = questions.map((q, i) => (isRight(q, session.answers[q.id]) ? -1 : i)).filter((i) => i >= 0);
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    heading.current?.focus({ preventScroll: true });
  }, []);

  return (
    <div className="results">
      <div className="results-main">
        <section className="sheet score-card">
          <div className="sticker" aria-hidden="true">
            <b>{right}</b>
            <span>out of {questions.length}</span>
          </div>
          <div className="score-text">
            <h1 ref={heading} tabIndex={-1}>
              <span className="sr-only">
                {right} out of {questions.length}.{" "}
              </span>
              {scoreTitle(ratio)}
            </h1>
            {session.quizId || session.memoryNote ? (
              <p className="memory-note" aria-live="polite">
                {session.memoryNote || "Kept in My quizzes: you can review or retake it later."}
              </p>
            ) : null}
            <ul className="levels" aria-label="Score by difficulty">
              {LEVELS.map((level) => {
                const of = questions.filter((q) => q.difficulty === level);
                if (!of.length) return null;
                const ok = of.filter((q) => isRight(q, session.answers[q.id])).length;
                return (
                  <li key={level}>
                    <span className="lv">{LEVEL[level]}</span>
                    <span className="track" aria-hidden="true">
                      <span style={{ width: `${(ok / of.length) * 100}%` }} />
                    </span>
                    <span className="n">
                      {ok}/{of.length}
                    </span>
                  </li>
                );
              })}
            </ul>
            <div className="score-actions">
              {!reviewMode && misses.length > 0 ? (
                <button type="button" className="btn btn-primary" onClick={() => onReplay(misses)}>
                  Replay the {misses.length === 1 ? "miss" : `${misses.length} misses`}
                </button>
              ) : null}
              {session.quizId ? (
                <button type="button" className="btn" onClick={onRetake}>
                  Retake the quiz
                </button>
              ) : null}
              <button type="button" className="btn" onClick={onNewDocument}>
                New document
              </button>
            </div>
          </div>
        </section>
        <section className="sheet answers">
          <h2>Your answers</h2>
          <ul>
            {questions.map((question, index) => (
              <AnswerRow key={question.id} question={question} session={session} onOpen={() => onOpenCard(index)} />
            ))}
          </ul>
        </section>
        {reviewMode && review ? <ReviewPanel {...review} /> : null}
      </div>
      <About result={session.result} demo={demo} />
    </div>
  );
}

function AnswerRow({ question, session, onOpen }: { question: Question; session: Session; onOpen: () => void }) {
  const state = session.answers[question.id];
  const right = isRight(question, state);
  const kind = !state?.checked ? "skip" : right ? "right" : "wrong";
  const lang = session.result.quiz.language;
  const chosen = [...(state?.chosen ?? [])].sort((a, b) => a - b);
  const status = { right: ["✓", "right"], wrong: ["✕", "wrong"], skip: ["–", "not answered"] }[kind];
  return (
    <li>
      <details open={Boolean(state?.checked) && !right}>
        <summary>
          <span className={`status ${kind}`} role="img" aria-label={status[1]}>
            {status[0]}
          </span>
          <span className="q" lang={lang}>
            {question.stem}
          </span>
          <span className="lvl">{LEVEL[question.difficulty] ?? question.difficulty}</span>
        </summary>
        <div className="answer-body">
          <p className="answer-line">
            {state?.checked && chosen.length ? (
              <>
                <span className="muted">You picked </span>
                {chosen.map(letter).join(", ")}
                <span className="muted">. </span>
              </>
            ) : null}
            <span className="muted">{question.correct_indices.length > 1 ? "Right answers: " : "Right answer: "}</span>
            <strong lang={lang}>{question.correct_indices.map((i) => question.options[i]).join(" / ")}</strong>
          </p>
          {question.citations.map((c) => (
            <blockquote key={`${c.passage_id}-${c.char_start}`} lang={lang}>
              « {c.quote} » <span className="where">{whereText(c)}</span>
            </blockquote>
          ))}
          <p className="explanation" lang={lang}>
            {question.explanation}
          </p>
          <button type="button" className="link-btn" onClick={onOpen}>
            Open this card
          </button>
        </div>
      </details>
    </li>
  );
}

function About({ result, demo }: { result: QuizResult; demo: boolean }) {
  const report = result.report;
  const fixed = report.regenerations + report.replacements;
  const notes = reportNotes(report);
  const download = useMemo(() => URL.createObjectURL(new Blob([JSON.stringify(result, null, 2)], { type: "application/json" })), [result]);
  useEffect(() => () => URL.revokeObjectURL(download), [download]);
  return (
    <aside className="about" aria-labelledby="about-title">
      <h2 id="about-title">About this quiz</h2>
      <dl className="stats">
        <div>
          <dt>Questions</dt>
          <dd>
            {report.delivered} of {report.requested}
          </dd>
        </div>
        <div>
          <dt>Time</dt>
          <dd>{Math.round(report.latency_ms / 1000)} s</dd>
        </div>
        <div>
          <dt>Cost</dt>
          <dd>
            ${report.cost.total_usd.toFixed(3)}
            {report.cost.complete === false ? <small>incomplete</small> : null}
          </dd>
        </div>
        <div>
          <dt>Text covered</dt>
          <dd>{Math.round(report.coverage * 100)} %</dd>
        </div>
      </dl>
      {fixed > 0 ? (
        <p className="about-rewritten">
          {plural(fixed, "question")} {fixed === 1 ? "was" : "were"} rewritten after a check found a flaw.
        </p>
      ) : null}
      {notes.length ? (
        <ul className="warnings">
          {notes.map((note) => (
            <li key={note}>{note}</li>
          ))}
        </ul>
      ) : null}
      <div className="models">
        {report.models.generation ? (
          <span>
            Written by <strong>{report.models.generation}</strong>
          </span>
        ) : null}
        {report.models.verification ? (
          <span>
            Checked by <strong>{report.models.verification}</strong>
          </span>
        ) : null}
      </div>
      <a className="download" href={download} download="quiz.json">
        Download the quiz (JSON)
      </a>
      {report.trace_id && !demo ? <p className="trace">trace {report.trace_id}</p> : null}
    </aside>
  );
}

export interface ReviewPanelProps {
  session: Session;
  needsKey: boolean;
  onKey: (key: string) => void;
  onTags: (tags: string[]) => void;
  onComment: (comment: string) => void;
  onFile: (file: File) => void;
  onSave: () => Promise<void>;
  onDiscard: () => void;
  status: { text: string; ok: boolean } | null;
}

function ReviewPanel({ session, needsKey, onKey, onTags, onComment, onFile, onSave, onDiscard, status }: ReviewPanelProps) {
  const review = session.review!;
  const saved = session.saved;
  const [saving, setSaving] = useState(false);
  const [repickHelp, setRepickHelp] = useState<string | null>(null);
  const source = session.source;
  const needsFile = source.kind === "file" && !session.file;

  async function repick(file: File | undefined) {
    if (!file || source.kind !== "file") return;
    const sha = source.sha256 ? await sha256Hex(file) : null;
    if (file.name !== source.filename || file.size !== source.size || (sha && sha !== source.sha256)) {
      setRepickHelp(`This is not the same file: "${source.filename}" (${source.size} bytes) is needed.`);
      return;
    }
    onFile(file);
  }

  return (
    <section className="sheet review-panel" aria-labelledby="review-title">
      <h2 id="review-title">Review of this quiz</h2>
      {session.restored ? <p className="muted">Review in progress restored from this browser.</p> : null}
      <div className="field">
        <span className="field-label">Flaws of the quiz as a whole</span>
        <TagButtons label="Flaws of the quiz" choices={QUIZ_TAGS} selected={review.tags} disabled={saved} onToggle={(value, on) => onTags(toggle(review.tags, value, on))} />
      </div>
      <div className="field">
        <label htmlFor="quiz-comment" className="field-label">
          Comment on the quiz (optional)
        </label>
        <textarea
          id="quiz-comment"
          className="comment"
          placeholder="Overall impression, what is missing, what gets in the way…"
          value={review.comment}
          disabled={saved}
          onChange={(event) => onComment(event.target.value)}
        />
      </div>
      {needsFile && source.kind === "file" && !saved ? (
        <div className="field">
          <label htmlFor="repick" className="field-label">
            Choose the file again to save
          </label>
          <input id="repick" type="file" onChange={(event) => void repick(event.target.files?.[0])} />
          <p className="field-hint">
            {repickHelp ?? `The file "${source.filename}" is not kept by the browser after a reload: choose it again to save it with the review.`}
          </p>
        </div>
      ) : null}
      {needsKey && !saved ? (
        <div className="field">
          <label htmlFor="review-key" className="field-label">
            Client API key, to save
          </label>
          <input id="review-key" className="input input-key" type="password" autoComplete="off" placeholder="qt_…" onChange={(event) => onKey(event.target.value)} />
        </div>
      ) : null}
      <p className="muted">{progressText(session)}</p>
      <div className="row">
        <button
          type="button"
          className="btn btn-primary"
          disabled={saved || saving}
          onClick={async () => {
            setSaving(true);
            await onSave();
            setSaving(false);
          }}
        >
          {saved ? "Review saved" : "Save review"}
        </button>
        <button type="button" className="btn" disabled={saved || saving} onClick={onDiscard}>
          Discard review
        </button>
        <span className={status?.ok ? "saved" : undefined} aria-live="polite">
          {saving ? "Saving…" : status?.text}
        </span>
      </div>
    </section>
  );
}
