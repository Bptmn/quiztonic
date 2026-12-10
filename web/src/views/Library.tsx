import { useEffect, useEffectEvent, useRef, useState } from "react";
import { ApiError, deleteAllQuizzes, deleteQuiz, listQuizzes } from "../api/client";
import type { QuizSummary } from "../api/types";
import { ProblemBox, type ProblemInfo } from "../components/ProblemBox";
import { dateText, plural } from "../lib/format";

// My quizzes: what the quiz memory keeps on this server, with its quotes but never the document,
// under the client key (docs/api.md, "Quiz memory").
interface Props {
  apiKey: string;
  /** Signed in with the instance password: the calls go with the session cookie. */
  signedIn: boolean;
  /** The public demo: deleting is refused, so the buttons explain why instead. */
  demo?: boolean;
  onDemoBlocked?: () => void;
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

export function Library({ apiKey, signedIn, demo = false, onDemoBlocked, onNew, onReview, onRetake, onDeleted, onMemoryDisabled, problem: outside }: Props) {
  const [items, setItems] = useState<QuizSummary[]>([]);
  const [cursor, setCursor] = useState<string | null>(null);
  const [retention, setRetention] = useState<number | null | undefined>(undefined);
  const [loading, setLoading] = useState(true);
  const [problem, setProblem] = useState<ProblemInfo | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const authed = Boolean(apiKey) || signedIn;

  async function loadOlder(from: string) {
    setLoading(true);
    setProblem(null);
    try {
      const page = await listQuizzes(apiKey, from);
      setItems((current) => [...current, ...page.items]);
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

  // The first page, on arrival (state set only once the server answered).
  useEffect(() => {
    if (!authed) return;
    let cancelled = false;
    listQuizzes(apiKey, null).then(
      (page) => {
        if (cancelled) return;
        setItems(page.items);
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
  }, [apiKey, authed]);

  async function remove(item: QuizSummary) {
    if (demo) {
      onDemoBlocked?.();
      return;
    }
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
    if (demo) {
      onDemoBlocked?.();
      return;
    }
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

  return (
    <div className="library">
      <div className="library-head">
        <h1 ref={heading} className="headline" tabIndex={-1}>
          My <mark>quizzes</mark>
        </h1>
        {items.length > 0 ? (
          <button type="button" className="btn btn-primary" onClick={onNew}>
            Make a new quiz
          </button>
        ) : null}
      </div>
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
      <ul className="library-list" aria-busy={loading}>
        {items.map((item) => (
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
              <button type="button" className="link-btn" onClick={() => void remove(item)} aria-label={`Delete ${item.title}`}>
                Delete
              </button>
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
        {items.length > 0 && !loading ? (
          <button type="button" className="link-btn danger" onClick={() => void removeAll()}>
            Delete every quiz
          </button>
        ) : null}
      </div>
    </div>
  );
}
