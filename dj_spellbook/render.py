# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""One document in, HTML out: the engine splits it, markdown-it and the blocks render the parts."""

from functools import partial

from django.utils.safestring import SafeString, mark_safe
from markdown_it import MarkdownIt
from spellbook_engine import Block, SpellbookSyntaxError, parse

from dj_spellbook.block import BasicSpellBlock
from dj_spellbook.refusal import SpellbookRefusal
from dj_spellbook.registry import BlockClass, SpellBlockRegistry

# CommonMark plus tables. A new line is a line break, as an author expects.
# Raw HTML passes through: a document is trusted.
_markdown = MarkdownIt("commonmark", {"breaks": True}).enable("table")

# Always accepted: they feed `class` and `id`, as `.name` and `#name` do.
_ALWAYS = ("class", "id")


def spellbook_render(document: str) -> SafeString:
    """The document as HTML; raises its first refusal before any template runs."""
    built, refusals = _build(_parse(document), SpellBlockRegistry.blocks())
    if refusals:
        raise refusals[0]
    return _render(built)


def spellbook_check(document: str) -> list[SpellbookRefusal]:
    """Every refusal the document would get, rendering nothing; empty when it renders."""
    try:
        nodes = _parse(document)
    except SpellbookRefusal as refusal:
        return [refusal]
    return _build(nodes, SpellBlockRegistry.blocks())[1]


def _parse(document: str) -> list[str | Block]:
    try:
        return parse(document)
    except SpellbookSyntaxError as error:
        reason = str(error).removeprefix(f"line {error.line}, column {error.column}: ")
        raise SpellbookRefusal(error.line, error.column, reason) from error


def _build(
    nodes: list[str | Block], blocks: dict[str, BlockClass]
) -> tuple[list[str | BasicSpellBlock], list[SpellbookRefusal]]:
    """Each block built and vetted once, bodies included, and every refusal in document order."""
    built: list[str | BasicSpellBlock] = []
    refusals: list[SpellbookRefusal] = []
    for node in nodes:
        if isinstance(node, str):
            built.append(node)
            continue
        try:
            block: BasicSpellBlock | None = _vet(node, blocks)
        except SpellbookRefusal as refusal:
            refusals.append(refusal)
            block = None
        body, inner = _build(node.body.nodes if node.body else [], blocks)
        refusals += inner
        if block is not None:
            block._render_body = partial(_render, body)
            built.append(block)
    return built, refusals


def _render(built: list[str | BasicSpellBlock]) -> SafeString:
    parts = [_markdown.render(part) if isinstance(part, str) else part.render() for part in built]
    return mark_safe("".join(parts))


def _vet(node: Block, blocks: dict[str, BlockClass]) -> BasicSpellBlock:
    """The node's block, built and vetted, or the node's refusal."""
    if (block_class := blocks.get(node.name)) is None:
        raise SpellbookRefusal(node.line, None, f"no SpellBlock is named `{node.name}`")
    accepted = (*block_class.arguments, *_ALWAYS)
    for kind, key, _ in node.attrs:
        if block_class.arguments and kind in ("pair", "flag") and key not in accepted:
            takes = ", ".join(f"`{name}`" for name in block_class.arguments)
            raise SpellbookRefusal(
                node.line, None, f"`{node.name}` takes no argument `{key}`; it takes {takes}"
            )
    block = block_class(node.body.source if node.body else None, **_kwargs(node))
    try:
        block.vet()
    except ValueError as error:
        raise SpellbookRefusal(node.line, None, f"`{node.name}`: {error}") from error
    return block


def _kwargs(node: Block) -> dict[str, str]:
    """`self.kwargs`: a pair under its key, a flag as its own name, classes and id combined."""
    kwargs = {
        key: key if value is None else value for kind, key, value in node.attrs if kind in ("pair", "flag")
    }
    if classes := node.classes():
        kwargs["class"] = " ".join(classes)
    if (id_ := node.id()) is not None:
        kwargs["id"] = id_
    return kwargs
