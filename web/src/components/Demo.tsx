import { useEffect, useRef } from "react";

// The public demo instance (docs/deployment.md, "A demo instance"): open to anyone, read-only,
// its quizzes reset every night, each visitor's scores kept in their own browser (C-new). The
// server refuses generation (403 demo_read_only); the dialog says why before the visitor tries.
// Deleting is not offered at all.

export const INSTALL_URL = "https://github.com/Bptmn/quiztonic/blob/main/docs/deployment.md";

export function DemoBanner() {
  return (
    <aside className="demo-banner" aria-label="About this demo">
      <p>
        <strong>Public demo.</strong> Browse and retake real quizzes that QuizTonic made from Wikipedia articles. Your scores stay in this browser, and the quizzes reset every night.{" "}
        <a href={INSTALL_URL}>Install it yourself</a> to make quizzes from your own documents.
      </p>
    </aside>
  );
}

export type DemoAction = "generate";

const TEXT: Record<DemoAction, { title: string; body: string }> = {
  generate: {
    title: "The demo does not make new quizzes",
    body: "Making a quiz calls AI models, which costs money, so this public demo only shows quizzes already made. Install QuizTonic with your own OpenRouter key to make quizzes from your documents: about $0.02 for 10 questions.",
  },
};

export function DemoDialog({ action, onClose }: { action: DemoAction; onClose: () => void }) {
  const close = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    close.current?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  const text = TEXT[action];
  return (
    <div className="demo-backdrop" onClick={onClose}>
      <div className="demo-dialog sheet" role="dialog" aria-modal="true" aria-labelledby="demo-dialog-title" onClick={(event) => event.stopPropagation()}>
        <h2 id="demo-dialog-title">{text.title}</h2>
        <p>{text.body}</p>
        <div className="demo-dialog-actions">
          <a className="btn btn-primary" href={INSTALL_URL}>
            Install it yourself
          </a>
          <button ref={close} type="button" className="btn" onClick={onClose}>
            Back to the demo
          </button>
        </div>
      </div>
    </div>
  );
}
