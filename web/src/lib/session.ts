// The quiz on screen and the player's answers. A plain value: every change makes a new one.
import type { AnswerIn, Question, QuizOptionsIn, QuizResult } from "../api/types";
import type { Review } from "./review";

/** What the quiz was made from; the review needs it to save the source again. */
export type Source =
  | { kind: "file"; filename: string; size: number; sha256?: string | null }
  | { kind: "markdown"; text: string }
  | { kind: "url"; url: string }
  | { kind: "stored"; title: string };

export interface Answer {
  chosen: number[];
  checked: boolean;
}

export interface Session {
  result: QuizResult;
  options: QuizOptionsIn | null;
  source: Source;
  /** The uploaded file, which a page reload loses (review mode re-asks for it). */
  file: File | null;
  /** Id in the quiz memory, or null when the server keeps no quiz. */
  quizId: string | null;
  answers: Record<string, Answer>;
  /** Indices of the questions of this round, in play order, and the card on screen. */
  order: number[];
  pos: number;
  /** A full round is an attempt the quiz memory records once, when its results first show. */
  attempt: "pending" | "done";
  memoryNote: string;
  review: Review | null;
  saved: boolean;
  restored: boolean;
}

export function freshAnswers(questions: Question[]): Record<string, Answer> {
  return Object.fromEntries(questions.map((q) => [q.id, { chosen: [], checked: false }]));
}

export function newSession(result: QuizResult, init: Partial<Session> & Pick<Session, "source">): Session {
  return {
    result,
    options: null,
    file: null,
    quizId: null,
    answers: freshAnswers(result.quiz.questions),
    order: result.quiz.questions.map((_, i) => i),
    pos: 0,
    attempt: "pending",
    memoryNote: "",
    review: null,
    saved: false,
    restored: false,
    ...init,
  };
}

export function isRight(question: Question, answer: Answer | undefined): boolean {
  if (!answer?.checked) return false;
  const correct = new Set(question.correct_indices);
  return answer.chosen.length === correct.size && answer.chosen.every((i) => correct.has(i));
}

export function sourceName(source: Source): string {
  switch (source.kind) {
    case "stored":
      return source.title;
    case "file":
      return source.filename;
    case "url":
      try {
        return new URL(source.url).hostname;
      } catch {
        return source.url;
      }
    case "markdown":
      return "your text";
  }
}

/** The checked answers of the round, as the quiz memory scores them. */
export function attemptAnswers(session: Session): AnswerIn[] {
  return session.result.quiz.questions
    .filter((q) => session.answers[q.id]?.checked)
    .map((q) => ({ question_id: q.id, chosen: [...session.answers[q.id]!.chosen].sort((a, b) => a - b) }));
}

/** A new round on the given questions (every question when none is given). */
export function restart(session: Session, indices?: number[]): Session {
  const questions = session.result.quiz.questions;
  const order = indices ?? questions.map((_, i) => i);
  const answers = { ...session.answers };
  for (const index of order) answers[questions[index]!.id] = { chosen: [], checked: false };
  return { ...session, answers, order, pos: 0, attempt: indices ? session.attempt : "pending", memoryNote: indices ? session.memoryNote : "" };
}
