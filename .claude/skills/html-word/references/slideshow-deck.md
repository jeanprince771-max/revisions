<!-- Adapté de f-labs-io/agent-html-skills v1.4.0 (html-slideshow-deck), licence MIT : voir ../LICENSE -->

# HTML Slideshow Decks

For presentations that need to be shared as a link, contain real code or live interactivity, or be quickly assembled from existing source material, an HTML deck beats PowerPoint. It opens in any browser, presents fullscreen, and embeds anything HTML embeds.

## When to use this skill

- "Make me slides / a deck / a presentation for X"
- "Tech talk on X"
- "Brief leadership on Y"
- "Walking deck for new hires on Z"
- "Lightning talk / brown-bag on W"
- Whenever the deliverable is sequential and visual but the user wants a URL, not a file

For decks intended for corporate distribution (board meetings, customer pitches), still consider .pptx. For internal tech talks and async sharing, prefer HTML.

## Output requirements

Keyboard-navigable: `→`/`space` for next, `←` for previous, `f` for fullscreen, `Esc` to exit fullscreen. Fixed 16:9 slide aspect ratio (or 16:10), centered with letterboxing on wider/narrower screens.

Each slide is a `<section>` with class `slide`. The active slide is shown; others hidden. URL hash (`#3`) updates with slide number so direct linking works.

Include a thin progress bar or slide counter (e.g., "4 / 17") in a corner.

## Core structure

1. **Title slide** — title, subtitle, presenter, date
2. **Hook / motivation** — why anyone should care
3. **Body slides** — the substance
4. **Recap** — the three things the audience should remember
5. **Q&A / closing** — call to action, contact info

Don't pad. A 15-minute talk is ~12–15 slides for tech, fewer for narrative. More than 30 slides for a short talk usually means the speaker is reading, not presenting.

## Slide types

### Title slide
Big serif or display font for the title. Subtitle smaller. Presenter name + date. No bullet points.

### One-idea slide
The default. One headline at the top, one visual or short prose body. The audience should be able to read everything in 5 seconds and then look at the speaker.

### Code slide
Monospace, generously sized. Highlight the line(s) being discussed. Don't put more than ~10 lines of code on a slide; if more is needed, split across slides with the cursor moving down.

### Diagram slide
Inline SVG diagram, big enough to read from the back of a room. Caption underneath, not crowded.

### Comparison slide
Two or three columns side-by-side. Use it sparingly; comparison slides eat reading time.

### Demo slide
Live HTML embedded right in the slide — a working button, a live chart, a small playground. The HTML deck's superpower.

### Section break
Just a phrase on a colored background. Resets attention before a new theme.

### Recap slide
Three bullets. The actual takeaways. Keep it short — the audience writes these down.

## Style direction

Pick a deliberate aesthetic and apply it consistently across slides. Defaults to avoid: bullet-heavy white-on-white, clip art, anything that smells like a corporate template.

Strong directions:
- **Editorial** — large serif headlines, generous whitespace, sparse color
- **Engineering** — monospace dominance, dark theme, single accent color
- **Brutalist** — heavy type, asymmetric layouts, bold flat color blocks
- **Documentary** — full-bleed photography (or geometric stand-ins), white type overlay

Pick one and commit. Mixed styles read as inconsistent.

## Speaker notes

For decks that will be presented live, support a presenter mode: pressing `n` toggles speaker notes (a sidebar showing notes for the current slide). Notes are written into `<aside>` inside each `<section>`.

## Building from source material

A common use is "build a deck from this codebase / this article / these notes". When doing this:

- Don't quote source text verbatim. Distill into one-idea-per-slide phrasing.
- Pull out the 3–5 strongest examples; don't try to cover everything.
- Generate diagrams to replace prose where possible.
- End with the "so what" — what the audience should do or remember.

## Anti-patterns

- Walls of bullets. If a slide needs more than 3 short bullets, it needs to be split or rewritten.
- Reading the slides aloud. Slides should support the speaker, not duplicate them.
- Text smaller than ~24pt body. Audiences squinting are audiences disengaging.
- Animations that don't carry meaning. A slide flying in just delays the content.
- Color schemes with insufficient contrast — projectors wash out everything.

## Example prompt

> Build me an HTML deck for an internal lightning talk on the new evaluation framework. 12 slides max, code-heavy in the middle, end with three takeaways. Use a monospace-dominant engineering aesthetic. Include speaker notes I can toggle.

Output: HTML deck with title slide, motivation, 8–9 body slides (mix of one-idea + code + one diagram), recap, and closing. Presenter mode with notes per slide. Keyboard navigation. Progress indicator in the corner.
