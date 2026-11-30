<!-- Adapté de f-labs-io/agent-html-skills v1.4.0 (html-brainstorm-grid), licence MIT : voir ../LICENSE -->

# HTML Brainstorm Comparison Grid

When the user is undecided between approaches, the strongest move is a grid of distinctly different options laid out side-by-side, each labeled with the tradeoff it makes. The grid forces contrast — if two options are too similar, one of them isn't pulling its weight.

> **Phase boundary.** This skill handles the *generative* phase of comparison — generating candidates the user hasn't named yet. Once specific candidates exist and the question shifts to "which one wins on these criteria", hand off to `references/comparison-matrix.md`. The boundary signal is whether candidates appear in the prompt: if not, generate them here; if so, score them there. The two skills are designed to compose — explore here, then evaluate there.

## When to use this skill

- "Generate a few approaches for X"
- "I'm not sure which direction to take"
- "Show me variations / alternatives / options"
- "Compare directions for X before I commit"
- "Try different X" (where X is layout, naming, structure, tone, etc.)
- Any time the user is exploring rather than committing

## When NOT to use this skill

- The user names specific candidates ("compare React, Vue, Svelte"). Use `references/comparison-matrix.md`.
- The user has already chosen and just wants to score the choice. Use `references/comparison-matrix.md`.
- The output is a single recommendation rather than a set of alternatives. Use `references/spec-planning.md`.
- The user wants to capture and rearrange their *own* ideas as an editable tree. Use `references/mind-map.md`.

## Output requirements

A grid of 3–6 cells. Each cell renders an actual instance of the option (not a description of it). Each cell has a label naming the tradeoff. The grid is the artifact — no long preamble, no conclusion section.

## The distinctness mandate

Three near-duplicates is worse than two contrasting options. Vary along multiple axes at once:

- For UI layouts: vary **layout** (vertical/horizontal/grid), **density** (sparse/dense), **emphasis** (which element dominates), **tone** (formal/playful/utilitarian)
- For naming: vary **register** (literal/evocative/playful), **length**, **etymology** (Latin/Germanic/coined)
- For architecture: vary **shape** (monolith/split/event-driven), **state location** (client/server/edge), **coupling** (sync/async/batch)

If two cells could be reasonably described in the same sentence, collapse them into one and add a more contrasting alternative.

## Core structure

1. **Header** — what was varied, what wasn't (the constants)
2. **Grid** — N cells, each with:
   - The actual rendered option
   - A short label for the tradeoff ("simplest, no cancel" / "abort on retype, +0 deps" / "library, 12kb dep")
   - A pros/cons or +/− list (1–2 lines)
3. **Choose button per cell** — selecting a cell records the pick; the single Submit button sends which one and why

## Patterns

### Pattern A: UI variant grid

For visual design exploration. 4–6 cells, each rendering a different layout for the same content. Tradeoff labels under each. Same content, different layouts.

### Pattern B: Architectural alternative grid

For technical decisions. 3–4 cells, each a small diagram + bullet list. Tradeoff labels in big text on each cell. Often paired with a comparison matrix below.

### Pattern C: Copy/naming grid

For text variations. Smaller cells, more options (6–10). Each cell shows the variant in context — not just the word, but the word in the actual UI it would live in.

### Pattern D: Configuration sweep

For "what if we did X with these parameters". Small multiples — same chart/diagram with different inputs. Tradeoff labels indicate what changes between cells.

## Layout conventions

- **3 options**: horizontal row
- **4 options**: 2×2 grid
- **6 options**: 2×3 or 3×2 grid
- **More than 6**: reconsider — probably collapsing some makes the comparison sharper

Each cell should be the same size. Inconsistent sizing implies hierarchy where there shouldn't be any. Use a clear monospace label for the tradeoff so it's easy to scan across the row.

## Tradeoff labeling

The label is what makes the grid useful. Bad labels: "Option A", "Variant 2". Good labels: "minimal, no animation", "playful but heavier", "matches existing system", "fastest to ship, hardest to extend".

The label should answer: "what does this one give up, what does it gain?"

## Choose and submit

When the user picks one, capture that choice plus a brief rationale and send it back through the single Submit button (wire-up below). Any prompt-shaped hand-off ("I'm going with C — now implement it") is derived agent-side from the envelope, not from a second button.

## Anti-patterns

- Five options that are visually identical with one detail changed. That's parameter tuning, not exploration — use the playground skill instead.
- Cells with placeholder content. Render real content so the comparison is meaningful.
- A "winner" picked for the user. The grid's job is to show options; let the user choose.
- Cells of different sizes implying ranking. The grid is for comparison, not recommendation.
- Silently choosing `AskUserQuestion`'s `preview:` chips over a real HTML grid for a visual comparison. Chips flatten color, type, density, motion, and interaction into monospace text. Ask "quick inline chip or full HTML grid?" and honor the answer — the moment you are about to fill `preview:` with a UI mockup is the trigger, whatever the request was called ("simulate", "demo", "mock up", "quick decision", "just for now" name the surface, not an exception).
- Underweighting the cost asymmetry: asking is one question; skipping when the user wanted HTML is a full redo.

## Example prompt

> I'm not sure what direction to take the onboarding screen. Generate 6 distinctly different approaches — vary layout, tone, and density — and lay them out as a single HTML file in a grid so I can compare them side by side. Label each with the tradeoff it's making.

Output: HTML file with a 2×3 or 3×2 grid of 6 onboarding screens, each rendered as actual UI, each labeled with one-line tradeoffs underneath, with a "pick this one" button per cell and a final Submit-to-Claude button.

Submit wire-up (see `## Submit pipeline` below): inline `${CLAUDE_PLUGIN_ROOT}/assets/submit-handler.js`, then call:
```js
submitToClaude({
  skill: 'html-brainstorm-grid',
  kind: 'pick-one',
  data: {
    chosen: 'C',
    title: 'Vertical, dense, utilitarian',
    tradeoff_label: 'fastest to read, no delight',
    rationale: '<optional user text>',
    candidates: ['A', 'B', 'C', 'D', 'E', 'F'],
  },
  version: 1,
});
```
