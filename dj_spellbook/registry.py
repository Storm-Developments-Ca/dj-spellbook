# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Which block class answers to which name."""

from collections.abc import Callable
from typing import ClassVar

from django.core.exceptions import ImproperlyConfigured

from dj_spellbook.block import BasicSpellBlock

type BlockClass = type[BasicSpellBlock]


class SpellBlockRegistry:
    _registry: ClassVar[dict[str, BlockClass]] = {}

    @classmethod
    def register(cls) -> Callable[[BlockClass], BlockClass]:
        """Decorator: `@SpellBlockRegistry.register()` on a `BasicSpellBlock` subclass."""

        def decorator(block: BlockClass) -> BlockClass:
            if not (isinstance(block, type) and issubclass(block, BasicSpellBlock)):
                raise ImproperlyConfigured(f"{block!r} does not extend BasicSpellBlock.")
            if not block.name or not block.template:
                raise ImproperlyConfigured(f"{block.__name__} needs both a `name` and a `template`.")
            if block.name in cls._registry:
                taken = cls._registry[block.name].__qualname__
                raise ImproperlyConfigured(f"SpellBlock name {block.name!r} is taken by {taken}.")
            cls._registry[block.name] = block
            return block

        return decorator

    @classmethod
    def blocks(cls) -> dict[str, BlockClass]:
        """Every registered block by name, as a copy."""
        return dict(cls._registry)
