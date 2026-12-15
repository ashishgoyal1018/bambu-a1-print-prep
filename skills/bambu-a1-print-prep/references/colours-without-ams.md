# Colours without an AMS lite

With no AMS lite, the printer holds one filament at a time. Every colour change is a manual swap at a pause.

## Order of preference

### 1. Layer by layer, with pauses (preferred)

Each colour occupies its own band of height, and the user swaps filament at a pause.

1. Export each colour's parts as STL **in their assembled position** (from the same project, without moving them).
2. Run:
   ```
   python -I scripts/color_layers.py white=base.stl pink=letters.stl,border.stl --layer 0.12 --first 0.2
   ```
   `--layer` is the layer height, `--first` the first-layer height.
3. It tries all 6 "which side up" orientations and prints, for each:
   - **conflict layers**: layers where two colours would have to print side by side (impossible without an AMS lite);
   - the **colour order** from bottom to top and the **number of swaps** (one pause each);
   - the **`top_z`** of the first layer of each new colour, where the pause goes;
   - **bed contact** and height, for stability.
4. Pick the orientation with **0 conflicts, the fewest swaps and good bed contact** (`bed_contact.py` rules still
   apply). The script marks it `BEST`.
5. Put each pause in `Metadata/custom_gcode_per_layer.xml`:
   ```xml
   <layer top_z="4.2" type="1" extruder="1" color="#F4B8C4" extra="" gcode="M400 U1"/>
   ```
   `type="1"` is a pause; `M400 U1` is the A1 / A1 mini pause command.
6. Re-slice and run `check_gcode3mf.py --expect-pauses N` with the number of pauses you planned.

**Tested cases:**
- Raised letters on a base: 1 pause.
- Two blocks side by side: turn the model on its side, 1 pause.
- One colour enclosed inside another: no orientation works. Use option 2 or 3.

### 2. Design for it

Small accents (a name, a knob, an eye) can often become a separate part printed in the accent colour and glued or
pegged on. Example: a gift-box knob on a Ø4.3 mm peg with 0.1 mm clearance, fixed with one drop of glue.

### 3. One plate per colour

When no orientation works, print each colour on its own plate. Put all same-colour parts on one plate to save start
flushes (about 0.3 g each).

## What to tell the user

- At which layer number or height each pause comes, which filament to load, and to stay near the printer then.
- **At the pause:** on the printer screen, Filament → Unload; wait for it to retract; take the old filament out and
  tuck its end into the spool's side holes; cut the new filament's end at 45°; push it into the feeder until the
  extruder grabs it; tap Load; let it purge until the colour is clean; remove the purged strings with tweezers without
  touching the part; tap Resume and watch the first layer of the new colour.
- Do the swap within a few minutes, so the paused print doesn't cool and lose grip.
- In Bambu Studio, a pause colour is counted under filament 1. Give the real per-colour grams in PRINT_GUIDE.md.

## Never

Suggest AMS-only features (prime tower, mid-layer filament change, multi-material in one layer) to a user without an
AMS lite.
