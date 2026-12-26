# Stage 12B — Mobile design foundation

**Implementation date:** 25 December 2026  
**Status:** PARTIAL — shared tokens and typed component contracts implemented; native rendered components blocked by the absent mobile project.

## 1. Scope and boundary

Stage 12B establishes a reusable, framework-neutral design foundation for the planned Capital Bridge mobile experience. It does not replace the existing React/Vite website and does not scaffold a new React Native/Expo application.

The latest project archive still has no `mobile/` directory, Expo app, EAS configuration, Android project or iOS project. Therefore, platform-native rendered components, app-specific font loading, safe-area adapters and Android/iOS visual tests cannot be implemented or verified in this stage without either recovering the original mobile source or receiving an explicit greenfield-app decision.

## 2. Brand decision and source

The official source artwork is `frontend/public/logo-full.svg`. Its SVG defines:

- Deep navy: `#06183F`
- Blue gradient: `#0A7CF0` to `#12B4FF`
- Supporting blue: `#0A78EA` to `#1A8BFF`

This aligns with the blue-and-white fintech direction in the Stage 12 handoff. The official logo and icon artwork are retained unchanged.

The solid action color is `#0A65D6`, a darker action shade derived from the supplied brand blue. White text on this shade measures 5.46:1 contrast, meeting the 4.5:1 WCAG AA target for normal-sized text. The bright logo blue and cyan remain accents and must not be used for small white-background text where contrast is insufficient.

The existing web design tokens in `frontend/src/styles/base.css` and current web screens were not changed in Stage 12B. Their green/olive palette remains as-is until a separately scoped web-brand migration is approved and regression-tested.

## 3. Files added

| File | Purpose |
|---|---|
| `shared/design-system/tokens.ts` | Typed source of truth for colors, typography, spacing, radii, borders, elevation, layout, motion, navigation, layering and accessibility. |
| `shared/design-system/contracts.ts` | Framework-neutral contracts for Button, TextField, Card, Header, StatusBadge, NavigationDestination, ModalSheet and feedback states. |
| `shared/design-system/index.ts` | Public exports for platform adapters. |
| `shared/design-system/README.md` | Usage, branding and future Metro/native integration notes. |
| `scripts/stage12b-design-tokens.test.mjs` | Dependency-free checks for brand values, contrast, tap target sizes and token consistency. |

## 4. Token system

### Color semantics

| Token | Value | Use |
|---|---|---|
| brand navy | `#06183F` | Primary brand dark surface and dark-mode-ready anchor |
| brand blue | `#0A7CF0` | Official logo blue and visual accents |
| primary action | `#0A65D6` | Primary buttons, links and selected controls |
| brand cyan | `#12B4FF` | Decorative/illustrative accent; not small text on white |
| canvas | `#F4F7FB` | Main application background |
| surface | `#FFFFFF` | Cards, sheets, fields and navigation surfaces |
| primary text | `#071833` | Headings and body text |
| secondary text | `#4D5D75` | Supporting content |
| muted text | `#66758A` | Captions and metadata where still readable |

Semantic status colors are defined for success, warning, danger and information, each with a foreground and pale background. Status must never be communicated by color alone; pair it with text and/or an icon.

### Typography

The type scale is semantic: display, H1–H3, title, body, body-small, caption, micro and button. Montserrat is the display family and Inter is the body family, consistent with the existing frontend font choices. The native app must load approved font files through its own asset pipeline; these names are not proof that native fonts are installed.

### Layout and interaction

- Four-point base spacing scale, from 4 to 80 dp.
- Semantic radii from 8 dp fields to 20 dp cards and 24 dp large sheets.
- Screen gutters: 20 dp standard, 16 dp compact.
- Standard button height: 48 dp; large button height: 56 dp.
- Text-field minimum height: 52 dp.
- Minimum interactive target: 48 dp.
- Five main navigation destinations: Home, Explore, Projects, Updates and Profile.
- Safe-area insets are supplied by the platform at the screen shell; device-specific insets are not hard-coded in shared tokens.

### Motion and elevation

Motion durations are 120/180/240 ms with explicit reduced-motion support. Elevation uses a small set of semantic levels and stores Android elevation and iOS shadow parameters separately for platform adapters. Avoid ornamental motion and large ambient shadows.

## 5. Component contracts and implementation specification

The typed contracts are framework-neutral. The following render rules must be applied when native components are implemented:

| Primitive | Required variants and behavior |
|---|---|
| Button | Primary, secondary, tertiary and destructive; small/medium/large; pressed, disabled and loading states; visible label; loading must not allow duplicate submission. |
| TextField | Label, value, placeholder, helper/error text, required state, keyboard type, secure-entry mode, focused/invalid/disabled/read-only states; errors announced accessibly. |
| Card | Default, interactive and selected emphasis; consistent padding and hairline border; interactive cards expose role/label and pressed feedback. |
| Header | Title, optional subtitle, back action and trailing action; minimum 56 dp before safe-area inset. |
| StatusBadge | Success, warning, danger and info; includes a text label and optional icon. |
| Bottom navigation | Exactly five user-facing destinations; role/capability-aware visibility; active state and optional count badge; never expose Reviewer, Finance Admin or Super Admin tools as ordinary tabs. |
| Modal/Sheet | Accessible title, dismiss action, predictable focus behavior and platform back handling; sheet handle is decorative, not the only dismissal control. |
| Skeleton | Reserves final content geometry; announces loading at the parent level rather than for every skeleton block; static fallback for reduced motion. |
| Empty/Error/Offline | Clear explanation and an action only when the action is supported; retry must call the real data operation; offline is distinct from unauthenticated. |
| Form validation | Field-level messages, summary where useful, preserve entered data after recoverable errors, and do not rely on color alone. |

## 6. Accessibility rules

1. Respect system text scaling and Dynamic Type; do not clip essential labels at larger sizes.
2. Apply at least 48 dp interactive targets and include accessible labels/hints for icon-only actions.
3. Ensure focus order follows visual order and returns sensibly after sheets/modals close.
4. Announce submission, loading completion, errors and status changes without repeatedly announcing decorative content.
5. Respect reduced-motion preferences and avoid essential meaning conveyed only through animation.
6. Preserve 4.5:1 contrast for ordinary text and 3:1 for large text/essential non-text UI boundaries; verify rendered component combinations after implementation.
7. Handle keyboard avoidance and input focus on Android/iOS; do not cover the active field with the keyboard.

## 7. Verification performed

Command:

```bash
node --experimental-strip-types --test scripts/stage12b-design-tokens.test.mjs
```

The test suite checks the official artwork values, white-on-primary-action contrast, primary/secondary/muted text contrast on white, minimum touch-target values, spacing order, body line-height, button sizing, reduced-motion support and the five destination keys.

Additional regression commands are recorded in `docs/IMPLEMENTATION_VERIFICATION.md`. No frontend screen, API, backend permission, database or payment code was modified.

## 8. Remaining Stage 12B work

| Item | Status | Reason |
|---|---|---|
| Cross-platform semantic tokens | PASS | Implemented in `shared/design-system/tokens.ts`. |
| Typed primitive contracts | PASS | Implemented; contracts do not render UI. |
| Official palette alignment | PASS | Based on exact colors in the official SVG artwork and handoff direction. |
| Accessibility and sizing rules | PARTIAL | Token requirements/specification defined; rendered native controls not yet testable. |
| Native Button/Field/Card/Header/Badge components | BLOCKED | No React Native/Expo source exists in this archive. |
| Bottom navigation and sheet components | BLOCKED | Requires the existing native navigation/container architecture. |
| Native font loading and safe-area adapter | BLOCKED | Requires the native application and its asset/build configuration. |
| Android/iOS visual, keyboard and screen-reader tests | BLOCKED | No native app or device/emulator build is available. |
| Web theme migration | NOT IN SCOPE | Preserve the existing web app; do not make an unapproved global redesign. |

## 9. Next gate

Recover and inspect the original mobile project, or explicitly authorize creation of a new React Native/Expo application. Once the mobile source is present, integrate these tokens through that app's actual architecture, implement the rendered primitives, and add native component/visual/accessibility tests before starting Stage 12C screen work.


## 10. Recovered-app continuation — 26 December 2026

The original app source has now been recovered from the separately supplied older archive and integrated into `mobile/`. The Stage 12B token system is connected through `mobile/src/theme.ts`, which imports `shared/design-system/tokens.ts`. A Metro monorepo watch-folder config enables the cross-folder token import. The native app icon, adaptive icons and horizontal logo now use assets from the latest project.

Native primitives have been implemented in `mobile/src/components/ui.tsx` and `mobile/src/components/design-system.tsx`. The implementation includes accessible controls, 48 dp tap targets, 52 dp form fields, reduced-motion-aware animation, semantic statuses, sheets, headers, cards and loading/empty/error/offline feedback. The session refresh logic retains an in-memory session through transient connectivity/server failures, and the mobile data hook ignores out-of-order responses.

Verification and limitations are recorded in `docs/STAGE12B_MOBILE_INTEGRATION.md`. Dependency-complete typecheck, Expo Doctor, Android/iOS builds, session-cookie persistence, push delivery and device accessibility remain **NOT RUN/BLOCKED**; the source recovery and Node-based design/API contract tests do not prove device behavior.
