// The colour theme, a choice of this browser only (C-74): light, dark, or the device's own.
// "device" leaves the choice to the stylesheet's prefers-color-scheme rule; the other two set
// data-theme on <html>, which the stylesheet reads. Applied before the first render (main.tsx).
export type Theme = "light" | "dark" | "device";

export const THEMES: readonly Theme[] = ["light", "dark", "device"];
const THEME_STORE = "quiztonic.theme";

export function readTheme(): Theme {
  try {
    const stored = localStorage.getItem(THEME_STORE);
    return THEMES.includes(stored as Theme) ? (stored as Theme) : "device";
  } catch {
    return "device";
  }
}

export function applyTheme(theme: Theme): void {
  const root = document.documentElement;
  if (theme === "device") delete root.dataset.theme;
  else root.dataset.theme = theme;
}

/** Applies the theme and keeps it in this browser; false when the browser refuses to keep it. */
export function saveTheme(theme: Theme): boolean {
  applyTheme(theme);
  try {
    if (theme === "device") localStorage.removeItem(THEME_STORE);
    else localStorage.setItem(THEME_STORE, theme);
    return true;
  } catch {
    return false;
  }
}
