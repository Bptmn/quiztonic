// My quizzes: the numbers over every kept quiz, and the search, filters and sort of the list.
// Computed in the browser from the summaries GET /v1/quizzes returns (docs/api.md, "Quiz memory").
import type { QuizSummary } from "../api/types";

/** A round below this share of right answers puts the quiz in "To retake". */
export const RETAKE_BELOW = 0.7;

export interface LibraryNumbers {
  quizzes: number;
  rounds: number;
  notTaken: number;
  /** Mean of each taken quiz's best score, as a share of its questions; null when none is taken. */
  averageBest: number | null;
  perfect: number;
  french: number;
  english: number;
  costUsd: number;
}

export function libraryNumbers(items: QuizSummary[]): LibraryNumbers {
  const taken = items.filter((item) => item.attempt_count > 0 && item.best_score !== null && item.question_count > 0);
  const bests = taken.map((item) => item.best_score! / item.question_count);
  return {
    quizzes: items.length,
    rounds: items.reduce((sum, item) => sum + item.attempt_count, 0),
    notTaken: items.filter((item) => item.attempt_count === 0).length,
    averageBest: bests.length ? bests.reduce((a, b) => a + b, 0) / bests.length : null,
    perfect: taken.filter((item) => item.best_score === item.question_count).length,
    french: items.filter((item) => item.language === "fr").length,
    english: items.filter((item) => item.language === "en").length,
    costUsd: items.reduce((sum, item) => sum + item.cost_usd, 0),
  };
}

export type Show = "all" | "retake" | "new" | "fr" | "en";
export type Sort = "newest" | "lowest" | "title";

export interface ListView {
  query: string;
  show: Show;
  sort: Sort;
}

export const ALL_QUIZZES: ListView = { query: "", show: "all", sort: "newest" };

/** The share of right answers of the last round, or null for a quiz not taken yet. */
function lastShare(item: QuizSummary): number | null {
  return item.attempt_count > 0 && item.last_score !== null && item.question_count > 0 ? item.last_score / item.question_count : null;
}

/** Lower case, accents dropped: "Révolution" is found by "revolution". */
function folded(text: string): string {
  return text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
}

export function viewQuizzes(items: QuizSummary[], view: ListView): QuizSummary[] {
  const query = folded(view.query.trim());
  const shown = items.filter((item) => {
    if (query && !folded(item.title).includes(query)) return false;
    switch (view.show) {
      case "retake": {
        const share = lastShare(item);
        return share !== null && share < RETAKE_BELOW;
      }
      case "new":
        return item.attempt_count === 0;
      case "fr":
      case "en":
        return item.language === view.show;
      default:
        return true;
    }
  });
  if (view.sort === "title") return [...shown].sort((a, b) => a.title.localeCompare(b.title));
  // Lowest last score first; quizzes not taken yet come after every taken one.
  if (view.sort === "lowest") return [...shown].sort((a, b) => (lastShare(a) ?? 2) - (lastShare(b) ?? 2));
  return shown; // The server sends the newest first.
}
