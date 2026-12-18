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

/** imwong's face, from docs/ui-references/icons/imwong.png. */
export function ImwongIcon({ winks }: { winks: boolean }) {
  return (
    <svg {...shared} viewBox="0 0 48 48" className={`imwong-icon${winks ? " winks" : ""}`}>
      <path d="M12 0h2v7h-2zm6 0h3v7h-3zm9 0h3v7h-3zm7 0h2v7h-2zM12 41h2v7h-2zm6 0h3v7h-3zm9 0h3v7h-3zm7 0h2v7h-2z" />
      <path d="M9 7h30v2H9zm0 32h30v2H9zM7 9h2v30H7zm32 0h2v30h-2z" />
      <path d="M0 13h7v2H0zm0 5h7v3H0zm0 9h7v3H0zm0 7h7v2H0zm41-21h7v2h-7zm0 5h7v3h-7zm0 9h7v3h-7zm0 7h7v2h-7z" />
      <path d="M14 15h2v2h-2zm18 0h2v2h-2zm-9 0h2v3h-2z" />
      <path className="face" d={`${FACE}${LEFT_EYE}M27 23h3v3h-3z`} />
      <path className="wink" d={`${FACE}${LEFT_EYE}M26 25h6v1h-6z`} />
    </svg>
  );
}

// Drawn with holes for the eyes and mouth
const FACE = "M16 18h16v3h2v10h-2v2H16v-2h-2V21h2zM21 27v3h6v-3z";
const LEFT_EYE = "M18 23h3v3h-3z";

export function RunIcon() {
  return (
    <svg {...shared}>
      <path d="M4 2h2v1h2v1h2v1h2v1h2v4h-2v1h-2v1H8v1H6v1H4z" />
    </svg>
  );
}
