# CYBER SNAKE 賽博蛇 — Handoff

Live: https://fung2222.github.io/cyber-snake/ · Demo: `?demo=1` · part of CYBER ARCADE (`fung2222/cyber-arcade`).
CYBER SNAKE predates cyber-kit; it has its own renderer/effects/UI. v1.1 (2026-10-02) made minimal-risk changes only.

## 1. Design
True-3D snake on a 20×20 neon grid. Eat cores → grow + score (combo up to ×3). Each level: target cores (5 → 10), faster tick (0.155 s → 0.062 s cap), new obstacle layout, **auto background swap** (8 curated cyber themes: floor pattern + rain/dust/fog + CSS haze; Hub Art Bible palette).

## 2. Endless mode (v1.1)
- Levels never end; there is no final level. Levels 1–6 use authored layouts; 7+ are procedural symmetric layouts seeded by level (`layoutFor`).
- Capped curve: `speedFor` floor 0.062 s/tick (reached at level 9), `targetFor` cap 10, procedural obstacle count cap 10.
- Milestones: every `MILESTONE_EVERY` = 10 levels → `milestoneBonus(level)` = 500 × level/10 points + milestone banner. Banner shows `ENDLESS` past level 6.
- Records: hi-score (`cyberSnake.hi`) and best level (`cyberSnake.bestLevel`, the endless record, shown on the start screen).
- Test hook: `window.__snake.levelTo(n)`.

## 3. Bilingual zh-HK / en (v1.1)
- Uses only cyber-kit v0.3.19 `core/i18n.js`, vendored standalone at `vendor/cyber-kit/core/i18n.js` (no other kit module adopted — lowest risk).
- Strings: `js/strings.js` (`{key: [zh-HK, en]}`). HTML uses `data-i18n`, `data-i18n-html`, `data-i18n-attr`. Dynamic text (level banner, death reason, WebGL error) via `t()` (imported as `tr` in `main.js` to avoid clashing with frame-time variables).
- Toggles: language lives in the gear settings sheet; pause also has `#btn-lang2`. Persisted in `localStorage cyber.lang` (shared by all CYBER games); `?lang=en|zh` forces; default from `navigator.language`.
- 3D shop-sign textures in `world.js` remain Chinese/English decoration (in-world art, not UI).
- Added `<meta name="robots" content="noindex,nofollow">` and a bilingual `privacy.html`.

## 4. Tests
`python tests/occlusion.py [url] [seeds]` — scenery-occlusion raycasts (see §7). `python tests/occlusion_shots.py URL OUT PREFIX [seed]` — snake parked in the bottom-right corner at 412×915 + 1280×800.
`python tests/smoke.py [url] [out]` — 412×915 touch + 1280×800: default language, toggle live + persisted, start, endless level 12 + level 20 milestone, pause/resume, forced wall death with translated reason, best level saved, demo, zero console errors.
`node tests/reachability.test.mjs` — food never spawns inside a sealed obstacle pocket (level 14). `node --test tests/audio.test.mjs` — no ambient BGM bed / noise percussion. `python tests/intro.py [url]` — one title intro, no separate `#loading` overlay; background dims to 0.34 over 2.6 s. `python tests/start-loading.py [url]` — START shows two rotating rings + `Loading...`, then clears before play.
Last run 2026-11-03: reachability + audio + intro + start-loading PASS; smoke pending full run.

## 5. Ads
Web build has no ads. If packaged: natural break = game-over screen (Retry/Menu), never mid-level or at a level-up banner.

## 6. Known issues / ideas
- Headless SwiftShader ≈ 3 FPS; tests poll state.
- Not on cyber-kit renderer/UI; a full port is possible but was out of scope (minimal-risk rule).
- Portrait follow camera frames the arena from far back (fit 2.3): with the snake on one side, the opposite arena edge can be outside the screen (framing, not occlusion; unchanged).

## Audio loudness + glow (2026-10-03, matches cyber-kit v0.3.0)
- `js/audio.js` keeps its own engine but now uses the kit chain: buses → glue compressor (−16 dB, 2.5:1) → limiter (−4 dB, 20:1) → soft clip → `out` (mute). `MUSIC_TRIM_DB` 3.9 / `SFX_TRIM_DB` 3.5 put the music at ≈ −20 LUFS and the SFX/BGM ratio near 0 dB like every other CYBER game (measure with cyber-kit `tests/loudness.py … cyber-snake:AudioEngine:snake`).
- Glow: `?glow=low|high` / shared `localStorage cyber.glow`, default LOW (bloom ×0.45, radius 0.25, threshold 0.92, less aberration). Pause screen GLOW button (`#btn-glow`). Fog density 0.017 → 0.012.

## 7. Scenery occlusion fix (2026-10-06)
**Bug (Roy, Android portrait ≈ 412×915):** near the bottom-right corner the snake vanished behind city buildings.
**Root cause:** the random skyline only kept a fixed clear square (|x|,|z| ≥ 27, buildings 10–40 tall from r ≈ 31), but on portrait screens every camera is pushed back by `fit` = 1.25/aspect (capped 2.3): the chase camera sits at z ≈ 33–35, y ≈ 26, the top camera at (0, 57.5, 34.5) and the attract/game-over orbit at r = 33, y 8–11, i.e. *inside* the building ring. Towers between camera and arena (often the camera was inside one) hid the near (bottom) edge and corners. Desktop (fit 1, camera z ≤ 19) was not affected.
**Fix (structural + safety):**
- `js/camrig.js` — single source of truth for camera poses (`followPose`, `topPose`, `orbitPose`, `shakeOffset`, `fitFor`) used by `main.js`, plus `cameraEnvelope()`: sampled positions for every mode, fit 1…2.3 (any aspect / rotation), head anywhere, any heading.
- `World.buildSightField()` — top-down height cap (0.5-unit grid) = lowest camera→arena-edge sight line over each spot (rays to the arena perimeter cover every cell: anything ground-based that blocks an inner cell also blocks the perimeter point below where that ray crosses the edge). City placement: footprint inflated by `SIGHT.MARGIN` 1.0 (shake + slop); a building taller than cap − 0.8 becomes a low neon **podium** under the sight lines, or is dropped if < 3 high. Signs must sit fully under the cap. Full-height towers now start ≈ r 40 in the camera's direction; podiums ring the near side. Cost ≈ 35 ms at load.
- `World.updateOcclusion()` (called after the camera each frame) — safety fade: any registered occluder (buildings under a sight line, signs, corner pylons) whose box crosses camera → snake head / food / arena edge samples dithers to 12 % (holographic Bayer dither, neon edges kept; pylons/signs via opacity). In practice it only fires for the corner pylons when the low title/game-over orbit lines up with a diagonal. `?nofade=1` disables it (tests).
- Test hooks on `window.__snake`: `THREE, world, camera, rig, cellToWorld, snakeView, camMode, setCamMode()`; `world.scenery` = every scenery mesh.
**Test:** `tests/occlusion.py` raycasts (THREE.Raycaster on the real scene, against `world.scenery`) — (1) envelope: follow (head on every cell → head cell; 9 heads → all 400 cells), top, orbit; fits = viewport + 1/1.65/2.3; no shake + 8 shake-box corners; run with `?nofade=1` (structural: zero building/sign/billboard hits in all modes, zero pylon hits in follow/top) and with the fade (zero hits of anything); (2) live game at levels 1–7, 12, 20: follow + top with the snake in all 4 corners and on all 4 edges (level 1) / bottom-right (others), camera transitions, attract orbit — all 400 cells; plus a negative-control self-test (injected tower must be detected). 412×915 touch + 1280×800, seeds 1,2,3. Last run 2026-10-06: ALL PASSED (99 checks), smoke ALL PASSED.
**Known gaps:** fade on a real 60 fps device takes ≈ 0.1–0.3 s (only reachable during camera swings / pylon diagonals); energy walls/rails, rain, dust and traffic sprites are not treated as occluders (additive/transparent); the envelope is sampled (dense + inflated margins), not analytic. If camera code changes, update `camrig.js` (the layout and the test follow it automatically).

## 8. Feel polish pass (2026-10-17)
Enhancement pass on the first CYBER game (keep endless + hub=`?hub=1` Arcade Menu; do not rewrite art).

### Boost / speed burst
- Hold **Shift**, **B**, or **Space** (while playing) for a short tick-rate boost (`BOOST_MULT` 1.85, duration 0.85 s, cooldown 2.4 s).
- Neon boost trail ribbon + sparkle drip while active; head/body emissive kick.
- Mobile / touch: on-screen **BOOST** button (bottom-left) with meter (ready / active / cooling).
- Logic in `js/game.js` (`setBoost`, `boostFrac`); SFX `boostStart` / `boostEnd`.

### Eat-bean VFX + tiers
- Suck-in swirl (`suckIn`) then layered burst / ring / shockwave.
- Food can be **special** (~18% or every 7th eat): bigger VFX, ×2 score, warm tint, `tier: special`.
- Combo eats use `tier: combo` SFX layers. Score popup kinds: `.special` / `.combo-eat`.

### Combo
- Existing HUD combo bar kept; added floating **COMBO ×N** toast, ground `ComboAura` glow ring, extra shockwave, `audio.combo(n)`.

### Turn trail
- `onTurn(nd, prev)` emits a short motion streak opposite the previous heading (`turnTrail`).

### Ambient
- Neon rain slightly more theme-tinted; billboard rare drop-out flicker; shop-sign flicker a touch snappier. Still soft — does not obscure play.

### Near-food hint
- Very soft additive chevron from head toward food when Manhattan distance ≥ 4 (`FoodHint`). Default **on**; toggle with **H** or HUD hint button; persisted `localStorage cyberSnake.foodHint` (`0` = off).

### SFX
- Tiered `eat`, `combo`, `boostStart`/`boostEnd`, fully tonal BGM (no ambient noise bed / hats / snare). Still the local `AudioEngine` (SynthAudio-style primitives, kit loudness chain).

### Controls (additions)
| Input | Action |
|---|---|
| Shift / B / Space (in play) | Boost hold |
| On-screen BOOST | Boost hold (touch) |
| H / hint button | Toggle food hint |

Shots: `/workspace/shots/snake-polish/`. Author commits as 嘉豐.

## Per-level backgrounds (2026-10-31)

On every `levelUp` → `setTheme(level)` → `world.setBackground(theme)` + `ui.setBgCss`.
Themes in `js/levels.js` `THEMES` (8, cycle via `themeFor`): `grid-alley`, `rain-streaks`, `scan-magenta`, `circuit-cyan`, `night-market`, `acid-caution`, `volt-hex`, `ember-harbor`.
Floor modes 0–7 in `world.js` NeonFloor shader (`uBgMode`); rain/dust/fogDensity lerp; CSS `#fx-atmo` + `#scanlines` crossfade.
Debug: `window.__snake.levelTo(n)` / `window.__snake.theme`.
Ad revive / reward revive / numbers combo juice = deferred (not this task). Tip neon-swarm untouched (v0.9.205).

## Deep pass 2026-11-03
See `docs/DEEP-AUDIT-2026-11-03.md`: food spawn now restricted to reachable cells (level 14 had sealed pockets); BGM no longer has an ambient noise bed or noise percussion; the separate boot overlay was removed so there is one title intro, with the background dimming to 0.34 over 2.6 s; START now shows two glowing rings + `Loading...` before play. Tests: `node tests/reachability.test.mjs`, `node --test tests/audio.test.mjs`, `python tests/intro.py`, `python tests/start-loading.py`.

## First-run coach + control hint + L1 ease-in (2026-12-20, v0.3.22)
Roy's "新手 5 分鐘" review of the opening (390×844):
- **Was:** no control hint anywhere; the snake started moving immediately, hitting the top wall in 2.3 s (15 cells × 0.155 s) before a new player could react.
- **First-run coach** — `#coach` overlay (`index.html`) + `coachStart()/coachEnd()` in `js/main.js`. On a device with no `localStorage cyberSnake.coach`, the first play starts frozen (`coach = true` → the frame loop skips `game.update`) showing a 4-arrow cluster + 「滑動轉向」/「撳住「衝刺」加速」 (touch) or the arrow-key line (desktop). The first directive input (`dir()`) or BOOST press calls `coachEnd()`: sets the flag, hides the overlay and queues that direction. Never shown again; `DEMO` / `?demo=1` skips it; `toMenu()` calls `coachEnd(false)` (no flag).
- **Start-screen hint** — `.snake-hint` block inside `.menu-meta`: touch shows `touchHint` (「手機：滑動轉向 · 撳「衝刺」加速」), desktop (`hover:hover` + `pointer:fine`) shows `keysMove`. NOTE: the class cannot be named `.controls-hint` / `.touch-hint` / `.keys-hint` — cyber-kit `ui/hud.css` force-hides those under `.menu-home .menu-meta` with `!important`.
- **Level-1 ease-in** — `speedFor(1) = 0.17 s`; from level 2 the old curve resumes shifted by one level (`0.155 − (level−2)×0.0125`, cap 0.062 at level 10). Levels 2+ feel identical to before, one step later.
- Cache-bust: `css/style.css?v=0.3.22`, `js/main.js?v=0.3.22`, and `./levels.js?v=0.3.22` in all four importers (`ai.js`, `game.js`, `main.js`, `world.js`) + `./strings.js?v=0.3.22` (same specifier everywhere so only one module instance).
- Test `tests/first-run.py`: hint visible · coach shown on first play · snake stays put for 3 s · first ArrowRight clears coach + sets flag + snake moves · second play no coach · L1 interval 0.17 / L2 0.155. Last run 2026-12-20: ALL PASSED (zero console errors). Debug hook `window.__snake.coach`.
