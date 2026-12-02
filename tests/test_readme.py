# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The README's badges, examples and lists are kept true here."""

import ast
import contextlib
import io
import re
import tomllib
from collections.abc import Iterator
from pathlib import Path

from django.template import Context, Template
from django.test import SimpleTestCase, override_settings

import dj_spellbook
from dj_spellbook import SpellBlockRegistry, spellbook_check
from dj_spellbook.spellblocks import ALERT_TYPES

REPO = Path(__file__).parent.parent
README = (REPO / "README.md").read_text()
PACKAGE = Path(dj_spellbook.__file__).parent
STYLESHEET = (PACKAGE / "static" / "dj_spellbook" / "spellbook.css").read_text()


def section(heading: str | None) -> str:
    """The README under `## heading`, up to the next heading; None is the text above the first.

    A `## ` line inside a fence is an example's, not the README's.
    """
    parts, fenced = [""], False
    for line in README.splitlines(keepends=True):
        fenced ^= line.startswith("```")
        if line.startswith("## ") and not fenced:
            parts.append("")
        parts[-1] += line
    if heading is None:
        return parts[0]
    (found,) = (part for part in parts[1:] if part.startswith(f"## {heading}\n"))
    return found


def fences(text: str, language: str) -> list[str]:
    return re.findall(rf"^```{language}\n(.*?)^```", text, re.DOTALL | re.MULTILINE)


def run(example: str, **names: object) -> tuple[dict[str, object], str]:
    """Runs a README example with `names` defined; returns its names and what it printed."""
    namespace = dict(names)
    with contextlib.redirect_stdout(io.StringIO()) as printed:
        exec(example, namespace)
    return namespace, printed.getvalue()


@contextlib.contextmanager
def the_readme_steps_block() -> Iterator[None]:
    """The README's `steps` class and template, standing in for the test app's block of that name."""
    writing = section("Writing a SpellBlock")
    saved = SpellBlockRegistry.blocks()
    loaders = [
        ("django.template.loaders.locmem.Loader", {"myapp/steps.html": fences(writing, "django")[0]}),
        "django.template.loaders.app_directories.Loader",
    ]
    backend = "django.template.backends.django.DjangoTemplates"
    templates = [{"BACKEND": backend, "OPTIONS": {"loaders": loaders}}]
    try:
        del SpellBlockRegistry._registry["steps"]
        run(fences(writing, "python")[0])
        with override_settings(TEMPLATES=templates):
            yield
    finally:
        SpellBlockRegistry._registry.clear()
        SpellBlockRegistry._registry.update(saved)


class ReadmeTests(SimpleTestCase):
    def test_the_badges_match_the_repository(self) -> None:
        tests = sum(
            isinstance(node, ast.FunctionDef) and node.name.startswith("test")
            for file in (REPO / "tests").glob("test_*.py")
            for cls in ast.parse(file.read_text()).body
            if isinstance(cls, ast.ClassDef)
            for node in cls.body
        )
        sources = sum(1 for file in PACKAGE.rglob("*.py") if file.read_text().strip())
        dependencies = len(tomllib.loads((REPO / "pyproject.toml").read_text())["project"]["dependencies"])
        for count, alt, label in (
            (tests, "tests", "tests"),
            (sources, "source files", "source_files"),
            (dependencies, "dependencies", "dependencies"),
        ):
            badge = f"![{count} {alt}](https://img.shields.io/badge/{label}-{count}-blue.svg)"
            self.assertTrue(badge in README, f"the README lacks {badge}")

    def test_the_opening_document_renders_the_html_shown(self) -> None:
        opening = section(None)
        (document,) = fences(opening, "markdown")
        names, _ = run(fences(opening, "python")[0], document=document)
        self.assertEqual(str(names["html"]).strip(), fences(opening, "html")[0].strip())

    def test_the_syntax_example_passes_the_check(self) -> None:
        (document,) = fences(section("The syntax"), "markdown")
        self.assertEqual(spellbook_check(document), [])

    def test_the_custom_block_renders_the_html_shown(self) -> None:
        writing = section("Writing a SpellBlock")
        (document,) = fences(writing, "markdown")
        with the_readme_steps_block():
            names, _ = run(fences(section(None), "python")[0], document=document)  # the opening's call
        self.assertEqual(str(names["html"]).strip(), fences(writing, "html")[0].strip())

    def test_the_check_example_prints_the_refusals_shown(self) -> None:
        refusals = section("Refusals and the check")
        (document,) = fences(refusals, "markdown")
        with the_readme_steps_block():
            _, printed = run(fences(refusals, "python")[0], document=document)
        self.assertEqual(printed, fences(refusals, "text")[0])

    def test_the_builtins_table_lists_each_builtin_and_its_arguments(self) -> None:
        rows = dict(re.findall(r"^\| `(\w+)` \| (.*?) \|", section("The built-ins"), re.MULTILINE))
        builtins = {
            name: block
            for name, block in SpellBlockRegistry.blocks().items()
            if block.__module__ == "dj_spellbook.spellblocks"
        }
        self.assertEqual(set(rows), set(builtins))
        for name, block in builtins.items():
            for argument in block.arguments:
                self.assertIn(f"`{argument}`", rows[name], f"the {name} row omits {argument}")
        for kind in ALERT_TYPES:
            self.assertIn(f"`{kind}`", rows["alert"])

    def test_the_documented_class_names_are_the_stylesheets(self) -> None:
        documented = set(re.findall(r"`(spell-[a-z-]+)`", section("The built-ins")))
        self.assertEqual(documented, set(re.findall(r"\.(spell-[a-z-]+)", STYLESHEET)))

    def test_the_documented_variables_are_the_stylesheets(self) -> None:
        documented = set(re.findall(r"`(--spell-[a-z]+)`", section("The stylesheet")))
        self.assertEqual(documented, set(re.findall(r"^\s*(--spell-[a-z]+):", STYLESHEET, re.MULTILINE)))

    @override_settings(STATIC_URL="/static/")
    def test_the_stylesheet_tag_names_the_shipped_file(self) -> None:
        tag = Template(fences(section("The stylesheet"), "django")[0]).render(Context())
        (path,) = re.findall(r'href="/static/([^"]+)"', tag)
        self.assertTrue((PACKAGE / "static" / path).is_file(), path)

    def test_tags_appear_in_fences_only(self) -> None:
        # The engine protects fenced code only: a tag in inline code is an unclosed block.
        outside = re.sub(r"^```.*?^```", "", README, flags=re.DOTALL | re.MULTILINE)
        self.assertNotIn("{~", outside)
