import type { MatchState } from "../client";

type Company = MatchState["company"];

export const COMPANY_NAMES: Record<Company, string> = {
  geronimos: "Geronimos",
  mvideo: "mvideo",
  blaute: "blaute",
};

/** The company's logo and name. Both take the same space for every company. */
export function Logo({ company }: { company: Company }) {
  return (
    <div className="company">
      <svg className="logo" viewBox="0 0 24 24" aria-hidden="true" shapeRendering="crispEdges">
        {DRAWINGS[company]}
      </svg>
      <span className="company-name">{COMPANY_NAMES[company]}</span>
    </div>
  );
}

const DRAWINGS: Record<Company, React.ReactNode> = {
  // A pizza slice
  geronimos: (
    <>
      <path fill="#006491" d="M0 0h24v24H0z" />
      <path
        fill="#fff"
        d="M3 4h18v4h-1v2h-1v2h-1v2h-1v2h-1v2h-1v2h-1v2h-4v-2H9v-2H8v-2H7v-2H6v-2H5v-2H4V8H3z"
      />
      <path fill="#e31837" d="M3 4h18v3H3zM7 9h3v3H7zm7 0h3v3h-3zm-3 5h3v3h-3z" />
    </>
  ),
  // A chip
  mvideo: (
    <>
      <path fill="#000" d="M0 0h24v24H0z" />
      <path
        fill="#76b900"
        d="M6 2h2v4H6zm5 0h2v4h-2zm5 0h2v4h-2zM6 18h2v4H6zm5 0h2v4h-2zm5 0h2v4h-2zM2 6h4v2H2zm0 5h4v2H2zm0 5h4v2H2zm16-10h4v2h-4zm0 5h4v2h-4zm0 5h4v2h-4zM6 6h12v12H6z"
      />
      <path fill="#000" d="M9 9h6v6H9z" />
    </>
  ),
  // A white flower
  blaute: (
    <>
      <path fill="#c15f3c" d="M0 0h24v24H0z" />
      <path
        fill="#fff"
        d="M9 2h6v7h7v6h-7v7H9v-7H2V9h7zM4 4h4v4H4zm12 0h4v4h-4zM4 16h4v4H4zm12 0h4v4h-4z"
      />
      <path fill="#c15f3c" d="M10 10h4v4h-4z" />
    </>
  ),
};
