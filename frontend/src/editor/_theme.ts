import { HighlightStyle, syntaxHighlighting } from "@codemirror/language";
import { EditorView } from "@codemirror/view";
import { tags } from "@lezer/highlight";

/** The editor is always dark, whatever the theme around it. Colours are in docs/11-design-spec.md. */
const looks = EditorView.theme(
  {
    "&": {
      backgroundColor: "#000000",
      color: "#FFFFFF",
      height: "100%",
      fontSize: "17px",
    },
    ".cm-scroller": {
      fontFamily: '"Comic Sans MS", "Comic Neue", cursive',
      lineHeight: "1.5",
      // Comic Sans has narrow spaces, which hides Python's indentation
      wordSpacing: "0.25em",
    },
    ".cm-content": { caretColor: "#FFFFFF", padding: "8px 0" },
    ".cm-cursor, .cm-dropCursor": { borderLeft: "2px solid #FFFFFF" },
    ".cm-activeLine": { backgroundColor: "#222222" },
    ".cm-activeLineGutter": { backgroundColor: "#222222", color: "#FFFFFF" },
    ".cm-gutters": { backgroundColor: "#000000", color: "#9AA0A6", border: "none" },
    ".cm-lineNumbers .cm-gutterElement": { padding: "0 12px 0 8px" },
    "&.cm-focused": { outline: "none" },
    "&.cm-focused .cm-selectionBackground, .cm-selectionBackground, ::selection": {
      backgroundColor: "#5454FF !important",
    },
  },
  { dark: true },
);

const colours = HighlightStyle.define([
  {
    tag: [
      tags.keyword,
      tags.controlKeyword,
      tags.definitionKeyword,
      tags.operatorKeyword,
      tags.bool,
      tags.null,
    ],
    color: "#FF8AD8",
  },
  {
    tag: [tags.function(tags.variableName), tags.function(tags.definition(tags.variableName))],
    color: "#5CD6FF",
  },
  { tag: tags.definition(tags.function(tags.variableName)), color: "#5CD6FF" },
  { tag: tags.number, color: "#FF9F1C" },
  { tag: [tags.string, tags.special(tags.string)], color: "#54FC81" },
  { tag: tags.comment, color: "#9AA0A6", fontStyle: "italic" },
]);

export const theme = [looks, syntaxHighlighting(colours)];
