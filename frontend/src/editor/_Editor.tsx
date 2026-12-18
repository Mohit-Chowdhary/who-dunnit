import { indentWithTab } from "@codemirror/commands";
import { python } from "@codemirror/lang-python";
import { indentUnit } from "@codemirror/language";
import {
  Compartment,
  EditorState,
  RangeSetBuilder,
  StateEffect,
  type Extension,
} from "@codemirror/state";
import {
  Decoration,
  EditorView,
  keymap,
  ViewPlugin,
  WidgetType,
  type DecorationSet,
  type ViewUpdate,
} from "@codemirror/view";
import { basicSetup } from "codemirror";
import { useEffect, useLayoutEffect, useRef, useSyncExternalStore } from "react";
import { yCollab } from "y-codemirror.next";
import * as Y from "yjs";
import { TEXT, type Codes, type RemoteCursor, type SaveStatus } from "./_codes";
import { theme } from "./_theme";

/** How another player appears in an opened task. */
export interface Person {
  name: string;
  colour: string;
}

const refresh = StateEffect.define<null>();

/** Shows a task's code. Others' cursors appear in opened tasks. */
export function Editor({
  codes,
  task,
  editable,
  shared,
  people,
  label,
}: {
  codes: Codes;
  task: string;
  /** False once time is up, or if you can only watch. */
  editable: boolean;
  /** An opened task, so cursors are shared. */
  shared: boolean;
  people: ReadonlyMap<string, Person>;
  /** Read by screen readers. */
  label: string;
}) {
  const box = useRef<HTMLDivElement>(null);
  const view = useRef<EditorView | null>(null);
  const doc = useSyncExternalStore(codes.subscribe, () => codes.doc(task));
  const latest = useRef({ people, codes, task, shared, editable });
  useLayoutEffect(() => {
    latest.current = { people, codes, task, shared, editable };
  });

  useEffect(() => {
    if (!box.current || !doc) return;
    const text = doc.getText(TEXT);
    const editor = new EditorView({
      parent: box.current,
      state: EditorState.create({
        doc: text.toString(),
        extensions: [
          basicSetup,
          python(),
          indentUnit.of("    "),
          // Escape and then Tab still leaves the editor, for people using only a keyboard
          keymap.of([indentWithTab]),
          theme,
          yCollab(text, null, { undoManager: new Y.UndoManager(text) }),
          EditorView.contentAttributes.of({
            "aria-label": `${label}. Press Escape and then Tab to leave.`,
          }),
          others(() => latest.current),
          EditorView.updateListener.of((update) => {
            const now = latest.current;
            if (now.shared && now.editable && update.selectionSet) {
              const { anchor, head } = update.state.selection.main;
              now.codes.moveCursor(now.task, anchor, head);
            }
          }),
          lockable(editable),
        ],
      }),
    });
    view.current = editor;
    return () => {
      editor.destroy();
      view.current = null;
    };
    // The editor is rebuilt only for a new document. Other changes are passed in below
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [doc]);

  // Lock or unlock without losing the cursor or undo history
  useEffect(() => {
    view.current?.dispatch({ effects: lock.reconfigure(locked(editable)) });
  }, [editable, doc]);

  // Redraw others' cursors whenever they move. Later, because this can happen mid-update
  useEffect(() => {
    let frame = 0;
    const stop = codes.subscribe(() => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => view.current?.dispatch({ effects: refresh.of(null) }));
    });
    return () => {
      stop();
      cancelAnimationFrame(frame);
    };
  }, [codes]);

  return <div className="editor" ref={box} />;
}

const lock = new Compartment();
const locked = (editable: boolean): Extension => [
  EditorState.readOnly.of(!editable),
  EditorView.editable.of(editable),
];
const lockable = (editable: boolean) => lock.of(locked(editable));

/** Saving, Saved or Locked, for the editor's title bar. */
export function useSaveStatus(codes: Codes, task: string): SaveStatus {
  const saved = useSyncExternalStore(codes.subscribe, () => JSON.stringify(codes.status(task)));
  return JSON.parse(saved) as SaveStatus;
}

/** Code nobody can change, such as at a standup. Coloured like the editor. */
export function CodeView({ code, label }: { code: string; label: string }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!box.current) return;
    const editor = new EditorView({
      parent: box.current,
      state: EditorState.create({
        doc: code,
        extensions: [
          basicSetup,
          python(),
          theme,
          EditorState.readOnly.of(true),
          EditorView.contentAttributes.of({ "aria-label": label }),
        ],
      }),
    });
    return () => editor.destroy();
  }, [code, label]);
  return <div className="editor read-only" ref={box} />;
}

/** Other players' cursors and selections, each with their name. */
function others(
  now: () => { codes: Codes; task: string; people: ReadonlyMap<string, Person> },
): Extension {
  return ViewPlugin.fromClass(
    class {
      decorations: DecorationSet;
      constructor(view: EditorView) {
        this.decorations = draw(view, now());
      }
      update(update: ViewUpdate) {
        this.decorations = draw(update.view, now());
      }
    },
    { decorations: (plugin) => plugin.decorations },
  );
}

function draw(
  view: EditorView,
  { codes, task, people }: { codes: Codes; task: string; people: ReadonlyMap<string, Person> },
): DecorationSet {
  const length = view.state.doc.length;
  const marks: { from: number; to: number; decoration: Decoration }[] = [];
  for (const cursor of codes.cursors(task)) {
    const person = people.get(cursor.player);
    if (!person) continue;
    const { from, to, head } = place(cursor, length);
    if (from < to) {
      marks.push({
        from,
        to,
        decoration: Decoration.mark({
          class: "remote-selection",
          attributes: { style: `background-color: ${person.colour}55` },
        }),
      });
    }
    marks.push({
      from: head,
      to: head,
      decoration: Decoration.widget({ widget: new Caret(person), side: 1 }),
    });
  }
  marks.sort((a, b) => a.from - b.from || a.to - b.to);
  const builder = new RangeSetBuilder<Decoration>();
  for (const { from, to, decoration } of marks) builder.add(from, to, decoration);
  return builder.finish();
}

function place(cursor: RemoteCursor, length: number) {
  const anchor = Math.min(cursor.anchor, length);
  const head = Math.min(cursor.head, length);
  return { from: Math.min(anchor, head), to: Math.max(anchor, head), head };
}

class Caret extends WidgetType {
  constructor(readonly person: Person) {
    super();
  }
  eq(other: Caret) {
    return other.person.name === this.person.name && other.person.colour === this.person.colour;
  }
  toDOM() {
    const caret = document.createElement("span");
    caret.className = "remote-caret";
    caret.style.borderColor = this.person.colour;
    const name = document.createElement("span");
    name.className = "remote-name";
    name.style.backgroundColor = this.person.colour;
    // Plain text, never HTML
    name.textContent = this.person.name;
    caret.append(name);
    return caret;
  }
  ignoreEvent() {
    return true;
  }
}
