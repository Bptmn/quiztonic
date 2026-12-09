// Names for the API shapes the page uses, all generated from the OpenAPI contract
// (tests/api/openapi.snapshot.json → schema.ts by `npm run gen:api`).
import type { components } from "./schema";

type Schemas = components["schemas"];

export type QuizResult = Schemas["QuizResult"];
export type QuizResponse = Schemas["QuizResponse"];
export type Question = Schemas["Question"];
export type Citation = Schemas["Citation"];
export type GenerationReport = Schemas["GenerationReport"];
export type QuizSummary = Schemas["QuizSummary"];
export type QuizPage = Schemas["QuizPage"];
export type StoredQuiz = Schemas["StoredQuiz"];
export type Attempt = Schemas["Attempt"];
export type AnswerIn = Schemas["AnswerIn"];
export type Problem = Schemas["Problem"];
export type SessionState = Schemas["SessionState"];
// What the page sends: the server fills in every option left out.
export type QuizOptionsIn = Partial<Schemas["QuizOptions"]>;
export type Difficulty = "easy" | "medium" | "hard";
