// The calls the page makes, with the client key exactly like an integrator would, or with the
// browser session (an empty key: the cookie goes along by itself, docs/api.md#browser-sessions).
import type { AnswerIn, Attempt, QuizOptionsIn, QuizPage, QuizResponse, SessionState, StoredQuiz } from "./types";

/** A failed call, in the words of the server's problem (RFC 9457) when it sent one. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string | null;
  readonly detail: string | null;

  constructor(status: number, title: string, detail: string | null = null, code: string | null = null) {
    super(title);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.code = code;
  }
}

export type SourceIn =
  | { kind: "file"; file: File }
  | { kind: "markdown"; text: string }
  | { kind: "url"; url: string };

function isAbort(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError";
}

async function call<T>(key: string, path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, {
      ...init,
      headers: { ...(key ? { Authorization: `Bearer ${key}` } : {}), ...init.headers },
    });
  } catch (error) {
    if (isAbort(error)) throw error;
    throw new ApiError(0, "The server could not be reached", "Check that QuizTonic is still running, then try again.");
  }
  const payload: unknown = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    const problem = (payload ?? {}) as { title?: unknown; detail?: unknown; code?: unknown };
    throw new ApiError(
      response.status,
      typeof problem.title === "string" ? problem.title : `The server answered ${response.status}`,
      typeof problem.detail === "string" ? problem.detail : null,
      typeof problem.code === "string" ? problem.code : null,
    );
  }
  return payload as T;
}

export function createQuiz(key: string, options: QuizOptionsIn, source: SourceIn, signal: AbortSignal): Promise<QuizResponse> {
  if (source.kind === "file") {
    // Every file is uploaded as it is: the server reads its format from its content (F-40).
    const form = new FormData();
    form.append("file", source.file);
    form.append("options", JSON.stringify(options));
    return call(key, "/v1/quizzes/from-file", { method: "POST", body: form, signal });
  }
  const body =
    source.kind === "url"
      ? { source: { type: "url", url: source.url }, options }
      : { source: { type: "markdown", text: source.text }, options };
  return call(key, "/v1/quizzes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
}

export function listQuizzes(key: string, cursor: string | null): Promise<QuizPage> {
  const query = new URLSearchParams({ limit: "100" });
  if (cursor) query.set("cursor", cursor);
  return call(key, `/v1/quizzes?${query}`);
}

/** Every kept quiz, page after page (at most MAX_PAGES), for My quizzes' numbers and search. */
const MAX_PAGES = 50;
export async function listAllQuizzes(key: string): Promise<QuizPage> {
  const first = await listQuizzes(key, null);
  const items = [...first.items];
  let cursor = first.next_cursor;
  for (let page = 1; cursor && page < MAX_PAGES; page++) {
    const next = await listQuizzes(key, cursor);
    items.push(...next.items);
    cursor = next.next_cursor;
  }
  return { ...first, items, next_cursor: cursor };
}

export function getQuiz(key: string, id: string): Promise<StoredQuiz> {
  return call(key, `/v1/quizzes/${encodeURIComponent(id)}`);
}

export async function deleteQuiz(key: string, id: string): Promise<void> {
  try {
    await call(key, `/v1/quizzes/${encodeURIComponent(id)}`, { method: "DELETE" });
  } catch (error) {
    if (!(error instanceof ApiError && error.status === 404)) throw error; // already gone
  }
}

export async function deleteAllQuizzes(key: string): Promise<void> {
  await call(key, "/v1/quizzes", { method: "DELETE" });
}

export function sendAttempt(key: string, id: string, answers: AnswerIn[]): Promise<Attempt> {
  return call(key, `/v1/quizzes/${encodeURIComponent(id)}/attempts`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ answers }),
  });
}

/** Review mode (C-49): the review record and the source, outside the OpenAPI contract. */
export function saveReview(key: string, form: FormData): Promise<{ review_id: string }> {
  return call(key, "/app/reviews", { method: "POST", body: form });
}

/** Whether this server signs browsers in with a password, and whether this one is. */
export function sessionState(): Promise<SessionState> {
  return call("", "/v1/session");
}

export async function signIn(password: string): Promise<void> {
  await call("", "/v1/session", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ password }),
  });
}

export async function signOut(): Promise<void> {
  await call("", "/v1/session", { method: "DELETE" });
}
