import { useEffect, useRef, useState } from "react";
import { INSTALL_URL } from "../components/Demo";
import { QuizOptions, type QuizShape } from "../components/QuizOptions";
import { USUAL_DEFAULTS, clearDefaults, readDefaults, saveDefaults } from "../lib/defaults";
import { THEMES, readTheme, saveTheme, type Theme } from "../lib/theme";

// Settings: choices kept in this browser only, never on the server (C-74).
const THEME_NAMES: Record<Theme, string> = { light: "Light", dark: "Dark", device: "Match my device" };

interface Props {
  /** The public demo makes no quiz: no New quiz choices to set. */
  demo: boolean;
  /** The New quiz page takes the new choices at once. */
  onDefaults: (defaults: QuizShape) => void;
}

export function Settings({ demo, onDefaults }: Props) {
  const [theme, setTheme] = useState<Theme>(readTheme);
  const [defaults, setDefaults] = useState<QuizShape>(readDefaults);
  const [kept, setKept] = useState(true);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    heading.current?.focus({ preventScroll: true });
  }, []);

  function chooseTheme(next: Theme) {
    setTheme(next);
    setKept(saveTheme(next));
  }

  function changeDefaults(patch: Partial<QuizShape>) {
    const next = { ...defaults, ...patch };
    setDefaults(next);
    setKept(saveDefaults(next));
    onDefaults(next);
  }

  function usualChoices() {
    clearDefaults();
    setDefaults(USUAL_DEFAULTS);
    onDefaults(USUAL_DEFAULTS);
  }

  return (
    <div className="settings">
      <div className="settings-head">
        <h1 ref={heading} className="headline" tabIndex={-1}>
          Settings
        </h1>
        <p className="serif muted">Kept in this browser only. Another browser, or another person, starts from the usual choices.</p>
      </div>
      {kept ? null : (
        <p className="note" role="status">
          This browser does not keep settings (private window or storage turned off): they last until the page is closed.
        </p>
      )}
      <section className="sheet settings-section" aria-labelledby="appearance">
        <h2 id="appearance">Appearance</h2>
        <fieldset className="themes">
          <legend>Theme</legend>
          {THEMES.map((value) => (
            <label key={value} className={`theme-choice theme-${value}`}>
              <span className="theme-preview" aria-hidden="true">
                <span />
              </span>
              <span className="theme-name">
                <input type="radio" name="theme" value={value} checked={theme === value} onChange={() => chooseTheme(value)} />
                {THEME_NAMES[value]}
              </span>
            </label>
          ))}
        </fieldset>
      </section>
      {demo ? (
        <p className="note serif">
          On your own QuizTonic, this page also sets what a new quiz opens with: how many questions, the level, several right answers, the language. The models, the budget and how long quizzes are kept are set on the server.{" "}
          <a href={INSTALL_URL}>Install it yourself</a>
        </p>
      ) : (
        <section className="sheet settings-section" aria-labelledby="quiz-defaults">
          <div className="settings-section-head">
            <h2 id="quiz-defaults">New quiz, ready as you like it</h2>
            <p className="muted">The New quiz page opens with these choices; you can still change them for one quiz.</p>
          </div>
          <QuizOptions state={defaults} onChange={changeDefaults} />
          <button type="button" className="link-btn settings-reset" onClick={usualChoices}>
            Back to the usual choices
          </button>
        </section>
      )}
    </div>
  );
}
