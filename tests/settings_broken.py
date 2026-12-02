# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""An app whose `spellblocks.py` fails to import: Django's startup must fail with it."""

from tests.settings import *  # noqa: F403

INSTALLED_APPS = ["dj_spellbook", "tests.broken"]
