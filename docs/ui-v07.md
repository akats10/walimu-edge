# Walimu Edge v0.7 — Classroom workspace

This frontend-only release retains the existing API, local history key, AI providers, curriculum retrieval and simulation components. No dependencies or remote assets are added.

- A restrained ivory and forest-green workspace with rust accents, local system fonts, serif page headings and locally defined SVG icons.
- Collapsible navigation, direct subject switching, segmented tutoring modes and a scrollable conversation with a dedicated composer. Enter submits; Shift+Enter inserts a newline.
- Compact answer controls, expandable source references and a bilingual translation panel. Local translation remains the default; Sunbird still requires explicit consent. Translation errors remain visible even when the controls are closed.
- Searchable lesson library with independent subject and term filters and links to the tutor and relevant simulations.
- Local intelligence status displays actual health fields, not synthetic performance data. The status button refreshes the backend and notes.
- All four v0.6 labs remain unchanged computationally; their layout and controls inherit the new visual style.

## Verify locally

From `frontend`, run `node --test tests/*.test.mjs`, then `npm.cmd run build` and `npm.cmd run dev` (Windows PowerShell). Keep the existing backend and Ollama running to test AI and translation. Check at desktop and phone widths, including keyboard navigation, sidebar toggling, the language panel, subject and mode changes, filtering, all simulations, streaming and cancellation. Disconnect internet and repeat the core workflow. A new chat still clears only the selected subject history after confirmation; it does not create a separate named conversation.

## Validation limits

Existing JavaScript tests cover calculation and math formatting, not interactive UI behavior. Full Next.js build and live browser checks are required on a machine with installed dependencies. The translation engine and its existing limitations are unchanged.
