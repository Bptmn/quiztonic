// The client key. start.sh opens /demo#key=…: the fragment never reaches the server. That key is
// kept for this tab only (a reload keeps it, closing the tab forgets it) and leaves the address
// bar at once; with it the page is the app as a user sees it, with no key box at all. Otherwise
// the key is typed once and may be remembered in this browser.
const KEY_STORE = "quiztonic.apiKey";
const SESSION_KEY_STORE = "quiztonic.sessionKey";

export interface InitialKey {
  key: string;
  /** The key came from start.sh: a 401 means that server stopped. */
  fromSession: boolean;
  remembered: boolean;
}

export function readInitialKey(): InitialKey {
  const linked = new URLSearchParams(window.location.hash.slice(1)).get("key");
  if (linked) window.history.replaceState(window.history.state, "", window.location.pathname + window.location.search);
  let sessionKey = linked;
  try {
    if (linked) sessionStorage.setItem(SESSION_KEY_STORE, linked);
    sessionKey = linked || sessionStorage.getItem(SESSION_KEY_STORE);
  } catch {
    // storage unavailable: the linked key still serves this page
  }
  if (sessionKey) return { key: sessionKey, fromSession: true, remembered: false };
  try {
    const stored = localStorage.getItem(KEY_STORE);
    if (stored) return { key: stored, fromSession: false, remembered: true };
  } catch {
    // storage unavailable: nothing to restore
  }
  return { key: "", fromSession: false, remembered: false };
}

export function rememberKey(key: string, remember: boolean): void {
  try {
    if (remember) localStorage.setItem(KEY_STORE, key);
    else localStorage.removeItem(KEY_STORE);
  } catch {
    // storage unavailable
  }
}
