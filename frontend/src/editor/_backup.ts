/**
 * The browser's own copy of code it can edit, in case the tab closes before the last edit is sent.
 *
 * Kept in localStorage, because it saves at once. IndexedDB saves later, so a refresh straight
 * after typing lost the last few letters.
 */

export interface Backup {
  /** The phase it was typed in. Only merged back in during the same phase. */
  phase: string;
  /** The whole Yjs document. */
  update: Uint8Array;
}

const PREFIX = "code/";

const key = (room: string, task: string) => `${PREFIX}${room}/${task}`;

export function readBackup(room: string, task: string): Backup | null {
  try {
    const saved = localStorage.getItem(key(room, task));
    if (!saved) return null;
    const { phase, update } = JSON.parse(saved) as { phase: string; update: string };
    return { phase, update: Uint8Array.from(atob(update), (c) => c.charCodeAt(0)) };
  } catch {
    return null; // Missing or damaged, so there's nothing to add
  }
}

export function writeBackup(room: string, task: string, { phase, update }: Backup): void {
  let text = "";
  for (const byte of update) text += String.fromCharCode(byte);
  try {
    localStorage.setItem(key(room, task), JSON.stringify({ phase, update: btoa(text) }));
  } catch {
    // Full or turned off. The server still gets every edit it can
  }
}

/** Forget every copy, such as when the match ends. */
export function clearBackups(): void {
  try {
    for (const name of Object.keys(localStorage)) {
      if (name.startsWith(PREFIX)) localStorage.removeItem(name);
    }
  } catch {
    // Nothing to clear
  }
}
