import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";
import { mockFetch, quizResponse, storedQuiz, summary, type Call } from "./fixtures";

const KEY = "qt_test_key";

function openAt(path: string) {
  window.history.replaceState(null, "", path);
  return render(<App />);
}

/** start.sh opens the page with its key in the fragment. */
function openWithKey(path = "/app") {
  return openAt(`${path}#key=${KEY}`);
}

const generateAndPlay = (calls: Call[]) => calls.filter((c) => c.url === "/v1/quizzes" && c.method === "POST");

async function makeQuizFromText(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole("radio", { name: /Some text/ }));
  await user.type(screen.getByLabelText(/Paste your notes/), "Plants turn sunlight into sugar.");
  await user.click(screen.getByRole("button", { name: "Make my quiz" }));
  await screen.findByText("What do plants make with light?");
}

beforeEach(() => {
  vi.spyOn(window, "scrollTo").mockImplementation(() => undefined);
  Element.prototype.scrollIntoView = vi.fn();
  URL.createObjectURL = vi.fn(() => "blob:quiz");
  URL.revokeObjectURL = vi.fn();
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("the instance password", () => {
  function passwordServer(signedIn = false) {
    let open = signedIn;
    const calls = mockFetch(async (call) => {
      if (call.url === "/v1/session" && call.method === "GET") return { body: { password_login: true, signed_in: open } };
      if (call.url === "/v1/session" && call.method === "POST") {
        const { password } = JSON.parse(String(call.body)) as { password: string };
        if (password !== "the right password") return { status: 401, body: { title: "Unauthorized", status: 401, code: "unauthorized" } };
        open = true;
        return { status: 204 };
      }
      if (call.url === "/v1/session" && call.method === "DELETE") {
        open = false;
        return { status: 204 };
      }
      if (!open) return { status: 401, body: { title: "Unauthorized", status: 401, code: "unauthorized" } };
      return { body: quizResponse() };
    });
    return { calls, end: () => (open = false) };
  }

  it("opens a sign-in screen, then the app without any key", async () => {
    const user = userEvent.setup();
    const { calls } = passwordServer();
    openAt("/app");
    const field = await screen.findByLabelText("Password");
    expect(screen.queryByRole("navigation", { name: "Main" })).toBeNull();
    await user.type(field, "a wrong password");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect((await screen.findByRole("alert")).textContent).toContain("Wrong password");
    await user.clear(field);
    await user.type(field, "the right password");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    await screen.findByRole("button", { name: "Make my quiz" });
    expect(screen.queryByLabelText("Client API key")).toBeNull();
    await makeQuizFromText(user);
    const [generated] = generateAndPlay(calls);
    expect(generated!.headers).not.toHaveProperty("Authorization");
  });

  it("signs out, and returns to the sign-in screen when the session ends", async () => {
    const user = userEvent.setup();
    const server = passwordServer(true);
    openAt("/app");
    await user.click(await screen.findByRole("button", { name: "Sign out" }));
    expect(server.calls.some((c) => c.url === "/v1/session" && c.method === "DELETE")).toBe(true);
    const field = await screen.findByLabelText("Password");
    await user.type(field, "the right password");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    await screen.findByRole("button", { name: "Make my quiz" });
    server.end();
    await user.click(screen.getByRole("radio", { name: /Some text/ }));
    await user.type(screen.getByLabelText(/Paste your notes/), "Some text.");
    await user.click(screen.getByRole("button", { name: "Make my quiz" }));
    expect(await screen.findByLabelText("Password")).toBeTruthy();
  });
});

describe("the key", () => {
  it("comes from start.sh's fragment, leaves the address and hides the key box", () => {
    openWithKey();
    expect(window.location.hash).toBe("");
    expect(sessionStorage.getItem("quiztonic.sessionKey")).toBe(KEY);
    expect(screen.queryByLabelText("Client API key")).toBeNull();
  });

  it("is asked for when there is none", async () => {
    const user = userEvent.setup();
    openAt("/app");
    expect(await screen.findByLabelText("Client API key")).toBeTruthy();
    await user.click(screen.getByRole("radio", { name: /Some text/ }));
    await user.type(screen.getByLabelText(/Paste your notes/), "Some text.");
    await user.click(screen.getByRole("button", { name: "Make my quiz" }));
    expect(screen.getByRole("alert").textContent).toContain("The client key is missing");
  });

  it("says the session ended when start.sh's server stopped", async () => {
    const user = userEvent.setup();
    mockFetch(() => ({ status: 401, body: { title: "Unauthorized", status: 401, code: "unauthorized" } }));
    openWithKey();
    await user.click(screen.getByRole("radio", { name: /Some text/ }));
    await user.type(screen.getByLabelText(/Paste your notes/), "Some text.");
    await user.click(screen.getByRole("button", { name: "Make my quiz" }));
    expect((await screen.findByRole("alert")).textContent).toContain("This session has ended");
  });
});

describe("a quiz", () => {
  it("is made, played one card at a time, and scored", async () => {
    const user = userEvent.setup();
    const calls = mockFetch((call) => {
      if (call.url === "/v1/quizzes") return { body: quizResponse() };
      if (call.url === "/v1/quizzes/q1/attempts") return { body: { id: "a1", created_at: "", score: 2, total: 2, answers: [] } };
      return { status: 404 };
    });
    openWithKey();
    await makeQuizFromText(user);

    const request = generateAndPlay(calls)[0]!;
    expect(request.headers.Authorization).toBe(`Bearer ${KEY}`);
    expect(JSON.parse(String(request.body))).toEqual({
      source: { type: "markdown", text: "Plants turn sunlight into sugar." },
      options: { count: 10, types: { single: 7, multiple: 3 } },
    });
    expect(window.location.pathname).toBe("/app/play");

    await user.click(screen.getByRole("radio", { name: /Sugar/ }));
    await user.click(screen.getByRole("button", { name: "Check" }));
    expect(screen.getByRole("status").textContent).toBe("Correct!");
    // The quotes stay folded until asked for.
    const proof = screen.getByText("See the quotes").closest("details")!;
    expect(proof.open).toBe(false);

    await user.click(screen.getByRole("button", { name: "Next card" }));
    await user.click(screen.getByRole("checkbox", { name: /Mars/ }));
    await user.click(screen.getByRole("checkbox", { name: /Jupiter/ }));
    await user.click(screen.getByRole("button", { name: "Check" }));
    await user.click(screen.getByRole("button", { name: "See my results" }));

    expect(window.location.pathname).toBe("/app/results");
    expect(screen.getByRole("heading", { level: 1 }).textContent).toContain("Perfect round!");
    await screen.findByText("Kept in My quizzes, with this score (2 out of 2).");
    const attempt = calls.find((c) => c.url.endsWith("/attempts"))!;
    expect(JSON.parse(String(attempt.body))).toEqual({
      answers: [
        { question_id: "s-01", chosen: [0] },
        { question_id: "s-02", chosen: [0, 2] },
      ],
    });
    // The report in plain words.
    expect(screen.getByText("$0.012")).toBeTruthy();
    expect(screen.getByText("Some pages were skipped (page 3).")).toBeTruthy();
    expect(screen.getByText("1 question was rewritten after a check found a flaw.")).toBeTruthy();
  });

  it("is answered with the keyboard", async () => {
    const user = userEvent.setup();
    mockFetch(() => ({ body: quizResponse(null) }));
    openWithKey();
    await makeQuizFromText(user);
    await user.keyboard("b");
    expect((screen.getByRole("radio", { name: /Salt/ }) as HTMLInputElement).checked).toBe(true);
    await user.keyboard("{Enter}");
    expect(screen.getByRole("status").textContent).toBe("Not quite");
    await user.keyboard("{ArrowRight}");
    expect(screen.getByText("Which ones are planets?")).toBeTruthy();
    await user.keyboard("{ArrowLeft}");
    expect(screen.getByText("What do plants make with light?")).toBeTruthy();
  });

  it("can be cancelled while it is made", async () => {
    const user = userEvent.setup();
    // The server answers only when the connection closes (C-62).
    mockFetch(
      (call) =>
        new Promise((_, reject) => {
          call.signal!.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")));
        }),
    );
    openWithKey();
    await user.click(screen.getByRole("radio", { name: /Some text/ }));
    await user.type(screen.getByLabelText(/Paste your notes/), "Text.");
    await user.click(screen.getByRole("button", { name: "Make my quiz" }));
    expect(screen.getByText("Shuffling your cards…")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: /Cancel/ }));
    expect((await screen.findByRole("alert")).textContent).toContain("Cancelled");
  });

  it("shows the server's problem when it refuses", async () => {
    const user = userEvent.setup();
    mockFetch(() => ({ status: 422, body: { title: "No valid question", detail: "No question passed verification.", code: "no_valid_question", status: 422 } }));
    openWithKey();
    await user.click(screen.getByRole("radio", { name: /A web page/ }));
    await user.type(screen.getByLabelText(/Address of a public web page/), "https://example.org/page");
    await user.click(screen.getByRole("button", { name: "Make my quiz" }));
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("No valid question");
    expect(alert.textContent).toContain("code no_valid_question");
  });

  it("screens without a quiz go back to the start", () => {
    openWithKey("/app/results");
    expect(window.location.pathname).toBe("/app");
  });
});

describe("my quizzes", () => {
  it("invites to make a first quiz when none is kept", async () => {
    mockFetch(() => ({ body: { items: [], next_cursor: null, retention_days: 90 } }));
    openWithKey("/app/quizzes");
    expect(await screen.findByText("No quiz kept yet")).toBeTruthy();
    expect(screen.getByText(/kept on this QuizTonic server for 90 days/)).toBeTruthy();
  });

  it("lists, deletes and reopens kept quizzes", async () => {
    const user = userEvent.setup();
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const calls = mockFetch((call) => {
      if (call.url.startsWith("/v1/quizzes?")) return { body: { items: [summary("q1", "Plants and planets", 1), summary("q2", "Volcanoes", 0, "fr")], next_cursor: null, retention_days: null } };
      if (call.method === "DELETE") return { status: 204 };
      if (call.url === "/v1/quizzes/q1") return { body: storedQuiz("q1") };
      return { status: 404 };
    });
    openWithKey("/app/quizzes");
    const item = (await screen.findByText("Volcanoes")).closest("li")!;
    expect(within(item).getByText("Not taken yet")).toBeTruthy();
    expect(within(item).getByText("FR")).toBeTruthy();
    expect(within(item).getByText("French")).toBeTruthy();
    expect(within(screen.getByText("Plants and planets").closest("li")!).getByText("EN")).toBeTruthy();
    await user.click(within(item).getByRole("button", { name: "Delete Volcanoes" }));
    await waitFor(() => expect(screen.queryByText("Volcanoes")).toBeNull());
    expect(calls.some((c) => c.method === "DELETE" && c.url === "/v1/quizzes/q2")).toBe(true);

    await user.click(screen.getByRole("button", { name: "Review Plants and planets" }));
    expect(window.location.pathname).toBe("/app/quizzes/q1");
    expect(await screen.findByText(/Your last round/)).toBeTruthy();
    expect(screen.getByRole("heading", { level: 1 }).textContent).toContain("1 out of 2");
  });

  it("loads every page, shows the numbers and filters the list", async () => {
    const user = userEvent.setup();
    const calls = mockFetch((call) =>
      call.url.includes("cursor=")
        ? { body: { items: [summary("q3", "Apollo 11")], next_cursor: null, retention_days: null } }
        : { body: { items: [summary("q1", "Plants and planets", 1), summary("q2", "Volcanoes", 0, "fr")], next_cursor: "page2", retention_days: null } },
    );
    openWithKey("/app/quizzes");
    expect(await screen.findByText("Apollo 11")).toBeTruthy();
    expect(calls.filter((c) => c.url.startsWith("/v1/quizzes?"))).toHaveLength(2);
    const numbers = within(screen.getByRole("region", { name: "Your numbers" }));
    expect(numbers.getByText("quizzes made").previousSibling?.textContent).toBe("3");
    expect(numbers.getByText("best score, on average").previousSibling?.textContent).toBe("100 %");
    expect(numbers.getByText("spent on AI models")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Not taken" }));
    expect(screen.queryByText("Plants and planets")).toBeNull();
    expect(screen.getByText("2 quizzes of 3.", { exact: false })).toBeTruthy();
    await user.type(screen.getByRole("searchbox", { name: "Search a title" }), "zzz");
    expect(screen.getByText("No quiz matches.", { exact: false })).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Show them all" }));
    expect(screen.getByText("Plants and planets")).toBeTruthy();
  });

  it("reopens a kept quiz from its address", async () => {
    mockFetch((call) => (call.url === "/v1/quizzes/q1" ? { body: storedQuiz("q1") } : { status: 404 }));
    openWithKey("/app/quizzes/q1");
    expect(await screen.findByText(/Your last round/)).toBeTruthy();
  });
});

describe("settings", () => {
  it("are reached from the header and switch the theme, kept in this browser", async () => {
    const user = userEvent.setup();
    mockFetch(() => ({ body: { items: [], next_cursor: null, retention_days: null } }));
    openWithKey();
    await user.click(screen.getByRole("link", { name: "Settings" }));
    expect(window.location.pathname).toBe("/app/settings");
    expect(screen.getByRole("heading", { level: 1, name: "Settings" })).toBeTruthy();
    expect((screen.getByRole("radio", { name: "Match my device" }) as HTMLInputElement).checked).toBe(true);
    await user.click(screen.getByRole("radio", { name: "Dark" }));
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(localStorage.getItem("quiztonic.theme")).toBe("dark");
    expect(screen.getByRole("link", { name: "Settings" }).getAttribute("aria-current")).toBe("page");
  });
});

describe("help", () => {
  it("opens from the bar, with the questions, the keys and a link to report a problem", async () => {
    const user = userEvent.setup();
    mockFetch(() => ({ body: { items: [], next_cursor: null, retention_days: null } }));
    openWithKey("/app");
    await user.click(screen.getByRole("link", { name: "Help" }));
    expect(window.location.pathname).toBe("/app/help");
    expect(screen.getByRole("heading", { level: 1, name: "Help" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Help" }).getAttribute("aria-current")).toBe("page");
    expect(screen.getByText("Is my document kept?")).toBeTruthy();
    expect(screen.getByText(/The quiz and your scores are kept on this server/)).toBeTruthy();
    expect(screen.getByRole("region", { name: "Keys, during a quiz" }).textContent).toContain("Enter");
    const report = screen.getByRole("link", { name: "Report a problem on GitHub" });
    expect(report.getAttribute("href")).toContain("/issues/new");
    expect(report.getAttribute("rel")).toContain("noopener");
  });
});

describe("new quiz defaults", () => {
  it("set in Settings, open the New quiz page and go in the request", async () => {
    const user = userEvent.setup();
    const calls = mockFetch((call) => (call.url === "/v1/quizzes" ? { body: quizResponse() } : { body: { items: [], next_cursor: null, retention_days: null } }));
    openWithKey("/app/settings");
    const defaults = within(screen.getByRole("region", { name: "New quiz, ready as you like it" }));
    await user.click(defaults.getByRole("radio", { name: "5" }));
    await user.click(defaults.getByRole("radio", { name: "Easy" }));
    await user.click(defaults.getByRole("radio", { name: "Français" }));
    expect(JSON.parse(localStorage.getItem("quiztonic.quizDefaults")!)).toMatchObject({ count: "5", difficulty: "easy", language: "fr" });
    await user.click(screen.getByRole("link", { name: "New quiz" }));
    expect((screen.getByRole("radio", { name: "5" }) as HTMLInputElement).checked).toBe(true);
    expect((screen.getByRole("radio", { name: "Easy" }) as HTMLInputElement).checked).toBe(true);
    await makeQuizFromText(user);
    const sent = JSON.parse(String(generateAndPlay(calls)[0]!.body));
    expect(sent.options).toMatchObject({ count: 5, difficulty: { easy: 1 }, language: "fr" });
  });

  it("go back to the usual choices", async () => {
    const user = userEvent.setup();
    mockFetch(() => ({ body: { items: [], next_cursor: null, retention_days: null } }));
    localStorage.setItem("quiztonic.quizDefaults", JSON.stringify({ count: "20" }));
    openWithKey("/app/settings");
    expect((screen.getByRole("radio", { name: "20" }) as HTMLInputElement).checked).toBe(true);
    await user.click(screen.getByRole("button", { name: "Back to the usual choices" }));
    expect((screen.getByRole("radio", { name: "10" }) as HTMLInputElement).checked).toBe(true);
    expect(localStorage.getItem("quiztonic.quizDefaults")).toBeNull();
  });
});

describe("the public demo", () => {
  function demoServer() {
    return mockFetch((call) => {
      if (call.url === "/v1/session") return { body: { password_login: false, signed_in: false, demo: true } };
      if (call.url.startsWith("/v1/quizzes?")) return { body: { items: [summary("q1", "Plants and planets", 1)], next_cursor: null, retention_days: 90 } };
      if (call.url === "/v1/quizzes/q1" && call.method === "GET") return { body: storedQuiz("q1") };
      return { status: 403, body: { title: "Forbidden", status: 403, code: "demo_read_only" } };
    });
  }

  it("opens on its quizzes with a banner, without a key, a sign-out or delete buttons", async () => {
    demoServer();
    openAt("/app");
    expect(await screen.findByRole("heading", { name: "Plants and planets" })).toBeTruthy();
    expect(window.location.pathname).toBe("/app/quizzes");
    expect(screen.getByRole("complementary", { name: "About this demo" }).textContent).toContain("stay in this browser");
    expect(screen.getAllByRole("link", { name: "Install it yourself" }).length).toBeGreaterThan(0);
    expect(screen.queryByText(/kept on this QuizTonic server/)).toBeNull();
    expect(screen.queryByRole("button", { name: "Sign out" })).toBeNull();
    expect(screen.queryByRole("button", { name: /Delete/ })).toBeNull();
    // The server's own count (one round) is never shown: rounds are this browser's.
    expect(screen.getByText("rounds you played").previousElementSibling!.textContent).toBe("0");
  });

  it("says in Help that the demo makes no quiz", async () => {
    demoServer();
    openAt("/app/help");
    expect(await screen.findByText(/This public demo makes no quiz/)).toBeTruthy();
  });

  it("offers the theme in Settings, says what an installation sets, but no New quiz choices", async () => {
    demoServer();
    openAt("/app/settings");
    expect(await screen.findByRole("radio", { name: "Dark" })).toBeTruthy();
    expect(screen.getByText(/On your own QuizTonic, this page also sets/)).toBeTruthy();
    expect(screen.queryByRole("region", { name: "New quiz, ready as you like it" })).toBeNull();
  });

  it("explains instead of generating, and calls nothing", async () => {
    const user = userEvent.setup();
    const confirm = vi.spyOn(window, "confirm");
    const calls = demoServer();
    openAt("/app/quizzes");
    await screen.findByRole("heading", { name: "Plants and planets" });
    await user.click(screen.getByRole("link", { name: "New quiz" }));
    expect(screen.queryByLabelText("Client API key")).toBeNull();
    await user.click(screen.getByRole("radio", { name: /Some text/ }));
    await user.type(screen.getByLabelText(/Paste your notes/), "Plants turn sunlight into sugar.");
    await user.click(screen.getByRole("button", { name: "Make my quiz" }));
    expect(screen.getByRole("dialog").textContent).toContain("does not make new quizzes");
    await user.click(screen.getByRole("button", { name: "Back to the demo" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(confirm).not.toHaveBeenCalled();
    expect(calls.some((c) => c.method !== "GET")).toBe(false);
  });

  it("opens a sample quiz, shows each quote at once and keeps the round in this browser", async () => {
    const user = userEvent.setup();
    const calls = demoServer();
    openAt("/app/quizzes");
    await user.click(await screen.findByRole("button", { name: "Try a sample quiz" }));
    await screen.findByText("What do plants make with light?");
    await user.click(screen.getByRole("radio", { name: /Sugar/ }));
    await user.click(screen.getByRole("button", { name: "Check" }));
    expect(screen.getByText("See the quotes").closest("details")!.open).toBe(true);
    expect(screen.getByText(/^From the article/)).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Next card" }));
    await user.click(screen.getByRole("checkbox", { name: /Mars/ }));
    await user.click(screen.getByRole("checkbox", { name: /Jupiter/ }));
    await user.click(screen.getByRole("button", { name: "Check" }));
    await user.click(screen.getByRole("button", { name: "See my results" }));
    expect(await screen.findByText(/Kept in this browser only, with this score \(2 out of 2\)/)).toBeTruthy();
    expect(screen.queryByText(/trace-1/)).toBeNull();
    expect(calls.some((c) => c.method !== "GET")).toBe(false);
    expect(calls.filter((c) => c.url === "/v1/quizzes/q1").every((c) => !("Authorization" in c.headers))).toBe(true);

    await user.click(screen.getByRole("link", { name: "My quizzes" }));
    await screen.findByRole("heading", { name: "Plants and planets" });
    expect(screen.getByText("round you played").previousElementSibling!.textContent).toBe("1");
    expect(screen.getByText("Best score 100 % on average")).toBeTruthy();
  });
});

describe("review mode", () => {
  beforeEach(() => {
    document.body.dataset.reviewMode = "on";
  });

  it("opens the quotes, adds the verdicts and saves the review with its source", async () => {
    const user = userEvent.setup();
    const calls = mockFetch((call) => {
      if (call.url === "/v1/quizzes") return { body: quizResponse() };
      if (call.url === "/app/reviews") return { body: { review_id: "2026-12-09T10-00-00_abcd1234" } };
      return { body: { id: "a1", created_at: "", score: 0, total: 2, answers: [] } };
    });
    openWithKey();
    expect(screen.getByText("Review mode")).toBeTruthy();
    await makeQuizFromText(user);
    // The level stays hidden until checked.
    expect(screen.queryByText("Easy")).toBeNull();
    await user.click(screen.getByRole("button", { name: "Check" }));
    expect(screen.getByText("Easy")).toBeTruthy();
    expect(screen.getByText("See the quotes").closest("details")!.open).toBe(true);

    const verdict = screen.getByRole("group", { name: "Your verdict on option B" });
    await user.click(within(verdict).getByRole("button", { name: "true" }));
    expect(screen.getByText("changed")).toBeTruthy();
    await user.click(within(screen.getByRole("group", { name: "Felt difficulty" })).getByRole("button", { name: /medium/ }));
    const draft = JSON.parse(localStorage.getItem("quiztonic.reviewDraft")!);
    expect(draft.review.questions["s-01"].verdicts).toEqual(["correct", "correct", "incorrect", "incorrect"]);

    await user.click(screen.getByRole("button", { name: "See results" }));
    expect(screen.queryByRole("button", { name: /Replay/ })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Save review" }));
    expect(await screen.findByText(/Saved as 2026-12-09T10-00-00_abcd1234/)).toBeTruthy();
    expect(localStorage.getItem("quiztonic.reviewDraft")).toBeNull();

    const saved = calls.find((c) => c.url === "/app/reviews")!;
    const form = saved.body as FormData;
    const record = JSON.parse(await (form.get("record") as Blob).text());
    expect(record.source_kind).toBe("markdown");
    expect(record.review.questions[0]).toMatchObject({ question_id: "s-01", felt_difficulty: "medium", verdicts: ["correct", "correct", "incorrect", "incorrect"] });
    expect(await (form.get("source") as Blob).text()).toBe("Plants turn sunlight into sugar.");
  });

  it("restores a draft left in the browser on its results", async () => {
    const { quiz, report } = quizResponse();
    localStorage.setItem(
      "quiztonic.reviewDraft",
      JSON.stringify({
        result: { quiz, report },
        options: { count: 2 },
        source: { kind: "file", filename: "notes.pdf", size: 10 },
        review: {
          questions: {
            "s-01": { verdicts: ["correct", "incorrect", "incorrect", "incorrect"], felt: null, tags: [], comment: "", skipped: false },
            "s-02": { verdicts: ["correct", "incorrect", "correct", "incorrect"], felt: null, tags: [], comment: "", skipped: true },
          },
          tags: [],
          comment: "",
        },
      }),
    );
    mockFetch(() => ({ status: 404 }));
    await act(async () => {
      openWithKey();
    });
    expect(window.location.pathname).toBe("/app/results");
    expect(screen.getByText("Review in progress restored from this browser.")).toBeTruthy();
    expect(screen.getByText(/choose it again to save it with the review/)).toBeTruthy();
    expect(screen.getByText(/1 not counted/)).toBeTruthy();
  });
});
