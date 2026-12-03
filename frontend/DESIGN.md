# Design record

**Register:** product (app UI) with an editorial landing page.
**Audience:** students, curious residents, and people checking local air quality.
**Personality:** calm, observational, trustworthy — a field notebook / weather almanac, not a SaaS dashboard.

## Principles
- Hairline rules and whitespace create structure; cards are used only where content is a discrete object (a source, a city).
- Numbers are the hero: serif display for headings, tabular figures for readings.
- Colour comes from the sky and land. One saturated accent at a time.
- Motion only for state (streaming text, loading); respects `prefers-reduced-motion`.

## Type
- Display: **Fraunces** (variable serif) — headings, big numbers.
- UI/body: **Source Sans 3** (humanist sans), 16px base, 1.55 line height.
- Scale (rem): 0.8125 · 0.9375 · 1 · 1.25 · 1.625 · 2.25 · 3.25.

## Colour tokens (WCAG contrast measured, not assumed)
| Token | Light | Dark |
|---|---|---|
| bg | `#F3F7F6` | `#0F1B1E` |
| surface | `#FBFDFC` | `#162428` |
| ink | `#1F3A34` (11.4:1 on bg) | `#E6EFEC` (15.0:1) |
| muted | `#4F6761` (5.6:1) | `#9DB4AE` (8.0:1) |
| primary | `#256762` (white text 6.6:1) | `#5FB5AD` (dark text 7.3:1) |
| accent (decor) | `#E0714F` | `#F08A6A` |
| accent-text | `#B8482A` (4.9:1) | `#F08A6A` (7.2:1) |
| sand | `#E8DCC4` | `#2C2B23` |

Notes from the contrast check: the first-draft teal `#2F7F79` was 4.4:1 on bg (below AA for text) so the darker `#256762` is used for text and buttons; the coral accent (2.9:1) is never used for body text on light.

AQI bands use the standard EPA hues as swatches only; the label is always text, so colour is never the sole signal.

## Signature motif
Thin, slightly irregular contour / isobar lines (SVG) behind the landing hero and empty states.

## Update: motion, glass and the landing page

The first version was deliberately plain; user feedback was that it lacked first impression and engagement, so this pass adds:

- **Glass surfaces** (`.glass`): translucent fill, backdrop blur and saturation, a one-pixel highlight, a glossy gradient and an occasional sheen sweep. Used on the auth cards, demo card, dashboard tiles and composer. Fill opacity is high enough that text keeps AA contrast over the coloured background.
- **Aurora** (`.aurora`): three blurred colour fields (teal, sky, apricot; deeper in dark mode) drifting slowly behind hero and auth screens.
- **Motion** (all disabled under `prefers-reduced-motion`):
  - Scroll reveal and word-by-word headline reveal using IntersectionObserver, fired once.
  - Content only starts hidden when JS has set a class before first paint, so nothing is invisible if scripts fail.
  - Streaming answers fade in new words only; history loaded from the server is static.
  - Count-up numbers, filling bars, a scripted hero demo with a replay button.
- **Weather-aware hero** on the dashboard: the sky gradient, sun/moon/stars, clouds, rain or snow follow the weather code and day/night, and text colour switches for contrast.
- **Trade-off acknowledged:** glass and gradients are common in generic AI-looking sites. They are kept tied to the subject (sky colours, contour motif, real data) rather than the usual purple gradient.
