import { useEffect, useRef, useState } from "react";
import { clock, plural } from "../lib/format";

const EXPECTED_SECONDS = 120;
const PHASES = ["Reading your document", "Writing questions, each tied to a quote", "A second AI checks every answer against the text"];

// The API answers once, at the end: the bar shows the time spent against the usual two minutes,
// and the steps advance on the clock, as a description of the work, not a measure.
export function Waiting({ count, from, startedAt, onCancel }: { count: number; from: string; startedAt: number; onCancel: () => void }) {
  const [now, setNow] = useState(() => Date.now());
  const cancel = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);
  useEffect(() => {
    cancel.current?.focus({ preventScroll: true });
  }, []);
  const seconds = Math.max(0, Math.round((now - startedAt) / 1000));
  const phase = seconds < 5 ? 0 : seconds < 25 ? 1 : 2;
  return (
    <div className="wait">
      <div className="deck" aria-hidden="true">
        <span />
        <span />
        <span>
          <i style={{ width: "90%" }} />
          <i style={{ width: "60%" }} />
          <b style={{ marginTop: 10 }} />
          <b />
          <b />
        </span>
      </div>
      <div className="wait-text">
        <h1>Shuffling your cards…</h1>
        <p className="serif muted wait-what">
          {plural(count, "question")} from <em>{from}</em>, spread across the whole document.
        </p>
        <div>
          <div
            className="bar"
            role="progressbar"
            aria-label="Time elapsed out of about two minutes"
            aria-valuemin={0}
            aria-valuemax={EXPECTED_SECONDS}
            aria-valuenow={Math.min(EXPECTED_SECONDS, seconds)}
            aria-valuetext={`${clock(seconds)} elapsed`}
          >
            <div className="bar-fill" style={{ width: `${Math.min(95, (seconds / EXPECTED_SECONDS) * 100)}%` }} />
          </div>
          <div className="bar-legend">
            <span>{clock(seconds)} elapsed</span>
            <span className="muted">up to about 2:00</span>
          </div>
        </div>
        <ol className="phases">
          {PHASES.map((text, i) => (
            <li key={text} className={i < phase ? "done" : i === phase ? "now" : ""} aria-current={i === phase ? "step" : undefined}>
              {text}
            </li>
          ))}
        </ol>
        <button ref={cancel} type="button" className="link-btn" onClick={onCancel}>
          Cancel (nothing more will be spent)
        </button>
      </div>
    </div>
  );
}
