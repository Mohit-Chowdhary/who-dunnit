import { useEffect, useState, type ComponentProps, type ReactNode } from "react";

/** A box with a title bar. */
export function Window({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="window" aria-label={title}>
      <header>
        <h2>{title}</h2>
      </header>
      <div className="inside">{children}</div>
    </section>
  );
}

/** Use `main` for the one main action on a screen. */
export function Button({ main, ...rest }: ComponentProps<"button"> & { main?: boolean }) {
  return <button type="button" className={main ? "main" : undefined} {...rest} />;
}

/** Copies text, and says whether that worked. */
export function CopyButton({ text }: { text: string }) {
  const [result, setResult] = useState<"Copied" | "Couldn't copy" | null>(null);

  useEffect(() => {
    if (!result) return;
    const timer = setTimeout(() => setResult(null), 2000);
    return () => clearTimeout(timer);
  }, [result]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setResult("Copied");
    } catch {
      setResult("Couldn't copy");
    }
  }

  return (
    <Button onClick={() => void copy()} aria-live="polite">
      {result ?? "Copy"}
    </Button>
  );
}

/** Something went wrong. Goes beside whatever caused it. */
export function Problem({ id, children }: { id?: string; children: ReactNode }) {
  return (
    <p className="problem" role="alert" id={id}>
      <svg viewBox="0 0 16 16" aria-hidden="true" shapeRendering="crispEdges">
        <path d="M7 1h2v2h1v3h1v3h1v3h1v3H3v-3h1V9h1V6h1V3h1z" />
        <path fill="#fff" d="M7 5h2v5H7zm0 6h2v2H7z" />
      </svg>
      <span>{children}</span>
    </p>
  );
}
