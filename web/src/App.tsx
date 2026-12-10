import { useCallback, useEffect, useRef, useState, type MouseEvent, type ReactNode } from "react";
import { ApiError, createQuiz, getQuiz, saveReview, sendAttempt, sessionState, signIn, signOut } from "./api/client";
import type { StoredQuiz } from "./api/types";
import { DemoBanner, DemoDialog, type DemoAction } from "./components/Demo";
import type { ProblemInfo } from "./components/ProblemBox";
import { ProblemBox } from "./components/ProblemBox";
import { dateText } from "./lib/format";
import { readDefaults } from "./lib/defaults";
import { recordRound, roundsOf } from "./lib/demoRounds";
import { readInitialKey, rememberKey } from "./lib/key";
import { clearDraft, loadDraft, newReview, reviewModeOn, saveDraft, sha256Hex, submission, type QuestionReview } from "./lib/review";
import { href, navigate, useRoute, type Route } from "./lib/router";
import { attemptAnswers, isRight, newSession, restart, sourceName, type Session } from "./lib/session";
import { INITIAL_SETUP, MissingInput, buildOptions, captureSource, type SetupState } from "./lib/setup";
import { Library } from "./views/Library";
import { Login } from "./views/Login";
import { Quiz } from "./views/Quiz";
import { Results, type ReviewPanelProps } from "./views/Results";
import { Help } from "./views/Help";
import { Settings } from "./views/Settings";
import { Setup, type KeyState } from "./views/Setup";
import { Waiting } from "./views/Waiting";

/** The browser session of a server with an instance password (docs/api.md#browser-sessions). */
interface Auth {
  checked: boolean;
  passwordLogin: boolean;
  signedIn: boolean;
  /** The public demo instance: open to anyone, read-only (docs/deployment.md, "A demo instance"). */
  demo: boolean;
}

interface Pending {
  controller: AbortController;
  startedAt: number;
  count: number;
  from: string;
}

const UNSAVED = "The review in progress is not saved. Leave it? The draft stays in this browser.";

function problemOf(error: unknown): ProblemInfo {
  if (error instanceof ApiError) return { title: error.message, detail: error.detail, code: error.code };
  return { title: "Something went wrong", detail: error instanceof Error ? error.message : String(error) };
}

/** A stored quiz opened for review: the answers of its last round, revealed (on the demo, the
 * last round kept in this browser). */
function reviewSession(stored: StoredQuiz, demo: boolean): Session {
  const session = newSession(stored.result, {
    source: { kind: "stored", title: stored.summary.title },
    quizId: stored.summary.id,
    attempt: "done",
  });
  const mine = demo ? roundsOf(stored.summary.id) : null;
  const last = demo ? (mine ? { created_at: mine.lastAt, answers: mine.answers } : undefined) : stored.attempts[0];
  const chosen = Object.fromEntries((last?.answers ?? []).map((a) => [a.question_id, a.chosen]));
  const answers = { ...session.answers };
  for (const question of stored.result.quiz.questions) {
    const picked = chosen[question.id];
    if (picked) answers[question.id] = { chosen: [...picked], checked: true };
  }
  const memoryNote = last ? `Your last round, ${dateText(last.created_at)}.` : "Not taken yet: here are the right answers and their quotes.";
  return { ...session, answers, memoryNote };
}

export function App() {
  const [reviewMode] = useState(reviewModeOn);
  const [keyState, setKeyState] = useState<KeyState>(() => {
    const initial = readInitialKey();
    return { key: initial.key, remember: initial.remembered, fromSession: initial.fromSession };
  });
  const [keyOpen, setKeyOpen] = useState(() => !keyState.key);
  // With a key (start.sh's, or one remembered) there is nothing to ask the server.
  const [auth, setAuth] = useState<Auth>(() => ({ checked: Boolean(keyState.key), passwordLogin: false, signedIn: false, demo: false }));
  const [demoAction, setDemoAction] = useState<DemoAction | null>(null);
  const [setup, setSetup] = useState<SetupState>(() => ({ ...INITIAL_SETUP, ...readDefaults() }));
  const [problem, setProblem] = useState<ProblemInfo | null>(null);
  const [pending, setPending] = useState<Pending | null>(null);
  const [session, setSession] = useState<Session | null>(() => {
    if (!reviewModeOn()) return null;
    const draft = loadDraft();
    if (!draft) return null;
    const session = newSession(draft.result, { options: draft.options, source: draft.source, review: draft.review, restored: true, attempt: "done" });
    // Every card of a restored review is shown checked, as when it was left.
    const answers = Object.fromEntries(Object.keys(session.answers).map((id) => [id, { chosen: [], checked: true }]));
    return { ...session, answers };
  });
  const [memory, setMemory] = useState(true);
  const [reviewStatus, setReviewStatus] = useState<{ text: string; ok: boolean } | null>(null);
  const [stored, setStored] = useState<{ id: string; problem: ProblemInfo | null } | null>(null);
  const [libraryProblem, setLibraryProblem] = useState<ProblemInfo | null>(null);
  const route = useRoute();
  const apiKey = keyState.key.trim();
  // On the demo, anyone passes: the calls go without a key or a cookie.
  const open = auth.signedIn || auth.demo;
  const authed = Boolean(apiKey) || open;
  const demo = auth.demo;

  // Does this server sign browsers in with a password, and is this one signed in?
  useEffect(() => {
    if (auth.checked) return;
    let cancelled = false;
    sessionState().then(
      (state) => {
        if (cancelled) return;
        const demo = Boolean(state.demo);
        setAuth({ checked: true, passwordLogin: Boolean(state.password_login), signedIn: Boolean(state.signed_in), demo });
        // The demo is there to retake quizzes: it opens on them, not on the empty form.
        if (demo && window.location.pathname.replace(/\/$/, "") === href({ name: "setup" }).replace(/\/$/, "")) navigate({ name: "library" }, { replace: true });
      },
      () => {
        if (!cancelled) setAuth({ checked: true, passwordLogin: false, signedIn: false, demo: false });
      },
    );
    return () => {
      cancelled = true;
    };
  }, [auth.checked]);

  /** A 401 while signed in with the session: it ended (30 days, or a new password); sign in again. */
  const sessionEnded = useCallback(
    (error: unknown) => {
      if (error instanceof ApiError && error.status === 401 && auth.signedIn && !apiKey) {
        setAuth((a) => ({ ...a, signedIn: false }));
        return true;
      }
      return false;
    },
    [auth.signedIn, apiKey],
  );

  // A restored review opens on its results.
  const restored = useRef(session?.restored ?? false);
  useEffect(() => {
    if (restored.current) navigate({ name: "results" }, { replace: true });
    restored.current = false;
  }, []);

  // The draft of a review follows every change until it is saved.
  useEffect(() => {
    if (session?.review && !session.saved && !saveDraft(session)) {
      // Browser storage is the external system here: its refusal is shown next to the save button.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setReviewStatus({ text: "Draft not kept in this browser (storage full or unavailable).", ok: false });
    }
  }, [session]);

  // A quiz screen without a quiz (a reload, a typed address) goes back to the start.
  useEffect(() => {
    if ((route.name === "play" || route.name === "results") && !session) navigate({ name: "setup" }, { replace: true });
  }, [route, session]);

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [route]);

  // /app/quizzes/<id>: a quiz of the memory, opened for review (once per visit of that address).
  const storedId = route.name === "stored" ? route.id : null;
  useEffect(() => {
    if (!storedId || !authed) return;
    let cancelled = false;
    getQuiz(apiKey, storedId).then(
      (quiz) => {
        if (cancelled) return;
        setSession(reviewSession(quiz, demo));
        setReviewStatus(null);
        setStored({ id: storedId, problem: null });
      },
      (error: unknown) => {
        if (!cancelled && !sessionEnded(error)) setStored({ id: storedId, problem: problemOf(error) });
      },
    );
    return () => {
      cancelled = true;
    };
  }, [storedId, apiKey, authed, sessionEnded, demo]);

  const unsavedReview = Boolean(reviewMode && session?.review && !session.saved);

  const go = useCallback(
    (target: Route) => {
      if (pending) return;
      if (unsavedReview && (target.name === "setup" || target.name === "library" || target.name === "settings" || target.name === "help") && !window.confirm(UNSAVED)) return;
      if (target.name === "library") setLibraryProblem(null);
      navigate(target);
    },
    [pending, unsavedReview],
  );

  async function generate() {
    setProblem(null);
    if (auth.demo) {
      setDemoAction("generate");
      return;
    }
    if (!authed) {
      setKeyOpen(true);
      setProblem({ title: "The client key is missing", detail: "Paste the client key this server's owner gave you." });
      requestAnimationFrame(() => document.getElementById("api-key")?.focus());
      return;
    }
    let options;
    let captured;
    try {
      options = buildOptions(setup);
      captured = captureSource(setup);
    } catch (error) {
      if (!(error instanceof MissingInput)) throw error;
      setProblem({ title: "Something is missing", detail: error.message });
      return;
    }
    if (unsavedReview && !window.confirm("The review in progress is not saved: a new quiz will replace it. Continue?")) return;
    if (!keyState.fromSession && apiKey) rememberKey(apiKey, keyState.remember);

    const controller = new AbortController();
    setPending({ controller, startedAt: Date.now(), count: options.count ?? 10, from: sourceName(captured.source) });
    try {
      const response = await createQuiz(apiKey, options, captured.request, controller.signal);
      const result = { quiz: response.quiz, report: response.report };
      let source = captured.source;
      if (reviewMode && source.kind === "file" && setup.file) {
        source = { ...source, sha256: await sha256Hex(setup.file).catch(() => null) };
      }
      setSession(
        newSession(result, {
          options,
          source,
          file: setup.file,
          quizId: response.id ?? null,
          review: reviewMode ? newReview(result) : null,
        }),
      );
      setReviewStatus(null);
      setStored(null);
      navigate({ name: "play" });
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") {
        setProblem({ title: "Cancelled", detail: "The generation was stopped; nothing more is spent." });
      } else if (sessionEnded(error)) {
        setProblem(null);
      } else if (error instanceof ApiError && error.status === 401 && keyState.fromSession) {
        // The key start.sh gave this tab died with its server: the page belongs to a stopped session.
        setProblem({ title: "This session has ended", detail: "QuizTonic was stopped or restarted since this page opened. Run ./start.sh again: it opens a new page." });
      } else {
        if (error instanceof ApiError && error.status === 401) setKeyOpen(true);
        setProblem(problemOf(error));
      }
    } finally {
      setPending(null);
    }
  }

  function showResults() {
    if (!session) return;
    navigate({ name: "results" });
    if (session.quizId && session.attempt === "pending" && demo) {
      // The demo records nothing on the server: the round stays in this browser (C-new).
      const questions = session.result.quiz.questions;
      const score = questions.filter((q) => isRight(q, session.answers[q.id])).length;
      const kept = recordRound(session.quizId, score, attemptAnswers(session));
      const memoryNote = kept ? `Kept in this browser only, with this score (${score} out of ${questions.length}).` : "This browser does not keep scores (private window or storage turned off).";
      setSession({ ...session, attempt: "done", memoryNote });
    } else if (session.quizId && session.attempt === "pending") {
      const id = session.quizId;
      const answers = attemptAnswers(session);
      setSession({ ...session, attempt: "done", memoryNote: "" });
      sendAttempt(apiKey, id, answers).then(
        (attempt) => setSession((s) => (s && s.quizId === id ? { ...s, memoryNote: `Kept in My quizzes, with this score (${attempt.score} out of ${attempt.total}).` } : s)),
        () => setSession((s) => (s && s.quizId === id ? { ...s, memoryNote: "Kept in My quizzes, but this score could not be saved." } : s)),
      );
    }
  }

  async function openFromLibrary(id: string) {
    try {
      const quiz = await getQuiz(apiKey, id);
      setSession(newSession(quiz.result, { source: { kind: "stored", title: quiz.summary.title }, quizId: quiz.summary.id }));
      setStored(null);
      navigate({ name: "play" });
    } catch (error) {
      if (!sessionEnded(error)) setLibraryProblem(problemOf(error));
    }
  }

  const updateQuestionReview = useCallback((questionId: string, patch: Partial<QuestionReview>) => {
    setSession((s) => {
      if (!s?.review) return s;
      const current = s.review.questions[questionId]!;
      return { ...s, review: { ...s.review, questions: { ...s.review.questions, [questionId]: { ...current, ...patch } } } };
    });
  }, []);

  const choose = useCallback((questionId: string, chosen: number[]) => {
    setSession((s) => (s ? { ...s, answers: { ...s.answers, [questionId]: { chosen, checked: false } } } : s));
  }, []);

  const check = useCallback((questionId: string) => {
    setSession((s) => (s ? { ...s, answers: { ...s.answers, [questionId]: { ...s.answers[questionId]!, checked: true } } } : s));
  }, []);

  async function save() {
    if (!session?.review) return;
    if (!authed) {
      setReviewStatus({ text: "Enter the client key to save.", ok: false });
      return;
    }
    if (session.source.kind === "file" && !session.file) {
      setReviewStatus({ text: "Choose the file above again first.", ok: false });
      return;
    }
    const form = new FormData();
    form.append("record", new Blob([JSON.stringify(submission(session))], { type: "application/json" }), "review.json");
    if (session.source.kind === "file" && session.file) form.append("source", session.file, session.file.name);
    if (session.source.kind === "markdown") form.append("source", new Blob([session.source.text], { type: "text/markdown" }), "text.md");
    try {
      const saved = await saveReview(apiKey, form);
      clearDraft();
      setSession((s) => (s ? { ...s, saved: true } : s));
      setReviewStatus({ text: `Saved as ${saved.review_id}. The draft is cleared.`, ok: true });
    } catch (error) {
      const detail = error instanceof ApiError ? `${error.status ? `(${error.status}) ` : ""}${error.detail ?? error.message}` : String(error);
      setReviewStatus({ text: `Failed ${detail}`, ok: false });
    }
  }

  const reviewPanel: ReviewPanelProps | null =
    reviewMode && session?.review
      ? {
          session,
          needsKey: !authed,
          onKey: (key) => setKeyState((k) => ({ ...k, key })),
          onTags: (tags) => setSession((s) => (s?.review ? { ...s, review: { ...s.review, tags } } : s)),
          onComment: (comment) => setSession((s) => (s?.review ? { ...s, review: { ...s.review, comment } } : s)),
          onFile: (file) => setSession((s) => (s ? { ...s, file } : s)),
          onSave: save,
          onDiscard: () => {
            if (!window.confirm("Discard this review? It will not be saved.")) return;
            clearDraft();
            setSession(null);
            navigate({ name: "setup" });
          },
          status: reviewStatus,
        }
      : null;

  function results(): ReactNode {
    if (!session) return null;
    return (
      <Results
        session={session}
        reviewMode={reviewMode}
        demo={demo}
        review={reviewPanel}
        onReplay={(indices) => {
          setSession(restart(session, indices));
          navigate({ name: "play" });
        }}
        onRetake={() => {
          setSession(restart({ ...session, review: null }));
          navigate({ name: "play" });
        }}
        onNewDocument={() => go({ name: "setup" })}
        onOpenCard={(index) => {
          const pos = session.order.indexOf(index);
          setSession(pos >= 0 ? { ...session, pos } : { ...session, order: session.result.quiz.questions.map((_, i) => i), pos: index });
          navigate({ name: "play" });
        }}
      />
    );
  }

  let view: ReactNode;
  switch (route.name) {
    case "setup":
      view = pending ? (
        <Waiting count={pending.count} from={pending.from} startedAt={pending.startedAt} onCancel={() => pending.controller.abort()} />
      ) : (
        <Setup
          state={setup}
          onChange={(patch) => setSetup((s) => ({ ...s, ...patch }))}
          keyState={keyState}
          signedIn={open}
          onKeyChange={(patch) => setKeyState((k) => ({ ...k, ...patch }))}
          keyOpen={keyOpen}
          onKeyOpen={setKeyOpen}
          problem={problem}
          reviewMode={reviewMode}
          busy={pending !== null}
          onSubmit={() => void generate()}
        />
      );
      break;
    case "play":
      view = session ? (
        <Quiz
          session={session}
          reviewMode={reviewMode}
          demo={demo}
          onChoose={choose}
          onCheck={check}
          onGo={(pos) => setSession((s) => (s && pos >= 0 && pos < s.order.length ? { ...s, pos } : s))}
          onFinish={showResults}
          onReview={updateQuestionReview}
        />
      ) : null;
      break;
    case "results":
      view = results();
      break;
    case "library":
      view = (
        <Library
          apiKey={apiKey}
          signedIn={open}
          demo={demo}
          problem={libraryProblem}
          onNew={() => go({ name: "setup" })}
          onReview={(id) => {
            setStored(null);
            navigate({ name: "stored", id });
          }}
          onRetake={(id) => void openFromLibrary(id)}
          onDeleted={(id) => setSession((s) => (s && (id === null || s.quizId === id) ? { ...s, quizId: null } : s))}
          onMemoryDisabled={() => setMemory(false)}
        />
      );
      break;
    case "help":
      view = <Help demo={auth.demo} memory={memory} />;
      break;
    case "settings":
      view = <Settings demo={auth.demo} onDefaults={(defaults) => setSetup((s) => ({ ...s, ...defaults }))} />;
      break;
    case "stored":
      if (!authed || (stored?.id === route.id && stored.problem)) {
        const shown = stored?.id === route.id && stored.problem ? stored.problem : { title: "The client key is missing", detail: "Enter it on the New quiz page, under the options, then come back." };
        view = (
          <div className="stored-problem">
            <ProblemBox problem={shown} />
            <a className="link-btn" href={href({ name: "library" })} onClick={(event) => follow(event, { name: "library" })}>
              Back to My quizzes
            </a>
          </div>
        );
      } else if (session && session.quizId === route.id && stored?.id === route.id) {
        view = results();
      } else {
        view = (
          <p className="loading" role="status">
            Opening the quiz…
          </p>
        );
      }
      break;
  }

  function follow(event: MouseEvent<HTMLAnchorElement>, target: Route) {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    go(target);
  }

  async function login(password: string): Promise<ProblemInfo | null> {
    try {
      await signIn(password);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) return { title: "Wrong password", detail: "Check it and try again." };
      return problemOf(error);
    }
    setAuth({ checked: true, passwordLogin: true, signedIn: true, demo: false });
    return null;
  }

  async function logout() {
    if (unsavedReview && !window.confirm(UNSAVED)) return;
    await signOut().catch(() => undefined);
    setSession(null);
    setAuth((a) => ({ ...a, signedIn: false }));
    navigate({ name: "setup" }, { replace: true });
  }

  if (!auth.checked) {
    view = (
      <p className="loading" role="status">
        Opening QuizTonic…
      </p>
    );
  } else if (auth.passwordLogin && !authed) {
    view = <Login onSignIn={login} />;
  }
  const signedOut = !auth.checked || (auth.passwordLogin && !authed);

  const inQuiz = route.name === "play" || route.name === "results" || route.name === "stored";
  const section = route.name === "library" || route.name === "stored" ? "library" : route.name === "settings" || route.name === "help" ? route.name : "setup";

  return (
    <>
      <a className="skip" href="#main">
        Skip to the content
      </a>
      <header className="top">
        <a className="brand" href={href({ name: "setup" })} onClick={(event) => follow(event, { name: "setup" })} aria-label="QuizTonic, new quiz">
          <span className="brand-mark" aria-hidden="true">
            Q
          </span>
          quiztonic
        </a>
        {inQuiz && session ? <span className="top-note">{sourceName(session.source)}</span> : null}
        {signedOut ? null : (
          <nav className="top-nav" aria-label="Main">
            <a
              href={href({ name: "setup" })}
              aria-current={section === "setup" && !inQuiz ? "page" : undefined}
              aria-disabled={pending ? true : undefined}
              onClick={(event) => follow(event, { name: "setup" })}
            >
              New quiz
            </a>
            {memory ? (
              <a
                href={href({ name: "library" })}
                aria-current={section === "library" ? "page" : undefined}
                aria-disabled={pending ? true : undefined}
                onClick={(event) => follow(event, { name: "library" })}
              >
                My quizzes
              </a>
            ) : null}
            <a
              href={href({ name: "help" })}
              className="top-icon"
              aria-current={section === "help" ? "page" : undefined}
              aria-disabled={pending ? true : undefined}
              onClick={(event) => follow(event, { name: "help" })}
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
                <circle cx="12" cy="12" r="9" />
                <path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6V14M12 17.5v.01" />
              </svg>
              <span className="top-icon-text">Help</span>
            </a>
            <a
              href={href({ name: "settings" })}
              className="top-icon"
              aria-current={section === "settings" ? "page" : undefined}
              aria-disabled={pending ? true : undefined}
              onClick={(event) => follow(event, { name: "settings" })}
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
                <circle cx="12" cy="12" r="3" />
                <path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1" />
              </svg>
              <span className="top-icon-text">Settings</span>
            </a>
            {auth.signedIn ? (
              <button type="button" className="top-signout" disabled={pending !== null} onClick={() => void logout()}>
                Sign out
              </button>
            ) : null}
          </nav>
        )}
      </header>
      {auth.demo ? <DemoBanner /> : null}
      <main id="main" className="view" tabIndex={-1}>
        {view}
      </main>
      {demoAction ? <DemoDialog action={demoAction} onClose={() => setDemoAction(null)} /> : null}
    </>
  );
}
