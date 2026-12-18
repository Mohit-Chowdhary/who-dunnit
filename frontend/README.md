# Frontend

The website players see. React and TypeScript, built with Vite. The commands are in `state.md`.

```
src/
  client/   current state and sending actions
  editor/   the code editor, live cursors and autosave
  ui/       pages, panels and themes
e2e/        tests that play in several real browsers against the real server
            quick_server.py is that server, but the host may pick very short timers and the PM jokes more
```

- **Import rule:** other folders may only import from a module's `index.ts`. Files starting with `_` are private, and the check command enforces this.
- **Message types** in `client/_contract.ts` are generated from `contract/openapi.json`. Never edit them by hand.
- **Looks:** follow `docs/11-design-spec.md`. No emojis. Use SVG icons or words.
- In development, Vite passes requests on to the game server, so both must be running.
