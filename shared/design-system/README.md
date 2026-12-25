# Capital Bridge shared design foundation

This directory is the framework-neutral source of design tokens and primitive component contracts for the Stage 12 mobile experience.

- `tokens.ts` — semantic palette, type scale, spacing, shape, elevation, layout, motion, layering and accessibility tokens.
- `contracts.ts` — typed contracts for reusable controls and feedback primitives. These are contracts, not rendered components.
- `index.ts` — public exports for future platform adapters.

## Branding

The palette is based on the supplied official SVG artwork (`frontend/public/logo-full.svg`): navy `#06183F` and the logo's blue/cyan gradient (`#0A7CF0` to `#12B4FF`). The solid primary action color is intentionally darkened to `#0A65D6` so white button labels meet the WCAG AA 4.5:1 text-contrast target. The bright logo blue and cyan are accent colors, not default small-text colors on white.

The existing web theme is not changed by this package. Native components must use the official logo assets; do not redraw or recolor the mark.

## Native integration

When the original React Native/Expo package is recovered, import the public API from this directory and configure Metro to watch/resolve the shared workspace directory if the app's existing monorepo configuration requires it. Apply device safe-area insets at the screen shell, not by hard-coding a device-specific inset in these tokens. Load the named Montserrat and Inter font files through the native app's approved asset pipeline before relying on them; until then, use the platform system fallback.

Do not treat these contracts as permission to scaffold a replacement native application. The app source is still absent from the current project archive.
