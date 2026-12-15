# Building and slicing Bambu Studio projects from the command line

## Where things are

| | Windows | macOS | Linux |
|---|---|---|---|
| Bambu Studio | `C:\Program Files\Bambu Studio\bambu-studio.exe` | `/Applications/BambuStudio.app/Contents/MacOS/BambuStudio` | the AppImage or `bambu-studio` |
| Config folder | `%APPDATA%\BambuStudio` | `~/Library/Application Support/BambuStudio` | `~/.config/BambuStudio` |
| System printer presets | `<config>\system\BBL\machine` | same, under the config folder | same |
| User presets | `<config>\user\<your-id>\` | same | same |

Check the user's own presets before using one: a user preset can hide surprises, such as a process profile that is
really **vase mode** (1 wall, no infill, no top). Never use a vase-mode preset for normal parts.

## Slicing

```
"<Bambu Studio>" --slice 0 --outputdir OUT --export-3mf NAME.gcode.3mf SRC.3mf
```

- `--slice 0` slices all plates.
- It prints nothing to the console and writes `result.json` into the **current folder**. Read it for errors.
- **Windows: keep every full path under 260 characters** (folder + file name). Longer paths make the CLI fail with
  "input files not found" although the files exist (lessons.md, lesson 9).

## The source 3MF must look like a Bambu Studio project

The CLI only applies the A1 / A1 mini printer, filament and process settings when the source 3MF is a Bambu Studio
project:
- `Application` metadata set to BambuStudio in `3D/3dmodel.model`;
- `Metadata/model_settings.config` (objects, plates, per-object settings);
- `Metadata/project_settings.config` (the flattened printer, filament and process settings).

A bare 3MF or STL from Blender, or from another slicer, is sliced with **generic defaults**. Build the project with
these files, or start from a project Bambu Studio itself saved, then confirm with `check_gcode3mf.py`.

## Building the printer settings correctly (lesson 1)

System preset JSON files use `include` and `inherits` to pull in templates (for example
`... template machine_start_gcode`). If you flatten a preset into `project_settings.config`:

1. Load the preset (e.g. `Bambu Lab A1 mini 0.4 nozzle.json`).
2. Resolve every `inherits` parent and every `include` template, in order, so later values override earlier ones.
3. Copy **every** machine key into the project config. Missing keys fall back to generic values, and generic start
   code moves the head off a 180 mm bed.
4. Then apply the filament and process presets the same way.
5. Slice and run `check_gcode3mf.py`. It must find `;===== machine: A1 mini` (or `;===== machine: A1`) in the G-code.

Easier and safer: open Bambu Studio once, select "Bambu Lab A1 mini 0.4 nozzle" (or A1), the filament and the process,
save an empty project, and use its `project_settings.config` as the template.

## Per-object settings

Set these on the object in `Metadata/model_settings.config`, not only globally:
- brim (`brim_type`, `brim_width`) and raft (`raft_layers`): the global brim value alone was ignored;
- infill pattern, when a plate mixes parts that grip the plate with small or tall ones;
- `support_on_build_plate_only`, since the CLI ignores support-blocker parts (lesson 4).

## Pauses

Pauses live in `Metadata/custom_gcode_per_layer.xml`, one `<layer top_z="…" type="1" … gcode="M400 U1"/>` per pause.
See `colours-without-ams.md`.

## Valid values that are easy to get wrong

- `print_sequence`: `"by layer"`
- `wall_sequence`: `"inner wall/outer wall"`
- Use `filament_z_hop`, not `z_hop` (a machine key, overwritten by the machine overlay).
