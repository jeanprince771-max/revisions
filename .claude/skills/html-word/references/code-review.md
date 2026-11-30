<!-- Adapté de f-labs-io/agent-html-skills v1.4.0 (html-code-review), licence MIT : voir ../LICENSE -->

# HTML Code Review & Understanding

The default GitHub diff view is fine for tiny PRs and useless for anything that touches multiple files, has subtle ordering, or involves a refactor. HTML lets you render the actual diff with margin annotations, severity tags, flowcharts of what changed, and risk maps showing which areas to look at hardest.

## When to use this skill

- "Review this PR / explain this change / write up this refactor"
- "I just made a change to X — generate an explainer to attach to the PR"
- "Help someone unfamiliar with X understand this code"
- "Walk me through how Y works in this codebase"
- "Map the risk of this refactor"
- Before merging any PR that touches more than one subsystem, has subtle ordering effects, or that a non-author needs to understand

## Output requirements

Render diffs as real HTML so reviewers can copy lines. Use a monospace font for code and a readable serif or sans for prose. Reviewers will open this on a phone during a commute, so the responsive collapse from the foundation block is load-bearing here.

Include a header with: PR title, author, branch, and a one-sentence summary. End with a "what to look at hardest" section that ranks the diff by reviewer attention required.

## Core structure

1. **Header** — PR identity, branch, summary, status pills
2. **TL;DR** — 2–3 sentences a non-author can understand
3. **What changed, why** — the narrative, not a file list
4. **Risk map** — visual showing which files/areas are hot vs safe
5. **Annotated diffs** — the actual code with margin notes
6. **Concept callouts** — for the parts that benefit from explanation outside the diff
7. **Test coverage** — what's tested, what isn't, why
8. **Reviewer checklist** — what you specifically want eyes on

## Patterns

### Pattern A: PR explainer (attach-to-PR)

Compact (~5 sections, ~1 screen of TL;DR + risk map at top). Diffs come second. Designed for a reviewer who has 10 minutes. Color findings by severity:

- **🔴 blocking** — must address before merge
- **🟡 nit** — author's choice
- **🟢 nice** — observation, no action needed

### Pattern B: Refactor risk map

For larger refactors. The top of the page is a visual map of files/modules colored by how much they changed and how exposed they are. Click a hot zone to jump to the annotated diff for that area. Include a "if I had 30 minutes, look at…" prioritized list.

### Pattern C: Subsystem tour

When the goal is teaching, not reviewing. Less diff-heavy, more explanation-heavy. Start with a flow diagram of how the subsystem works, then the 3–5 key files annotated, then a "gotchas" section at the bottom.

### Pattern D: Migration before/after

For migrations (DB schema, API version, framework upgrade). Side-by-side before/after at multiple zoom levels: high-level architecture at the top, then per-file diffs, then per-line for the critical bits.

## Annotation style

Inline annotations sit in the right margin next to the diff line(s) they reference. Use a thin connecting line or color-matched dot to anchor them. Keep each annotation under ~40 words — link out for longer context.

Don't bury concerns in prose paragraphs that come after the diff. Put them next to the line.

## Anti-patterns

- Re-stating the diff in prose. The diff is already there.
- Annotations longer than the code they annotate. Link out instead.
- A wall of green checkmarks. Reviewers stop reading those by the third one.
- Pretending you reviewed parts you didn't. Mark sections as "skipped" honestly.

## Example prompt

> Help me review this PR by creating an HTML artifact that describes it. I'm not very familiar with the streaming/backpressure logic, so focus on that. Render the diff with inline margin annotations, color-code findings by severity, and put a risk map at the top.

Output: HTML file with a top-of-page risk map (streaming layer marked red, everything else green), TL;DR, narrative, then full annotated diffs of the streaming files with severity-tagged margin notes, ending with a 5-item reviewer checklist.
