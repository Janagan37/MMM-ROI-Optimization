# Dashboard redesign: design

## Intent
A senior colleague will show this dashboard to a client. It should look finished, read quickly on a
shared screen, and never show a figure that looks wrong.

## Goals
- One shared layout on every page: header, page title, filter row, number tiles, charts, tables.
- Light and dark themes, switchable from the header.
- New font, calmer background, one accent colour, icons in the menu.
- Fix the three logic problems below.
- Works on laptop, projector (1280px) and phone.

## Non-goals
- No new features, pages or model changes. Same routes, filters, downloads and API behaviour,
  apart from the one added reach field.
- No sign-in or accounts.

## Anti-goals
- Hiding that the data is synthetic. A client must be able to see that on every page.
- A restyle that breaks sorting, filtering, CSV download, keyboard use or the text size setting.

## Approaches
1. **Light console with sidebar.** Easiest to read; weaker in a dim room.
2. **Dark executive with sidebar.** Striking on a projector; dense tables are harder to read.
3. **Top tabs, full width.** More room for tables; eleven pages do not fit well in tabs.

**Chosen (by the user): 1 and 2 together**, as the light and dark themes of one sidebar layout.

## Design

### Theme
- Colours are CSS variables. Light: page `#f6f7f9`, surface `#ffffff`, text `#14171f`, accent `#2456d6`.
  Dark: page `#0f1420`, surface `#171e2d`, text `#eef1f7`, accent `#7aa2ff`.
  One accent hue in both, so the product looks the same in either theme.
- First visit follows the computer's setting. A sun/moon button in the header overrides it, and the
  choice is saved in the browser. Settings offers System, Light and Dark.
- Charts, tooltips, landing page and form controls all use the same variables.

### Font
Inter, self-hosted (`@fontsource-variable/inter`), replacing Public Sans. Tabular figures for numbers.

### Layout
- **Sidebar** (232px): product name, grouped links with one-colour icons, Settings at the bottom.
  Collapsible as now; a drop-down menu on phones.
- **Header**: menu button, policy search, "Synthetic data" chip, theme button, profile.
- **Synthetic data**: the large banner becomes the header chip. Clicking or focusing it shows the
  full sentence. The footer keeps saying it too.
- **Page head**: title and one-line description.
- **Filters**: one slim row with short controls; wraps only on narrow screens.
- **Tiles**: compact, in a grid that does not leave a lone tile on its own row.
- **Cards**: plain title, thin border, no tinted header band, no hover shadow.
- **Tables**: first column stays in view while scrolling sideways, so wide tables remain readable.

### Logic fixes
1. **Large counts** use Indian units (K, L, Cr) without stacking them: "1,100 Cr", never "1.1KCr".
2. **Reach** is shown as average weekly reach, not every week added together.
3. **Loading** placeholders on Budget optimization (and any page that loads outside the shared
   loader), so it never looks empty.

## Checking
- Backend test for the weekly reach figure; a small check for the number format.
- Every page opened in the browser in both themes, at 1280px and phone width, with no console errors.

## Left to the builder
Exact spacing, sizes, icon drawings and the dark chart palette, checked for readable contrast.
