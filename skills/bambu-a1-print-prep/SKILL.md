---
name: bambu-a1-print-prep
description: Prepare, slice and check 3D prints for a Bambu Lab A1 mini or A1 (0.4 nozzle, with or without AMS lite). Use whenever making a model "ready to print", building Bambu Studio projects or .gcode.3mf files, choosing slicer settings, comparing filament use or print time, planning colours without an AMS, diagnosing a failed print, or planning printer maintenance on these printers. Holds filament-budget rules, multi-colour pause planning, and mandatory pre-flight checks learned from real failed prints.
license: MIT
---

# Bambu Lab A1 / A1 mini print prep

Turn a downloaded or designed model into a sliced file that prints right the first time, uses no more filament than
it needs, and comes with clear instructions. Everything here was learned on a real A1 mini; the A1 is the same
bed-slinger design with a larger bed, so the same rules apply.

## 1. Know the user's setup (ask once, then remember)

**First, read `my-setup.md` in this skill's folder if it exists.** It holds this user's printer, filaments and
preferences, and it is private: it is git-ignored and never published.

**This skill may be published publicly.** Put anything specific to this user (their filaments, presets, file paths,
names, projects) in `my-setup.md`, never in SKILL.md, `references/` or the scripts. General lessons and measurements
belong in `references/`.

Ask for anything you don't know (and that isn't in `my-setup.md`), then save it to `my-setup.md` (copy
`my-setup.example.md` to start):

| Item | Default if the user doesn't say | Why it matters |
|---|---|---|
| Printer | A1 mini | Bed size and the start G-code. **A1 mini: 180 x 180 x 180 mm. A1: 256 x 256 x 256 mm.** Both are bed-slingers: the bed moves in Y and jerks the part. |
| Nozzle | 0.4 mm stainless steel (stock) | Abrasive filaments (glow-in-the-dark, CF, wood, marble) need hardened steel. |
| Plate | Textured PEI | Adhesion and first-layer settings. |
| AMS lite | **None** | Without it, a second colour needs a manual pause or a separate plate (section 6). |
| Filaments on hand | Ask: brand, type, colours | Use only filaments the user actually has. Use the matching `@BBL A1M` (A1 mini) or `@BBL A1` system profile. |
| Speed preference | Prints on Silent? | See "Delivering" (section 8). |
| Weight preference | Light parts, good finish | See section 3. |

Paths to Bambu Studio and its presets on each system are in `references/bambu-studio-cli.md`.

## 2. Workflow

1. **Get the model.** Prefer the designer's own 3MF over a bare STL: it carries a tested profile.
   Check the licence: MakerWorld's "Standard Digital File License" is personal use only (no selling prints).
2. **Check the setup** (section 1) and pick filaments the user has.
3. **Plan orientation and adhesion** with `scripts/bed_contact.py` (section 5).
4. **Plan colours** if there is more than one (section 6).
5. **Build the project** with the correct printer settings. This is where most failures start:
   read `references/bambu-studio-cli.md` and lesson 1 in `references/lessons.md`.
6. **Slice, then measure:** `scripts/filament_breakdown.py` for grams per feature and % of solid.
7. **Offer options** when they differ by more than about 20% in grams or time (section 3).
8. **Run the mandatory pre-flight** (section 7). Never skip it.
9. **Deliver** the ready file, the editable project and a short PRINT_GUIDE.md (section 8).

## 3. Filament and time are requirements, not afterthoughts

Users notice wasted filament. Every setting that adds material or time has to earn it, and the user sees the cost
before printing.

**Default: light parts, good finish.** About 57–60% of solid is right for most decorative and gift items. Parts may
be hollow inside; quality comes from finish settings, not mass: slow outer walls and top surface, enough top and
bottom layers, supports only where an overhang would sag, and a clean seam.
Default to **2 walls + 15% infill** unless a part is structural or very thin, and say why if it needs more.
Infill pattern: **grid** for opaque parts that grip the plate well, **gyroid** for small or tall parts and for
translucent filament (lesson 7).

1. **Know the ceiling.** Solid mass = mesh volume (cm³) x 1.24 g/cm³ for PLA. A 100% infill print weighs almost
   exactly that. Report every option as "% of solid".
2. **Start from the designer's profile** (walls, infill, supports in the downloaded 3MF). It is tested. Change only
   what has a reason (the printer's limits, adhesion, the user's colours, the look), and state the reason and the
   gram cost of each change.
3. **Infill only fills what walls don't.** A slab of thickness *t* is all wall once 2 x wall_loops x 0.45 mm ≥ *t*.
   Measure the part's wall and floor thickness first. Adding walls until thick slabs are solid is the heavier
   "solid walls" option; offer it, don't default to it. 100% infill is the heaviest option.
4. **Translucent PLA does not turn clear at 100% infill.** It turns evenly frosted, and costs far more
   (+38% filament and +1 h 19 min on a measured part, lesson 5). Gyroid at 15% looks intentional through clear
   walls; grid shows a hard criss-cross.
5. **Show options before delivering** whenever they differ by more than about 20% in grams or time: a small table
   of Light / Balanced / Max with *sliced* time and grams, the recommended one marked. Never pick the heaviest
   silently.
6. **Waste outside the parts counts too.** The start flush costs about 0.3 g per print, so put same-colour parts on
   one plate. Use "supports on build plate only" where possible. Add rafts and brims only where `bed_contact.py` says
   they are needed.
7. **Speed changes time, not grams.** Keep slow only what is seen (outer wall, top surface). Speed up the hidden
   interior within the filament's max volumetric flow. Measured: three slices of one plate at different interior
   speeds all weighed 67.29 g and took 4 h 21, 4 h 35 and 4 h 55.

Measured option tables and tested settings are in `references/settings.md`.

## 4. Settings that work (summary)

- **Opaque PLA Basic:** 220 °C nozzle / 65 °C bed, max volumetric flow 12–15 mm³/s, 0.12 mm layers for faces and
  lettering, seam "back" to keep it off faces, grid infill if the part grips the plate (gyroid otherwise).
- **Translucent PLA:** 2 walls (Arachne), 15% gyroid, 6 top and 6 bottom layers, outer wall 50 mm/s at 1000 mm/s²,
  max volumetric flow 12 (Bambu's own value; don't raise it), fan 80–100%, 220 °C / 65 °C.
- **Raised ribs, beads, flutes or deep texture:** `minimum_sparse_infill_area = 0` and
  `ensure_vertical_shell_thickness = partial`, or the relief prints solid (lesson 8).
- **Small, tall or slender parts:** gentle travel (`travel_speed 250`, `travel_acceleration 3000`,
  `default_acceleration 1500`, `filament_z_hop 0.6`) plus a brim or raft per section 5 (lesson 2).
- **Elephant-foot compensation:** 0.15 for print-in-place hinges and pegs, 0 for rounded bottom edges.
- **Print-in-place hinges:** a "floating regions" warning is usually a false alarm. Never put supports into a hinge
  or lever gap.

Full detail: `references/settings.md`.

## 5. Will it stay on the plate?

Run `python -I scripts/bed_contact.py PART.stl ...` on every part **in its print orientation**:

| Contact / height ratio (mm² per mm) | Do this |
|---|---|
| **< 3** | Raft (`raft_layers 3`, `raft_contact_distance 0.1`) or re-orient. A brim alone is not enough. |
| **3–15** | Brim (3–5 mm) plus gentle travel. Use gyroid infill. |
| **≥ 15** | Fine as is. |

In a Bambu project 3MF, set brim and raft **per object** in `Metadata/model_settings.config`; the global value alone
was ignored for the brim. Bambu Studio silently drops the brim where tree-support bases touch the part (lesson 2).

## 6. Colours without an AMS lite

Every colour change is manual. Plan in this order (full method: `references/colours-without-ams.md`):

1. **Layer by layer, with pauses (preferred).** Export each colour's parts in their **assembled** position, then run
   `python -I scripts/color_layers.py white=base.stl pink=letters.stl [--layer 0.12] [--first 0.2]`.
   It tries all 6 orientations and reports conflict layers, colour order, number of swaps and the exact `top_z` for
   each pause. Pick 0 conflicts, the fewest swaps and good bed contact. Put each pause in
   `Metadata/custom_gcode_per_layer.xml` as `<layer top_z="…" type="1" … gcode="M400 U1"/>`.
2. **Design for it.** Small accents (a name, a knob) can become a separate part in the accent colour, glued or pegged
   on (e.g. a Ø4.3 mm peg with 0.1 mm clearance).
3. **One plate per colour** when no orientation works; put all same-colour parts on one plate.
4. Tell the user the height or layer of each pause, which filament to load, and to be near the printer then.
5. Never suggest AMS-only features (prime tower, mid-layer colour change) to a user without an AMS lite.

## 7. Mandatory pre-flight (never deliver a sliced file without it)

1. `python -I scripts/check_gcode3mf.py FILE.gcode.3mf [--expect-pauses N] [--printer a1mini|a1] [--ams]`
   on **every** .gcode.3mf. It must say **PASS**. It checks the printer's own start code, every move within the bed's
   reach, the nozzle reaching the filament's temperature, no unplanned pauses, and no filament changes without an AMS.
   Its info lines give the **time, weight and layer count** to quote to the user (never compute the layer count:
   lesson 6).
2. `python -I scripts/bed_contact.py` on every part in its print orientation (section 5).
3. If a brim or raft was planned, confirm it is in the G-code (the checker lists brim sections and raft_layers),
   and check *where* the brim lines are.
4. Re-slice the editable project and confirm it reproduces the delivered time and weight.
5. `python -I scripts/filament_breakdown.py FILE.gcode.3mf`: state the grams per plate, the % of solid, and how they
   compare with the designer's settings. If the delivery is more than 20% heavier than the designer's settings, the
   user must have seen and chosen that option.

If the plugin's hooks are installed, a Stop hook re-runs check 1 on every new or changed `.gcode.3mf` in the working
folder and blocks the reply until a failing file is fixed.

## 8. Delivering

- Give the ready-to-print `.gcode.3mf`, the editable project `.3mf`, and a short `PRINT_GUIDE.md` with: per plate the
  time, weight and layer count (from the checker), filament and colour, pauses and what to load at each, and any
  options table.
- **Tell the user not to re-slice.** Open the `.gcode.3mf` with File > Open and press Print plate. Switching the
  Process or Filament dropdowns silently resets settings to defaults: one real plate came out at 2 h 29 / 54 g
  instead of 5 h 54 / 93 g that way.
- When the user opens the editable project: "keep project settings", and don't touch the Process or Filament
  dropdowns.
- **Silent mode:** if the user normally prints Silent, bake Silent-level speeds (about half of Standard, slower on
  outer walls) into the file and tell them to **leave the printer on Standard**. Switching the printer to Silent would
  halve the speeds again.
- **Filament colours:** set each filament slot's colour to the real filament so thumbnails look right
  (e.g. yellow `#F8DD60`, white `#FFFFFF`, baby pink `#F4B8C4`). A colour added at a manual pause (`M400 U1`) is not a
  filament change for Bambu: its grams are counted under filament 1. List the pause colour as filament 2 so the user
  sees what to load, and give the real per-colour grams in PRINT_GUIDE.md.
- Put heavier or slower alternatives in `alternatives/`, with grams and time in the file name
  (e.g. `..._SOLID-WALLS_81g_5h27m.gcode.3mf`).
- **The start flush is normal.** Without an AMS the start code extrudes about 2 m of thin string off the front-left
  corner (about 0.3 g). Tell the user to lift it off before the first layer; never edit it out (lesson 3).
- Respect model licences.

## 9. Lessons from real failures

Read `references/lessons.md` before building a project for the first time in a session. Short version:

1. Flattened printer presets without resolving `include` templates → wrong start code, moves off the bed, wrong
   temperature.
2. A tall part on a tiny footprint came off the plate → raft + gentle travel; brims get dropped under tree supports.
3. The start-up flush string is normal (about 0.3 g).
4. The Bambu Studio CLI ignores support-blocker parts.
5. The heaviest option was delivered without showing its cost → always show the options table.
6. The layer count is not height ÷ layer height when supports have their own layer height.
7. Infill pattern: grid for parts that grip the plate, gyroid for small, tall and translucent parts.
8. Raised ribs printed solid → `minimum_sparse_infill_area = 0`.
9. Windows paths over 260 characters → "input files not found".
10. Name plates made from fonts are broken meshes → union and check watertight for every new name.

## 10. Maintenance

When the user asks about plate cleaning, calibration, lubrication, nozzle wear or spare parts, use
`references/maintenance.md`.

## Scripts

| Script | What it does | Needs |
|---|---|---|
| `scripts/check_gcode3mf.py` | Pre-flight PASS/FAIL for a sliced file, all plates | Python 3.9+ only |
| `scripts/filament_breakdown.py` | Grams per feature (walls, infill, skins, supports, brim, flush) | Python 3.9+ only |
| `scripts/color_layers.py` | Can this multi-colour model print with pauses? Which side up? | Python 3.9+ only |
| `scripts/bed_contact.py` | Bed contact vs height: raft, brim or fine | `pip install numpy trimesh` |

Run them with `python -I` (or `python3 -I`, or `py -3 -I` on Windows) from this skill's folder.
