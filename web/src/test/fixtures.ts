import { vi } from "vitest";
import type { QuizResponse, QuizSummary, StoredQuiz } from "../api/types";

export function quizResponse(id: string | null = "q1"): QuizResponse {
  return {
    id,
    quiz: {
      language: "en",
      questions: [
        {
          id: "s-01",
          type: "single",
          difficulty: "easy",
          stem: "What do plants make with light?",
          options: ["Sugar", "Salt", "Sand", "Stone"],
          correct_indices: [0],
          explanation: "Photosynthesis stores light as chemical energy in sugars.",
          citations: [
            { passage_id: "p-1", page: 2, char_start: 0, char_end: 40, quote: "plants turn sunlight into sugar", origin: "text_layer", supports_options: [0] },
          ],
        },
        {
          id: "s-02",
          type: "multiple",
          difficulty: "hard",
          stem: "Which ones are planets?",
          options: ["Mars", "The Moon", "Jupiter", "The Sun"],
          correct_indices: [0, 2],
          explanation: "Mars and Jupiter orbit the Sun.",
          citations: [
            { passage_id: "p-2", page: null, char_start: 10, char_end: 60, quote: "eight planets, Mars and Jupiter among them", origin: "text_layer", supports_options: [0, 2] },
          ],
        },
      ],
    },
    report: {
      requested: 2,
      delivered: 2,
      by_type: { single: 1, multiple: 1 },
      by_difficulty: { easy: 1, hard: 1 },
      attempts: 2,
      regenerations: 1,
      replacements: 0,
      first_pass_rejections: 1,
      rejections: {},
      blind_check: { checked: 0, failed: 0, rejected: 0 },
      coverage: 0.9,
      cost: { total_usd: 0.0123, provider_billed_usd: 0.0123, complete: true, by_task: {} },
      latency_ms: 42000,
      models: { generation: "gen/model", verification: "check/model" },
      seed: 1,
      partial_reason: null,
      warnings: ["pages_skipped"],
      skipped_pages: [3],
      damaged_pages: [],
      ocr_pages: [],
      ocr_failed_pages: [],
      request_id: "req_1",
      trace_id: "trace-1",
    },
  };
}

export function summary(id: string, title: string, attempts = 0, language: QuizSummary["language"] = "en"): QuizSummary {
  return {
    id,
    created_at: "2026-12-09T10:00:00Z",
    title,
    source_kind: "markdown",
    language,
    question_count: 2,
    cost_usd: 0.01,
    attempt_count: attempts,
    last_score: attempts ? 1 : null,
    best_score: attempts ? 2 : null,
  };
}

export function storedQuiz(id = "q1"): StoredQuiz {
  const { quiz, report } = quizResponse(id);
  return {
    summary: summary(id, "Plants and planets", 1),
    result: { quiz, report },
    attempts: [
      {
        id: "a1",
        created_at: "2026-12-09T11:00:00Z",
        score: 1,
        total: 2,
        answers: [
          { question_id: "s-01", chosen: [0], correct: true },
          { question_id: "s-02", chosen: [1], correct: false },
        ],
      },
    ],
  };
}

export interface Call {
  method: string;
  url: string;
  headers: Record<string, string>;
  body: BodyInit | null | undefined;
  signal: AbortSignal | null | undefined;
}

type Handler = (call: Call) => { status?: number; body?: unknown } | Promise<{ status?: number; body?: unknown }>;

/** Replaces fetch with a handler; returns the calls it saw. */
export function mockFetch(handler: Handler): Call[] {
  const calls: Call[] = [];
  vi.stubGlobal("fetch", async (input: RequestInfo | URL, init: RequestInit = {}) => {
    const call: Call = {
      method: init.method ?? "GET",
      url: String(input),
      headers: (init.headers ?? {}) as Record<string, string>,
      body: init.body,
      signal: init.signal,
    };
    calls.push(call);
    if (init.signal?.aborted) throw new DOMException("aborted", "AbortError");
    const { status = 200, body = null } = await handler(call);
    return new Response(status === 204 ? null : JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    });
  });
  return calls;
}
