// The first screen's choices, and what they become in the request.
import type { SourceIn } from "../api/client";
import type { Difficulty, QuizOptionsIn } from "../api/types";
import type { Source } from "./session";

export type Mode = "file" | "text" | "url";

export interface SetupState {
  mode: Mode;
  file: File | null;
  text: string;
  url: string;
  count: string; // "5" | "10" | "15" | "20" | "other"
  countOther: string;
  difficulty: "mixed" | Difficulty;
  multiple: boolean;
  language: "auto" | "fr" | "en";
}

export const INITIAL_SETUP: SetupState = {
  mode: "file",
  file: null,
  text: "",
  url: "",
  count: "10",
  countOther: "8",
  difficulty: "mixed",
  multiple: true,
  language: "auto",
};

export const ACCEPT =
  "application/pdf,.pdf,.docx,.pptx,.odt,.odp,.epub,application/epub+zip,.srt,.vtt,text/vtt," +
  "image/png,image/jpeg,image/webp,.png,.jpg,.jpeg,.webp,text/markdown,.md,.markdown,text/plain,.txt";

/**
 * Share of multiple-answer questions per preset (C-new). The server gives them to hard questions
 * first, then medium, never easy: a mix of ten asks three, which land on one hard and two medium.
 */
const MULTIPLE_SHARE: Record<SetupState["difficulty"], number> = { mixed: 1 / 3, easy: 0, medium: 1 / 3, hard: 1 / 2 };

/** A choice the server would refuse, in words the person can act on. */
export class MissingInput extends Error {}

export function buildOptions(state: SetupState): QuizOptionsIn {
  const count = Number.parseInt(state.count === "other" ? state.countOther : state.count, 10);
  if (!Number.isInteger(count) || count < 1 || count > 20) {
    throw new MissingInput("The number of questions must be between 1 and 20.");
  }
  const multiple = state.multiple ? Math.round(count * MULTIPLE_SHARE[state.difficulty]) : 0;
  const types: Record<string, number> = {};
  if (count - multiple > 0) types.single = count - multiple;
  if (multiple > 0) types.multiple = multiple;
  const options: QuizOptionsIn = { count, types };
  // "A mix" keeps the server's default mix; a preset asks every question at one level.
  if (state.difficulty !== "mixed") options.difficulty = { [state.difficulty]: 1 };
  if (state.language !== "auto") options.language = state.language;
  return options;
}

export function captureSource(state: SetupState): { request: SourceIn; source: Source } {
  if (state.mode === "file") {
    const file = state.file;
    if (!file) {
      throw new MissingInput("Choose a file: PDF, Word, PowerPoint, OpenDocument, EPUB, subtitles, image, Markdown or text.");
    }
    return { request: { kind: "file", file }, source: { kind: "file", filename: file.name, size: file.size } };
  }
  if (state.mode === "url") {
    const url = state.url.trim();
    if (!url) throw new MissingInput("Enter the address of a web page, starting with https://.");
    return { request: { kind: "url", url }, source: { kind: "url", url } };
  }
  const text = state.text.trim();
  if (!text) throw new MissingInput("Paste a text to turn into a quiz.");
  return { request: { kind: "markdown", text }, source: { kind: "markdown", text } };
}
