import { useEffect, useRef } from "react";

// Help: the questions a user asks, the quiz's keys, and where to report a problem.
export const ISSUES_URL = "https://github.com/Bptmn/quiztonic/issues/new";

const KEYS: [string[], string][] = [
  [["A", "…", "F"], "pick an option (or 1 to 6)"],
  [["Enter"], "check the answer, then go to the next card"],
  [["←", "→"], "go to the previous or next card"],
];

export function Help({ demo, memory }: { demo: boolean; memory: boolean }) {
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    heading.current?.focus({ preventScroll: true });
  }, []);

  return (
    <div className="help">
      <h1 ref={heading} className="headline" tabIndex={-1}>
        Help
      </h1>
      <div className="help-grid">
        <section className="sheet help-faq" aria-labelledby="faq">
          <h2 id="faq">Questions people ask</h2>
          <details>
            <summary>What can I turn into a quiz?</summary>
            <p>
              A PDF (scanned pages are read by OCR), a Word, PowerPoint or OpenDocument file, an EPUB, subtitles (SRT, VTT), photos of pages, Markdown or
              plain text, or a web page from its address. The server sets the size limits; by default 20 MB and 100 pages.
            </p>
          </details>
          <details>
            <summary>How do I know an answer is right?</summary>
            <p>
              Each answer comes with the passage that proves it, quoted word for word with its page, slide, chapter or timestamp. Before you see a question, a
              second AI model, from another company, checks it against the document. Mistakes stay possible: when in doubt, read the quote.
            </p>
          </details>
          <details>
            <summary>Why did I get fewer questions than I asked for?</summary>
            <p>
              A question that fails the checks is rewritten; if there is no time or budget left to fix it, it is dropped rather than delivered wrong. The results
              page says so.
            </p>
          </details>
          <details>
            <summary>What do the levels mean?</summary>
            <p>
              Easy questions ask for a fact the document states plainly, with a single right answer. Hard ones link several passages and may have more than one
              right answer. "A mix" spreads the quiz across the levels.
            </p>
          </details>
          <details>
            <summary>Is my document kept?</summary>
            <p>
              {demo
                ? "This public demo makes no quiz: it shows quizzes made beforehand from Wikipedia articles. Your scores stay in this browser, never on the server."
                : memory
                  ? "No: the document is read for the quiz, then forgotten. The quiz and your scores are kept on this server, so that you can review or retake it; My quizzes deletes them whenever you want."
                  : "No: the document is read for the quiz, then forgotten, and this server keeps no quiz either."}
            </p>
          </details>
          <details>
            <summary>What does a quiz cost?</summary>
            <p>
              The AI models are paid per use; the results page shows what each quiz cost. A quiz of 10 questions usually costs a few cents, more when pages
              need OCR.
            </p>
          </details>
          <details>
            <summary>Where are my settings kept?</summary>
            <p>In this browser only: another browser, or a private window, starts from the usual choices.</p>
          </details>
        </section>
        <div className="help-side">
          <section className="sheet help-keys" aria-labelledby="keys">
            <h2 id="keys">Keys, during a quiz</h2>
            <dl>
              {KEYS.map(([keys, action]) => (
                <div key={action}>
                  <dt>
                    {keys.map((key) => (key === "…" ? <span key={key}>…</span> : <kbd key={key}>{key}</kbd>))}
                  </dt>
                  <dd>{action}</dd>
                </div>
              ))}
            </dl>
          </section>
          <section className="sheet help-report" aria-labelledby="report">
            <h2 id="report">Something wrong?</h2>
            <p className="muted">A wrong answer, a file it cannot read, a bug: tell us, without your document if it is private.</p>
            <a className="btn" href={ISSUES_URL} target="_blank" rel="noopener noreferrer">
              Report a problem on GitHub
            </a>
          </section>
        </div>
      </div>
    </div>
  );
}
