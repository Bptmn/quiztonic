import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

afterEach(() => {
  cleanup();
  localStorage.clear();
  sessionStorage.clear();
  document.body.removeAttribute("data-review-mode");
  document.documentElement.removeAttribute("data-theme");
  window.history.replaceState(null, "", "/app");
});
