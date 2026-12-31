---
doc_id: ai-project-context
version: 1.1.2
canonical_path: .ai/PROJECT_CONTEXT.md
updated: 2026-12-31
---

# Pomodoro Timer Context

The only file in `.ai/` allowed to know what the project is; every other
document survives being copied elsewhere because this one exists. Keep it a
routing map a run can read in one breath.

## repository_mode

```text
repository_mode: personal
```

`.ai/REPOSITORY.md` § *Repository mode* reads this line and nothing else to
decide merge authority, and defines what each of the three values means. Do not
restate the definitions here — this section is the value, not the rule.

Set it deliberately. It is the one line that decides whether an agent may
complete a merge on its own.

## Facts the checks read

```text
base_branch: stable
merge_deploys: no
runtime_gate: none
test_command: npm test
lint_command: none
build_command: npm run dist
generated: build/icon.ico, renderer/icon.png, renderer/tray-icon.png, renderer/tray-icon@2x.png (from assets/pomodoro-app-icon.svg via `npm run icons`; add --no-sandbox when running as root)
external_scripts: none
public_ids: none
owner_ledger: docs/OWNER_ACTIONS.md
```

Who reads each fact: `merge_deploys` → `.ai/REPOSITORY.md` § *Merge and
deploy*; `runtime_gate` → `.ai/UX.md` § *Runtime/visual gate*; the three
commands → the compile and build ladder and every report; `generated` →
`.ai/CORE.md` § *Generated artefacts*; `external_scripts`, `public_ids` →
`.ai/CORE.md` § *Public identifiers and secrets*; `owner_ledger` →
`.ai/REPORTING.md` § *Owner ledger*.

## Authoritative product constraints

- Installable **native desktop app** (Electron), not a web app or PWA. The
  deliverable is a Windows installer (`electron-builder`, NSIS) plus a
  portable `.exe`; distribution target is Windows first.
- Single-window Pomodoro timer: work/break countdown, always-on-top toggle,
  corner-snap to a chosen monitor, native OS notification plus a single
  synthesized chime on phase change, system tray icon with minimize-to-tray,
  settings persisted to disk between launches. Frameless AND transparent
  window shaped entirely by CSS as a rounded "pill": no native title bar,
  no fullscreen; the pin/settings/close buttons live in a top-right cluster
  hidden until the widget is hovered.
- No account system, no network calls, no telemetry, no ads. Fully offline.
- Korean-language UI (target user is a Korean speaker); code, comments and
  commit messages stay in English per repository convention.

## Current architecture

- `main.js` — Electron main process: window lifecycle, JSON settings file
  under `app.getPath('userData')`, display/monitor queries, corner-snap
  geometry, native `Notification`. No renderer process touches Node/fs
  directly — all of that is IPC through `preload.js`.
- `preload.js` — `contextBridge`-exposed `window.pomodoro` API; renderer runs
  with `contextIsolation: true`, `nodeIntegration: false`.
- `renderer/` — UI: `index.html` (CSP-locked), `style.css`, `renderer.js`
  (timer state machine, settings panel, corner-snap controls, an SVG ring
  around the timer digits whose `stroke-dashoffset` tracks the
  remaining-time fraction each tick, and background image/blur/tint +
  accent-color controls). No framework; vanilla DOM.
- Background image handling: `main.js` stores only the picked file's path
  in settings; `imageFileToDataUrl()` re-reads and base64-encodes it into a
  `data:` URL on demand (`background:pick`/`background:get` IPC), so
  `settings.json` stays small. The renderer applies it via
  `background-size: cover` (fills on the short side, crops the long side)
  behind a separate tint overlay div, both clipped to `#app`'s rounded
  shape (`overflow: hidden`) and behind a set of translucent, saturated
  `backdrop-filter: blur() saturate()` "Liquid Glass" surfaces — `#app`
  itself (the whole widget body) and the settings panel (deliberately
  darker/less saturated than `#app`, for text contrast). The accent color
  is a single CSS custom property (`--accent`) the user repoints live;
  break mode overrides it to a fixed turquoise regardless.
- `#app` is the entire visible widget, not just an inner card: `frame: false`
  plus `transparent: true` on the `BrowserWindow` (`hasShadow: false`, since
  the CSS box-shadow replaces the native one) let a single continuously
  rounded div be the whole shape, window edges included — the area outside
  it is genuinely transparent to the desktop. The pin/gear/close cluster is
  `position: absolute`, `opacity: 0` by default, revealed only on
  `#app:hover`, so the idle widget stays clean. Top to bottom: close,
  settings, pin — no icon glyphs at all now, each button IS a plain 10px
  circle (`width/height: 10px`, `border-radius: 50%`), identified only by
  its native `title=` tooltip. Pin is the one with real state: hollow
  (`border`, transparent `background`) unlocked, solid filled locked. A
  `box-shadow` keeps the white dots legible regardless of what's behind
  the transparent window. No text mode-label — the ring's own color (key
  color for work,
  fixed turquoise for break) is the only mode indicator now.
- `package.json` — `electron-builder` config targets `nsis` (installer) and
  `portable` for `win`/`x64`.
- Build/run this repo can verify directly: `npm install`, syntax/lint of the
  JS, and screenshots captured via `webContents.capturePage()` under Xvfb
  (see the recent commits for what that caught). Producing and running the
  actual Windows `.exe` requires Windows (or Wine) and is out of reach of
  this Linux container — see
  `docs/OWNER_ACTIONS.md`.

## Current development slice

- Brought the Electron prototype (window, timer, settings persistence,
  monitor snapping, notifications) from a prior working session into this
  repository as the project's actual source, under version control.
- Added a system tray icon and minimize-to-tray (toggleable in settings,
  default on): minimizing hides the window instead of dropping to the
  taskbar; the tray icon shows/hides it and offers a real quit.
- Added close-to-tray (toggleable in settings, default off): when on, the
  window's own close (X) button hides to tray instead of quitting; quitting
  from the tray menu, or window-all-closed on non-mac, still quits for real.
- Restyled onto a dark/pink-red palette (CSS custom properties).
- Tried an animated canvas galaxy/black-hole background; the user found it
  too busy and asked to cancel it — reverted, and replaced with a plain SVG
  progress ring around the timer digits instead (remaining-time fraction as
  a depleting accent-colored arc on a muted track). Collapsed window height
  bumped 200 → 250 to fit the ring.
- Added a user-selectable background image (cover-fit, short side fills the
  window), background blur and tint (color + strength), and a
  user-selectable accent/key color for the ring and buttons — settings
  persist and re-apply on the next launch. Restyled the titlebar, the timer
  card and the settings panel onto a glassmorphism look (translucent,
  blurred, thin-bordered "glass" surfaces) so those controls read as
  floating over whatever background the user picks. Expanded settings
  panel height bumped 520 → 660 for the new rows.
- Removed the fullscreen toggle entirely (button, IPC handler, and the
  `isFullScreen()` guards in the resize/snap paths). Removed the native
  window frame (`frame: false`, `fullscreenable: false`); the in-app
  titlebar now carries its own close (✕) button next to the gear icon
  (`window.close()` from the renderer, which still routes through the
  existing close-to-tray logic). Corner-snap buttons dropped their text
  labels down to arrow-only icons (with a `title` tooltip) and shrank.
- Added a single synthesized chime (Web Audio API oscillator, no bundled
  audio asset) alongside the existing native notification on phase change.
- Titlebar mode-label reads "Pomodoro Timer" during work mode (was "작업");
  break mode unchanged ("휴식").
- Widened the window (the ring and buttons read as cramped against the
  glass card's edges at 260px): default/collapsed width 260 → 340,
  expanded width 300 → 340 (now equal, so the window no longer narrows
  when the settings panel opens). Glass-card padding 18px → 26px.
- Added a pin-toggle button (`#pin-btn`, 📌) in the titlebar, left of the
  gear icon: `window:setSizeLocked` IPC calls `mainWindow.setResizable()`
  and persists `sizeLocked`; the button's `aria-pressed` attribute drives
  both its accent-colored active styling and its state on load.
- Added a settings toggle for the native Windows notification on phase
  change (`notifyOnPhaseChange`, default on) — the renderer now gates
  `window.pomodoro.notify(...)` behind it in `switchMode()`; the chime
  added earlier stays unconditional (a separate, later request).
- Pin button restyled from an emoji to an inline SVG circle whose CSS
  fill/stroke toggle with `aria-pressed` (hollow outline off, solid white
  on) instead of a background-color highlight.
- Start/pause button restyled from Korean text to an inline SVG play
  triangle / pause bars, toggled via a `.running` class on the button.
- Break mode now forces `--accent` to a fixed turquoise (`#40e0d0`)
  regardless of the user's key-color setting; work mode still uses it.
  `applyModeColor()` (renamed from `applyAccentColor()`) is called from
  `switchMode()`, the accent-color picker, and init.
- Pin-then-open-settings-then-close now restores the exact size the window
  was pinned at (not the generic collapsed default): `setSizeLocked`
  returns the current size, the renderer remembers it as `pinnedSize` while
  locked, and the gear-close path prefers it. Along the way, found and
  fixed a real bug reproduced in complete isolation (no app code): on this
  platform, `BrowserWindow.setSize()` is unreliable while
  `resizable: false`. Fixed by having the `window:resize` IPC handler
  briefly unlock, resize, and relock around every programmatic resize —
  the window is never user-draggable in between, since it's synchronous.
- Reworked the glassmorphism pass into a "Liquid Glass" look (Apple's
  material language): deeper blur (16px → 26px) plus
  `backdrop-filter: saturate(180%)` for color bleed-through, a layered
  `--glass-shadow` (outer drop shadow + inset top highlight + inset bottom
  shadow) for a sense of glass thickness, pill/circular button shapes
  (`border-radius: 999px`/`50%`), a soft `drop-shadow` glow on the ring's
  accent arc, and `:active` press-scale feedback. The settings panel keeps
  its own darker, less-saturated background (`saturate(140%)` over a
  near-opaque dark gradient, plus a text-shadow on row labels) because the
  saturated titlebar/card treatment made its denser text unreadable over a
  busy background image — verified by screenshotting both before and after
  that fix under Xvfb with a vivid gradient standing in for a busy photo.
- Reshaped the whole window into a rounded "pill" widget per a user-supplied
  reference image: transparent + frameless `BrowserWindow`, `#app` as the
  single rounded glass body (46px radius, `overflow: hidden` clipping
  everything to it), the old horizontal titlebar removed in favor of a
  vertical pin/gear/close cluster pinned to the top-right corner. That
  cluster is invisible until the widget is hovered (a later request in the
  same batch). Ring enlarged (130px → 190px) and thinned (stroke 8 → 3) to
  match the reference's airy outline look; start/pause and reset are both
  large circular icon buttons now (reset gained a ↺ icon, replacing its
  "초기화" text). Default/collapsed size 340×250 → 300×460 (tall, not wide);
  expanded 340×690 → 300×780.
  NOT VERIFIED: because the window is genuinely OS-transparent, its real
  appearance depends on whatever is behind it on the user's actual desktop
  — only tested against Xvfb's plain background here. Flagged to the user.
- Removed the "Pomodoro Timer"/"휴식" text mode-label entirely (element,
  CSS, and the render() line that set it) - the reference image had no
  label. Fixed a real bug the same conversation surfaced: the pin/gear/
  close buttons weren't perfect circles because they inherited the generic
  `button` rule's `padding: 7px 14px`, which (under `box-sizing:
  border-box`) left less width than the 22px box could hold, stretching
  them oval; added `padding: 0` to fix. Then restyled all three from
  icon/emoji buttons (📌/⚙/✕) to plain uniform dots (matching pin's
  existing inline-SVG-circle approach, extended to gear/close) identified
  only by their `title=` tooltip, per a follow-up request in the same
  batch.
- Reordered the top-right cluster to close/settings/pin (top to bottom)
  and gave close and settings distinct shapes again (✕ path, □ rounded
  rect) instead of uniform dots, per a follow-up request — only pin stays
  a circle, since it's the one with actual on/off state. Added a
  `drop-shadow` filter to the cluster's icons: a verification screenshot
  in this plain-background test environment showed them nearly invisible
  (white-on-white), confirmed via computed-style checks to be a contrast
  issue rather than a rendering bug, then fixed with the shadow rather than
  changing the icon color outright (since the transparent window's real
  background is unknown either way).
- Dropped the X/square/circle icon shapes entirely per a follow-up
  request: the three buttons are now plain 10px circles with no inner SVG
  at all, the button element itself is the dot (confirmed 10x10 via
  `getBoundingClientRect()` under Xvfb). Pin's hollow/filled state moved
  from an inner circle's fill/stroke to the button's own
  background/border.
- Reduced `#app`'s outer corner radius 46px → 32px per a follow-up request
  ("iPhone style" — tighter, more device-like corners, less of a full
  pill).
- First real Windows build showed a rectangle around the rounded `#app`
  shape. First attempt, `backgroundColor: '#00000000'` on the
  `BrowserWindow`, was a MISDIAGNOSIS: I assumed a Windows-only
  compositing quirk I couldn't reproduce here, and the user confirmed the
  box was still there. Kept anyway (harmless, correct practice).
  Real cause, reproduced here once I used the user's actual settings
  (gray tint ~75%): `#bg-image` and `#bg-tint` were children of `<body>`,
  siblings of `#app`, so `#app`'s rounded `overflow: hidden` never clipped
  them. Any non-zero tint or a background image painted the whole
  rectangular window. The CSS comment even claimed they were clipped.
  Every earlier test used a fresh settings.json (tint 0, no image), so the
  layers were invisible and the bug hid. Fixed by moving both inside `#app`
  with `z-index: -1` (above its glass background, below its content).
  Evidence: the corner pixel went from `rgba(60,60,60,193)` to
  `rgba(0,0,0,9)` (only the box-shadow edge).
  Lesson: reproduce with the user's real settings before blaming the
  platform.
- Added a 4th hover dot (last): fullscreen/window toggle. Removed
  `fullscreenable: false`. Works while pinned. main.js captures the windowed
  bounds on entry and restores them itself on 'leave-full-screen' (with
  the pinned size if pinned). Without that, Xvfb (no window manager) left
  the window screen-sized after exit, and it no longer depended on the OS.
  Resize, snap and saving size on close are all ignored while fullscreen.
  Verified under Xvfb, both pinned and unpinned: fullscreen, then settings
  open/close, then exit returns 420x340. Real Windows is OA-9.
- Timer states made distinct, set as `data-state` on #app
  (idle/running/paused):
  - idle: no color, empty ring, dim digits, glass start button.
  - running: accent ring with glow, plus a tip dot that rotates with the
    arc end.
  - paused: ring at 40% with no glow, digits blink slowly (static under
    prefers-reduced-motion).
  - Phase switch: the ring refills clockwise in the new color (dashoffset
    jumps to +C, then transitions to 0).
- Streak: 4 dots under the digits count consecutive completed work
  sessions per set of four, with "xN" for full sets. The reset button
  zeroes the streak only in work mode.
- Verified under Xvfb by speeding up the renderer's setInterval from the
  test harness (no app code changed for the test).
- Found while screenshotting: #app's `0 12px 40px` outer shadow overflowed
  the 3px window margin. It was cut off at the window edge, leaving a
  hard-edged shadow rectangle (alpha 78 at the bottom edge), which is a
  second contributor to the user's "box". Shrunk it to `0 1px 2px`; the
  edge alpha is now 0-4.
- Replaced the streak dots, at the user's request, with persisted totals
  under the controls: 총 턴 (completed work sessions), 총 학습시간 (every
  work-mode second actually ticked, including abandoned sessions), and a
  초기화 button.
  - The totals reset is a single click, per the user's request. An
    earlier version asked for a second click within 3s.
  - The timer reset no longer touches any count.
  - Totals are saved to settings.json on each phase switch, on
    pause/reset, and every 10 work seconds, so at most 10s is lost if the
    app is killed.
  - Verified across a restart under Xvfb: 2 turns / 151s saved and
    restored, then the two-click reset cleared both.
- All UI text switched to English at the user's request: HTML labels and
  tooltips, renderer strings (notifications, study-time format `3h 5m`),
  tray menu, display labels, file dialog title, package description, and
  `lang="en"`. Grep for Hangul across the app sources returns 0. Checked
  under Xvfb: no settings or stats row overflows.
- Ring: replaced the white tip dot, which the user found awkward, with a
  color gradient along the arc. The arc is now a conic-gradient div masked
  to the ring band. The SVG keeps only the track. Arc angles are
  `@property` angles, so depletion and the phase-switch refill still
  animate. The color runs from the accent at the moving end to
  `oklch(from accent, h+45)` at 30% alpha. The glow sits on a parent
  wrapper, because a filter on the masked element gets masked away.
- Notifications on both phase ends stay up until user input:
  - Windows: a toastXml with `scenario="reminder"`, which needs a button,
    so it has a system Dismiss button.
  - Elsewhere: `timeoutType: 'never'`.
  - Silent, because the in-app chime is the only sound.
  - Only one is kept at a time. It closes on toast click (which also shows
    the window), on start/pause/reset, or when the next phase replaces it.
  - Added `app.setAppUserModelId(appId)` on win32. It was missing, which
    can stop toasts from showing on installed builds.
  - The lifecycle was verified with a stubbed Notification via a
    Module._load hook. Windows rendering is OA-12.
- Windows installer built in the container (no Windows machine needed):
  - Installed Wine 9.0 from the Ubuntu archive, with the 32-bit variant,
    because NSIS runs its 32-bit installer to extract the uninstaller.
  - The container's `libgd3` came from the ondrej/php PPA and blocked
    `libgd3:i386`. Downgrading amd64 to the archive version 2.3.3-9ubuntu5
    unblocked it. That downgrade is in the container only, not the repo.
  - Then `npx electron-builder --win --x64` produced
    `dist/PomodoroTimer-Setup-1.0.0.exe` and `-Portable-`, about 78MB
    each, unsigned.
  - Set `build.win.icon` to `renderer/icon.png` (256px), because it had
    been shipping the default Electron icon.
  - Checks:
    - `app.asar` holds HEAD's code.
    - `wine Setup.exe /S` installs to
      `%LOCALAPPDATA%\Programs\Pomodoro Timer` with shortcuts and an
      uninstaller.
    - The installed exe opens a 300x460 window under Wine.
- GitHub Releases, per the user, via Actions (the session has no release
  API). The user's rule is that Actions must never cost money.
  `.github/workflows/release.yml` keeps to that:
  - ubuntu-latest only, with the Windows build in the
    `electronuserland/builder:wine` container. Windows runners bill 2x.
  - Triggered only by changes to package.json or the workflow, or by
    hand.
  - A 1-minute `check` job skips the build when release `v<version>`
    already exists.
  - Timeouts of 3 and 25 minutes.
  - No upload-artifact.
  - Ships the Setup exe, the Portable exe and SHA256SUMS.txt.
  - While the repo was private, GitHub refused to start any job: no
    runner was assigned and there were no logs. The owner chose to make
    the repo public, which makes Actions free.
  - The first real run then failed. The container's mounted HOME,
    /github/home, isn't owned by root, and wine refuses to use it. Fixed
    with `HOME: /root`.
  - Release v1.0.0 is published: Setup, Portable and SHA256SUMS.
  - The Setup exe was downloaded anonymously and its checksum matches.
    It installs under Wine.
- Before merging I read the former “Paid automation” section of
  `.ai/REPOSITORY.md`. It required an owner approval record and a workflow
  that failed closed.
  Neither had been done.
  - Added OA-13 as the approval record.
  - Added a first step that exits unless `repository.private == false`
    and today is on or before 2027-03-26. That date is Claude's proposal;
    the owner can change it.
  - Dropped the feature branch from the triggers.
  - Lesson: read REPOSITORY.md before adding any automation, not at merge
    time.
- Real Windows screenshot, after the merge: the corner dots only appeared
  over the ring, and the stats' second row and Reset were cut off below
  the window edge.
  - Cause of the hover bug: Windows sends no mouse events over
    `-webkit-app-region: drag`, so CSS :hover only fired on the no-drag
    ring. Fix: main.js polls `screen.getCursorScreenPoint()` against the
    window bounds every 120ms and sends `window:pointer`; the renderer
    toggles `#app.pointer-inside`.
  - Cause of the clipping: main had a fixed content height. Fix: main is
    now a size container. The ring is
    `clamp(96px, min(100cqw, 100cqh - 158px), 190px)`, and the digits
    and the ring mask scale with it (the mask now uses percentages).
    Watch out: cq units measure the content box, so padding is not part
    of the reserve.
  - Stats now span the ring's width (label at its left edge, value at
    its right edge, per the user's mockup), are at least 176px wide, and
    have 14px above Reset. The settings panel is capped at 48% and
    scrolls.
  - Verified under Xvfb at 300x460, 320x380, 260x330 and with settings
    open. xdotool hover over a drag area toggles the dots on and off.
- Gauge: the default is now a filled pie (the same conic gradient, masked
  to a disc out to the track's outer edge, 85% alpha at the moving edge
  so the digits stay readable). Settings > Gauge style switches between
  `pie` and `stroke` via `#app[data-gauge]`, persisted as `gaugeStyle`.
  Play/pause lost `.primary` and is now clear glass like reset, so the
  idle-state overrides were dropped. Both styles and persistence across
  a restart were verified under Xvfb.
- Portable-only builds, per the user: the nsis target is dropped, and
  the release workflow ships the Portable exe plus SHA256SUMS.
- History, goals and Google Calendar, per the user.
  - UX contract:
    - Entry: the 2nd dot opens a Goals / Calendar / Settings tabbed panel.
    - "What are you working on?" sits under the controls.
    - A focus session is recorded when it completes, or when it is reset
      after at least 60s of work.
    - Goals are checkable and deletable.
    - Calendar: a month grid shaded by focus time, and a day list whose
      notes are editable.
    - Empty-state hints, and Google status/error text in Settings.
  - `store.js` holds records.json: sessions and goals, as pure functions.
  - `gcal.js` holds OAuth for installed apps: loopback plus PKCE (S256)
    plus state, with scope `calendar.app.created`, so it only touches its
    own "Pomodoro Timer" calendar.
    - The refresh token is encrypted with safeStorage (DPAPI), and kept in
      memory only when encryption is unavailable.
    - Sessions become timed events; reached goals become all-day events.
      Unchecking or deleting a goal deletes its event.
    - If the calendar was deleted, it is recreated and everything is
      replayed.
    - `invalid_grant` disconnects with a clear message. Apps left in
      "Testing" get 7-day refresh tokens.
  - main.js `syncPending()` runs after changes and at startup.
  - The client ID and secret are pasted in-app, never committed (OA-15).
  - `npm test` runs node:test: 13 tests for store and gcal, against a fake
    Google plus a fake browser.
  - E2E under Xvfb used the real main/gcal with only fetch and
    shell.openExternal faked. The whole flow passed: task, session, goals,
    calendar, note edit, connect, sync, note patch, un-reach deletes the
    event, disconnect revokes.
  - The portable build contains the new files and runs under Wine.
  - No product-design skill exists for this user (listed and searched);
    `.ai/UX.md` was used instead.
- Panel height is now fixed at 48% of #app for every tab (`flex: 0 0 48%`),
  per the user, so switching tabs never moves the timer. Goals may leave
  empty space; Calendar and Settings scroll. It measured 371px on all
  three tabs under Xvfb. Also added a thin translucent scrollbar and
  bumped the version to 1.0.2.
- Panel tabs, per the user: plain text, no background and no underline. The
  active tab is only in the key color (`var(--accent)`, turquoise during
  breaks).
- The panel no longer scrolls as a whole. The tab bar is fixed and only
  the `.tab` body scrolls, with 32px bottom padding so the last row clears
  the rounded corners. Earlier, the sticky bar's 90%-opaque background let
  rows sliding under it show through. (First misread as a sticky-offset
  bug; measuring disproved that.)
- App icon, per the user: the owner uploaded `pomodoro-app-icon.svg` to
  stable (the SVG chat attachment was rejected). It was reviewed (no
  scripts or external refs) and moved to `assets/`.
  - `scripts/make-icons.js` (`npm run icons`) rasterizes the SVG separately
    at each size in offscreen Chromium, with alpha. It writes a 7-size
    PNG-entry `build/icon.ico` (the exe icon), the 256px window icon, and
    tray 16px plus @2x 32px.
  - `win.icon` now points to build/icon.ico.
  - The tray loads tray-icon.png, and nativeImage picks up @2x (scale
    factors [1,2]). Before, it was a 256px icon resized to 16.
  - The `wrestool` extract of the built exe shows all 7 sizes.
- Google Calendar sync removed, per the user (no external calendar
  connection): gcal.js, its tests, gcal IPC and preload methods, the
  Settings > Google Calendar section, and `gcalEventId` bookkeeping in
  store.js (setGoalEvent, pendingSync, clearEventIds).
  - The user first said to drop the Calendar tab too, then reversed that
    mid-edit. The in-app Calendar tab stays: month grid, day list, note
    editing, all local.
  - OA-15 is marked not applicable.
  - Existing users' google-calendar.json in userData is left alone
    (harmless).
- The panel (gear) dot moved to the bottom-right corner, per the user, in
  `.corner-actions.bottom`. It's placed after the panel in the DOM so it
  stays clickable over the open panel, and is revealed on hover like the
  top-right cluster, which is now close · pin · fullscreen. It sits
  15px/15px from the corner, above the tab body's 32px bottom padding.
  Version 1.0.3.
- Window size and fullscreen, per the user:
  - The launch size equals the expanded-panel size, 300x780 (the
    largest). The panel opens inside the window, and `window:resize`, the
    COLLAPSED/EXPANDED sizes and pinnedSize were all removed. It is
    clamped to the primary work area height. Old installs are migrated
    once via `fullHeightLayout`, and later manual sizes are kept.
  - Fullscreen state is tracked in main (`fullscreenBounds`) instead of
    via isFullScreen(). Exit restores the exact pre-fullscreen bounds,
    pinned or not: once immediately, again on 'leave-full-screen', and
    again after 400ms. A re-entrancy guard is needed because setBounds
    while leaving fullscreen re-emits 'leave-full-screen' synchronously
    (a stack overflow reproduced under Xvfb).
  - Esc exits, via before-input-event.
  - The window is locked while fullscreen: `#app.fullscreen` sets
    no-drag, plus a `will-move` preventDefault. The user first asked for
    drag-to-exit, then changed it to locked.
  - The renderer is told of changes via `window:fullscreen` (button title,
    class).
  - Version 1.0.4.
- The timer's goal field is synced with the Goals list, per the user.
  - Enter in `#task-input` adds the text as a goal. `store.addGoal` now
    reuses an open goal with the same title, case-insensitively, and the
    field is then normalized to that goal's title.
  - Clicking a goal title (or Enter/Space on it) in the Goals tab sets it
    as the timer's goal. The current goal is highlighted in the key
    color.
  - Events: `goals-changed` and `task-changed` keep the list fresh.
  - The placeholder is now "Goal for this session".
  - E2E under Xvfb used real typing: insertText plus an Enter keydown.
- 1.0.5 UI fixes, per the user.
  - The gear dot now lives inside `<main>` (`position: relative`), so it
    sits at the bottom-right of the timer area and rides just above the
    panel when that opens, instead of staying pinned to the window corner.
  - Calendar: today is shown in bright orange (#ffa53d, number and ring);
    the goal-reached check marks on days were removed. Reached goals are
    still listed in the day view.
  - The stats reset button reads "Reset Session".
  - Edge-drag resizing, which never worked on Windows: Electron documents
    transparent windows as not resizable, yet a resizable frameless
    window still reserves a dead ~5px native resize strip at its edges.
    The window is now always `resizable: false` (those pixels then reach
    the page, measured with real X input under Xvfb). Eight
    `#resize-handles` strips/corners drive `window:resizeStart/Move/End`,
    which recomputes bounds from the drag start and applies them via
    `withResizeUnlocked`. The size lock is now an app flag only (handles
    hidden, main refuses). Fullscreen hides the handles, main refuses, and
    a `will-resize` backstop cancels anything else; setFullScreen is
    wrapped in `withResizeUnlocked`.
  - Goal check: a round check at the timer goal field's left, shown on
    hover or focus once there is a goal, shows that goal's reached state.
    A click flips it. Reaching it loads the next unreached goal in the
    Goals list order (after it, else the first one); when all are
    reached, the goal stays. Text not yet in the list is added, then
    marked reached. Goal edits anywhere dispatch `goals-changed`.
  - Reset Session also resets the timer fully: stop, record an
    in-progress focus session like ↻ does, back to work mode, idle.
  - A double-click on the widget flips fullscreen <-> windowed. Over the
    drag region Windows gives the page no mouse events, so main hooks
    `WM_NCLBUTTONDBLCLK` (HTCAPTION only) and defers `toggleFullscreen`;
    elsewhere (fullscreen is all no-drag) a page `dblclick` does it,
    skipping buttons, inputs, labels, the panel and the resize handles.
    Not verifiable here: Xvfb has no WM, so a "fullscreen" X window keeps
    its old geometry, and under Wine xdotool input never reached the app
    window. The page path was checked with sendInputEvent.
  - Timer bug found in research: it counted one second per
    `setInterval` tick, and a hidden window's timers are throttled
    (Chromium intensive throttling; `backgroundThrottling` was on), so in
    the tray it ran about 1 second per minute (measured: 7 minutes hidden
    = 5 seconds). Now it keeps time by the wall clock (`phaseEndAt`,
    `advanceTo` crediting focus time in whole seconds with a carry; each
    new phase starts where the last ended), ticks every 250ms, and
    `backgroundThrottling: false` keeps phase ends on time.
    `powerMonitor` 'suspend' pauses it (it stays paused, per the user);
    a gap of more than 3 minutes between ticks is treated as a missed
    suspend: not credited, and paused. settings.json is now written to a
    temp file and renamed, like records.json.
  - Focused text, number and select fields drop the browser focus ring
    (orange on Windows, drawn outside the box and clipped by the
    scrolling panel) for a brighter border. Select options get a dark
    background and light text: the native popup's white background hid
    the inherited white text of unselected items.
- 1.0.6: three items the user picked from the feature research.
  - Long break: a `longBreak` mode after every `longBreakEvery`
    (default 4, 2-12) finished focus sessions, lasting `longBreakMinutes`
    (default 15). `focusInCycle` is in memory only; Reset Session zeroes
    it.
  - Auto-start choice: `autoStartBreaks` and `autoStartFocus` (both
    default true, the old behavior). When off, `advanceTo` stops at the
    phase switch and the new phase waits idle at full time; the
    notification adds "Press Start when you're ready."
  - Taskbar progress: `window:progress` sets the elapsed share
    (normal), yellow when paused, -1 when idle, sent only on change
    (about once a second). The tray tooltip gets the phase and time too,
    added because minimize-to-tray (the default) removes the taskbar
    button.
  - Verified under Xvfb by skewing the renderer's Date.now, since timing
    is wall-clock: every transition, the saved settings, and the
    setProgressBar calls.
- 1.0.7: Reset Size, and a compact default size, per the user.
  - The default window is 340x470, measured from the user's screenshot
    (at 100% scale; element positions matched within 1-3px). Installs
    still on an old default (300x780 or 300x460, never resized) move to
    it once (`compactDefault` flag); custom sizes are kept.
  - This replaces the 1.0.4 rule "launch size = panel-open size": the
    user chose to grow the window when the panel opens. Opening grows it
    to at least 780 tall (moved up if the screen bottom is in the way);
    closing gives the height and shift back (`panelGrowth`). In
    fullscreen, the saved windowed bounds are adjusted instead, and the
    window fits after exit. The size saved on close excludes the growth.
  - A fourth top-right dot, "Reset Size", returns to the default size,
    keeping the top-left corner on screen (grown again if the panel is
    open). It works while size-locked, and from fullscreen it returns to
    windowed mode at the default size.
- 1.0.8: double-click toggling didn't work on real Windows (user
  report). The WM_NCLBUTTONDBLCLK hook over the drag region (unverified
  in 1.0.5) never fired there. Wine couldn't show why: in a Wine virtual
  desktop the transparent BrowserWindow constructor never returned.
  - Fix: no native drag region at all (`#app` is `no-drag`). The renderer
    moves the window (`window:moveStart/moveBy/moveEnd`, like the resize
    handles), starting only past a 3px slop and capturing the pointer
    then. Every click now reaches the page, so the page `dblclick`
    toggle (verified) covers the whole widget; the hook is removed.
    Main refuses moves while fullscreen.
  - Nothing lost: Aero Snap already couldn't apply to a non-resizable
    window.
  - Lesson: a Windows-only path that can't be exercised here is a bet.
    Prefer designs whose behavior is testable in the page.
  - Also in 1.0.8, per the user: the background image is copied into
    userData as `background.<ext>` (`backgroundImageFile`; temp copy,
    then rename; other `background.*` removed). Moving or deleting the
    original no longer loses it, and Clear deletes the copy. The old
    `backgroundImagePath` is migrated on the first `background:get`
    while the original still exists; if it's gone, the setting is left
    alone.
- 1.0.9: visual quality, per the user ("find and use visual skills"). No
  UI or product-design skill exists or is installable (searched), so the
  work used the dataviz skill (for the calendar heatmap) and `.ai/UX.md`.
  - Heatmap: the old alpha-mixed accent ramp failed the dataviz ordinal
    checks (level 0 to 1 ΔL 0.019; light end 1.13:1). It is now a fixed
    OKLCH lightness ramp (0.52 / 0.65 / 0.75 / 0.86, chroma <= 0.16) in
    the key color's hue (`--key`, which unlike `--accent` doesn't turn
    turquoise on breaks). It passes for eight key colors, rendered in
    Chromium and validated. Day numbers: white on step 1, ink on 2-4
    (>= 4.5:1). A Less-to-More legend with threshold tooltips was added;
    cell tooltips now include the date. Today keeps the orange ring; its
    number stays orange only where readable.
  - `--text-muted` raised from #8b8d9c (3.9:1 on the panel) to #a9abb8
    (5.6:1).
- 1.0.10: phase-end sound is the Windows alarm sound, played once, per
  the user (they chose "once" over looping until dismissed). The toast XML
  moved to `toast.js` (unit-tested): `<audio src="ms-winsoundevent:
  Notification.Looping.Alarm" loop="false"/>` instead of silent. The
  app's own chime plays only when notifications are off or no toast was
  shown (`notify` resolves false). Trade-off: with Windows Do Not
  Disturb / Focus Assist on, the toast and its sound are both hidden,
  whereas the old chime always played.
- 1.0.11, per user reports and requests:
  - Window drag/resize now polls screen.getCursorScreenPoint() in main
    (already relied on by trackPointer()) instead of trusting a renderer
    mouse event's own screenX/screenY, which is the documented root
    cause of Electron/Windows drag and resize drifting across monitors
    at different DPI scale (screen coordinates are DIP-consistent;
    per-event screenX is not guaranteed to be). Every move tick also
    reasserts the exact size the window had when the drag began (wrapped
    in withResizeUnlocked so the reassertion can win over any size the
    OS already applied), which is the fix for "size keeps growing while
    dragging a pinned window" - not reproducible on Linux (single
    display, no real per-monitor DPI), so this is reasoned from the
    documented mechanism, not observed directly; the existing regression
    scripts (real X input) still pass unchanged. preload.js/renderer.js
    no longer compute or send dx/dy at all; moveStart/resizeStart(edge)
    and moveEnd/resizeEnd are the whole surface now.
  - Calendar: the heatmap is now Math.min(4, floor(sec/3600)) - under 1h
    is uncolored, then one step per further hour, capped at 4h+. Session
    rows and "Goal reached" rows in the day view each got a × (row-delete
    class, shared with the Goals tab's), calling the existing deleteGoal
    or the new store.deleteSession/records:deleteSession. Deleting a
    goal from Calendar removes it from Goals too (same store).
  - Reset Session now confirms first via dialog.showMessageBox (Reset
    Session / Cancel, Cancel is the default and Escape's target) -
    verified by mocking showMessageBox for both answers.
- Settings tab overhaul, per the user, same release as 1.0.11's fixes
  (still on the same branch/PR at the time of writing):
  - Grouped under titled sections (Timer/Window/Display/Background/
    Appearance/Data), .group-title headings replacing the old <hr>s.
  - Monitor and Gauge style are now a custom dropdown (makeDropdown() in
    renderer.js): a native <select> popup's highlighted-row color follows
    the OS accent and isn't restylable with CSS (a longstanding Chromium
    limitation) - confirmed by screenshot, the selected row was OS blue
    against this app's pink/red key color. The real <select> stays in the
    DOM (class "hidden") for its value and change event, so every
    existing listener on it is unchanged; the dropdown is only a view,
    rebuilt from its current <option>s on open (so Monitor's dynamic list
    stays live) and after any programmatic value/option change (a
    `.refresh()` call at each such site).
  - A draggable splitter (#panel-splitter, between main and
    #settings-panel) sets --panel-split, the panel's share of #app's
    height as a percentage (persisted as `panelSplit`, default 0.48 -
    matching the old fixed 48%), clamped in pixels (both sides keep at
    least ~90-100px) so it scales sanely across window sizes.
  - Data section: "Reset All Records" (store.hasAnyRecords/
    resetAllRecords; disabled with nothing to lose; confirms via a
    second native dialog, separate wording from Reset Session's) and
    "Reset Configuration" (settings:resetConfig - every CONFIG_KEYS
    value back to DEFAULT_SETTINGS, drops the stored background image
    copy, and - since alwaysOnTop is the one setting also mirrored live
    onto the window - calls mainWindow.setAlwaysOnTop(false) directly,
    since writing settings.json alone wouldn't un-set it. No confirm, by
    the user's own spec: reversible by hand, unlike deleting records).
    Both call the same applyConfigToUI(settings), extracted from init().
  - About footer: "Designed by Lim Jeongsu" and the version
    (app:getVersion -> Electron's app.getVersion(), which reads
    package.json correctly only when launched as the real app (`electron
    .`/packaged) - confirmed 0.1 that way; invoking main.js from an
    external script, as most of this project's own throwaway test
    harnesses do, makes Electron report its own version instead. Not a
    product bug; the harness invocation is the anomaly.)
  - Versioning scheme changed at the user's request: 0.x from here on,
    x +1 each build, jumping to 1.0 only once declared the official
    release. This build is 0.1 (package.json), a deliberate "downgrade"
    in the number - confirmed harmless: release.yml only checks whether
    a `v<version>` tag/release already exists, never compares ordering.
  - Lesson (costly mid-session): `git checkout -- main.js`, meant to
    discard one throwaway debug line added on top of substantial
    uncommitted feature work, discarded the whole file back to HEAD -
    silently dropping panelSplit/app:getVersion/resetConfig/hasAnyRecords/
    resetAllRecords until an E2E rerun surfaced "no handler registered"
    and the loss was diagnosed and every handler re-applied. `git
    checkout`/`restore` on a file mid-feature is never the right way to
    undo a small addition - edit it back out instead, or stash first.
- App icon replaced again, per the user: they uploaded a new
  `pomodoro_timer_icon.svg` (a circular timer-dial design, progress arc,
  centered "25") directly to `stable` via GitHub's web upload, ahead of
  where this branch's PR was based - merged stable in first, then moved
  the file over `assets/pomodoro-app-icon.svg` (the path `npm run icons`
  reads) and deleted the root-level upload, then re-ran the script.
  Regenerated: build/icon.ico, renderer/icon.png, renderer/tray-icon.png,
  renderer/tray-icon@2x.png. Checked visually at 256px and 32px (tray).
- A third control button, per the user: manually switches work<->break
  (#skip-mode-btn, after Reset). Deliberately NOT switchMode() reused
  wholesale: that function's totalTurns++/finishSession(true) treats the
  work phase as genuinely completed, which a manual early skip is not,
  so skipping a work phase instead calls finishSession(false) (records
  "stopped early" only past 60s, matching Reset's own semantics) with no
  turn credited and no long-break-cycle progress; it always lands on the
  short break, and either break always returns to work. No chime/
  notification (an explicit user action, not an unattended completion).
  Verified: idle toggle, a <60s skip (nothing recorded), a 61s skip
  (recorded stopped-early, turns unchanged).
- Goals tab overhaul, per the user ("Goal 개선"): a live clock, goal
  groups, drag-and-drop reordering/filing, and per-item rename.
  - Clock: date/weekday + HH:MM:SS (Intl.DateTimeFormat via
    toLocaleDateString/toLocaleTimeString, so DST/zone data comes from
    the bundled ICU, not hand-rolled offset math), a curated 10-zone
    picker (Local/UTC/KST/JST/PT/ET/GMT/CET/IST/AEST) reusing
    makeDropdown() from renderer.js (exposed as window.makeDropdown,
    since panel.js loads after it in the same page - no module system
    here). Persisted as settings.clockTimeZone. Ticks only while the
    Goals tab is the active tab AND the panel is open (startClock/
    stopClock from showTab()/panel-toggled).
  - Groups: store.js gained a `groups` array (id/name/createdAt) and
    goals gained `groupId` (null = ungrouped). listGoals() dropped
    createdAt-based sorting for OPEN goals in favor of array position
    being the manual order (addGoal now unshifts, so "newest first"
    still holds until something is dragged); done goals are unaffected,
    still sorted by doneAt desc, and not draggable (a history, not a
    working set) - a deliberate scope cut from the request, which didn't
    address done items specifically.
  - Drag-and-drop uses the native HTML5 DnD API (draggable="true" +
    dragstart/dragover/drop/dragend), not a custom pointer-driven one:
    it gives the cursor-following ghost image for free (exactly what was
    asked), and a thin border shows the drop line (before/after the
    hovered row). Dropping on a group's header (or a differently-grouped
    row) files the goal there via the new store.setGoalGroup, then
    store.reorderGoal places it - added because, once goals can be
    grouped, having no way to move one between groups after creation
    would be a dead end; not explicitly requested, a natural extension
    of the ask. Verified with synthetic DragEvent + a real DataTransfer
    dispatched at the DOM (not xdotool - intra-page HTML5 DnD is a JS
    protocol; this exercises the actual listeners end to end).
  - Rename: an inline <input> swapped in for the title/name span on
    click (Enter commits via renameGoal/renameGroup, Escape cancels,
    blur commits like Enter) - same pattern for both goals and groups.
  - "+ New Group" toggles into an inline input the same way, Enter-only
    (blank or Escape cancels, no group is created).
  - hasAnyRecords/resetAllRecords (Settings > Data) now also cover
    groups.
- Next: nothing queued; ask before adding more.
- Fixed: the v0.1 release build (run #13) failed in 1s at the
  electron-builder step with `Invalid version: "0.1"` - electron-builder
  requires a strict x.y.z semver, and the new "0.x, +1 per build" scheme
  had set package.json's version to the bare "0.1". Changed to "0.1.0"
  (next builds: "0.2.0", etc., still jumping to "1.0.0" at the official
  release) - same policy, semver-legal form. No download link existed for
  v0.1 until this is released.
- Added: a GitHub Pages landing site (feature overview + a download link
  to the latest release) on an orphan `gh-pages` branch - `index.html`
  plus `img/*.png` screenshots (timer/goals/calendar/settings) and the
  new app icon, no build step. Chose classic "Deploy from a branch" Pages
  over an Actions-based Pages workflow specifically to stay outside the
  `.ai/REPOSITORY.md` "Paid automation" approval gate (that policy targets
  hosted-runner automation; a branch-deploy Settings toggle uses zero
  Actions minutes and isn't automation). Logged as OA-17 in
  `docs/OWNER_ACTIONS.md`: the one remaining step (Settings → Pages →
  Source: "Deploy from a branch" → `gh-pages` / `(root)`) needs the repo
  owner, since no available tool can flip that toggle.
- Fixed: the progress ring's pie-cut edge showed a jagged/stair-stepped
  diagonal line, and the fill looked opaque near the moving edge instead
  of translucent throughout. Root cause: the mask's sector conic-gradient
  used true 0-width hard stops (transparent directly to #000 at the same
  angle) - conic-gradient hard stops render without antialiasing, so the
  cut line came out jagged instead of a clean radial edge. Fix: a 0.75deg
  angular blend at each mask edge (still visually a hard cut, but now
  antialiased) plus lower alpha on the fill gradient's near-opaque end
  (0.85 → 0.5 fill mode, solid → 0.55 stroke mode) so the whole disc reads
  as translucent, not just its faded far side. Verified via a headless
  Xvfb screenshot with a zoomed crop on the seam.
- Fixed: the Goals tab's time zone dropdown showed badly clipped labels
  ("KST (", "PT (L", ...) plus both a vertical and a horizontal scrollbar.
  Root cause: makeDropdown's position() forced the list's width to match
  its trigger button's width exactly - fine for Settings' Gauge
  style/Monitor buttons (already wide enough for their own short options),
  but the Goals tab's compact "Local ▾" button is far narrower than
  labels like "KST (Seoul)". Fixed generally (not just for this one
  dropdown): the list now measures its own natural (max-content) width
  and widens to fit the longest option, never narrower than the button;
  measured with max-height/overflow-y suspended so a soon-to-appear
  vertical scrollbar's width isn't carved out of the very box being
  measured (which was clipping rows by exactly the scrollbar's width even
  after the main fix, until a SCROLLBAR_WIDTH probe compensated for it).
  Verified via a headless Xvfb screenshot; re-checked the Settings tab's
  two dropdowns for regressions (unaffected - already wide enough).
- Added: the in-app close (X) button now asks before acting, instead of
  silently quitting (when "Close to tray" is off, the default) with no
  warning at all. A native confirm dialog (same style as the existing
  Reset Session/Reset All Records confirms) offers Quit, Hide to Tray, or
  Cancel. "Close to tray (keeps running)" in Settings is unchanged - when
  it's on, close still hides immediately without asking, since that's an
  explicit standing choice. Verified end-to-end under Xvfb + xdotool:
  clicking close blocks on the dialog (the app doesn't quit or hide on
  its own), and pressing Enter (the default "Quit" button) does trigger a
  real app.quit() (before-quit/will-quit both fired). The Cancel path
  couldn't be reliably automated here (no window manager under Xvfb to
  give the modal dialog reliable keyboard focus for Escape), but the
  branch is a direct no-op read of the same response value already
  proven correct for Quit.
- Fixed (dropdown audit): every custom dropdown (Gauge style, Monitor,
  Goals time zone) could open detached from its button, e.g. pinned in a
  bottom corner. Root cause: #app and #settings-panel both use
  backdrop-filter, which - like filter/transform - makes an element the
  containing block for position:fixed descendants, so the list was
  "fixed" to the panel's box (and clipped by its overflow:hidden) while
  position() computed window coordinates. Proven by measuring: the open
  list's bottom edge sat exactly on the panel's bottom edge, nowhere near
  the button. Fix: makeDropdown moves each list to <body> once; the
  outside-click check also treats clicks inside the list as inside; the
  list closes when anything but itself scrolls (fixed to the window, it
  would otherwise stay put while its button scrolls away); the browser
  focus ring on the list is dropped (the highlighted row already shows
  keyboard position). Audited all 3 dropdowns at 470 and 780px: anchored
  4px below/above the button, inside the window, topmost at its center,
  rows unclipped, picking/outside-click/scroll-close correct.
- Changed: both gauge styles are fully opaque again, at the owner's
  request (reverses the earlier translucency change; the antialiased
  seam fix stays).
- Fixed: the "Permanently excluded scope" heading below had been dropped
  by an earlier log edit; restored.

- Added: Settings > Background "Match window to image ratio" - Keep
  width / Keep height resize the window so the widget (window minus
  #app's 3px margins) has the background image's aspect ratio. The
  renderer reads the image's natural size (any format Chromium decodes)
  and main (fitAspect) keeps the named side, scales the whole result to
  fit the display's work area and MIN_SIZE, keeps the top-left on
  screen, and makes it the base size (panelGrowth set to 0, so an open
  panel isn't grown on top of it and closing the panel doesn't shrink
  it). Works pinned and from fullscreen, like Reset Size. Buttons are
  disabled with no image. Also: #bg-image now overhangs the widget by 2x
  the blur radius (was a fixed 40px) - the fixed overhang cropped ~30%
  of an image even in a ratio-matched window; at blur 0 the image now
  shows whole, at max blur (20) the overhang is the same 40px as before.
  Verified against the real main.js under Xvfb: 1600x900 gives 1.777
  from either button, panel-open keep-height clamps 1382 wide to
  1024x579 (screen width) and survives closing/reopening the panel, a
  1:2 image clamps to 515x1024, invalid input returns null, pinned
  works, Clear disables the buttons, and the red frame of the test image
  is fully visible at blur 0. Not verified: real Windows, multi-monitor
  work areas, fullscreen path (no window manager under Xvfb).

- Adversarial review of #12-#17 (two fresh reviewers on a different
  model, one for #14/#16 UI, one for #17 incl. the Electron 33->44 upgrade
  and release pipeline), plus an owner-reported bug. Fixed:
  - Owner-reported: the close (X) button never asked Quit / Hide to Tray.
    Root cause is #14 itself, not the Electron upgrade: the button called
    the page's window.close(), which destroys the window without emitting
    BrowserWindow 'close' (reproduced identically on Electron 33 and 44),
    so the dialog code never ran. #14's "verification" misread the app
    quitting (before-quit/will-quit after the window died) as the dialog's
    Quit working. Lesson: when verifying an interactive prompt, assert the
    prompt itself was shown (stub dialog.showMessageBox and count calls),
    never infer it from what happened afterwards. The button now sends
    IPC 'window:close' -> mainWindow.close(); tests cover it.
  - #17 (Major): with a damaged records.json or a read-only data folder
    the app could never quit: every pre-quit save failed and the only
    answer was "try again". Now Keep Open / Quit Without Saving; a failed
    window-size save no longer cancels a close; a damaged records file
    keeps Reset All Records enabled (hasAnyRecords reads strictly).
  - #16 (Major): a dropdown opened from a half-hidden button closed
    immediately (the focus-induced scroll hit close-on-scroll). The list
    now follows its button while the holder scrolls and closes only once
    the button is out of view; closing no longer scrolls the panel back.
  - #14 (Minor): the mask's edge blend left a faint notch at 12 o'clock on
    a full ring (measured); the blend now narrows to 0 where there's no cut.
  - #17 (Minor): the Goals clock on "Local" stayed on the old zone after
    an OS time zone change (cached formatters); rebuilt on a change.
  - #17 (Minor): no test failed when pauseAt's sleep clamp was removed;
    added one (fails without the clamp).
  Not changed: the paused state dims the ring to 40% (a deliberate state
  signal predating the "fully opaque" request; owner's call).
  Not verified (need real Windows): logoff/shutdown with the pre-quit save
  handshake, whether performance.now() advances across sleep, Windows 10
  support in Electron 44 / Chromium 152, lists over the rounded corners.

- Changed: calendar heatmap, per the owner ("higher saturation = longer
  work"). The 1.0.9 ramp kept chroma flat (<= 0.16) and raised lightness
  (0.52 -> 0.86), so 4h+ read as the palest step. New ramp: chroma is a
  share of the key's own (20/45/72/100%) and lightness steps DOWN 0.87 ->
  0.665 - more work = more saturated, 4h+ = the key color itself. Lightness
  had to fall, not rise: the key's full chroma only exists in sRGB near its
  own lightness, and a lighter vivid top step was clipped for blue/purple
  (measured: dL < 0.06, chroma no longer rising). All day numbers now take
  dark ink. Measured from rendered pixels for eight key colors on a dark
  backdrop: chroma rises every step, dataviz ordinal checks pass (one hue,
  monotone L, dL >= 0.06, strongest step >= 4.8:1 vs panel), numbers >=
  5:1. With a white desktop behind the panel the strongest step is
  1.55-1.86:1 vs the (then gray) panel - below the 2:1 floor, but up from
  1.04-1.15:1 for the old ramp.

- Added: five gauge styles from the owner's chosen concept page (Time
  disk, Glow ring, Tick dial, Minute beads, Liquid), selectable in
  Settings > Gauge style beside Filled pie and Stroke. Drawn on one
  <canvas> (#ring-canvas, overhanging the ring by 12px so glows aren't
  clipped) from the same state the CSS styles use; the CSS pie/stroke
  and the SVG track are hidden while a canvas style is active
  (data-gauge-kind). The 600ms refill-from-12 sweep is reproduced with an
  ease-out. Only Liquid animates between ticks (a ripple while running,
  ~20 fps, none with prefers-reduced-motion); every other style redraws
  from render(). Minute beads reads focusInCycle/longBreakEvery for its
  cycle dots. Verified in the real app under Xvfb: all 7 styles in
  idle/running/paused/break, the refill sweep on Tick dial, Liquid 23
  draws/s running and 0 paused, Tick dial 0 draws/s paused.

- Added: eight more gauge styles from the two follow-up concept pages
  (minimal F-I: Hairline ring, Dashed arc, Sundial, Minute bars;
  typographic J-M: Ink digits, Halo, Top arc, Underline bar), 15 in all.
  Seven draw on the gauge canvas like A-E; Ink digits is CSS on
  #timer-display (background-clip: text with --ink-level/--ink-alpha set
  from the same gauge state, text-shadow dropped since it would show
  through the transparent fill), so drawGauge computes the state before
  it needs a canvas. Cycle dots are shared by Minute beads and Top arc
  (gaugeCycleDots). Verified in the real app under Xvfb: all 15 styles
  in idle/running/paused/break (zoomed check of Ink at 70% remaining and
  paused), Liquid 22.5 draws/s running, every other style 0 draws/s
  while paused. Minute bars shows one bar per minute of the phase, so a
  1-minute test phase shows a single bar (by design).

- Verified: window-size feature interactions, per the owner. New
  test/e2e/size-interactions.js runs the real main.js under Xvfb WITH a
  window manager (openbox, so fullscreen actually fills the screen) and
  real xdotool edge drags: 16 scenarios / 48 checks, all pass -
  fullscreen round trips restore exact bounds (default, custom, pinned);
  pin refuses edge drags before and after fullscreen and fullscreen still
  works pinned; panel open/close grows to 780 and gives back exactly the
  growth (also when the panel is opened or closed while fullscreen, and
  when the window was dragged taller meanwhile); Reset Size from
  fullscreen and while pinned; Match-to-image-ratio survives panel and
  fullscreen round trips and works pinned; Esc leaves fullscreen; a rapid
  double toggle doesn't stick; move/resize are refused while fullscreen;
  closing with the panel open saves the base size. Two first-run FAILs
  were test mistakes, not app bugs: a south-east drag from a window whose
  bottom already sits on the screen edge can't move the cursor further
  (fixed: drag the top edge), and fitPanel only moves the window up when
  the bottom would go off screen. Not in npm test (needs a display, a WM
  and xdotool); results go to test/e2e/out/ (gitignored). Lesson: never
  `pkill -f` a pattern that also appears in the shell's own command line.

- Extended the window-size interaction test with 6 more scenarios
  targeting "Match window to image ratio" specifically, per the owner
  ("이미지 사이즈에 맞추는 것도" - fit-to-image-size too): calling fitAspect
  while ALREADY fullscreen (not via a round trip) exits to windowed at
  the fitted size; a plain edge drag still works after a fit (not
  implicitly pinned); Reset Size after a fit returns to the TRUE default,
  not the fit's ratio; two fits in a row each recompute from the CURRENT
  bounds, not stale state (2:1 keep-width -> 340x173, then 1:1 keep-
  height correctly computes 173x173 but clamps up to MIN_SIZE 180x180 -
  first-run expectation was wrong here, not an app bug); an extreme
  ratio that needs scaling DOWN to fit the screen (not just up to
  MIN_SIZE) still preserves the exact target ratio; a fit survives two
  panel open/close cycles with no drift. 62/62 checks pass.

## Permanently excluded scope

- No macOS/Linux packaging unless explicitly requested — Windows installer
  is the only committed target for now.
- No cloud sync, accounts, or analytics of any kind.
- No auto-update mechanism (would require a hosted update feed / signing
  infrastructure not currently owned).
