/** Small blocky icons. Each sits beside a word, so screen readers skip it. */

const shared = {
  viewBox: "0 0 16 16",
  "aria-hidden": true,
  shapeRendering: "crispEdges",
  className: "icon",
} as const;

export function PassedIcon() {
  return (
    <svg {...shared}>
      <path d="M13 3h2v2h-1v2h-1v2h-1v2h-1v2H9v1H7v-1H6v-2H5V9H3V7h2v1h1v2h1v1h2V9h1V7h1V5h1z" />
    </svg>
  );
}

export function FailedIcon() {
  return (
    <svg {...shared}>
      <path d="M2 2h3v1h1v1h1v1h2V4h1V3h1V2h3v3h-1v1h-1v1h-1v2h1v1h1v1h1v3h-3v-1h-1v-1H9v-1H7v1H6v1H5v1H2v-3h1v-1h1V9h1V7H4V6H3V5H2z" />
    </svg>
  );
}

export function LockIcon() {
  return (
    <svg {...shared}>
      <path d="M5 1h6v1h1v4h2v9H2V6h2V2h1zm1 2v3h4V3zm1 6v3h2V9z" />
    </svg>
  );
}

export function RunIcon() {
  return (
    <svg {...shared}>
      <path d="M4 2h2v1h2v1h2v1h2v1h2v4h-2v1h-2v1H8v1H6v1H4z" />
    </svg>
  );
}
