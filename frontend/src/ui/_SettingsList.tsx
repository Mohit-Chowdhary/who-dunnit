import { useEffect, useRef, useState, type CSSProperties } from "react";
import type { Company, Settings, TimerRanges } from "../client";
import { length } from "./_time";

const COMPANIES: Record<Company, string> = {
  random: "Random",
  geronimos: "Geronimos",
  mvideo: "mvideo",
  blaute: "blaute",
};

const TIMERS: [Exclude<keyof Settings, "company">, string, keyof TimerRanges][] = [
  ["round_1", "Round 1", "round"],
  ["standup_1", "Standup 1", "standup"],
  ["round_2", "Round 2", "round"],
  ["standup_2", "Standup 2", "standup"],
  ["round_3", "Round 3", "round"],
  ["final_standup", "Final standup", "standup"],
  ["repair", "Repair", "repair"],
];

const STEP = 5; // Seconds

interface Props {
  settings: Settings;
  ranges: TimerRanges;
  /** Leave out for players who can only look. */
  onChange?: (changes: Partial<Settings>) => void;
}

export function SettingsList({ settings, ranges, onChange }: Props) {
  if (!onChange) {
    return (
      <dl className="settings">
        <dt>Company</dt>
        <dd>{COMPANIES[settings.company]}</dd>
        {TIMERS.map(([key, name]) => [
          <dt key={key}>{name}</dt>,
          <dd key={`${key}-value`}>{length(settings[key])}</dd>,
        ])}
      </dl>
    );
  }
  return (
    <div className="settings can-edit">
      <label htmlFor="company">Company</label>
      <select
        id="company"
        value={settings.company}
        onChange={(event) => onChange({ company: event.target.value as Company })}
      >
        {Object.entries(COMPANIES).map(([value, name]) => (
          <option key={value} value={value}>
            {name}
          </option>
        ))}
      </select>
      {TIMERS.map(([key, name, range]) => (
        <Slider
          key={key}
          id={key}
          name={name}
          value={settings[key]}
          range={ranges[range]}
          onChange={(seconds) => onChange({ [key]: seconds })}
        />
      ))}
    </div>
  );
}

interface SliderProps {
  id: string;
  name: string;
  value: number;
  range: { low: number; high: number };
  onChange: (seconds: number) => void;
}

/** A timer's slider. The time follows your hand, and is only saved when you let go. */
function Slider({ id, name, value, range, onChange }: SliderProps) {
  const slider = useRef<HTMLInputElement>(null);
  const [dragged, setDragged] = useState<number | null>(null);
  const seconds = dragged ?? value;

  // React's onChange fires all the way through a drag. The browser's own event waits for the end.
  useEffect(() => {
    const element = slider.current;
    if (!element) return;
    const letGo = () => {
      onChange(Number(element.value));
      setDragged(null);
    };
    element.addEventListener("change", letGo);
    return () => element.removeEventListener("change", letGo);
  }, [onChange]);

  const filled = ((seconds - range.low) / (range.high - range.low)) * 100;
  return (
    <>
      <label htmlFor={id}>{name}</label>
      <input
        id={id}
        ref={slider}
        type="range"
        min={range.low}
        max={range.high}
        step={STEP}
        value={seconds}
        aria-valuetext={length(seconds)}
        style={{ "--filled": `${filled}%` } as CSSProperties}
        onChange={(event) => setDragged(Number(event.target.value))}
      />
      <output htmlFor={id}>{length(seconds)}</output>
    </>
  );
}
