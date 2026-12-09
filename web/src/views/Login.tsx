import { useState, type FormEvent } from "react";
import type { ProblemInfo } from "../components/ProblemBox";
import { ProblemBox } from "../components/ProblemBox";

interface Props {
  onSignIn: (password: string) => Promise<ProblemInfo | null>;
}

/** The sign-in screen of a server with an instance password (docs/api.md#browser-sessions). */
export function Login({ onSignIn }: Props) {
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<ProblemInfo | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!password) return;
    setBusy(true);
    setProblem(null);
    const refused = await onSignIn(password);
    setBusy(false);
    if (refused) setProblem(refused);
  }

  return (
    <form className="login" onSubmit={(event) => void submit(event)}>
      <h1 className="headline">
        Sign <mark>in</mark>
      </h1>
      <p className="muted">This QuizTonic server is private. Enter its password: this browser then stays signed in for 30 days.</p>
      <label htmlFor="password" className="field-label">
        Password
      </label>
      <input
        id="password"
        className="input"
        type="password"
        autoComplete="current-password"
        autoFocus
        value={password}
        onChange={(event) => setPassword(event.target.value)}
      />
      {problem ? <ProblemBox problem={problem} focus /> : null}
      <button type="submit" className="btn btn-primary" disabled={busy || !password}>
        Sign in
      </button>
    </form>
  );
}
