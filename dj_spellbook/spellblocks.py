# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The built-in SpellBlocks: `alert`, `card` and `accordion`.

Their class names are stable: `static/dj_spellbook/spellbook.css` styles them, and so may a user's own CSS.
"""

from typing import Any

from dj_spellbook.block import BasicSpellBlock
from dj_spellbook.registry import SpellBlockRegistry

ALERT_TYPES = ("info", "warning", "success", "danger")


@SpellBlockRegistry.register()
class AlertBlock(BasicSpellBlock):
    """A callout: `spell-callout spell-callout--<type>`, no icon."""

    name = "alert"
    template = "dj_spellbook/alert.html"
    arguments = ("type",)

    def vet(self) -> None:
        if self.kwargs.get("type", "info") not in ALERT_TYPES:
            allowed = ", ".join(ALERT_TYPES)
            raise ValueError(f"type `{self.kwargs['type']}` is not one of {allowed}")

    def get_context(self) -> dict[str, Any]:
        return {**super().get_context(), "type": self.kwargs.get("type", "info")}


@SpellBlockRegistry.register()
class CardBlock(BasicSpellBlock):
    """A card, with a `title` header and a `footer` when given."""

    name = "card"
    template = "dj_spellbook/card.html"
    arguments = ("title", "footer")


@SpellBlockRegistry.register()
class AccordionBlock(BasicSpellBlock):
    """A `<details>` under a `title`; the bare flag `open` starts it open."""

    name = "accordion"
    template = "dj_spellbook/accordion.html"
    arguments = ("title", "open")

    def vet(self) -> None:
        if self.kwargs.get("open", "open") != "open":
            raise ValueError("`open` is a flag: write it bare, or leave it out")
