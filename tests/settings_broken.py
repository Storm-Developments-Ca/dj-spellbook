"""An app whose `spellblocks.py` fails to import: Django's startup must fail with it."""

from tests.settings import *  # noqa: F403

INSTALLED_APPS = ["dj_spellbook", "tests.broken"]
