# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Checks only an installed upload can pass: `make dist` runs them, `make test` never finds them."""

import sysconfig
from importlib import metadata
from pathlib import Path

from django.test import SimpleTestCase

import dj_spellbook

README = (Path(__file__).parent.parent / "README.md").read_text()


class InstalledTests(SimpleTestCase):
    def test_the_package_is_the_installed_one(self) -> None:
        # Imported from the repo, every other test proves nothing about the upload.
        installed = Path(sysconfig.get_paths()["purelib"]).resolve()
        self.assertTrue(Path(dj_spellbook.__file__).resolve().is_relative_to(installed))

    def test_the_description_is_the_readme(self) -> None:
        # Whole, not by title: CONTEXT.md opens with the same heading.
        self.assertEqual(metadata.metadata("dj-spellbook").json["description"], README)

    def test_the_installed_files_include_the_licence_and_py_typed(self) -> None:
        files = {path.as_posix() for path in metadata.files("dj-spellbook") or []}
        self.assertIn("dj_spellbook/py.typed", files)
        self.assertTrue(any(path.endswith(".dist-info/licenses/LICENSE") for path in files), files)
