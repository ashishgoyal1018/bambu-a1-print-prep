# Lessons from real failures (do not repeat)

Every lesson below happened on a real Bambu Lab A1 mini with real prints. The measurements are from those prints and
their sliced files.

## 1. Wrong start and end G-code

**What happened:** the project's printer settings had been flattened from Bambu Studio's system preset JSON
**without resolving its `include` templates**. That pulled generic and X1/P1 start and end code into the project.
The result: a purge line drawn to Y200, the head parked at Y265 on a 180 mm bed, and the nozzle held at 205 °C
instead of 220 °C. Every file delivered that day had it.

**Fix:**
- When building the machine config, resolve every `include` (the `... template machine_start_gcode` etc. JSON files
  in the system `BBL/machine` folder; paths in `bambu-studio-cli.md`), then copy every machine key over the project
  config.
- Or start from a project that Bambu Studio itself saved with "Bambu Lab A1 mini 0.4 nozzle" (or "Bambu Lab A1 0.4
  nozzle") selected.
- Valid enum strings: `print_sequence: "by layer"`, `wall_sequence: "inner wall/outer wall"`.
- `z_hop` is a *machine* key and the machine overlay overwrites it. Set `filament_z_hop` instead.
- `check_gcode3mf.py` now catches this: it looks for the printer's own start-code marker and checks every move
  against the bed.

## 2. A tall part with a tiny footprint came off the plate

**What happened:** a cat head (from the MakerWorld "Cute Cat Motion Key Holder") stands on a 5.5 mm peg disc: about
23 mm² of contact, centre of mass 10 mm up, tree supports under it. One came loose mid-print and fell, and
spaghetti followed.

**Contributing causes:** `auto_brim` added no brim; default travel was 700 mm/s at 10000 mm/s² on a sliding bed.

**A brim does not fix this.** Bambu Studio silently **drops or clips the brim where tree-support bases touch the
part** (tested). It only appears with "on build plate only" supports, and even then only as a fragment.

**What fixed it:**
- `raft_layers 3`, `raft_contact_distance 0.1`. Bed contact went from 23 to about 510 mm² per part, for 5 minutes
  and 0.9 g.
- `travel_speed 250`, `travel_acceleration 3000`, `default_acceleration 1500`, `filament_z_hop 0.6`.

**Rule:** in a Bambu project 3MF, set brim and raft options **per object**, as metadata on the object in
`Metadata/model_settings.config`. The global value alone was ignored for the brim. `bed_contact.py` encodes the
thresholds: ratio < 3 raft, 3–15 brim + gentle travel, ≥ 15 fine. The cat head had a ratio of 1.2.

## 3. The "lots of wasted filament" at the start is normal

- Without an AMS, the A1 mini start code flushes **50 + 50 + 5 mm** of filament at X -13.5, Y 0, in mid-air off the
  bed's front-left corner, then shakes and wipes the nozzle.
- Through a 0.4 mm nozzle that becomes about 2 m of thin string, but it is only **about 0.3 g**.
- Do not edit or shorten it: it clears the previous colour (e.g. translucent after white), and Bambu tuned it.
- Tell the user to lift the strings off after the wipe and before the first layer, or to put a catch tray at the
  front-left.

## 4. Supports on clear parts, and the CLI ignores support blockers

- On translucent prints, keep supports off outer faces, e.g. over a rounded bottom edge.
- **The Bambu Studio CLI ignores support-blocker parts** (tested): a blocker in the project changed nothing in the CLI
  slice. Instead:
  - use `support_on_build_plate_only = 1` for that object, or re-orient the part;
  - or change the geometry so the overhang needs no support (e.g. fill hidden inside ceilings to 45°);
  - if a blocker is truly needed, set it in the Bambu Studio GUI, slice there, and confirm the support grams with
    `filament_breakdown.py`.
- Never put supports into a print-in-place hinge or lever gap.

## 5. The heaviest option was delivered without showing its cost

**What happened:** to get a "glass look", plate 1 of the cat key holder went out with 6 walls and 100% infill:
5 h 54 min and 92.7 g, 97% of solid. No lighter option was offered. The user's own re-slice with Studio defaults came
to 2 h 29 min and 54 g, and the user rightly asked why the gap was 39 g.

**Where the grams went:** the box walls and floor are 4 mm thick and the cover has a solid 25 mm wedge. 6 walls plus
100% infill printed all of that solid.

**Measured options for that plate** (same parts, all sliced, grams from `filament_breakdown.py`; solid = 95.2 g):

| Option | Time | Grams | % of solid |
|---|---|---|---|
| Studio defaults, no supports | 2 h 29 | 53.8 | 57% |
| Studio defaults + supports | 2 h 39 | 55.3 | 58% |
| **Light: 2 walls + 15% gyroid + all fixes (chosen)** | 4 h 09 | 57.5 | 60% |
| Balanced: the designer's 3 walls + 15% gyroid + all fixes | 4 h 35 | 67.3 | 71% |
| 4 walls + 15% gyroid (slower interior) | 5 h 09 | 75.3 | 79% |
| Solid walls: 6 walls + 15% gyroid (slower interior) | 5 h 27 | 81.2 | 85% |
| Glass look: 6 walls + 100% | 5 h 54 | 92.7 | 97% |

Light and "defaults + supports" weigh about the same, but Light takes 1 h 29 min longer: the slow, glossy outer walls
(50 mm/s at 1000 mm/s² vs Studio's 200 at 5000) and gentle travel. Tell the user that this time buys quality and
safety, not filament.

**Fix:** always show the options table (SKILL.md section 3). Deliver the light option as the main file; put the others
in `alternatives/` with grams and time in their names.

## 6. The layer count is not height ÷ layer height

**What happened:** the user was told to expect "225 layers" (36 mm ÷ 0.16 mm) for a plate with tree supports. The
file had **315**.

**Why:** with `independent_support_layer_height = 1`, supports print at their own heights, and Bambu counts those as
layers. Only the no-support slice had 225.

**Rule:** quote the layer count that `check_gcode3mf.py` reads from the G-code header (`total layer number`).

## 7. Infill pattern: gyroid only where it earns its time

**Measured** on a stacked ribbed gift box: 2 boxes per plate, PLA Basic, 0.12 mm, 2 walls, 15%, only the pattern
changed:

| Pattern | Time | Grams | Sparse infill |
|---|---|---|---|
| gyroid | 9 h 10 | 102.1 | 16.3 g |
| grid (Bambu's default) | 8 h 21 | 94.8 | 9.0 g |
| cubic | 8 h 46 | 98.6 | 12.8 g |
| zig-zag | 8 h 43 | 99.2 | 13.4 g |
| lightning | 7 h 43 | 87.1 | 1.3 g, on only 73 of 340 layers |

- **The outside is identical with every pattern.** Outer wall, inner wall, top surface and bridge grams matched in all
  five slices; the pattern changes only the hidden interior.
- **Crossings:** grid and cubic cross their own lines within a layer, so the nozzle passes over fresh plastic at every
  crossing. On a bed-slinger each pass nudges the part: harmless for a part that grips the plate, a risk for a small
  or tall one. Gyroid, zig-zag and lightning never cross within a layer.
- Nozzle wear is not a reason to pick either pattern: PLA is soft.

**Rule:**
- Opaque filament on a part that grips the plate (`bed_contact.py` ratio ≥ 15): **grid**.
- **Gyroid** for: ratio < 15 (small, tall, slender parts); translucent filament at any size (grid shows a hard
  criss-cross through clear walls); functional parts loaded in several directions (clips, hinges, handles).
- **Lightning** only if the user chooses it after a test print: it leaves thick walls nearly hollow.
- On a plate that mixes both kinds, set the pattern per object, and check each object's sparse-infill grams against a
  slice of that object alone.
- Slice both and quote the difference: on the gift box it was 50 min and 7 g per plate.
- On the first grid print, look at the outer walls for infill print-through.

## 8. Raised ribs and surface relief printed solid

**What happened:** the ribbed gift box sliced at 89% of solid (58.7 g, 3 h 41 min per box). With default settings,
Bambu turns narrow ribs and the thin bands behind them into solid infill.

**Fix:** `minimum_sparse_infill_area = 0` and `ensure_vertical_shell_thickness = partial` on any part with raised ribs,
beads, flutes or deep texture. Check the % of solid after slicing; it should be near 57–60% for a light part.

## 9. "Input files not found" with files that exist (Windows)

**Cause:** the full path was over 260 characters (deep folders plus long descriptive file names).

**Rule:** keep every input and output path under 260 characters; shorten folder names before renaming files.

## 10. Name plates made from fonts are often broken meshes

**What happened:** a script-font name plate was non-manifold: the letters overlapped each other and the backing had
tiny gaps.

**Fix:** rebuild the name as one solid before slicing: union the letters (or rasterise to a height map, close gaps of
about 0.8 mm, and remesh), then check it is watertight. Do this **for every new name**: every name overlaps
differently. Check the thinnest stroke is at least 0.7 mm and the raised height is what the user asked for.
