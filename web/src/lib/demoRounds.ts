// The public demo records no round on the server (C-new): each visitor's rounds stay in their own
// browser, so one visitor's score is never shown to another. The quiz ids change at every nightly
// reset, so rounds of quizzes no longer listed are dropped.
import type { AnswerIn, QuizSummary } from "../api/types";

const ROUNDS_STORE = "quiztonic.demoRounds";

/** One quiz's rounds in this browser: how many, the last and best scores, the last answers. */
export interface LocalRounds {
  count: number;
  last: number;
  best: number;
  lastAt: string;
  answers: AnswerIn[];
}

type Stored = Record<string, LocalRounds>;

function read(): Stored {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem(ROUNDS_STORE) ?? "{}");
    return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? (parsed as Stored) : {};
  } catch {
    return {};
  }
}

function write(rounds: Stored): boolean {
  try {
    localStorage.setItem(ROUNDS_STORE, JSON.stringify(rounds));
    return true;
  } catch {
    return false;
  }
}

/** Keeps a full round in this browser; false when the browser refuses to keep it. */
export function recordRound(quizId: string, score: number, answers: AnswerIn[], at: Date = new Date()): boolean {
  const rounds = read();
  const before = rounds[quizId];
  rounds[quizId] = {
    count: (before?.count ?? 0) + 1,
    last: score,
    best: Math.max(before?.best ?? 0, score),
    lastAt: at.toISOString(),
    answers,
  };
  return write(rounds);
}

export function roundsOf(quizId: string): LocalRounds | null {
  return read()[quizId] ?? null;
}

/** The summaries with this browser's rounds in place of the server's (which has none on a demo). */
export function withLocalRounds(items: QuizSummary[]): QuizSummary[] {
  const listed = new Set(items.map((item) => item.id));
  const all = Object.entries(read());
  const rounds: Stored = Object.fromEntries(all.filter(([id]) => listed.has(id)));
  if (Object.keys(rounds).length < all.length) write(rounds);
  return items.map((item) => {
    const mine = rounds[item.id];
    return mine ? { ...item, attempt_count: mine.count, last_score: mine.last, best_score: mine.best } : { ...item, attempt_count: 0, last_score: null, best_score: null };
  });
}
