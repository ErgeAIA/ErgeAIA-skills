# Changelog

> Only changes that affect external behaviour are recorded. Format follows
> [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) with the six categories
> (Added / Changed / Deprecated / Removed / Fixed / Security) and SemVer;
> `metadata.version` in `SKILL.md` matches the top version block here.

## [Unreleased]

## v0.1.1 (2026-12-13)

Documentation alignment, command hardening, and path clean-up (no tracing algorithm or output changes).

### Fixed

- Added `--no-project` and `--with pillow` consistently across `SKILL.md`, `README.md`, `README.en.md`, and `references/evidence.md` so `uv run` never triggers unrelated project builds or drops `pillow` under `--check`.
- Removed stale "node overlay / 节点叠印" mentions after the static node layer was removed, and fixed the broken `SKILL 「Modes at a glance」` reference in `references/evidence.md`.

### Changed

- Added `scripts/studio.py` to bilingual README directory trees, updated self-check counts from 16 to 23, and aligned version tracking across 5 sources (including `VERSION` in `scripts/raster2svg.py`).
- Tightened font-studio UI details in `SKILL.md` and removed local machine/draft paths from `CHANGELOG.md` and `references/evidence.md`.

## v0.1.0 (2026-11-22)

First release. The draft `text-png-to-svg` was renamed `raster-to-svg` and the core was rewritten against measured evidence.

### Added

- **Grouped editable SVG**: one `<path id="cNN" fill-rule="evenodd">` per component (outer contour plus holes), grouped by horizontal gap into `<g id="glyph-NN">`.
- **Real-renderer verification**: `--check` rasterises **the SVG you are shipping** with resvg / rsvg-convert and reports `iou_rendered` / `ink_ratio`; with no renderer it sets `surrogate_metric` and the proxy must not be quoted as fidelity.
- **Typed words**: `--text "开源" --size 160` renders one line with a font and traces it — no image needed.
- **Colour layers**: `--colors` / `--merge` / `--merge-share` / `--grow`; K is an upper bound, not a promise of layer count.
- **Font studio** `scripts/studio.py`: lists CJK-capable faces on this machine (tofu rejected by comparing two glyph renders), previews them with `@font-face` and pure CSS, and only calls the tracer when you press generate; new `--font-index` selects a face inside a `.ttc`. **Three-way compare**: pick A/B/C side by side, a filter that matches font name and file path (Chinese names included), and generate from whichever column wins; the last 10 runs stay as thumbnails.
- **Removed the "show nodes" toggle**: the static vertex overlay duplicated the editor's live handles, ignored letter-spacing, and caused the stray-dots incident; the whole layer is gone (checkbox, CSS, JS, SVG injection). Use "edit nodes" to see vertices — those follow spacing.
- **Component labels bigger and clearer**: `c01…` on the canvas went from 9px grey to **13px bold dark grey** (white halo widened to 2.2px), moved 5px above each part's bbox; clicking a label highlights it orange and selects the row; labels track the spacing slider (measured x: 209 → 239).
- **Swatches now come from the theme vault**: 8 hand-picked colours became **26 in four groups** — 夜灯 (erge-dark, starting `#F2570F`), 晨光 (erge-light, starting `#FF6A2B`), 功能 (5), 基础 (5); values read from `ThemeVault/themes/erge/*/palette.md`, tooltips show "theme · role + hex". Data lives in `REPORT_PALETTE`.
- **Fixed the white dots in the vector view**: the vertex overlay `<g id="r2s-nodes">` had no initial `display`, so its 72 dots showed on page load regardless of the "show nodes" checkbox (which only toggled afterwards). It now starts at `display:none` and appears only when ticked (verified none → block).
- **Studio compare area is now horizontal**: three full-width bands (font name | wide preview | generate button) instead of three tall columns; long text auto-shrinks to fit (7 chars at 150px → 42px).
- **Studio lists every installed font**: previously only the 55 CJK-capable faces; now all faces (measured 258, 69 of them CJK), every face inside a `.ttc` expanded, and Latin-only fonts are usable for Latin text; new "CJK only" checkbox. The tofu probe now renders at 72px/40px, so fewer false rejections.
- **Generated links no longer 404**: the report link was broken because the Chinese file name was neither URL-encoded nor decoded server-side; URLs are now `quote()`d and the handler `unquote()`s them, and run directories are persisted so **links keep working after a restart** (verified 200 after restart). A missing run returns a human-readable page instead of a blank error.
- **Performance: 5-10x faster per trace, byte-identical output** (measured with `cProfile`, not estimated):
  - `fit_error` computed pairwise distances by broadcasting, allocating a `(samples x contour x 2)` temporary and taking **89%** of a run; rewritten as `|p|^2+|c|^2-2p.c`, one BLAS matmul: 3.57s → 1.06s on 4 glyphs.
  - `dense_poly`'s double Python loop vectorised (`np.repeat` + parameter grid), checked against the loop version on 50 random polygons at `atol=1e-9`.
  - Combined: 2 glyphs **1.40s → 0.27s**, 4 glyphs **3.57s → 0.67s** (~5.3x); the 12-glyph corpus keeps IoU mean 0.9468 / min 0.8937 and all 12 SVGs are **byte-identical**.
  - Tried and **deliberately rejected**: subsampling the `fit_error` probe to 300 (byte-identical on 16 glyphs). A randomised check showed it can miss the worst-distance spike by 17%, and that number picks the engine - luck, not correctness. Reverted, with a test pinning it to brute force within 1e-3.
  - Tried and **not faster**: `cv2.pointPolygonTest` measured 2x slower than BLAS, with different semantics (distance to boundary, not to nearest point).
- **Studio self-check banner**: when the process started before `raster2svg.py` was last modified, the page shows a yellow banner naming both timestamps and the exact restart command; it stays absent when fresh. `--reload` restarts the studio automatically instead (spawns a child because `os.execv` splits paths on spaces on Windows).
- **Studio favourites and memory**: starred fonts float to a "收藏" group at the top of every dropdown; the A/B/C picks and favourites live in `localStorage` and come back on reload; history thumbnails now render the **traced SVG itself** instead of the source raster, so polygon-vs-curve quality is visible at a glance.
- **Letter-spacing follow fix**: node handles and component labels did not move with the spacing slider because they live in SVG global coordinates while each glyph is translated by `<g transform="translate(dx,0)">`. Positions now include the parent group's translate and dragging goes through the path's own CTM; measured 350.5 → 380.5 (+30) on the second glyph.
- **Component labels on canvas**: `c01…c08` drawn over the artwork (muted, zoom-compensated), clicking one selects it, with a "show labels" toggle.
- **Interactive report / editor** `<name>.html` (generated by default): four views, zoom/pan, per-component toggles, node overlay, hover-highlighted coordinate table; no CDN, all assets inlined. Editing: per-part colours (picker, hex text, 8-swatch palette; hex strips # and 0x, accepts f00, rejects invalid values without touching the path), draggable anchors and Bézier handles, letter-spacing (per-group translation), simulated weight (stroke, not a font swap), undo/redo/reset, and SVG export. The source image is never written back.
- **Tests and corpus**: 16 unittest cases; an 8-image colour corpus generator (pure OpenCV, deterministic).

### Changed

- **Edge extraction**: now the 50%-coverage iso-line at 4x supersampling; the ink plane adapts to paper and ink core (grey text traces; black-on-white stays 127.5).
- **Engine routing**: per contour, fit both engines and keep the smaller max deviation (ties → fewer nodes); rectilinear shapes are no longer forced to curves (口 at 96 px: 0.93 → 0.52).
- **Defaults**: `--min-area` 300 → 20 (the old value deleted the 189 px² dot of 之 at 128 px); `--close` 2 → 0; `--ss` now also applies to colour mode.
- **One ship gate**: `--check` = iou ≥ 0.88 **and** ink_ratio ∈ [0.95, 1.05] **and** a renderer present; 0.90 is the high-precision target (corpus minimum 0.8937).
- **SKILL.md rewritten in Chinese and slimmed**: 208 → 163 lines, description is now "what it does + Use when"; measured numbers moved to `references/`.
- **Decoupled from the host**: host-specific paths and tools removed; plain file paths plus an optional renderer.
- **Docs and assets**: `SKILL.md` rewritten in Chinese in execution order (208 → 133 lines, conclusion first); added `README.en.md` and `CHANGELOG.en.md`; a skill banner (`assets/banner.svg`, `.json`, `.png`); and `assets/shot.ps1`, a screenshot helper (zero-margin wrapper, renders 300px taller, crops to content, warns on overflow) shared by the banner and the evidence page instead of hand-rolled one-offs that clipped a strip.

### Fixed

- Non-ASCII paths could not be read: any Chinese or spaced filename failed with `cannot read image`.
- Low-contrast ink produced no contours: `#999` 0.9399, `#ccc` 0.9354 (potrace returns an empty file on both).
- Half-pixel inset eroded thin strokes by 10-25%.
- Counters were filled in (口 / 日 / 回 inner areas).
- Colour scoring was wrong twice: first against a white canvas, then by converting the colour render to grey (16.9 → 34.5 dB).
- `--text` rendered onto a canvas 4x too large; pillow was missing from the requirements; a failed colour render still produced a score.
- 17 places where the docs disagreed with the measurements (number ranges, colour output contract, the "not tested" list, test counts).

### Verified

- 12 reference glyphs, IoU: 0.933 mean / 0.894 worst here; vtracer polygon 0.913 / 0.856; potrace 1.16 0.957 / 0.918.
- Real photos at K=16: 31.84 / 27.40 dB (vtracer 22.32 / 15.79); colour corpus at K=6: 28.9 dB mean (vtracer 26.5).
- Reproduce commands and untested items: `references/evidence.md`.
