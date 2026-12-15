# Settings that worked on the A1 mini

All values are Bambu Studio setting names. They apply to the A1 too, which uses the same hotend and the same kind of
moving bed. Use the `@BBL A1M` filament and process profiles on an A1 mini and the `@BBL A1` ones on an A1.

## Translucent PLA: light with a good finish (default)

| Setting | Value | Why |
|---|---|---|
| `wall_loops` | 2 (Arachne) | Light; finish comes from speed, not walls |
| `sparse_infill_density` / pattern | 15% gyroid | Gyroid looks intentional through clear walls; grid shows a hard criss-cross |
| `top_shell_layers` / `bottom_shell_layers` | 6 / 6 (about 1 mm) | The top closes cleanly over light infill |
| Outer wall speed / acceleration | 50 mm/s / 1000 mm/s² | Visible faces slow and glossy |
| Top surface acceleration | 1000 mm/s² | Same |
| Inner wall speed | 100 mm/s | Inner walls show faintly through the outer wall |
| Sparse infill / internal solid infill speed | 200 / 150 mm/s | Hidden, so fast |
| Other moves acceleration | 4000 mm/s² | Hidden |
| Max volumetric flow | 12 mm³/s | Bambu's value for PLA Translucent; don't raise it to save minutes |
| Fan | 80–100% | |
| Nozzle / bed | 220 °C / 65 °C | |
| Seam | aligned, or "back" when the face points to -Y | |
| Supports | only where an overhang would sag: tree (slim), 30° | Keep them off rounded outer edges |

Measured: cat key holder plate 1 took 4 h 09 min, 57.5 g, 60% of solid. The designer's 3 walls: 4 h 35 min, 67.3 g, 71%.

## Translucent "glass look" (only when the user chooses it after seeing its cost)

Walls that fill every thin slab (e.g. 6 on 4 mm walls), 100% infill, volumetric flow 10. It comes out **evenly
frosted, not clear**. Cat key holder plate 1: 5 h 54 min, 92.7 g, 97% of solid.

## Opaque PLA Basic (white, ivory, pink, yellow and other colours)

| Setting | Value |
|---|---|
| Nozzle / bed | 220 °C / 65 °C |
| Max volumetric flow | 12–15 mm³/s |
| Layer height | 0.12 mm for faces and lettering; 0.16–0.20 mm for hidden or large parts |
| Infill | 2 walls + 15%: grid if `bed_contact.py` ratio ≥ 15, gyroid below |
| Seam | "back", to keep it off faces |

## Parts with raised ribs, beads, flutes or deep texture

`minimum_sparse_infill_area = 0`, `ensure_vertical_shell_thickness = partial`. Without them the relief prints solid
(the ribbed gift box sliced at 89% of solid).

## Small, tall or slender parts (bed-slinger safety)

| Setting | Value |
|---|---|
| `travel_speed` | 250 mm/s |
| `travel_acceleration` | 3000 mm/s² |
| `default_acceleration` | 1500 mm/s² |
| `filament_z_hop` | 0.6 mm (not `z_hop`: that is a machine key and gets overwritten) |
| Raft (ratio < 3) | `raft_layers 3`, `raft_contact_distance 0.1` |
| Brim (ratio 3–15) | 3–5 mm, set per object in `model_settings.config` |

## Other

- **Elephant-foot compensation:** 0.15 for print-in-place hinges and pegs, 0 for rounded bottom edges.
- **"Floating regions" warning on print-in-place hinges:** usually a false alarm. Do not enable supports for it.
- **Silent mode:** Silent is about half of Standard speed. If the user prints Silent, bake those speeds into the file
  and tell them to leave the printer on Standard.

## How much does a print weigh and how long does it take?

Measured throughput on the A1 mini with these quality settings:

| Settings | Grams per hour |
|---|---|
| 0.12 mm, slow glossy outer walls | about 12 g/h |
| 0.16 mm | about 14 g/h |
| 0.20 mm, detailed parts | about 17 g/h |
| 0.20 mm, simple chunky parts, faster settings | 20–30 g/h |

Use these only for rough planning. Always quote the sliced time from `check_gcode3mf.py`.
