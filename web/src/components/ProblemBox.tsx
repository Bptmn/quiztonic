import { useEffect, useRef } from "react";

export interface ProblemInfo {
  title: string;
  detail?: string | null;
  code?: string | null;
}

/** An error, said plainly: what happened and what to do. */
export function ProblemBox({ problem, focus = false }: { problem: ProblemInfo; focus?: boolean }) {
  const ref = useRef<HTMLElement>(null);
  useEffect(() => {
    if (focus) ref.current?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [focus, problem]);
  return (
    <section ref={ref} className="problem" role="alert">
      <h2>{problem.title}</h2>
      {problem.detail ? <p>{problem.detail}</p> : null}
      {problem.code ? <span className="problem-code">code {problem.code}</span> : null}
    </section>
  );
}
