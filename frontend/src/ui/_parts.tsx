import type { ComponentProps, ReactNode } from "react";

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
