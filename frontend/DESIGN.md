# Design record

**Register:** product (app UI) with an editorial landing page.
**Audience:** students, curious residents, and people checking local air quality.
**Personality:** clear, calm, trustworthy: white space and blue, like clean sky.

## Direction
- **Palette: white, blue and sky blue only** (plus red for errors and the standard EPA hues on the air-quality scale, which carry meaning).
- **No glass or frosted effects.** Surfaces are flat white panels with a thin blue-tinted border and a soft blue shadow. No transparency over blurred backgrounds.
- **Light theme only.** The earlier dark theme was removed to keep one consistent white-and-blue look.
- Numbers are the hero: serif display type for headings and big readings, tabular figures for data.
- Motion supports understanding (scroll reveal, streaming words, a scripted demo) and is disabled under `prefers-reduced-motion`.

## Type
- Display: **Fraunces** (variable serif, with italic for accent words).
- UI/body: **Source Sans 3** (humanist sans), 16px base, 1.55 line height.

## Colour tokens (WCAG contrast measured, not assumed)
| Token | Value | Notes |
|---|---|---|
| bg | `#FFFFFF` | page |
| surface | `#F3F9FE` | sidebar, section bands |
| tint | `#E0F2FE` | chips, user bubbles, active nav (sky 100) |
| ink | `#0B2545` | 15.4:1 on white, 13.4:1 on tint |
| muted | `#4A6078` | 6.5:1 on white, 5.7:1 on tint |
| primary | `#1D4ED8` | white text on it 6.7:1; as text on white 6.7:1 |
| primary-hover | `#1741B0` | white text 8.7:1 |
| accent (sky) | `#0284C7` | decoration and large elements only (4.1:1 on white) |
| accent-text | `#0369A1` | sky for small text: 5.9:1 on white, 5.2:1 on tint |
| line | `#D6E4F3` | borders and dividers |
| danger | `#B42318` | errors, 6.6:1 on white |

Sky blue `#0284C7` fails AA for body text, so small sky text uses `#0369A1`.

## Weather-aware hero (dashboard)
The sky gradient follows the weather code and day/night: pale sky for clear days, deep blue for night, slate-blue for rain, near-white blue for snow and fog. Text colour switches (navy on light skies, white on dark ones). A sun, moon and stars, drifting clouds, rain or snow are drawn with CSS only.

## Signature motif
Thin, slightly irregular contour / isobar lines (SVG), slowly rotating behind hero and auth screens, with one sky-blue ring.
