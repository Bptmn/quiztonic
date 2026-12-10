import { useId, useRef, type ReactNode } from "react";
import type { SetupState } from "../lib/setup";

// The quiz's shape: how many questions, how hard, several right answers, which language. On the
// New quiz page for one quiz, and in Settings for the choices it opens with (lib/defaults.ts).
export type QuizShape = Pick<SetupState, "count" | "countOther" | "difficulty" | "multiple" | "language">;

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

export function QuizOptions({ state, onChange }: { state: QuizShape; onChange: (patch: Partial<QuizShape>) => void }) {
  const countOther = useRef<HTMLInputElement>(null);
  const ids = useId();
  return (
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
  );
}
