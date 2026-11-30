<!-- Adapté de f-labs-io/agent-html-skills v1.4.0 (html-mind-map), licence MIT : voir ../LICENSE -->

# HTML Mind Map & Concept Map

Some thinking is tree-shaped or graph-shaped: brainstorming variations of an idea, mapping a knowledge domain, working through "what if X is the cause" debugging trees, or organizing nested concepts. A mind map externalizes that structure so the user can see it, rearrange it, and hand it back to the agent for the next step.

## When to use this skill

- "Brainstorm / map out / explore X"
- "What are all the possibilities for Y"
- "Help me think through the causes of Z"
- "Organize these ideas / concepts / hypotheses"
- "Build me a concept map for X"
- Any explanation that branches recursively

## Output requirements

Nodes draggable. New nodes addable inline. Connections between nodes (most often a tree, sometimes a graph). Always include one Submit button that sends the map back as a structured tree in the standard envelope.

The map starts populated with whatever the user provided as starting nodes; the user expands from there.

Boundary: this skill captures and rearranges the *user's* ideas as an editable tree. When the user wants Claude to *generate* N distinct alternatives to compare, use `references/brainstorm-grid.md`; for a written plan, `references/spec-planning.md`.

## Core structure

1. **Canvas** — the main interactive area where nodes live
2. **Root / starting node** — central, larger, anchored
3. **Branches** — child nodes radiating outward (or hanging downward)
4. **Connections** — lines (sometimes labeled) showing parent-child or relational links
5. **Toolbar** — add node, delete, reset
6. **Submit** — one button that sends the tree back

## Patterns

### Pattern A: Brainstorm capture

Tree shape, root in the center, ideas radiate. New ideas added by clicking a parent + "+". Loose — branches don't need to be balanced. Color-coded by category if useful (e.g., features in blue, risks in red, questions in yellow).

Submit `data`: the tree; the agent renders an indented outline from it.

### Pattern B: Knowledge map

For organizing a domain. Hierarchical tree, often with cross-links between distant nodes (a true graph, not a pure tree). Nodes have short titles; click to see longer description in a side panel. Useful for mapping an unfamiliar codebase, an API surface, or a topic.

Submit `data`: the JSON tree, suitable for a documentation generator.

### Pattern C: Debugging tree / hypothesis explorer

For "what could be causing X". Root is the symptom. Children are hypotheses. Each hypothesis has children for evidence (✓ supports, ✗ refutes), tests to run, and sub-hypotheses. Branches that get refuted are visually pruned but kept for record.

Submit `data`: the hypothesis tree with evidence and pruned branches marked.

### Pattern D: Decision tree

For walking through a multi-step decision. Root is the question. Branches are options. Each option's children are sub-questions, consequences, or further options. Often used for runbook-style "if X, do Y" content.

Submit `data`: the decision tree; the agent renders a runbook outline from it.

### Pattern E: Concept relationships (graph, not tree)

For when relationships aren't strictly hierarchical (e.g., "this concept relates to that one in two different ways"). Nodes connect with labeled edges. Force-directed layout. Useful for showing systems of interacting ideas.

Submit `data`: nodes plus labeled edges (an adjacency list).

## Interaction

- **Drag** to reposition nodes
- **Click + plus icon** to add a child
- **Double-click a node** to edit text
- **Right-click / long-press** for delete, color, mark
- **Pan** the canvas (drag background) and **zoom** (scroll/pinch)
- **Keyboard**: `Tab` to add child, `Enter` to add sibling, `Delete` to remove (Workflowy-like)

## Layout

For tree-shaped maps:
- **Horizontal tree** (root on left, branches to the right) — feels like an outline with visual structure
- **Radial** (root in center, branches in a circle) — feels like a brainstorm
- **Vertical** (root at top, branches downward) — feels like a hierarchy

For graph-shaped maps:
- **Force-directed** — nodes repel, connections attract; produces organic layouts
- **Manual** — user positions nodes; connections follow

Pick a default and let the user toggle if it matters.

## Visual style

Avoid the corporate-mindmap aesthetic (rainbow gradients, clip art, MS Office vibes). Better defaults:

- **Soft & analog** — paper-like background, hand-drawn-feeling lines, warm neutrals
- **Editorial** — confident type, two-color palette, generous whitespace
- **Engineering** — monospace labels, dark theme, single accent color, crisp lines

The map's purpose informs the style. Brainstorms benefit from a softer feel; debugging trees benefit from technical clarity.

## Submit shape

The submission is what makes the map useful beyond the session. `data` carries the tree itself — `{ "title": "Caching strategies", "children": [...] }` with per-node color, favorite, and note fields — plus any cross-links as labeled edges. Outlines, prose summaries, and DOT graphs are derived by the agent from that tree after submit; the page has one Submit button and no format picker.

## Anti-patterns

- Mind maps that can't be edited. Static visualizations are less useful than interactive maps for this use case.
- Forgetting the Submit button. Without it, the map is trapped in the artifact.
- Heavy library dependencies for a tool that should be lightweight.
- Forcing tree shape when the data is graph-shaped (or vice versa).
- Auto-layouts that fight the user's manual positioning.

## Example prompt

> Help me brainstorm names for our new internal AI tool. Build me a mind map starting with three branches: "literal & functional", "evocative & poetic", "playful & weird". Pre-fill each branch with 3–4 starter names. Let me add more, color-mark favorites, and submit the final list back to you.

Output: HTML file with a radial mind map, three colored branches with 3–4 starter nodes each, drag-to-reposition, click-plus-to-add-child, double-click-to-edit, right-click for color/delete/favorite, and a Submit-to-Claude button.

Submit wire-up (see `## Submit pipeline` below): inline `${CLAUDE_PLUGIN_ROOT}/assets/submit-handler.js`, then call:
```js
submitToClaude({
  skill: 'html-mind-map',
  kind: 'mind-map-tree',
  data: {
    root: 'naming the AI tool',
    branches: [
      { label: 'literal & functional', color: 'blue', favorites: ['Tabby', 'Atlas'], all: [...] },
      { label: 'evocative & poetic',  color: 'amber', favorites: ['Glimpse'], all: [...] },
      { label: 'playful & weird',     color: 'green', favorites: [], all: [...] },
    ],
  },
  version: 1,
});
```
