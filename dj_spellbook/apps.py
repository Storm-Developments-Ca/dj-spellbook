# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""dj-spellbook as a Django app: finds every installed app's `spellblocks.py`."""

from django.apps import AppConfig
from django.utils.module_loading import autodiscover_modules


class SpellbookConfig(AppConfig):  # type: ignore[misc]
    name = "dj_spellbook"

    def ready(self) -> None:
        # Re-raises when the app has a `spellblocks.py` that fails to import.
        autodiscover_modules("spellblocks")
