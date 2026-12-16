/** A countdown, such as 08:12. */
export function clock(seconds: number): string {
  const left = Math.max(0, Math.ceil(seconds));
  return [Math.floor(left / 60), left % 60].map((n) => String(n).padStart(2, "0")).join(":");
}

/** A length of time, such as 2 min 30 sec. */
export function length(seconds: number): string {
  const minutes = Math.floor(seconds / 60);
  const rest = seconds % 60;
  return [minutes && `${minutes} min`, rest && `${rest} sec`].filter(Boolean).join(" ") || "0 sec";
}
