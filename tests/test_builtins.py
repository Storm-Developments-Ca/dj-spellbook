# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import re
from pathlib import Path

from django.test import SimpleTestCase

import dj_spellbook
from dj_spellbook import SpellBlockRegistry, spellbook_check, spellbook_render

STYLESHEET = Path(dj_spellbook.__file__).parent / "static" / "dj_spellbook" / "spellbook.css"


class BuiltinTests(SimpleTestCase):
    def test_the_three_builtins_are_registered_by_discovery(self) -> None:
        self.assertLessEqual({"alert", "card", "accordion"}, set(SpellBlockRegistry.blocks()))

    def test_an_unknown_alert_type_is_refused_by_the_check_naming_the_four(self) -> None:
        [refusal] = spellbook_check('Intro.\n\n{~ alert type="nope" ~}\nHi.\n{~~}\n')
        self.assertEqual(refusal.line, 3)
        self.assertIn("`nope`", refusal.reason)
        self.assertIn("info, warning, success, danger", refusal.reason)

    def test_each_alert_type_renders_its_modifier(self) -> None:
        for kind in ("info", "warning", "success", "danger"):
            html = spellbook_render(f'{{~ alert type="{kind}" ~}}\nHi.\n{{~~}}\n')
            self.assertIn(f'class="spell-callout spell-callout--{kind}"', html)

    def test_an_alert_with_no_type_is_info_and_prints_no_emoji(self) -> None:
        html = spellbook_render("{~ alert ~}\nHeads up.\n{~~}\n")
        self.assertIn('class="spell-callout spell-callout--info"', html)
        self.assertIn("<p>Heads up.</p>", html)
        self.assertFalse(re.search(r"[^\x00-\x7f]", html), html)
        self.assertNotIn("icon", html)

    def test_an_alert_takes_no_other_argument(self) -> None:
        [refusal] = spellbook_check('{~ alert title="x" ~}\nHi.\n{~~}\n')
        self.assertIn("`title`", refusal.reason)

    def test_an_open_accordion_renders_details_open(self) -> None:
        html = spellbook_render('{~ accordion open title="x" ~}\nInside.\n{~~}\n')
        self.assertIn('<details class="spell-accordion" open>', html)
        self.assertIn('<summary class="spell-accordion-summary">x</summary>', html)

    def test_an_accordion_without_open_starts_closed(self) -> None:
        html = spellbook_render('{~ accordion title="x" ~}\nInside.\n{~~}\n')
        self.assertIn('<details class="spell-accordion">', html)

    def test_an_accordion_title_is_escaped(self) -> None:
        html = spellbook_render('{~ accordion title="<b>" ~}\nInside.\n{~~}\n')
        self.assertIn(">&lt;b&gt;</summary>", html)

    def test_open_given_a_value_is_refused(self) -> None:
        [refusal] = spellbook_check('{~ accordion open="false" title="x" ~}\nInside.\n{~~}\n')
        self.assertIn("`open` is a flag", refusal.reason)

    def test_a_card_prints_title_and_footer_escaped(self) -> None:
        html = spellbook_render('{~ card title="<b>T</b>" footer="F" ~}\nBody.\n{~~}\n')
        self.assertIn('<header class="spell-card-head">&lt;b&gt;T&lt;/b&gt;</header>', html)
        self.assertIn('<footer class="spell-card-foot">F</footer>', html)

    def test_a_card_without_title_or_footer_prints_neither(self) -> None:
        html = spellbook_render("{~ card ~}\nBody.\n{~~}\n")
        self.assertNotIn("spell-card-head", html)
        self.assertNotIn("spell-card-foot", html)

    def test_a_card_prints_title_and_footer_each_on_its_own(self) -> None:
        footed = spellbook_render('{~ card footer="F" ~}\nBody.\n{~~}\n')
        titled = spellbook_render('{~ card title="T" ~}\nBody.\n{~~}\n')
        self.assertIn('<footer class="spell-card-foot">F</footer>', footed)
        self.assertNotIn("spell-card-head", footed)
        self.assertIn('<header class="spell-card-head">T</header>', titled)
        self.assertNotIn("spell-card-foot", titled)

    def test_class_and_id_reach_each_builtin(self) -> None:
        for tag in ("alert", "card", "accordion"):
            html = spellbook_render(f"{{~ {tag} .wide #top ~}}\nBody.\n{{~~}}\n")
            self.assertRegex(html, r'class="spell-[a-z]+(?: spell-callout--info)? wide" id="top"', tag)

    def test_every_class_the_stylesheet_styles_appears_in_a_builtin(self) -> None:
        documents = [
            f'{{~ alert type="{kind}" ~}}\nx\n{{~~}}' for kind in ("info", "warning", "success", "danger")
        ]
        documents += ['{~ card title="t" footer="f" ~}\nx\n{~~}', '{~ accordion open title="t" ~}\nx\n{~~}']
        rendered = {
            name
            for html in map(spellbook_render, documents)
            for names in re.findall(r'class="([^"]*)"', html)
            for name in names.split()
        }
        css = re.sub(r"/\*.*?\*/", "", STYLESHEET.read_text(), flags=re.S)
        styled = set(re.findall(r"\.(-?[a-zA-Z_][\w-]*)", css))
        self.assertTrue(styled)
        self.assertLessEqual(styled, rendered, f"styled but never rendered: {styled - rendered}")
