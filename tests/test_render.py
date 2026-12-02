# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from unittest import mock

from django.test import SimpleTestCase
from django.utils.safestring import SafeString

from dj_spellbook import render, spellbook_render
from tests.app.spellblocks import ProbeBlock

FENCE = "`" * 3

# The road from the published post, as Markdown and as the HTML it replaced.
STEPS = '{~ steps here="3" ~}\n- Tested locally\n- Tested on staging\n- The alpha\n- Customer nodes\n{~~}\n'
STEPS_HTML = """<ol class="prop-steps">
  <li class="prop-step"><span class="prop-step-n">01</span>Tested locally</li>
  <li class="prop-step"><span class="prop-step-n">02</span>Tested on staging</li>
  <li class="prop-step prop-step--here"><span class="prop-step-n">03</span>The alpha</li>
  <li class="prop-step"><span class="prop-step-n">04</span>Customer nodes</li>
</ol>"""


class RenderTests(SimpleTestCase):
    def setUp(self) -> None:
        ProbeBlock.seen.clear()

    def test_the_published_steps_example_renders_the_posts_html(self) -> None:
        self.assertHTMLEqual(spellbook_render(STEPS), STEPS_HTML)

    def test_markdown_and_blocks_join_in_document_order(self) -> None:
        html = spellbook_render('Before.\n\n{~ tile name="Mid" /~}\n\nAfter.\n')
        self.assertHTMLEqual(html, '<p>Before.</p><div class="tile">Mid</div><p>After.</p>')

    def test_content_is_the_body_as_written_and_process_content_renders_the_tile(self) -> None:
        html = spellbook_render('{~ probe ~}\nSome *words*.\n{~ tile name="A" /~}\n{~~}\n')
        (probe,) = ProbeBlock.seen
        self.assertEqual(probe.content, '\nSome *words*.\n{~ tile name="A" /~}\n')
        self.assertInHTML('<div class="tile">A</div>', probe.process_content())
        self.assertInHTML("<em>words</em>", html)
        self.assertInHTML('<div class="tile">A</div>', html)

    def test_each_block_is_vetted_once_and_the_document_parsed_once(self) -> None:
        document = "{~ probe ~}\nText.\n{~ probe /~}\n{~~}\n"
        with (
            mock.patch.object(ProbeBlock, "vet", autospec=True) as vet,
            mock.patch("dj_spellbook.render.parse", wraps=render.parse) as parse,
        ):
            spellbook_render(document)
        self.assertEqual((vet.call_count, parse.call_count), (2, 1))

    def test_a_self_closing_block_has_no_content(self) -> None:
        spellbook_render("{~ probe /~}\n")
        self.assertIsNone(ProbeBlock.seen[0].content)

    def test_kwargs_hold_pairs_flags_classes_and_id(self) -> None:
        spellbook_render('{~ probe lead name="A" .a .b #top /~}\n')
        self.assertEqual(
            ProbeBlock.seen[0].kwargs, {"lead": "lead", "name": "A", "class": "a b", "id": "top"}
        )

    def test_explicit_class_is_appended_and_explicit_id_wins(self) -> None:
        spellbook_render('{~ probe class="z" .a id="q" #top /~}\n')
        self.assertEqual(ProbeBlock.seen[0].kwargs, {"class": "a z", "id": "q"})

    def test_a_value_is_passed_as_it_stands(self) -> None:
        spellbook_render('{~ probe ratio="0.5" colour="#fff" /~}\n')
        self.assertEqual(ProbeBlock.seen[0].kwargs, {"ratio": "0.5", "colour": "#fff"})

    def test_an_empty_value_stays_empty_not_a_flag(self) -> None:
        spellbook_render('{~ probe name="" /~}\n')
        self.assertEqual(ProbeBlock.seen[0].kwargs, {"name": ""})

    def test_the_result_is_a_safe_string(self) -> None:
        self.assertIsInstance(spellbook_render("Plain.\n"), SafeString)

    def test_raw_html_in_the_markdown_passes_through(self) -> None:
        self.assertInHTML("<span>kept</span>", spellbook_render("A <span>kept</span> word.\n"))

    def test_a_value_printed_by_a_template_is_escaped(self) -> None:
        html = spellbook_render('{~ tile name="<b>" /~}\n')
        self.assertIn("&lt;b&gt;", html)
        self.assertNotIn("<b>", html)

    def test_a_markdown_table_renders_a_table(self) -> None:
        html = spellbook_render("| a | b |\n|---|---|\n| 1 | 2 |\n")
        self.assertIn("<table>", html)
        self.assertInHTML("<td>1</td>", html)

    def test_a_new_line_in_a_paragraph_is_a_line_break(self) -> None:
        html = spellbook_render("**Effective:** today\n**Updated:** today\n")
        self.assertIn("today<br />\n<strong>Updated:", html)

    def test_a_block_tag_inside_a_code_fence_stays_text(self) -> None:
        html = spellbook_render(f'{FENCE}\n{{~ tile name="A" /~}}\n{FENCE}\n')
        self.assertIn("{~ tile name=&quot;A&quot; /~}", html)
        self.assertNotIn('class="tile"', html)
