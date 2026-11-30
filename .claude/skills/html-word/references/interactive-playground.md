<!-- Adapté de f-labs-io/agent-html-skills v1.4.0 (html-interactive-playground), licence MIT : voir ../LICENSE -->

# HTML Interactive Playground

Some values are easier to find by feel than by reasoning — animation timings, easing curves, color combinations, threshold values, layout dimensions. A playground turns the parameter space into a UI: sliders for continuous values, dropdowns for discrete ones, live preview, and a Submit button.

This is the two-way interaction pattern: the user explores in the browser, then submits what worked back to the agent to apply for real.

## When to use this skill

- "Help me tune X" / "Find the right value for Y"
- "Try different settings for Z and let me pick"
- "I'm not sure what value should be / what feels right"
- "Build a playground for X"
- Any time the user is in "I'll know it when I see it" territory

## Output requirements

Real-time updating preview as the user manipulates controls. One Submit button that calls `submitToClaude` with the tuned values — the receiving agent reads the standard envelope and applies them.

Critical: the playground must work without explanation. Sliders should be labeled, ranges should be sensible, defaults should be the user's current values (or reasonable starting points).

## Core structure

1. **Title** — what's being tuned, in plain language
2. **Preview area** — the thing the parameters control, prominently shown
3. **Controls** — sliders/dropdowns/toggles for each parameter
4. **Current values display** — show the chosen values as code/data, updating live
5. **Submit button** — one button only. Calls `submitToClaude` with the chosen values in the standard payload envelope. The receiving agent extracts whatever shape it needs (CSS variables, JSON, JS object) from the envelope when responding — no need for parallel "copy as CSS" / "copy as JSON" buttons on the page.
6. **Reset** — back to defaults

## Patterns

### Pattern A: Single-component tuner

One thing on stage (a button, a card, an animation). Every parameter exposed as a control. Live preview front and center. Used for animation tuning, component styling, hover effects.

Layout: stage at top or left, controls grouped at bottom or right. Group related controls under headers ("Timing", "Visual", "Behavior").

### Pattern B: Algorithm parameter explorer

For non-visual parameters (debounce window, retry count, batch size, threshold). The "preview" is a synthetic visualization of what the algorithm does — a chart, a simulated event stream, a metric. Show the resulting behavior, not just the inputs.

### Pattern C: Value picker for text-painful values

Color pickers, easing curve editors, regex testers, cron schedule pickers, crop region selectors. The control IS the preview — manipulate the value visually, see it applied immediately.

### Pattern D: Multi-parameter sweep

For when the user wants to compare a grid of combinations. Lock most values, vary 1–2, see the cross-product. Useful for "how does this look at different sizes" or "what happens at different concurrency levels".

## Control conventions

- **Sliders** — continuous numeric values with sensible min/max. Show current value next to the label.
- **Dropdowns** — discrete options where order doesn't matter
- **Segmented buttons** — discrete options where it's nice to see all at once (e.g., "spring | ease-out | linear")
- **Toggles** — booleans
- **Number inputs** — when the range is large or the user wants to type
- **Color inputs** — `<input type="color">` for color, plus a hex display

Always show the current value as text next to (or under) the control. Numbers without units are confusing — include "ms", "px", "%" labels.

## Submission shape

The envelope's `data` object should carry both the raw values and a short context string so the receiving session knows what to do with them:

```js
submitToClaude({
  skill: 'html-interactive-playground',
  kind:  'tuned-params',
  data: {
    target: 'checkout button hover/press animation',
    params: { duration_ms: 220, scale: 1.04, shadow_px: 8, easing: 'cubic-bezier(0.34, 1.56, 0.64, 1)' },
    note:   'Apply to CheckoutButton.tsx',
  },
  version: 1,
});
```

`target` and `note` give the receiving agent context; `params` is the structured truth. Don't fork this into a separate "copy as prompt" button — the JSON envelope IS the export.

## Anti-patterns

- Sliders with no value displayed. The user can't tell what they picked.
- Defaults that don't match the user's actual current setup. They'll spend the first minute resetting.
- Preview that updates only on button-click. Live updates are the whole point.
- Playgrounds without a Submit button. Without it, the user has to manually transcribe values, which defeats the purpose.

## Example prompt

> Build me a playground for tuning the debounce on our search input. I want to see synthetic keystroke events fire and the resulting query firing pattern. Sliders for debounce ms, leading/trailing edge, max wait. Submit button to send the params back.

Output: HTML file with a synthetic keystroke generator at top, a timeline showing keystrokes vs query fires below, three sliders + two toggles for the debounce parameters, and a Submit-to-Claude button.

Submit wire-up (see `## Submit pipeline` below): inline `${CLAUDE_PLUGIN_ROOT}/assets/submit-handler.js`, then call:
```js
submitToClaude({
  skill: 'html-interactive-playground',
  kind: 'tuned-params',
  data: {
    target: 'search-input debounce',
    params: { debounce_ms: 220, leading: false, trailing: true, max_wait_ms: 800 },
    note:   'Apply to SearchInput.tsx',
  },
  version: 1,
});
```
