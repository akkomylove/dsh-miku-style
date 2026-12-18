<div align="center">

# Hatsune Miku · MIKU 39

**An unofficial Hatsune Miku fan theme for DeepSeek Harness**

MIKU / 39 · a desktop stage for the electronic diva

</div>

<p align="center">
  <a href="README.en.md">English</a> · <a href="README.md">简体中文</a> · <a href="docs/MIKU.md">Theme notes and previews</a>
</p>

<p align="center">
  <img src="docs/miku/preview-light.png" alt="Hatsune Miku theme · light home" width="100%">
</p>

This package is a fork of [dsh-claude-style](https://github.com/Nwflower/dsh-claude-style) 0.23.4's MIT-licensed source. It keeps that theme's layout, motion and settings, and adds a Hatsune Miku brand style, palette and chibi mascot. It is a personal fan theme and has no affiliation with or endorsement from Crypton Future Media or DeepSeek.

## Preview

[Light home](docs/miku/preview-light.png) · [Dark home](docs/miku/preview-dark.png) · [Seated idle](docs/miku/preview-sit.webp) · [Desk work](docs/miku/preview-working.webp) · [Pondering](docs/miku/preview-thinking.webp) · [Startled](docs/miku/preview-exclaim.webp) · [Stage song](docs/miku/preview-music.webp) · [Success finale](docs/miku/preview-happy.webp) · [Running icon](docs/miku/preview-running-icon.png) · [Status icons](docs/miku/preview-status-icons.png) · [Data palette](docs/miku/preview-data-palette.png) · [Turn rail · light](docs/miku/preview-nav-light.png) · [Turn rail · dark](docs/miku/preview-nav-dark.png) · [Host settings · light](docs/miku/preview-host-settings.png) · [Plugins](docs/miku/preview-pages-plugins.png) · [Plugin market](docs/miku/preview-pages-marketplace.png) · [Automations](docs/miku/preview-pages-automation.png) · [Context insight](docs/miku/preview-pages-context.png) · [Running options](docs/miku/preview-running-options.png) · [Theme settings](docs/miku/preview-settings.png) · [Dark settings](docs/miku/preview-settings-dark.png) · [Theme-style cards](docs/miku/preview-brand-cards.png) · [Context meter · light](docs/miku/preview-context-light.png) · [Context meter · dark](docs/miku/preview-context-dark.png) · [Motion previews · light](docs/miku/preview-motion-light.png) · [Motion previews · dark](docs/miku/preview-motion-dark.png) · [Settings tabs · light](docs/miku/preview-settings-tabs.png) · [Settings tabs · dark](docs/miku/preview-settings-tabs-dark.png) · [Narrow window](docs/miku/preview-narrow.png) · [Narrow 390 · light](docs/miku/preview-narrow-light-390.png) · [Narrow 390 · dark](docs/miku/preview-narrow-dark-390.png) · [Narrow 560](docs/miku/preview-narrow-light-560.png)

## What is in the theme

- **Brand style** — Settings → Hatsune Miku → Theme style now offers a third card beside DeepSeek and Claude. It uses an original `39` + twin-tail mark and a Chinese/English wordmark.
- **MIKU palette** — a pale teal light canvas and a deep ink-teal dark canvas. The `#39C5BB` brand colour is the starting point; links and text use darker, contrast-checked teals and magenta is reserved for small accents. The default context-meter ramp now runs from aqua through iris to magenta, and the pie, ring, percentage readout and popover share those colours in place of the old red-brown warning tones. Ten categorical colours move from aqua and ice blue through iris, magenta, mint and coral; both themes pass contrast and colour-distance checks and drive the home model stats, heat grid, context legend, chips and session-detail cards, while warnings and errors keep the host's semantic colours. Light and dark follow the system and the palette manager still works.
- **Hatsune Miku typography** — Appearance → Typefaces gains a **Miku** preset as the default. It uses the bundled Inter for display, prose and UI and JetBrains Mono for code and readouts, so it no longer depends on the optional Anthropic faces or shows the missing-font note. The old Claude, system-sans, host-default and custom stacks remain selectable.
- **A full stage** — the light canvas layers pale aqua and magenta lights over a fine grid, and the dark canvas is an ink-teal night with a dotted field. The home headline becomes a bold aqua gradient; the dashboard, stat tiles and heat grid become glass and aqua steps; the sidebar's New conversation key is a lit aqua CTA and the chosen row gets an aqua bar and gradient; menus and popovers carry an aqua rim, twin-tail gradient crest and glass fill; settings cards, switches and segments share the same luminous aqua keys.
- **Hatsune Miku settings tabs** — the six tabs sit on a frosted aqua mixing deck with a `39` emblem and a small `MIKU` wordmark on the left. The active tab rides a luminous aqua slider with a frosted icon tile, punctuated by a magenta dot. Narrow columns fold the tabs into a 3×2 grid; switching to Claude or DeepSeek restores the neutral segmented strip.
- **Narrow screens and phones** — below 480 pixels the theme-style preview cards become one column while the six settings tabs stay 3×2 and segmented controls wrap in their rows. The search category strip scrolls sideways, footer shortcuts wrap and the input stays at least 16 pixels so mobile browsers do not zoom. Conversation view tabs keep the host's overflow menu, composer controls follow the host's own narrow ladder, the Miku mascot scales to 84% and steps up to the composer's top edge, and status icons shrink to 18 pixels.
- **Host settings dialog** — the account-and-balance, general settings and other host pages get the same aqua mixing desk on the left: the current page rides a luminous aqua pill and hovering leaves a thin wash. The Open config file key turns into aqua glass, the close key gets a soft hover, and account and settings cards share fine aqua rims and a light glass fill while tabs, inputs and switches keep their host behaviour.
- **Plugins, market and statistics pages** — the Plugins page turns its Installed / Plugin market / Connectors / Discover tabs, experimental list, icon tiles and buttons into aqua glass with gradient selection. The plugin market gets a glass head, search field, category pills, catalogue cards, install keys and pager. Automation filters, search fields and task rows, and the context-insight metric cards, range controls, session cards and charts all adopt the Miku palette; chart series read the same ten-colour data disk as the dashboard. The code-review split pane, empty hint and semantic error notices sit on the same pale glass background.
- **Conversation, input and stage motion** — the hero and in-chat composer get an aqua-to-magenta light strip, an aqua focus halo and an aqua send key with a magenta stop key; user bubbles are aqua-glass lyric bubbles, while quotes, inline code, code blocks, tables, tool and process rows and question cards follow the same palette. While generating, the three-dot loader, sweep and gradient wash, sidebar running lamp and ring, running-title glint, overtime badge, message-arrival motion, glow-stick caret and context ring all switch to Miku's aqua, ice and magenta. On a running conversation the old breathing dot at the left is now a tiny twin-tail Miku icon that hops from side to side, with her headset and a magenta note still readable at 20 pixels; an unread answer gets a twinkling smiling icon, and a question waiting for the reader gets a tilted, questioning one, with a magenta note ahead of the overtime badge. The top Conversation / Trace / Context / Team / Statistics tabs get a short aqua-to-magenta underline, the settled turn capsule becomes a light stage strip, and the search pane, consent pill, top effort chip and back-to-end button share the same glass and magenta accents. The Motion settings card shows the running choice as **Miku icon**, while the spinning ring and title shimmer options keep their own looks. Streamed answers fade in through aqua before settling into their reading colour, and every motion still honours the Reduced animation setting.
- **Animated chibi Miku mascot** — the composer's top edge shows a frame-by-frame character rigged from the user's pose references. The pack contains 14 actions and 340 frames: idle, dozing and waking use the seated reference with boots dangling and gently swinging; work states all share the desk scene — focused writing (`working`) with a scribbling pen hand and nodding head, chin-on-hand pondering (`thinking`) with a tilted head and thought sparkles, and startled exclamation (`error`, also used for notifications) with raised hands, wide eyes, a sweat drop and a popping exclamation mark; the typing state now also uses desk writing instead of the retired holographic keyboard. Stage song uses the microphone pose with a grooving sway, a light bounce and floating notes; the success finale uses the peace-sign pose with closed-eye cheer, hops and floating hearts and sparkles. Humming, curious head tilt, poke, giggle tickle and dangling drag complete the set. All 30 scenes map onto these 14 actions; while idle she rotates between humming, a curious tilt and a little walk, and while waiting for the reader she tilts her head curiously. Working, thinking, errors, sleep and dragging keep their own poses, and hidden pages or Reduced motion suppress the idle extras.
- **Existing personalisation remains** — the username `AKKO`, Sodium rendering and the other Claude Style settings continue to work. Claude and DeepSeek styles remain available for switching back.
- **Turn navigation and auxiliary panels** — the left turn rail becomes a small aqua setlist: resting ticks fade from aqua to ice, the current turn carries an aqua-to-magenta tick and soft glow, and its hover card uses the same marks. Retract, edit, rerun and history buttons become aqua-glass keys while delete keeps the host's error red; rewind and revision-history dialogs, the mascot balance bubble, the character workshop and the studio share the same glass, twin-tail gradient crest and monospaced figures. The inline message editor adds an aqua focus halo and caret with a thin-glass cancel pill and an aqua-gradient save key; revision rows, hover wash and the current-version mark follow the same palette.

## Install

The recommended installation uses the prebuilt `dist` branch on GitHub, so no clone or local build is needed. The example `web` can be replaced by your own profile name (the desktop client usually uses `desktop`):

```bash
dsh plugin --profile web add akkomylove/dsh-miku-style#dist
```

Restart DeepSeek Harness after installation, then follow the steps below to pick the theme style.

The package is not yet published to npm. You can also build from source and install the checkout; Node.js and npm are required:

```bash
git clone https://github.com/akkomylove/dsh-miku-style.git
cd dsh-miku-style
npm install
npm run build
```

After the build, install this checkout into your DSH profile with the bundled plugin command. Replace the value after `file:` with the absolute path to the checkout, using `/` as the separator; on Windows, for example, `file:C:/Users/you/dsh-miku-style`:

```bash
dsh plugin --profile web add file:<absolute-path-to-checkout>
```

Restart DeepSeek Harness, then follow the steps below to open the Hatsune Miku settings and pick the theme style.

## Use

Requires dsh ≥ 0.2.2-rc.3 (verified on 0.3.0-rc.4). Enable one theme at a time; restart DeepSeek Harness after installing or switching.

1. After enabling the plugin, quit DeepSeek Harness completely and open it again if the previous theme or the host default UI is still showing. The first install needs one full restart.
2. Open **Settings → Hatsune Miku → Theme style** and pick **Hatsune Miku**. The palette follows the brand by default; if a colour card was pinned before, use the toast's “Follow brand” action after choosing the theme.
3. If an older font choice is still stored, open **Settings → Hatsune Miku → Appearance → Typefaces** and confirm **Miku** is selected; the legacy Claude faces remain available under Claude.
4. The local install has already imported `miku-pack` and pinned it. On a new installation, open **Settings → Hatsune Miku → Appearance → Mascot → Open Mascot Workshop**, import this package's `miku-pack/` directory, then click the character card to pin it. “Follow brand” uses the pack in the Hatsune Miku style.

## Roll back

Both themes take over the whole page, so only one is enabled at a time. To return to Claude Style:

1. Disable `dsh-miku-style` in Settings → Plugins.
2. Enable `dsh-claude-style` again (its local configuration is kept).

The pack and theme configuration remain on disk for another switch.

## Artwork and licence

- The code is based on `dsh-claude-style` 0.23.4 under MIT; its copyright notices and third-party notices remain in `docs/NOTICE.md` and `docs/THIRD_PARTY_NOTICES.md`.
- The Hatsune Miku character design comes from the user-supplied reference sheet; the animated frames are drawn from it by `scripts/art/draw-miku.py` using layered rigging. `docs/miku/reference-sheet.png` is kept for visual comparison and is not part of the pack. `miku-mark.svg`, `miku-word.svg` and the MIKU palette were made for this theme. No official logo is included. Hatsune Miku is a character of Crypton Future Media; this theme is for personal, non-commercial use. Check Crypton's current derivative-work terms before publishing it.
- Bundled fonts keep the upstream SIL OFL licences. The special notes for Anthropic's fonts, Clawd and Deepy are in the upstream notices.
