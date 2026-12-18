from base64 import b64encode

from pycrdt import Doc, Text

from app.config import WebLimits
from app.errors import ErrorCode, GameError

TEXT = "code"  # Where the text lives in the Yjs document


class SharedCode:
    """One task's code, as a Yjs document that browsers can edit."""

    def __init__(self, starter: str, limits: WebLimits) -> None:
        self._limits = limits
        self._doc: Doc[Text] = Doc()
        self._doc[TEXT] = Text(starter)

    @property
    def text(self) -> str:
        return str(self._doc.get(TEXT, type=Text))

    @property
    def document(self) -> str:
        """The whole document in base64, for a browser that has nothing yet."""
        return b64encode(self._doc.get_update()).decode()

    @property
    def state(self) -> str:
        """Which edits the server has, in base64."""
        return b64encode(self._doc.get_state()).decode()

    def replace_line(self, line: int, old: str, new: str) -> str:
        """Change one line, counting from 1, and leave the rest alone. Returns the edit in base64.

        Refused if the line isn't `old` any more.
        """
        lines = self.text.split("\n")
        if not 1 <= line <= len(lines) or lines[line - 1] != old:
            raise GameError(ErrorCode.LINE_CHANGED, "That line has changed. Look at it again.")
        changed: Doc[Text] = Doc()
        changed.apply_update(self._doc.get_update())
        text = changed.get(TEXT, type=Text)
        start = len("".join(f"{before}\n" for before in lines[: line - 1]).encode())
        del text[start : start + len(old.encode())]  # Positions are counted in bytes
        text.insert(start, new)
        update = changed.get_update(self._doc.get_state())
        self.edit(update)
        return b64encode(update).decode()

    def edit(self, update: bytes) -> None:
        """Add an edit, or refuse it and change nothing.

        Edits can't be taken back out, so each one is tried on a copy first.
        """
        changed: Doc[Text] = Doc()
        changed.apply_update(self._doc.get_update())
        try:
            changed.apply_update(update)
            text = str(changed.get(TEXT, type=Text))
            size = len(text.encode())
        except Exception as error:
            raise GameError(ErrorCode.BAD_INPUT, "That edit couldn't be read.") from error
        if list(changed.keys()) != [TEXT]:
            raise GameError(ErrorCode.BAD_INPUT, "That edit couldn't be read.")
        if size > self._limits.code_size:
            limit = self._limits.code_size // 1024
            raise GameError(ErrorCode.CODE_TOO_LONG, f"Code can be at most {limit} KB.")
        if len(changed.get_update()) > self._limits.code_history:
            raise GameError(ErrorCode.CODE_TOO_LONG, "This code has been edited too much.")
        self._doc = changed
