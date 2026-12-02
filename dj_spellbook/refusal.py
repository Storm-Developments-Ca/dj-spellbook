# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The one error a wrong document gets."""


class SpellbookRefusal(ValueError):  # noqa: N818 (CONTEXT.md's word is Refusal)
    """A refused document: the line, the column and the reason.

    `column` is None when the engine names no column: it gives one for syntax only.
    """

    def __init__(self, line: int, column: int | None, reason: str) -> None:
        self.line, self.column, self.reason = line, column, reason
        where = f"line {line}" if column is None else f"line {line}, column {column}"
        super().__init__(f"{where}: {reason}")
