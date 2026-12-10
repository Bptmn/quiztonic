import { useEffect, useEffectEvent, useRef, useState } from "react";
import { ApiError, deleteAllQuizzes, deleteQuiz, listAllQuizzes, listQuizzes } from "../api/client";
import type { QuizSummary } from "../api/types";
import { ProblemBox, type ProblemInfo } from "../components/ProblemBox";
import { withLocalRounds } from "../lib/demoRounds";
import { dateText, plural } from "../lib/format";
import { ALL_QUIZZES, libraryNumbers, viewQuizzes, type ListView, type Show, type Sort } from "../lib/library";

// My quizzes: what the quiz memory keeps on this server, with its quotes but never the document,
// under the client key (docs/api.md, "Quiz memory").
interface Props {
  apiKey: string;
  /** Signed in with the instance password: the calls go with the session cookie. */
  signedIn: boolean;
  /** The public demo: a sample quiz first, rounds from this browser, no delete buttons (C-new). */
  demo?: boolean;
  onNew: () => void;
  onReview: (id: string) => void;
  onRetake: (id: string) => void;
  onDeleted: (id: string | null) => void;
  onMemoryDisabled: () => void;
  problem: ProblemInfo | null;
}

// The quiz's language, shown as a tag beside its title: "FR" or "EN", read out in full.
const LANGUAGE_NAMES: Record<QuizSummary["language"], string> = { fr: "French", en: "English" };

function problemOf(error: unknown): ProblemInfo {
  if (error instanceof ApiError) return { title: error.message, detail: error.detail, code: error.code };
  return { title: "Something went wrong", detail: String(error) };
}

function privacyText(days: number | null): string {
  const kept = days ? `for ${plural(days, "day")}` : "until you delete them";
  return `Your quizzes are kept on this QuizTonic server ${kept}: the questions, the answers, the quotes from your document and your scores. The document itself is never kept.`;
}

export function Library({ apiKey, signedIn, demo = false, onNew, onReview, onRetake, onDeleted, onMemoryDisabled, problem: outside }: Props) {
  const [items, setItems] = useState<QuizSummary[]>([]);
  const [cursor, setCursor] = useState<string | null>(null);
  const [retention, setRetention] = useState<number | null | undefined>(undefined);
  const [loading, setLoading] = useState(true);
  const [problem, setProblem] = useState<ProblemInfo | null>(null);
  const [view, setView] = useState<ListView>(ALL_QUIZZES);
  const heading = useRef<HTMLHeadingElement>(null);
  const authed = Boolean(apiKey) || signedIn;

  async function loadOlder(from: string) {
    setLoading(true);
    setProblem(null);
    try {
      const page = await listQuizzes(apiKey, from);
      setItems((current) => [...current, ...(demo ? withLocalRounds(page.items) : page.items)]);
      setCursor(page.next_cursor);
    } catch (error) {
      setProblem(problemOf(error));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    heading.current?.focus({ preventScroll: true });
  }, []);

  // An effect event, so that a new callback from a re-render of App does not fetch page 1 again
  // and drop the pages already loaded.
  const memoryDisabled = useEffectEvent(() => onMemoryDisabled());

  // Every page, on arrival, for the numbers and the search (state set only once the server answered).
  useEffect(() => {
    if (!authed) return;
    let cancelled = false;
    listAllQuizzes(apiKey).then(
      (page) => {
        if (cancelled) return;
        setItems(demo ? withLocalRounds(page.items) : page.items);
        setCursor(page.next_cursor);
        setRetention(page.retention_days);
        setLoading(false);
      },
      (error: unknown) => {
        if (cancelled) return;
        if (error instanceof ApiError && error.code === "memory_disabled") memoryDisabled();
        setProblem(problemOf(error));
        setLoading(false);
      },
    );
    return () => {
      cancelled = true;
    };
  }, [apiKey, authed, demo]);

  async function remove(item: QuizSummary) {
    if (!window.confirm(`Delete "${item.title}" and its scores? This cannot be undone.`)) return;
    try {
      await deleteQuiz(apiKey, item.id);
      setItems((current) => current.filter((x) => x.id !== item.id));
      onDeleted(item.id);
    } catch (error) {
      setProblem({ ...problemOf(error), title: "The quiz could not be deleted" });
    }
  }

  async function removeAll() {
    if (!window.confirm("Delete every quiz kept on this server, with their scores? This cannot be undone.")) return;
    try {
      await deleteAllQuizzes(apiKey);
      setItems([]);
      setCursor(null);
      onDeleted(null);
    } catch (error) {
      setProblem({ ...problemOf(error), title: "The quizzes could not be deleted" });
    }
  }

  const missingKey: ProblemInfo | null = authed
    ? null
    : { title: "The client key is missing", detail: "Enter it on the New quiz page, under the options, then come back." };
  const shown = outside ?? missingKey ?? problem;
  const empty = !loading && !problem && authed && items.length === 0;
  const shownItems = viewQuizzes(items, view);
  const filtered = view.query.trim() !== "" || view.show !== "all";
  // The demo's sample: the first quiz in the order the server lists them.
  const sample = items[0];

  return (
    <div className="library">
      <div className="library-head">
        <h1 ref={heading} className="headline" tabIndex={-1}>
          My <mark>quizzes</mark>
        </h1>
        {items.length > 0 && !demo ? (
          <button type="button" className="btn btn-primary" onClick={onNew}>
            Make a new quiz
          </button>
        ) : null}
      </div>
      {demo && sample && !loading ? (
        <section className="sheet demo-start" aria-labelledby="demo-start-title">
          <div>
            <h2 id="demo-start-title">New here? Start with one quiz</h2>
            <p className="muted">
              {plural(sample.question_count, "question")} on <strong>{sample.title}</strong>. After each answer, the quote from the article that proves it.
            </p>
          </div>
          <button type="button" className="btn btn-primary demo-start-btn" onClick={() => onRetake(sample.id)}>
            Try a sample quiz
          </button>
        </section>
      ) : null}
      {items.length > 0 && !loading ? <Numbers items={items} demo={demo} /> : null}
      {retention !== undefined && !demo ? <p className="note serif">{privacyText(retention)}</p> : null}
      {shown ? <ProblemBox problem={shown} /> : null}
      {empty ? (
        <section className="sheet empty">
          <div className="empty-cards" aria-hidden="true">
            <span />
            <span />
          </div>
          <div className="empty-text">
            <h2>No quiz kept yet</h2>
            <p className="muted">Every quiz you make here is added to this list, with your scores, so you can review or retake it later.</p>
            <button type="button" className="btn btn-primary" onClick={onNew}>
              Make my first quiz
            </button>
          </div>
        </section>
      ) : null}
      {items.length > 1 && !loading ? <ListControls view={view} onView={setView} /> : null}
      {filtered && !loading ? (
        <p className="library-count" role="status">
          {shownItems.length === 0 ? "No quiz matches." : `${quizCount(shownItems.length)} of ${items.length}.`}{" "}
          {shownItems.length === 0 ? (
            <button type="button" className="link-btn" onClick={() => setView({ ...ALL_QUIZZES, sort: view.sort })}>
              Show them all
            </button>
          ) : null}
        </p>
      ) : null}
      <ul className="library-list" aria-busy={loading}>
        {shownItems.map((item) => (
          <li key={item.id} className="sheet library-item">
            <div className="library-title">
              <h2>{item.title}</h2>
              <span className="pill lang-tag" title={LANGUAGE_NAMES[item.language]}>
                <span aria-hidden="true">{item.language.toUpperCase()}</span>
                <span className="sr-only">{LANGUAGE_NAMES[item.language]}</span>
              </span>
            </div>
            <div className="library-meta">
              <span>{dateText(item.created_at)}</span>
              <span>{plural(item.question_count, "question")}</span>
              {item.attempt_count ? (
                <>
                  <span>
                    Last score <strong>{item.last_score}/{item.question_count}</strong>
                  </span>
                  <span>
                    Best <strong>{item.best_score}/{item.question_count}</strong>
                  </span>
                  <span>{plural(item.attempt_count, "round")}</span>
                </>
              ) : (
                <span>Not taken yet</span>
              )}
            </div>
            <div className="library-actions">
              <button type="button" className="btn" onClick={() => onReview(item.id)} aria-label={`Review ${item.title}`}>
                Review
              </button>
              <button type="button" className="btn btn-primary" onClick={() => onRetake(item.id)} aria-label={`Retake ${item.title}`}>
                Retake
              </button>
              {demo ? null : (
                <button type="button" className="link-btn" onClick={() => void remove(item)} aria-label={`Delete ${item.title}`}>
                  Delete
                </button>
              )}
            </div>
          </li>
        ))}
        {loading && apiKey
          ? [0, 1, 2].map((i) => (
              <li key={`skeleton-${i}`} className="sheet library-item skeleton" aria-hidden="true">
                <i style={{ width: "55%" }} />
                <i style={{ width: "35%" }} />
              </li>
            ))
          : null}
      </ul>
      {loading && apiKey ? <p className="sr-only" role="status">Loading your quizzes…</p> : null}
      <div className="row">
        {cursor && !loading ? (
          <button type="button" className="btn" onClick={() => void loadOlder(cursor)}>
            Show older quizzes
          </button>
        ) : null}
        {items.length > 0 && !loading && !demo ? (
          <button type="button" className="link-btn danger" onClick={() => void removeAll()}>
            Delete every quiz
          </button>
        ) : null}
      </div>
    </div>
  );
}

function quizCount(n: number): string {
  return `${n} ${n === 1 ? "quiz" : "quizzes"}`;
}

function percent(share: number): string {
  return `${Math.round(share * 100)} %`;
}

function dollars(amount: number, digits: number): string {
  return `$${amount.toFixed(digits)}`;
}

/** The numbers over every kept quiz; on the demo, what the quizzes are and this browser's rounds. */
function Numbers({ items, demo }: { items: QuizSummary[]; demo: boolean }) {
  if (demo) return <DemoNumbers items={items} />;
  const n = libraryNumbers(items);
  return (
    <section className="numbers" aria-labelledby="numbers-title">
      <h2 id="numbers-title" className="sr-only">
        Your numbers
      </h2>
      <div className="sheet number">
        <b>{n.quizzes}</b>
        <span>{n.quizzes === 1 ? "quiz made" : "quizzes made"}</span>
        <small>
          {n.french} French · {n.english} English
        </small>
      </div>
      <div className="sheet number">
        <b>{n.rounds}</b>
        <span>{n.rounds === 1 ? "round played" : "rounds played"}</span>
        <small>{n.notTaken ? `${quizCount(n.notTaken)} not taken yet` : "Every quiz taken"}</small>
      </div>
      <div className="sheet number number-marker">
        <b>{n.averageBest === null ? "–" : percent(n.averageBest)}</b>
        <span>best score, on average</span>
        <small>{n.perfect ? `${quizCount(n.perfect)} at 100 %` : "None at 100 % yet"}</small>
      </div>
      <div className="sheet number">
        <b>{dollars(n.costUsd, 2)}</b>
        <span>spent on AI models</span>
        <small>about {dollars(n.costUsd / n.quizzes, 3)} a quiz</small>
      </div>
    </section>
  );
}

/** The demo's numbers: facts about its quizzes, and the rounds kept in this browser (C-new),
 * never another visitor's. */
function DemoNumbers({ items }: { items: QuizSummary[] }) {
  const n = libraryNumbers(items);
  const questions = items.reduce((sum, item) => sum + item.question_count, 0);
  return (
    <section className="numbers" aria-labelledby="numbers-title">
      <h2 id="numbers-title" className="sr-only">
        These quizzes, and your rounds in this browser
      </h2>
      <div className="sheet number">
        <b>{n.quizzes}</b>
        <span>{n.quizzes === 1 ? "quiz made" : "quizzes made"}</span>
        <small>
          {n.french} French · {n.english} English
        </small>
      </div>
      <div className="sheet number">
        <b>{questions}</b>
        <span>questions, each one checked</span>
        <small>by a second AI model, against the article</small>
      </div>
      <div className="sheet number">
        <b>{dollars(n.costUsd / n.quizzes, 3)}</b>
        <span>in AI models per quiz</span>
        <small>
          {dollars(n.costUsd, 2)} for all {n.quizzes}
        </small>
      </div>
      <div className="sheet number number-marker">
        <b>{n.rounds}</b>
        <span>{n.rounds === 1 ? "round you played" : "rounds you played"}</span>
        <small>{n.averageBest === null ? "Kept in this browser only" : `Best score ${percent(n.averageBest)} on average`}</small>
      </div>
    </section>
  );
}

const SHOWS: [Show, string][] = [
  ["all", "All"],
  ["retake", "To retake"],
  ["new", "Not taken"],
  ["fr", "French"],
  ["en", "English"],
];

function ListControls({ view, onView }: { view: ListView; onView: (view: ListView) => void }) {
  return (
    <div className="list-controls">
      <label className="search">
        <span className="sr-only">Search a title</span>
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
          <circle cx="11" cy="11" r="7" />
          <path d="M20 20l-4-4" />
        </svg>
        <input type="search" placeholder="Search a title" value={view.query} onChange={(event) => onView({ ...view, query: event.target.value })} />
      </label>
      <div className="show" role="group" aria-label="Show">
        {SHOWS.map(([value, text]) => (
          <button key={value} type="button" aria-pressed={view.show === value} onClick={() => onView({ ...view, show: value })}>
            {text}
          </button>
        ))}
      </div>
      <label className="sort">
        Sort
        <select value={view.sort} onChange={(event) => onView({ ...view, sort: event.target.value as Sort })}>
          <option value="newest">Newest first</option>
          <option value="lowest">Lowest score first</option>
          <option value="title">A to Z</option>
        </select>
      </label>
    </div>
  );
}
