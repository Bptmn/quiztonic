import { useEffect, useRef, useState } from "react";
import { THEMES, readTheme, saveTheme, type Theme } from "../lib/theme";

// Settings: choices kept in this browser only, never on the server (C-74).
const THEME_NAMES: Record<Theme, string> = { light: "Light", dark: "Dark", device: "Match my device" };

export function Settings() {
  const [theme, setTheme] = useState<Theme>(readTheme);
  const [kept, setKept] = useState(true);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    heading.current?.focus({ preventScroll: true });
  }, []);

  function choose(next: Theme) {
    setTheme(next);
    setKept(saveTheme(next));
  }

  return (
    <div className="settings">
      <div className="settings-head">
        <h1 ref={heading} className="headline" tabIndex={-1}>
          Settings
        </h1>
        <p className="serif muted">Kept in this browser only. Another browser, or another person, starts from the usual choices.</p>
      </div>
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
                <input type="radio" name="theme" value={value} checked={theme === value} onChange={() => choose(value)} />
                {THEME_NAMES[value]}
              </span>
            </label>
          ))}
        </fieldset>
        {kept ? null : (
          <p className="note" role="status">
            This browser does not keep settings (private window or storage turned off): the theme lasts until the page is closed.
          </p>
        )}
      </section>
    </div>
  );
}
