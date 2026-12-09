// Review mode (C-49): the owner's judgement of a quiz made from their own document. The server
// turns it on (QUIZTONIC_DEMO__REVIEW_DIR) by marking <body data-review-mode="on">.
import type { Question, QuizResult } from "../api/types";
import type { Session } from "./session";

export type Verdict = "correct" | "incorrect" | "undeterminable";
export type Felt = "easy" | "medium" | "hard";

export interface QuestionReview {
  verdicts: Verdict[];
  felt: Felt | null;
  tags: string[];
  comment: string;
  skipped: boolean;
}

export interface Review {
  questions: Record<string, QuestionReview>;
  tags: string[];
  comment: string;
}

export const VERDICTS: [Verdict, string][] = [
  ["correct", "true"],
  ["incorrect", "false"],
  ["undeterminable", "undeterminable"],
];
export const FELT: [Felt, string][] = [
  ["easy", "warm-up (easy)"],
  ["medium", "solid (medium)"],
  ["hard", "tough (hard)"],
];
export const QUESTION_TAGS: [string, string][] = [
  ["about_document_itself", "about the document itself (title, author, genre, metadata)"],
  ["trivial_detail", "trivial detail / not a real topic"],
  ["ambiguous", "ambiguous"],
  ["several_correct", "several correct answers"],
  ["citation_does_not_prove", "the quote does not prove the answer"],
  ["badly_worded", "badly worded"],
  ["wrong_language", "wrong language"],
  ["guessable_without_text", "too easy to guess without the text"],
];
export const QUIZ_TAGS: [string, string][] = [
  ["repetitive", "repetitive questions"],
  ["incomplete_coverage", "incomplete coverage of the document"],
  ["too_easy_overall", "too easy overall"],
  ["too_hard_overall", "too hard overall"],
];

export function reviewModeOn(): boolean {
  return document.body.dataset.reviewMode === "on";
}

export function claimedVerdicts(question: Question): Verdict[] {
  const correct = new Set(question.correct_indices);
  return question.options.map((_, i) => (correct.has(i) ? "correct" : "incorrect"));
}

export function newReview(result: QuizResult): Review {
  const questions: Record<string, QuestionReview> = {};
  for (const question of result.quiz.questions) {
    questions[question.id] = { verdicts: claimedVerdicts(question), felt: null, tags: [], comment: "", skipped: false };
  }
  return { questions, tags: [], comment: "" };
}

export function toggle(list: string[], value: string, on: boolean): string[] {
  const without = list.filter((item) => item !== value);
  return on ? [...without, value] : without;
}

export function progressText(session: Session): string {
  const review = session.review;
  if (!review) return "";
  const states = Object.values(review.questions);
  const counted = states.filter((s) => !s.skipped);
  const felt = counted.filter((s) => s.felt).length;
  let modified = 0;
  for (const question of session.result.quiz.questions) {
    const state = review.questions[question.id];
    if (!state) continue;
    const claimed = claimedVerdicts(question);
    modified += state.verdicts.filter((v, i) => v !== claimed[i]).length;
  }
  const flagged = counted.filter((s) => s.tags.length).length;
  const skipped = states.length - counted.length;
  const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;
  return `${felt} / ${counted.length} felt difficulties · ${plural(modified, "option")} changed · ${plural(flagged, "question")} with a flaw${skipped ? ` · ${skipped} not counted` : ""}`;
}

/** The record POST /demo/reviews validates (domain/review.py, ReviewSubmission). */
export function submission(session: Session) {
  const review = session.review!;
  const source = session.source;
  return {
    source_kind: source.kind,
    url: source.kind === "url" ? source.url : null,
    options: session.options,
    result: session.result,
    review: {
      questions: session.result.quiz.questions.map((q) => {
        const state = review.questions[q.id]!;
        return {
          question_id: q.id,
          skipped: state.skipped,
          verdicts: state.verdicts,
          felt_difficulty: state.felt,
          tags: state.tags,
          comment: state.comment.trim(),
        };
      }),
      tags: review.tags,
      comment: review.comment.trim(),
    },
  };
}

// The draft stays in this browser until "Save review": the API response, the options, the
// source and the review so far.
const DRAFT_STORE = "quiztonic.reviewDraft";

export interface Draft {
  result: QuizResult;
  options: Session["options"];
  source: Session["source"];
  review: Review;
}

export function saveDraft(session: Session): boolean {
  if (!session.review || session.saved) return true;
  const draft: Draft = { result: session.result, options: session.options, source: session.source, review: session.review };
  try {
    localStorage.setItem(DRAFT_STORE, JSON.stringify(draft));
    return true;
  } catch {
    return false;
  }
}

export function clearDraft(): void {
  try {
    localStorage.removeItem(DRAFT_STORE);
  } catch {
    // storage unavailable
  }
}

export function loadDraft(): Draft | null {
  try {
    const raw = localStorage.getItem(DRAFT_STORE);
    if (!raw) return null;
    const draft = JSON.parse(raw) as Partial<Draft>;
    return draft.result && draft.review && draft.source ? (draft as Draft) : null;
  } catch {
    return null;
  }
}

export async function sha256Hex(blob: Blob): Promise<string | null> {
  if (!window.crypto?.subtle) return null;
  const digest = await crypto.subtle.digest("SHA-256", await blob.arrayBuffer());
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
