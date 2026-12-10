// The choices the New quiz page opens with, set in Settings and kept in this browser only (C-74).
// A stored value the app no longer offers falls back to the usual choice, field by field.
import type { QuizShape } from "../components/QuizOptions";
import { INITIAL_SETUP } from "./setup";

const DEFAULTS_STORE = "quiztonic.quizDefaults";

export const USUAL_DEFAULTS: QuizShape = {
  count: INITIAL_SETUP.count,
  countOther: INITIAL_SETUP.countOther,
  difficulty: INITIAL_SETUP.difficulty,
  multiple: INITIAL_SETUP.multiple,
  language: INITIAL_SETUP.language,
};

const COUNTS = ["5", "10", "15", "20", "other"];
const DIFFICULTIES = ["mixed", "easy", "medium", "hard"];
const LANGUAGES = ["auto", "fr", "en"];

function pick<T>(value: unknown, allowed: readonly string[], fallback: T): T {
  return typeof value === "string" && allowed.includes(value) ? (value as T) : fallback;
}

export function readDefaults(): QuizShape {
  let stored: Record<string, unknown> = {};
  try {
    const raw = localStorage.getItem(DEFAULTS_STORE);
    const parsed: unknown = raw ? JSON.parse(raw) : null;
    if (parsed && typeof parsed === "object") stored = parsed as Record<string, unknown>;
  } catch {
    return USUAL_DEFAULTS;
  }
  const other = typeof stored.countOther === "string" ? Number.parseInt(stored.countOther, 10) : NaN;
  return {
    count: pick(stored.count, COUNTS, USUAL_DEFAULTS.count),
    countOther: other >= 1 && other <= 20 ? String(other) : USUAL_DEFAULTS.countOther,
    difficulty: pick(stored.difficulty, DIFFICULTIES, USUAL_DEFAULTS.difficulty),
    multiple: typeof stored.multiple === "boolean" ? stored.multiple : USUAL_DEFAULTS.multiple,
    language: pick(stored.language, LANGUAGES, USUAL_DEFAULTS.language),
  };
}

/** Keeps the choices in this browser; false when the browser refuses to keep them. */
export function saveDefaults(defaults: QuizShape): boolean {
  try {
    localStorage.setItem(DEFAULTS_STORE, JSON.stringify(defaults));
    return true;
  } catch {
    return false;
  }
}

export function clearDefaults(): void {
  try {
    localStorage.removeItem(DEFAULTS_STORE);
  } catch {
    // Nothing was kept, then.
  }
}
