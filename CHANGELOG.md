# Changelog

## 1.1.0

- Private `my-setup.md` (git-ignored): the skill reads the user's own printer, filaments and preferences from it,
  and keeps personal details out of the published files.
- Auto-sync: `tools/sync-to-github.ps1` / `.sh` publish skill changes to GitHub after each Claude reply, with a
  privacy guard, sanity checks and a patch-version bump; `tools/setup-auto-sync.ps1` sets it all up on Windows.

## 1.0.0

First public release.

- Skill `bambu-a1-print-prep` for the Bambu Lab A1 mini and A1, with or without AMS lite.
- Scripts: `check_gcode3mf.py` (pre-flight, all plates, A1 and A1 mini), `filament_breakdown.py` (all plates),
  `bed_contact.py`, `color_layers.py`.
- References: 10 lessons from real failures, tested settings, colours without an AMS, Bambu Studio command line,
  maintenance.
- Hooks: 3D-printing reminder and pre-flight gate, with a cross-platform Python launcher and on/off settings.
- Claude Code plugin and marketplace manifests; pytest suite and GitHub Actions CI.
