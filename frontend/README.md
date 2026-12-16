# Frontend

Built in ticket 03, which needs the images in `docs/ui-references/` first. Planned structure:

```
src/
  client/   current state and sending actions
  editor/   code editor, live cursors and autosave
  ui/       pages, panels and themes
```

**Import rule:** other folders may only import from a module's `index.ts`. Ticket 03 adds a check for this.

No emojis. Use SVG icons or words.
