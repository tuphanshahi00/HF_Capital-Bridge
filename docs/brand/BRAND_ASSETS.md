# Capital Bridge brand asset inventory

**Last inspected:** 25 December 2026.

## Source artwork

`frontend/public/brand/capital-bridge-official.png` is identified by the asset README as the official artwork supplied by the team. The accompanying SVG files are traced from this artwork; use those supplied files rather than redrawing the identity.

## Available assets

- Full logo: `logo-full.svg`, `logo-full-white.svg`, PNG equivalents.
- Stacked logo: `logo-stacked.svg`, `logo-stacked-white.svg`, PNG equivalents.
- Horizontal logo: `logo-horizontal.svg`, `logo-horizontal-white.svg`, PNG equivalents.
- Symbol: `symbol.svg`, `symbol-white.svg`, PNG equivalents.
- Wordmark: `wordmark.svg`, `wordmark-white.svg`, PNG equivalents.
- App/icon assets: `icon-tile.svg`, `icon-tile-512.png`, `icon-maskable-512.png`.
- Site assets: root favicons, `app-icon-512.png`, `apple-touch-icon.png`, `og-image.png`, and `site.webmanifest`.

SVG assets are preferred for scalable UI usage. The light-background variants use dark navy/ink in place of white; `-white` variants are intended for dark surfaces.

## Current web visual tokens

The current `frontend/src/styles/base.css` defines a light canvas (`#F3F5F2`), white surfaces, dark olive (`#233022`), forest green (`#1E4D3B`), sage (`#4B8366`), soft mint (`#E7F2EC`), charcoal ink, muted text, and hairline borders. Display typography uses Montserrat Variable and body typography uses Inter Variable.

## Stage 12B mobile palette decision

The official `logo-full.svg` artwork explicitly defines deep navy `#06183F` and a blue/cyan gradient from `#0A7CF0` to `#12B4FF`, with supporting blue `#0A78EA` to `#1A8BFF`. This is consistent with the blue-and-white direction in the Stage 12 handoff. Stage 12B therefore uses the official navy/blue/cyan artwork as the mobile brand reference. The solid primary action shade is `#0A65D6` for white-label contrast.

The current web CSS remains green/olive and was not modified in Stage 12B. A web-wide palette migration is a separate scope and must be planned and regression-tested; the supplied logo assets must not be redrawn or arbitrarily recolored.


## Stage 12B native asset integration (26 December 2026)

The recovered `mobile/assets/` now uses the latest `frontend/public/app-icon-512.png`, `brand/icon-maskable-512.png`, `brand/icon-tile-512.png`, and horizontal logo assets. The four existing onboarding illustrations were preserved. The native theme adapter reads the shared design token module; the mobile UI no longer uses the older forest/olive palette.
