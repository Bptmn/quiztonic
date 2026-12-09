import type { Citation, Difficulty, GenerationReport } from "../api/types";

export const LETTERS = ["A", "B", "C", "D", "E", "F"];

// The page names the three levels; the API values stay easy, medium and hard.
export const LEVEL: Record<string, string> = { easy: "Warm-up", medium: "Solid", hard: "Tough" };
export const LEVELS: Difficulty[] = ["easy", "medium", "hard"];

export function plural(n: number, word: string): string {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

export function clock(seconds: number): string {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

export function sizeText(bytes: number): string {
  return bytes < 1e6 ? `${Math.max(1, Math.round(bytes / 1e3))} kB` : `${(bytes / 1e6).toFixed(1)} MB`;
}

export function letter(index: number): string {
  return LETTERS[index] ?? String(index + 1);
}

export function listText(items: string[]): string {
  if (items.length < 2) return items.join("");
  return `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`;
}

export function dateText(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

/** Where a quote sits in the document, or "" when the source has no pages, cues or chapters. */
export function whereText(citation: Citation): string {
  const place = citation.timestamp
    ? `At ${citation.timestamp.replace(/\.\d+$/, "")}`
    : citation.chapter
      ? `Chapter "${citation.chapter}"`
      : citation.page
        ? `Page ${citation.page}`
        : "";
  return `${place}${citation.origin === "ocr" ? " (read by OCR)" : ""}`;
}

// Plain-language text for the report's warning codes (docs/api.md, "Response").
const WARNINGS: Record<string, (pages: string) => string> = {
  pages_skipped: (p) => `Some pages were skipped${p}.`,
  text_layer_damaged: (p) => `The text of some pages looked damaged${p}.`,
  pages_ocr_failed: (p) => `Some pages could not be read by OCR${p}.`,
  language_unsupported: () => "The document is neither in French nor in English: the questions may be weaker.",
  credit_limit_reached: () => "The OpenRouter credit limit was reached before the end.",
  cost_incomplete: () => "Part of the cost could not be measured: the total is a lower bound.",
  html_converted: () => "The pasted HTML was converted to text.",
  duplicate_check_skipped: () => "Some questions were accepted without the duplicate check.",
  hard_as_medium: () => "Some tough questions became solid: their part of the text had a single relevant passage.",
};

const PARTIAL: Record<string, string> = {
  budget_exhausted: "the cost cap was reached",
  deadline_exceeded: "the time limit was reached",
  credit_limit_reached: "the OpenRouter credit ran out",
};

/** The report's warnings, in plain words. */
export function reportNotes(report: GenerationReport): string[] {
  const pagesOf: Record<string, number[]> = {
    pages_skipped: report.skipped_pages,
    text_layer_damaged: report.damaged_pages,
    pages_ocr_failed: report.ocr_failed_pages,
  };
  const notes: string[] = [];
  if (report.partial_reason) {
    notes.push(`Partial quiz: ${PARTIAL[report.partial_reason] ?? report.partial_reason}.`);
  }
  for (const code of report.warnings) {
    const pages = pagesOf[code] ?? [];
    const where = pages.length ? ` (${pages.length === 1 ? "page" : "pages"} ${pages.join(", ")})` : "";
    const text = WARNINGS[code];
    notes.push(text ? text(where) : `Warning: ${code}${where}.`);
  }
  const ocr = report.ocr_pages;
  if (ocr.length) {
    notes.push(`${ocr.length === 1 ? "Page" : "Pages"} ${ocr.join(", ")} ${ocr.length === 1 ? "was" : "were"} read by OCR.`);
  }
  return notes;
}
