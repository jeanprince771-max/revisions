<!-- Adapté de f-labs-io/agent-html-skills v1.4.0 (html-spec-planning), licence MIT : voir ../LICENSE -->

# HTML Spec, Planning & Exploration

Use HTML as the working surface for thinking through problems — brainstorms, alternative explorations, mockups, and implementation plans. Markdown specs over ~100 lines stop getting read; HTML specs get read because they're navigable, visual, and shareable as a link.

## When to use this skill

- "Write a spec / RFC / design doc / proposal for X"
- "I'm not sure how to approach X — explore the options"
- "Make me an implementation plan for X"
- "Lay out the tradeoffs for X"
- Whenever the planning artifact will be reviewed by humans, or later read by another Claude session for implementation

For tree-shaped idea capture the user edits, use `references/mind-map.md`; for N rendered alternatives to compare, use `references/brainstorm-grid.md`.

## Output requirements

Save with a descriptive filename like `<topic>-spec.html` or `<topic>-plan.html` so multiple planning artifacts on one project compose into a readable folder rather than colliding on `output.html`.

## Core structure

A planning artifact has predictable sections. Use them or a deliberate variation:

1. **Title + one-sentence framing** — what this document is and isn't
2. **Context / problem** — what we're trying to solve, who cares
3. **Constraints** — non-negotiables, scope boundaries
4. **Approach(es)** — either one chosen direction or a comparison of N
5. **Mockups / diagrams** — visuals for any spatial or relational concept
6. **Data flow / sequence** — if relevant, an SVG or HTML+CSS diagram
7. **Implementation plan** — concrete steps, files to touch, code snippets
8. **Open questions** — things the writer doesn't know yet, surfaced not buried
9. **Out of scope** — explicit "we are not solving X here" list

Not every doc needs every section. A pure brainstorm may stop at section 4. An implementation plan starts at section 7.

## Patterns

### Pattern A: Single-direction spec

When the direction is decided. Lead with the chosen approach, justify briefly, then go deep on implementation. Mockups inline. Code snippets in `<pre>` with syntax highlighting via a tiny inline highlighter or copy-pasted from a tokenizer.

### Pattern B: N-way exploration

When the direction isn't decided. Lay out 3–6 distinct approaches in a grid. Each card has: name, sketch, +pros, −cons, "best when…". End with a recommendation section if asked, or leave the choice open.

### Pattern C: Multi-file web

For larger problems, produce several linked HTML files: `01-context.html`, `02-options.html`, `03-chosen-approach.html`, `04-implementation.html`. Cross-link them with `<a href>`. A reviewer or a follow-up Claude session can then pull all of them in for broader context, instead of one giant doc nobody reads end-to-end.

## Anti-patterns

- Generic AI aesthetic (purple gradients, Inter font, centered hero with three feature cards). Pick a clear visual direction matched to the document's tone.
- Decorative mockups that don't carry information. Every visual should add something prose can't say efficiently.
- Burying open questions in a long flat doc. Surface them visually — a sidebar, a banner, a colored callout.
- Code snippets as screenshots. Use real `<pre><code>` so they can be copied.

## Example prompt

> Create a spec in HTML for adding offline sync to our notes app. Cover the conflict resolution strategy, give me 3 alternatives with tradeoffs, sketch the data flow, and end with an implementation plan I can hand to another session.

Output: one HTML file with sections for context, three approach cards, an SVG sync-flow diagram, an implementation plan with file-by-file steps, and an "open questions" callout. Save as `offline-sync-spec.html`.
