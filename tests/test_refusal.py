# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from unittest import mock

from django.test import SimpleTestCase

from dj_spellbook import SpellbookRefusal, spellbook_check, spellbook_render
from tests.app.spellblocks import ProbeBlock

STEPS_BODY = "\n- One\n- Two\n{~~}\n"


class RefusalTests(SimpleTestCase):
    def setUp(self) -> None:
        ProbeBlock.seen.clear()

    def refusal(self, document: str) -> SpellbookRefusal:
        with self.assertRaises(SpellbookRefusal) as caught:
            spellbook_render(document)
        return caught.exception

    def test_an_unclosed_block_is_refused_with_the_engines_line_and_column(self) -> None:
        refusal = self.refusal("Intro.\n\n  {~ probe ~}\nNever closed.\n")
        self.assertEqual((refusal.line, refusal.column), (3, 3))
        self.assertTrue(refusal.reason.startswith("block `probe` is never closed"), refusal.reason)
        self.assertEqual(str(refusal), f"line 3, column 3: {refusal.reason}")

    def test_an_unregistered_name_is_refused_naming_it_and_its_line(self) -> None:
        refusal = self.refusal("Intro.\n\n{~ nosuch /~}\n")
        self.assertEqual(refusal.line, 3)
        self.assertIn("`nosuch`", refusal.reason)

    def test_a_block_inside_a_body_is_refused_at_its_document_line(self) -> None:
        document = "Intro.\n\n{~ probe ~}\nText.\n\n{~ nosuch /~}\n{~~}\n"
        self.assertEqual(self.refusal(document).line, 6)
        self.assertEqual([r.line for r in spellbook_check(document)], [6])

    def test_an_undeclared_argument_is_refused_naming_it(self) -> None:
        refusal = self.refusal('Intro.\n\n{~ steps her="3" ~}' + STEPS_BODY)
        self.assertEqual(refusal.line, 3)
        self.assertIn("`her`", refusal.reason)

    def test_an_undeclared_flag_is_refused_naming_it(self) -> None:
        self.assertIn("`loud`", self.refusal("{~ steps loud ~}" + STEPS_BODY).reason)

    def test_a_block_declaring_no_arguments_accepts_any(self) -> None:
        spellbook_render('{~ probe her="3" ~}' + STEPS_BODY)
        self.assertEqual(ProbeBlock.seen[0].kwargs, {"her": "3"})

    def test_class_and_id_need_no_declaring(self) -> None:
        html = spellbook_render('{~ steps here="1" .wide #top class="x" id="y" ~}' + STEPS_BODY)
        self.assertIn("prop-step--here", html)

    def test_a_vetting_refusal_carries_its_reason_and_line_by_render_and_check(self) -> None:
        document = "Intro.\n\n{~ veto /~}\n"
        refusal = self.refusal(document)
        (checked,) = spellbook_check(document)
        for found in (refusal, checked):
            self.assertEqual((found.line, found.column), (3, None))
            self.assertIn("bad", found.reason)
            self.assertEqual(str(found), f"line 3: {found.reason}")

    def test_render_raises_the_first_refusal_in_document_order(self) -> None:
        self.assertEqual(self.refusal('{~ nosuch /~}\n\n{~ steps her="3" ~}' + STEPS_BODY).line, 1)

    def test_a_refused_document_renders_no_template(self) -> None:
        with mock.patch("dj_spellbook.block.render_to_string") as render:
            self.refusal("{~ probe /~}\n\n{~ veto /~}\n")
        render.assert_not_called()


class CheckTests(SimpleTestCase):
    def test_a_good_document_has_no_refusals_and_calls_no_template(self) -> None:
        with mock.patch("dj_spellbook.block.render_to_string") as render:
            refusals = spellbook_check('Text.\n\n{~ probe ~}\n{~ tile name="A" /~}\n{~~}\n')
        self.assertEqual(refusals, [])
        render.assert_not_called()

    def test_every_refusal_is_returned_in_document_order(self) -> None:
        refusals = spellbook_check('{~ nosuch /~}\n\n{~ steps her="3" ~}' + STEPS_BODY + "\n{~ veto /~}\n")
        self.assertEqual([r.line for r in refusals], [1, 3, 8])

    def test_a_refused_blocks_body_is_still_checked_after_it(self) -> None:
        refusals = spellbook_check("{~ nosuch ~}\nText.\n{~ veto /~}\n{~~}\n")
        self.assertEqual([(r.line, "`nosuch`" in r.reason) for r in refusals], [(1, True), (3, False)])

    def test_a_syntax_refusal_is_returned_not_raised(self) -> None:
        (refusal,) = spellbook_check("{~ probe ~}\n")
        self.assertEqual((refusal.line, refusal.column), (1, 1))
