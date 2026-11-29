# dj-spellbook

Tier: timeless. This file holds the words dj-spellbook uses and what each one
means. It carries no implementation detail and nothing that decays.

dj-spellbook renders markdown that contains SpellBlocks into HTML, inside a
Django project.

## Language

**Renderer**:
The part that takes one markdown string and returns HTML. It is all of dj-spellbook today.
_Avoid_: parser, engine, processor

**Engine**:
`spellbook-engine`, the separate package that decides what a document means: where each block starts and ends, and which documents the syntax refuses. The renderer asks it and never decides syntax itself.
_Avoid_: parser, core

**SpellBlock**:
A named block an author writes in markdown, `{~ name ~} ... {~~}`, which the renderer replaces with a rendered Django template.
_Avoid_: component, shortcode, tag

**Custom SpellBlock**:
A SpellBlock a project defines for itself: a class with a name, a template and a context, registered so every document the project renders can use it.
_Avoid_: plugin, extension

**Built-in SpellBlock**:
A SpellBlock dj-spellbook ships itself, so a document can use it in any project and on any host of the engine.
_Avoid_: default block, core block, standard block

**Argument**:
One value an author writes in a SpellBlock's tag, such as `here="3"`. A SpellBlock may name the arguments it accepts; one that does refuses any other.
_Avoid_: parameter, option, kwarg, attribute

**Document**:
One markdown string handed to the renderer. A document is trusted: it is written by the project's own people, and raw HTML in it passes through.
_Avoid_: content, source, input, page

**Refusal**:
What a wrong document gets: an error naming the line, the column and the reason. A refused document is never partly rendered.
_Avoid_: warning, failure, fallback

**Check**:
Asking whether a document would be refused, without rendering it. Used where a document is saved or imported.
_Avoid_: validate, lint

**Generator**:
Turning a folder of markdown files into pages with views and URLs. Named as the next thing; not part of dj-spellbook today.
_Avoid_: builder, compiler, CMS
