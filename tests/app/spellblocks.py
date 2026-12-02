# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Blocks found by discovery alone: no setting or test imports this file."""

from typing import Any, ClassVar

from dj_spellbook import BasicSpellBlock, SpellBlockRegistry


@SpellBlockRegistry.register()
class StepsBlock(BasicSpellBlock):
    """The published post's block, its website helper reduced to `- ` lines."""

    name = "steps"
    arguments = ("here", "how")
    template = "app/steps.html"

    def get_context(self) -> dict[str, Any]:
        here = self.kwargs.get("here", "").strip()
        items = [line[2:].strip() for line in (self.content or "").splitlines() if line.startswith("- ")]
        steps = [{"n": f"{n:02d}", "text": text, "here": here == str(n)} for n, text in enumerate(items, 1)]
        return {"steps": steps, "how": self.kwargs.get("how", "").lower() in ("yes", "true")}


@SpellBlockRegistry.register()
class TileBlock(BasicSpellBlock):
    name = "tile"
    template = "app/tile.html"


@SpellBlockRegistry.register()
class ProbeBlock(BasicSpellBlock):
    """Keeps every instance it renders, so a test can read `content` and `kwargs`."""

    name = "probe"
    template = "app/probe.html"
    seen: ClassVar[list["ProbeBlock"]] = []

    def get_context(self) -> dict[str, Any]:
        ProbeBlock.seen.append(self)
        return super().get_context()


@SpellBlockRegistry.register()
class VetoBlock(BasicSpellBlock):
    """Refuses every value it is given."""

    name = "veto"
    template = "app/probe.html"

    def vet(self) -> None:
        raise ValueError("bad")
