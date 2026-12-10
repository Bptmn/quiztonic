import { useId, useRef, useState, type FormEvent, type ReactNode } from "react";
import { ProblemBox, type ProblemInfo } from "../components/ProblemBox";
import { sizeText } from "../lib/format";
import { ACCEPT, type Mode, type SetupState } from "../lib/setup";

export interface KeyState {
  key: string;
  remember: boolean;
  /** start.sh gave the key: no key box at all. */
  fromSession: boolean;
}

interface Props {
  state: SetupState;
  onChange: (patch: Partial<SetupState>) => void;
  keyState: KeyState;
  /** Signed in with the instance password: no key to ask for. */
  signedIn: boolean;
  onKeyChange: (patch: Partial<KeyState>) => void;
  keyOpen: boolean;
  onKeyOpen: (open: boolean) => void;
  problem: ProblemInfo | null;
  reviewMode: boolean;
  busy: boolean;
  onSubmit: () => void;
}

const MODES: { value: Mode; name: string; hint: string }[] = [
  { value: "file", name: "A file", hint: "PDF, Word, EPUB, photos…" },
  { value: "text", name: "Some text", hint: "Notes or Markdown" },
  { value: "url", name: "A web page", hint: "Article, Wikipedia…" },
];

function Chips<T extends string>({
  name,
  value,
  choices,
  onChange,
  marker = false,
  children,
}: {
  name: string;
  value: T;
  choices: [T, string][];
  onChange: (value: T) => void;
  marker?: boolean;
  children?: ReactNode;
}) {
  return (
    <div className={marker ? "chips marker" : "chips"}>
      {choices.map(([choice, text]) => (
        <label key={choice} className="chip">
          <input type="radio" name={name} value={choice} checked={value === choice} onChange={() => onChange(choice)} />
          {text}
        </label>
      ))}
      {children}
    </div>
  );
}

export function Setup({ state, onChange, keyState, signedIn, onKeyChange, keyOpen, onKeyOpen, problem, reviewMode, busy, onSubmit }: Props) {
  const fileInput = useRef<HTMLInputElement>(null);
  const countOther = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  const ids = useId();
  const file = state.file;
  const dot = file ? file.name.lastIndexOf(".") : -1;

  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit();
  }

  return (
    <form id="setup-form" className="setup" noValidate onSubmit={submit}>
      <h1 className="headline">
        What are we revising <mark>today?</mark>
      </h1>

      {reviewMode ? (
        <section className="note">
          <h2 className="note-title">Review mode</h2>
          <p>
            After checking each card, give your verdict on each option (the stated answer is pre-filled: click only where you
            disagree), the difficulty you felt and the flaws. Nothing is saved until you press "Save review" on the results
            page; until then the draft stays in this browser.
          </p>
          <p className="muted">
            The review, the quiz and a copy of the document stay on this machine, in the server's review folder; they are never
            committed.
          </p>
        </section>
      ) : null}

      <section className="step">
        <h2>1 · Bring your material</h2>
        <div className="source">
          <div className="tabs" role="radiogroup" aria-label="Source">
            {MODES.map((mode) => (
              <label key={mode.value} className="tab">
                <input type="radio" name="mode" value={mode.value} checked={state.mode === mode.value} onChange={() => onChange({ mode: mode.value })} />
                <span className="tab-name">{mode.name}</span>
                <span className="tab-hint">{mode.hint}</span>
              </label>
            ))}
          </div>
          <div className="panel">
            {state.mode === "file" ? (
              <div className="field">
                <label
                  htmlFor="file"
                  className={over ? "drop over" : "drop"}
                  onDragOver={(event) => {
                    event.preventDefault();
                    setOver(true);
                  }}
                  onDragLeave={() => setOver(false)}
                  onDrop={(event) => {
                    event.preventDefault();
                    setOver(false);
                    const dropped = event.dataTransfer.files[0];
                    if (dropped) onChange({ file: dropped });
                  }}
                >
                  <strong>
                    Drop a file here, or <u>browse</u>
                  </strong>
                  <span className="field-hint">
                    PDF (scanned pages are read by OCR), Word, PowerPoint, OpenDocument, EPUB, subtitles (SRT, VTT), images of
                    text, Markdown or text
                  </span>
                </label>
                <input
                  ref={fileInput}
                  id="file"
                  name="file"
                  type="file"
                  className="sr-only"
                  accept={ACCEPT}
                  onChange={(event) => onChange({ file: event.target.files?.[0] ?? null })}
                />
                {file ? (
                  <div className="file-chip">
                    <span className="file-ext">{dot > 0 ? file.name.slice(dot + 1, dot + 6) : "file"}</span>
                    <span className="file-name">{file.name}</span>
                    <span className="field-hint">{sizeText(file.size)}</span>
                    <button
                      type="button"
                      aria-label="Remove the file"
                      onClick={() => {
                        if (fileInput.current) fileInput.current.value = "";
                        onChange({ file: null });
                        fileInput.current?.focus();
                      }}
                    >
                      ✕
                    </button>
                  </div>
                ) : null}
              </div>
            ) : null}
            {state.mode === "text" ? (
              <div className="field">
                <label htmlFor="text" className="field-label">
                  Paste your notes, a chapter or Markdown
                </label>
                <textarea
                  id="text"
                  className="input"
                  placeholder="At least a few paragraphs (500 characters minimum)."
                  value={state.text}
                  onChange={(event) => onChange({ text: event.target.value })}
                />
                <span className="field-hint">Pasted HTML is converted to text.</span>
              </div>
            ) : null}
            {state.mode === "url" ? (
              <div className="field">
                <label htmlFor="url" className="field-label">
                  Address of a public web page
                </label>
                <input
                  id="url"
                  className="input"
                  type="url"
                  inputMode="url"
                  placeholder="https://en.wikipedia.org/wiki/Water_cycle"
                  value={state.url}
                  onChange={(event) => onChange({ url: event.target.value })}
                />
                <span className="field-hint">
                  The server keeps the page's main text, without menus or footer. Pages built by JavaScript can't be read: paste
                  their text instead.
                </span>
              </div>
            ) : null}
          </div>
        </div>
      </section>

      <section className="step">
        <h2>2 · Shape the quiz</h2>
        <div className="options-grid">
          <fieldset>
            <legend>How many questions?</legend>
            <Chips
              name="count"
              value={state.count}
              choices={[
                ["5", "5"],
                ["10", "10"],
                ["15", "15"],
                ["20", "20"],
                ["other", "Other"],
              ]}
              onChange={(count) => {
                onChange({ count });
                if (count === "other") requestAnimationFrame(() => countOther.current?.focus());
              }}
            >
              {state.count === "other" ? (
                <>
                  <label htmlFor={`${ids}-count`} className="sr-only">
                    Number of questions, from 1 to 20
                  </label>
                  <input
                    ref={countOther}
                    id={`${ids}-count`}
                    className="count-other"
                    type="number"
                    min={1}
                    max={20}
                    value={state.countOther}
                    onChange={(event) => onChange({ countOther: event.target.value })}
                  />
                </>
              ) : null}
            </Chips>
          </fieldset>
          <fieldset>
            <legend>How hard?</legend>
            <Chips
              name="difficulty"
              marker
              value={state.difficulty}
              choices={[
                ["mixed", "A mix"],
                ["easy", "Easy"],
                ["medium", "Medium"],
                ["hard", "Hard"],
              ]}
              onChange={(difficulty) => onChange({ difficulty })}
            />
          </fieldset>
          <fieldset>
            <legend>Questions with several right answers</legend>
            <label className="check">
              <input
                type="checkbox"
                checked={state.multiple && state.difficulty !== "easy"}
                disabled={state.difficulty === "easy"}
                onChange={(event) => onChange({ multiple: event.target.checked })}
              />
              {state.difficulty === "easy" ? "None in easy questions" : "Include some (mostly in hard questions, never in easy ones)"}
            </label>
          </fieldset>
          <fieldset>
            <legend>Language</legend>
            <Chips
              name="language"
              value={state.language}
              choices={[
                ["auto", "Like the document"],
                ["fr", "Français"],
                ["en", "English"],
              ]}
              onChange={(language) => onChange({ language })}
            />
          </fieldset>
        </div>
      </section>

      {keyState.fromSession || signedIn ? null : (
        <details className="key" open={keyOpen} onToggle={(event) => onKeyOpen(event.currentTarget.open)}>
          <summary>Client key</summary>
          <div className="key-body">
            <label htmlFor="api-key" className="field-label">
              Client API key
            </label>
            <input
              id="api-key"
              className="input input-key"
              type="password"
              autoComplete="off"
              placeholder="qt_…"
              value={keyState.key}
              onChange={(event) => onKeyChange({ key: event.target.value })}
            />
            <label className="check">
              <input type="checkbox" checked={keyState.remember} onChange={(event) => onKeyChange({ remember: event.target.checked })} />
              Remember the key in this browser
            </label>
            <p className="field-hint">
              The server configuration must hold the hash of this key (<code>uv run quiztonic hash-key</code>). With{" "}
              <code>./start.sh</code> there is nothing to paste: the page opens with its key.
            </p>
          </div>
        </details>
      )}

      {problem ? <ProblemBox problem={problem} focus /> : null}

      <div className="go">
        <button type="submit" className="btn btn-primary btn-go" disabled={busy}>
          Make my quiz
        </button>
        <span className="muted go-note">Takes up to 2 minutes: every answer is checked against your document by a second AI.</span>
      </div>
    </form>
  );
}
