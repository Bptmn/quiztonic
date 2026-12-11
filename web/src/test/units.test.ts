import { describe, expect, it, vi } from "vitest";
import { reportNotes, whereText } from "../lib/format";
import { href, parse } from "../lib/router";
import { INITIAL_SETUP, MissingInput, buildOptions, captureSource } from "../lib/setup";
import { USUAL_DEFAULTS, readDefaults, saveDefaults } from "../lib/defaults";
import { applyTheme, readTheme, saveTheme } from "../lib/theme";
import { libraryNumbers, viewQuizzes, ALL_QUIZZES } from "../lib/library";
import { recordRound, roundsOf, withLocalRounds } from "../lib/demoRounds";
import { quizResponse, summary } from "./fixtures";

describe("options", () => {
  it("asks about a third of multiple-answer questions by default", () => {
    expect(buildOptions(INITIAL_SETUP)).toEqual({ count: 10, types: { single: 7, multiple: 3 } });
  });

  it("asks half multiple for a hard preset, a third for medium, none for easy", () => {
    expect(buildOptions({ ...INITIAL_SETUP, difficulty: "hard" }).types).toEqual({ single: 5, multiple: 5 });
    expect(buildOptions({ ...INITIAL_SETUP, count: "15", difficulty: "medium" }).types).toEqual({ single: 10, multiple: 5 });
    expect(buildOptions({ ...INITIAL_SETUP, difficulty: "easy" }).types).toEqual({ single: 10 });
  });

  it("sends a level preset and a language only when chosen", () => {
    const options = buildOptions({ ...INITIAL_SETUP, count: "other", countOther: "4", multiple: false, difficulty: "hard", language: "fr" });
    expect(options).toEqual({ count: 4, types: { single: 4 }, difficulty: { hard: 1 }, language: "fr" });
  });

  it("refuses a count out of range and a missing source", () => {
    expect(() => buildOptions({ ...INITIAL_SETUP, count: "other", countOther: "21" })).toThrow(MissingInput);
    expect(() => captureSource({ ...INITIAL_SETUP, mode: "url", url: "  " })).toThrow(MissingInput);
    expect(() => captureSource(INITIAL_SETUP)).toThrow(/Choose a file/);
  });
});

describe("router", () => {
  it("reads every screen address and writes it back", () => {
    for (const path of ["/app", "/app/play", "/app/results", "/app/quizzes", "/app/quizzes/q%201"]) {
      expect(href(parse(path))).toBe(path);
    }
    expect(parse("/app/quizzes/q%201")).toEqual({ name: "stored", id: "q 1" });
    expect(parse("/app/quizzes/")).toEqual({ name: "library" });
  });
});

describe("report", () => {
  it("says the warnings in plain words, with their pages", () => {
    expect(reportNotes(quizResponse().report)).toEqual(["Some pages were skipped (page 3)."]);
  });

  it("places a quote by page, chapter or time, and flags OCR", () => {
    const citation = quizResponse().quiz.questions[0]!.citations[0]!;
    expect(whereText(citation)).toBe("Page 2");
    expect(whereText({ ...citation, page: null, timestamp: "00:01:02.500" })).toBe("At 00:01:02");
    expect(whereText({ ...citation, origin: "ocr" })).toBe("Page 2 (read by OCR)");
  });
});

describe("theme", () => {
  it("follows the device until a theme is chosen, and ignores an unknown value", () => {
    expect(readTheme()).toBe("device");
    localStorage.setItem("quiztonic.theme", "purple");
    expect(readTheme()).toBe("device");
  });

  it("keeps a chosen theme in this browser and marks the page with it", () => {
    expect(saveTheme("dark")).toBe(true);
    expect(localStorage.getItem("quiztonic.theme")).toBe("dark");
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(readTheme()).toBe("dark");
    saveTheme("device");
    expect(localStorage.getItem("quiztonic.theme")).toBeNull();
    expect(document.documentElement.dataset.theme).toBeUndefined();
  });

  it("still applies the theme when the browser refuses to keep it", () => {
    const setItem = vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new DOMException("quota", "QuotaExceededError");
    });
    expect(saveTheme("light")).toBe(false);
    expect(document.documentElement.dataset.theme).toBe("light");
    setItem.mockRestore();
    applyTheme("device");
  });
});

describe("new quiz defaults", () => {
  it("start from the usual choices and keep what is saved", () => {
    expect(readDefaults()).toEqual(USUAL_DEFAULTS);
    const mine = { ...USUAL_DEFAULTS, count: "15", difficulty: "hard" as const, language: "fr" as const, multiple: false };
    expect(saveDefaults(mine)).toBe(true);
    expect(readDefaults()).toEqual(mine);
  });

  it("fall back field by field on a value the app no longer offers", () => {
    localStorage.setItem("quiztonic.quizDefaults", JSON.stringify({ count: "12", countOther: "99", difficulty: "brutal", multiple: "yes", language: "en" }));
    expect(readDefaults()).toEqual({ ...USUAL_DEFAULTS, language: "en" });
    localStorage.setItem("quiztonic.quizDefaults", "not json");
    expect(readDefaults()).toEqual(USUAL_DEFAULTS);
  });
});

describe("my quizzes numbers and list", () => {
  const scored = (id: string, title: string, last: number, best: number, language: "fr" | "en" = "en") => ({
    ...summary(id, title, 2, language),
    question_count: 10,
    last_score: last,
    best_score: best,
    cost_usd: 0.02,
  });
  const items = [scored("a", "Révolution française", 5, 10, "fr"), scored("b", "Volcanoes", 8, 8), summary("c", "Apollo 11")];

  it("count quizzes, rounds and languages, and average the best scores of taken quizzes", () => {
    expect(libraryNumbers(items)).toEqual({ quizzes: 3, rounds: 4, notTaken: 1, averageBest: 0.9, perfect: 1, french: 1, english: 2, costUsd: 0.05 });
    expect(libraryNumbers([summary("c", "Apollo 11")]).averageBest).toBeNull();
  });

  it("search titles without accents or case, filter and sort", () => {
    const titles = (view: Partial<typeof ALL_QUIZZES>) => viewQuizzes(items, { ...ALL_QUIZZES, ...view }).map((item) => item.title);
    expect(titles({ query: "REVOLUTION" })).toEqual(["Révolution française"]);
    expect(titles({ show: "retake" })).toEqual(["Révolution française"]);
    expect(titles({ show: "new" })).toEqual(["Apollo 11"]);
    expect(titles({ show: "fr" })).toEqual(["Révolution française"]);
    expect(titles({ sort: "lowest" })).toEqual(["Révolution française", "Volcanoes", "Apollo 11"]);
    expect(titles({ sort: "title" })).toEqual(["Apollo 11", "Révolution française", "Volcanoes"]);
  });
});

describe("demo rounds in this browser", () => {
  it("keep the count, last and best scores, and drop quizzes no longer listed", () => {
    recordRound("q1", 2, [{ question_id: "a", chosen: [0] }]);
    recordRound("q1", 1, []);
    recordRound("gone", 1, []);
    const [item] = withLocalRounds([summary("q1", "Plants", 5), summary("q2", "Planets", 3)]);
    expect([item!.attempt_count, item!.last_score, item!.best_score]).toEqual([2, 1, 2]);
    expect(withLocalRounds([summary("q2", "Planets", 3)])[0]!.attempt_count).toBe(0);
    expect(roundsOf("gone")).toBeNull();
    expect(roundsOf("q1")).toBeNull();
  });
});
