<!-- Adapté de f-labs-io/agent-html-skills v1.4.0 (html-design-prototypes), licence MIT : voir ../LICENSE -->

# HTML Design & Prototypes

HTML is the fastest design surface available — instant feedback loop, real layout engine, real typography, real interaction. Use it to sketch designs even when the production target is React Native, Swift, or anything else. The translation from HTML+CSS to the final framework is mechanical; the design exploration is what's hard.

## When to use this skill

- "Design / mock / prototype a [component, screen, animation, transition]"
- "Help me visualize how X should look"
- "Try a few directions for the [hero, card, modal, button]"
- "Tune this animation / interaction"
- "Build a quick playground for the [tooltip, dropdown, picker]"
- Whenever the user is in the design-thinking phase, even if the final target is non-web

## Output requirements

Real CSS, no Tailwind unless asked. Real fonts via Google Fonts. Real animations via CSS transitions/keyframes or the Web Animations API.

For interactive prototypes, always include a **Submit button** (calls `submitToClaude`) that sends the chosen values back to the agent in the standard payload envelope, ready to apply to the real component:

```js
submitToClaude({
  skill: 'html-design-prototypes',
  kind: 'tuned-component',
  data: { component: 'CheckoutButton', params: { duration: '220ms', scale: 1.04, shadow: '8px', easing: 'spring' } },
  version: 1,
});
```

## Patterns

### Pattern A: Component playground

A single component on a stage, surrounded by sliders/dropdowns/toggles for every parameter that's worth tuning. Live preview updates as values change. Always end with a Submit button.

Layout convention: stage on the left (or top), controls on the right (or bottom). Reset button. Show current values in a code panel that updates live.

### Pattern B: Variant grid

A grid of one component in many configurations — sizes, states (default/hover/active/disabled), variants (primary/secondary/ghost), themes (light/dark). Useful for design system documentation and for spotting inconsistencies.

### Pattern C: Animation tuner

Specifically for animations. Sliders for duration, easing, scale, opacity, etc. A "play" button to replay. Show the resulting CSS keyframes or transition string in a code block. Copy button on the code.

### Pattern D: Side-by-side comparison

Two or three variants of the same screen/component side by side, each with a label describing the tradeoff it makes. Useful when the user is undecided. Add a "vote" control that records the chosen variant; the Submit button sends the choice back.

### Pattern E: Multi-screen flow

A horizontal strip of mock screens showing a user flow. Click a screen to zoom. Useful for onboarding, checkout, signup flows. Each screen is a real responsive layout, not a screenshot.

## Style direction

Pick a deliberate aesthetic before starting. Don't default to generic AI styling (Inter font, purple gradient, three-card hero). Match the aesthetic to the product domain — utilitarian for dev tools, lush for consumer, editorial for content.

Use distinctive type pairings. Some defaults that aren't generic and are all available on Google Fonts: Fraunces + Geist · Instrument Serif + IBM Plex Sans · Newsreader + DM Sans · Spectral + Outfit. (Avoid commercial-only families like GT Sectra or Söhne unless the user has a license; they break the "Google Fonts only" rule from the foundation.)

## Anti-patterns

- Lorem ipsum content. Use realistic content — real-sounding names, real-shaped data — so the design is judged in context.
- Static mockups for things that need motion. If hover/transition matters, prototype it.
- Ten variants when three would do. Distinct, contrasting variants beat a continuum of near-duplicates.
- Forgetting the Submit button. Without it, the playground is a dead-end.
- Silently choosing `AskUserQuestion`'s `preview:` chips over a real HTML prototype for a UI direction question. Chips are monospace text and cannot show color, type, spacing, motion, or interaction. Ask "quick inline chip or a real HTML prototype?" and honor the answer — the moment you are about to fill `preview:` with a UI mockup is the trigger, whatever the request was called ("simulate", "demo", "mock up", "quick decision" name the surface, not an exception).
- Underweighting the cost asymmetry: asking is one question; skipping when the user wanted HTML is a full redo.

## Example prompt

> I want to prototype a new checkout button — when clicked it does a play animation and then turns purple quickly. Create an HTML file with sliders for duration, scale, shadow, and easing. End with a Submit button that sends the parameters that worked well back to you, so you can apply them to the real component.

Output: HTML file with the button on stage, four sliders, a play button, live CSS displayed in a code panel, and a Submit-to-Claude button at the bottom.

Submit wire-up (see `## Submit pipeline` below): inline `${CLAUDE_PLUGIN_ROOT}/assets/submit-handler.js`, then call:
```js
submitToClaude({
  skill: 'html-design-prototypes',
  kind: 'tuned-component',
  data: {
    component: 'CheckoutButton',
    params: { duration: '220ms', scale: 1.04, shadow: '8px', easing: 'cubic-bezier(0.34, 1.56, 0.64, 1)', final_color: 'rebeccapurple' },
    note:   'Apply to the real CheckoutButton component',
  },
  version: 1,
});
```
