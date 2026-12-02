# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The base class every SpellBlock extends."""

from collections.abc import Callable
from typing import Any

from django.template.loader import render_to_string


def _unbuilt() -> str:
    raise RuntimeError("process_content() needs a block built by spellbook_render")


class BasicSpellBlock:
    """One SpellBlock: `name` is typed between the tildes, `template` renders it.

    `arguments` names the arguments the block accepts; empty accepts any.
    `content` is the body exactly as written, or None for a self-closing block.
    """

    name: str = ""
    template: str = ""
    arguments: tuple[str, ...] = ()

    def __init__(self, content: str | None = None, **kwargs: str) -> None:
        self.content = content
        self.kwargs = kwargs
        self._render_body: Callable[[], str] = _unbuilt  # the renderer hands over the parsed body

    def vet(self) -> None:
        """Refuse a bad argument value by raising ValueError. It touches no template."""

    def get_context(self) -> dict[str, Any]:
        return {"content": self.process_content(), **self.kwargs}

    def process_content(self) -> str:
        """The body rendered to HTML, self-closing blocks inside included."""
        return "" if self.content is None else self._render_body()  # a SafeString: prints as is

    def render(self) -> str:
        html: str = render_to_string(self.template, self.get_context())
        return html
