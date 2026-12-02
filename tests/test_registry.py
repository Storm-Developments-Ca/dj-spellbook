# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import subprocess
import sys
from pathlib import Path
from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from dj_spellbook import BasicSpellBlock, SpellBlockRegistry

ROOT = Path(__file__).resolve().parent.parent


def make_block(name: str, template: str = "t.html") -> type[BasicSpellBlock]:
    return type("Made", (BasicSpellBlock,), {"name": name, "template": template})


class RegistryTests(SimpleTestCase):
    def setUp(self) -> None:
        # Each test registers into a copy; the discovered blocks come back after.
        patcher = mock.patch.dict(SpellBlockRegistry._registry)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_app_spellblocks_is_discovered_and_listed(self) -> None:
        listed = SpellBlockRegistry.blocks()
        self.assertEqual(listed["steps"].__module__, "tests.app.spellblocks")

    def test_a_taken_name_is_refused_naming_it(self) -> None:
        SpellBlockRegistry.register()(make_block("twice"))
        with self.assertRaisesMessage(ImproperlyConfigured, "'twice'"):
            SpellBlockRegistry.register()(make_block("twice"))

    def test_a_class_not_extending_basic_spell_block_is_refused(self) -> None:
        stranger = type("Stranger", (), {"name": "stranger", "template": "t.html"})
        with self.assertRaisesMessage(ImproperlyConfigured, "does not extend BasicSpellBlock"):
            SpellBlockRegistry.register()(stranger)
        self.assertNotIn("stranger", SpellBlockRegistry.blocks())

    def test_a_function_is_refused_as_not_a_block(self) -> None:
        def steps() -> None: ...

        with self.assertRaisesMessage(ImproperlyConfigured, "does not extend BasicSpellBlock"):
            SpellBlockRegistry.register()(steps)  # type: ignore[arg-type]

    def test_a_block_without_a_name_is_refused(self) -> None:
        with self.assertRaisesMessage(ImproperlyConfigured, "needs both"):
            SpellBlockRegistry.register()(make_block(""))

    def test_a_block_without_a_template_is_refused(self) -> None:
        with self.assertRaisesMessage(ImproperlyConfigured, "needs both"):
            SpellBlockRegistry.register()(make_block("bare", template=""))

    def test_the_listing_is_a_copy(self) -> None:
        SpellBlockRegistry.blocks()["sneaked"] = make_block("sneaked")
        self.assertNotIn("sneaked", SpellBlockRegistry.blocks())

    def test_register_returns_the_class_itself(self) -> None:
        block = make_block("same")
        self.assertIs(SpellBlockRegistry.register()(block), block)


class BlockTests(SimpleTestCase):
    def test_the_constructor_keeps_content_and_kwargs(self) -> None:
        block = BasicSpellBlock("- one", here="3")
        self.assertEqual((block.content, block.kwargs), ("- one", {"here": "3"}))

    def test_a_body_renders_only_through_the_renderer(self) -> None:
        self.assertEqual(BasicSpellBlock().process_content(), "")
        with self.assertRaisesRegex(RuntimeError, "spellbook_render"):
            BasicSpellBlock("- one").process_content()


class StartupTests(SimpleTestCase):
    def test_a_spellblocks_that_fails_to_import_fails_startup(self) -> None:
        run = subprocess.run(
            [sys.executable, "-c", "import django; django.setup()"],
            cwd=ROOT,
            env={"DJANGO_SETTINGS_MODULE": "tests.settings_broken", "PATH": ""},
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("dj_spellbook_no_such_module", run.stderr)
