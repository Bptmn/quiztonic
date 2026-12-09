/** A row of buttons of which at most one is pressed; `allowNone` lets a click unpress it. */
export function Segmented<T extends string>({
  choices,
  value,
  onChange,
  allowNone = false,
  disabled = false,
  label,
}: {
  choices: [T, string][];
  value: T | null;
  onChange: (value: T | null) => void;
  allowNone?: boolean;
  disabled?: boolean;
  label: string;
}) {
  return (
    <span className="seg" role="group" aria-label={label}>
      {choices.map(([choice, text]) => (
        <button
          key={choice}
          type="button"
          aria-pressed={choice === value}
          disabled={disabled}
          onClick={() => onChange(allowNone && choice === value ? null : choice)}
        >
          {text}
        </button>
      ))}
    </span>
  );
}

export function TagButtons({
  choices,
  selected,
  onToggle,
  disabled = false,
  label,
}: {
  choices: [string, string][];
  selected: string[];
  onToggle: (value: string, on: boolean) => void;
  disabled?: boolean;
  label: string;
}) {
  return (
    <div className="tags" role="group" aria-label={label}>
      {choices.map(([value, text]) => {
        const on = selected.includes(value);
        return (
          <button key={value} type="button" className="tag" aria-pressed={on} disabled={disabled} onClick={() => onToggle(value, !on)}>
            {text}
          </button>
        );
      })}
    </div>
  );
}
