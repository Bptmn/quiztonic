// The few screens that have an address, so the browser's Back button and links work. The server
// serves the page on each of these paths (api/webapp.py, PAGE_PATHS).
import { useMemo, useSyncExternalStore } from "react";

export type Route =
  | { name: "setup" }
  | { name: "play" }
  | { name: "results" }
  | { name: "library" }
  | { name: "settings" }
  | { name: "help" }
  | { name: "stored"; id: string };

const BASE = "/app";

export function parse(pathname: string): Route {
  const path = pathname.replace(/\/+$/, "");
  if (path === `${BASE}/play`) return { name: "play" };
  if (path === `${BASE}/results`) return { name: "results" };
  if (path === `${BASE}/quizzes`) return { name: "library" };
  if (path === `${BASE}/settings`) return { name: "settings" };
  if (path === `${BASE}/help`) return { name: "help" };
  const stored = path.match(/^\/app\/quizzes\/([^/]+)$/);
  if (stored?.[1]) return { name: "stored", id: decodeURIComponent(stored[1]) };
  return { name: "setup" };
}

export function href(route: Route): string {
  switch (route.name) {
    case "setup":
      return BASE;
    case "play":
      return `${BASE}/play`;
    case "results":
      return `${BASE}/results`;
    case "library":
      return `${BASE}/quizzes`;
    case "settings":
      return `${BASE}/settings`;
    case "help":
      return `${BASE}/help`;
    case "stored":
      return `${BASE}/quizzes/${encodeURIComponent(route.id)}`;
  }
}

const listeners = new Set<() => void>();

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  window.addEventListener("popstate", listener);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("popstate", listener);
  };
}

function snapshot(): string {
  return window.location.pathname;
}

export function navigate(route: Route, options: { replace?: boolean } = {}): void {
  const target = href(route);
  if (target !== window.location.pathname) {
    if (options.replace) window.history.replaceState(null, "", target);
    else window.history.pushState(null, "", target);
  }
  listeners.forEach((listener) => listener());
}

export function useRoute(): Route {
  const pathname = useSyncExternalStore(subscribe, snapshot);
  return useMemo(() => parse(pathname), [pathname]);
}
