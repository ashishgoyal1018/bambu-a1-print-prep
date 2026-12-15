<div align="center">

# 🖨️ Bambu A1 / A1 mini Print Prep

**A Claude skill and Claude Code plugin that turns a downloaded model into a print that works the first time on a
Bambu Lab A1 mini or A1, and uses no more filament than it needs.**

[![Tests](https://github.com/ashishgoyal1018/bambu-a1-print-prep/actions/workflows/test.yml/badge.svg)](https://github.com/ashishgoyal1018/bambu-a1-print-prep/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-orange)
![Printers](https://img.shields.io/badge/printers-A1%20mini%20%7C%20A1-blue)

</div>

---

Every rule in this skill comes from a **real failed or wasteful print** on an A1 mini, with the measurements to prove
it: a part that flew off the plate, start G-code that drove the head off a 180 mm bed, a "glass look" print that used
39 g more filament than it needed. The skill makes Claude check for all of them before it ever hands you a file.

## ✨ What it does

| | |
|---|---|
| 🧮 **Filament budget first** | Reports every option as "% of solid", shows a Light / Balanced / Max table of *sliced* grams and time, and never picks the heaviest option silently. |
| ✅ **Mandatory pre-flight check** | `check_gcode3mf.py` fails a sliced file if it has the wrong printer's start code, moves off the bed, never heats to the filament's temperature, or has pauses or filament changes you didn't plan. |
| 🧲 **Will it stay on the plate?** | `bed_contact.py` measures bed contact against height and tells you raft, brim or fine: tuned for bed-slingers, where the moving bed jerks tall parts. |
| 🎨 **Multi-colour without an AMS lite** | `color_layers.py` tries all 6 orientations of a multi-colour model and finds where to put pauses so each colour is its own band of layers, with the exact `top_z` for every pause. |
| ⚖️ **Where does the filament go?** | `filament_breakdown.py` gives grams per feature: walls, infill, top/bottom skins, supports, brim, start-up flush. |
| 🪝 **Automatic guard rails** | Two optional hooks: one reminds Claude to use the skill on any 3D-printing request, the other re-checks every new `.gcode.3mf` after each reply and blocks Claude from calling a failing file "ready". |
| 🛠️ **Maintenance guide** | Plate cleaning, calibration, lubrication, nozzle wear and spare parts, with links to the Bambu Lab wiki. |
| 📚 **10 lessons from real failures** | Each with what happened, why, the measured numbers and the fix. |

## 🖨️ Supported printers

| Printer | Bed | Status |
|---|---|---|
| **Bambu Lab A1 mini** | 180 x 180 x 180 mm | ✅ Developed and tested on real prints |
| **Bambu Lab A1** | 256 x 256 x 256 mm | 🟡 Same design and rules; bed limits derived from the A1's size. Reports from A1 owners welcome. |

Works with or without an **AMS lite**, with the stock 0.4 mm nozzle and a Textured PEI plate (other plates work; adjust
the first-layer advice).

## 📦 Installation

### Option 1: Claude Code plugin (recommended: skill + hooks)

In Claude Code:

```
/plugin marketplace add ashishgoyal1018/bambu-a1-print-prep
/plugin install bambu-a1-print-prep@bambu-a1-print-prep
```

Restart Claude Code. That installs the skill and both hooks.

### Option 2: Skill only, for Claude Code

```bash
git clone https://github.com/ashishgoyal1018/bambu-a1-print-prep.git
cp -r bambu-a1-print-prep/skills/bambu-a1-print-prep ~/.claude/skills/
```

On Windows (PowerShell):

```powershell
git clone https://github.com/ashishgoyal1018/bambu-a1-print-prep.git
Copy-Item -Recurse bambu-a1-print-prep\skills\bambu-a1-print-prep $env:USERPROFILE\.claude\skills\
```

To add the hooks by hand, see [docs/hooks.md](docs/hooks.md).

### Option 3: Claude.ai or the Claude desktop app

1. Download this repository as a ZIP and unzip it.
2. Zip the folder `skills/bambu-a1-print-prep` on its own.
3. In Claude, go to **Settings → Capabilities → Skills**, choose **Upload skill**, and pick that zip.

### Requirements

- **Python 3.9+** for the scripts (standard library only), plus `pip install numpy trimesh` for `bed_contact.py`.
- **Bambu Studio** if you want Claude to slice from the command line.

## 🚀 Usage

Just talk to Claude about your print. For example:

> Make this MakerWorld model ready to print on my A1 mini. I have white and pink PLA Basic and no AMS.

> This name plate should be white with pink letters. Where do I put the pause?

> Why did this part come off the plate halfway through?

> Compare 2, 3 and 6 walls for this box: grams and time.

> My prints stopped sticking. When should I wash the plate and recalibrate?

The first time, Claude asks for your setup (printer, nozzle, plate, AMS lite, filaments on hand) and then follows the
workflow: designer's profile → orientation and adhesion → colour plan → slice → measure → options table →
**pre-flight check** → deliver with a print guide.

### Using the scripts directly

```bash
cd skills/bambu-a1-print-prep

# Pre-flight check: must say PASS
python -I scripts/check_gcode3mf.py MyPart.gcode.3mf --expect-pauses 1 --printer a1mini

# Grams per feature, per plate
python -I scripts/filament_breakdown.py MyPart.gcode.3mf

# Raft, brim or fine?
python -I scripts/bed_contact.py head.stl body.stl

# Two colours without an AMS lite: which side up, and where are the pauses?
python -I scripts/color_layers.py white=base.stl pink=letters.stl --layer 0.12 --first 0.2
```

<details>
<summary>Example output</summary>

```
PASS MyPart.gcode.3mf
  info: plate_1: printer: A1 mini (detected)
  info: plate_1: brim sections: 0, raft_layers: 0, brim_type: auto_brim
  info: plate_1: time 4h 9m 12s, weight 57.50 g, layers 228 (quote these three to the user); layer height 0.16, nozzle 220 C, travel 250 mm/s @ 3000 mm/s2
```

```
BEST +Z up (as given): height 4.2 mm, bed contact 800 mm2 (ratio 190.5), conflict layers 0
    colour order: white -> pink; swaps/pauses: 1
    pause before layer top_z=3.08: load pink
```

</details>

## ⚙️ Hook settings

Both hooks are optional and can be tuned with environment variables (set them in your shell or in the `env` block of
Claude Code's `settings.json`):

| Variable | Effect |
|---|---|
| `BAMBU_PRINT_PREP_REMINDER=0` | Turn off the reminder hook |
| `BAMBU_GCODE_GATE=0` | Turn off the pre-flight gate |
| `BAMBU_PRINTER=a1` or `a1mini` | Check every file against your printer (otherwise detected per file) |
| `BAMBU_HAS_AMS=1` | You have an AMS lite: allow filament changes during a print |

The gate only looks at `.gcode.3mf` files changed in the last 24 hours in the folder Claude is working in, checks each
version once, and on a second stop in a row only warns, so it can never trap Claude in a loop.

## 📁 What's inside

```
bambu-a1-print-prep/
├── .claude-plugin/
│   ├── plugin.json              # Claude Code plugin manifest
│   └── marketplace.json         # lets /plugin marketplace add find it
├── hooks/hooks.json             # registers the two hooks
├── skills/bambu-a1-print-prep/
│   ├── SKILL.md                 # the workflow Claude follows
│   ├── my-setup.example.md      # template for your private my-setup.md
│   ├── references/
│   │   ├── lessons.md           # 10 real failures, measured, with fixes
│   │   ├── settings.md          # settings that worked, option tables, g/h throughput
│   │   ├── colours-without-ams.md
│   │   ├── bambu-studio-cli.md  # building projects and slicing from the command line
│   │   └── maintenance.md       # plate, calibration, lubrication, nozzle, spares
│   ├── scripts/                 # check_gcode3mf, filament_breakdown, bed_contact, color_layers
│   └── hooks/                   # print_prep_reminder, gcode_gate, run_python.sh
├── docs/
│   ├── hooks.md                 # manual hook setup
│   └── auto-sync.md             # publish your changes to GitHub automatically
├── tools/                       # sync-to-github (.ps1/.sh), setup-auto-sync.ps1
└── tests/                       # pytest suite (synthetic G-code and meshes)
```

## 📏 Highlights from the measurements

- **Infill pattern changes only the inside.** On a ribbed gift box, grid vs gyroid had identical outer-wall, top and
  bridge grams, but grid saved 50 min and 7 g per plate.
- **Translucent PLA never prints clear.** 100% infill made it evenly frosted and cost +38% filament and +1 h 19 min.
- **Brims vanish under tree supports.** Bambu Studio silently drops the brim where support bases touch the part; a
  3-layer raft took a tall part from 23 to about 510 mm² of bed contact for 0.9 g.
- **The start-up string is only about 0.3 g.** Don't edit it out: it clears the previous colour.
- **Layer count ≠ height ÷ layer height** when supports use their own layer height (225 expected, 315 real).

All the details are in [`references/lessons.md`](skills/bambu-a1-print-prep/references/lessons.md).

## 🔄 Keep your copy in sync with GitHub

Forked this or maintaining your own version? `tools/setup-auto-sync.ps1` (Windows) makes your clone the live skill
Claude Code uses, and a Stop hook publishes every change automatically: privacy check, sanity checks, version bump,
commit and push. Your own printer details stay in a private `my-setup.md` that is never published.
See [docs/auto-sync.md](docs/auto-sync.md).

## 🧪 Development

```bash
pip install -r requirements-dev.txt
pytest -q
```

The tests build small synthetic `.gcode.3mf` files and STL meshes, so no printer or slicer is needed.

## 🤝 Contributing

Measurements from real prints are the most valuable contribution, especially from **A1** owners. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## ⚠️ Disclaimer

This project is not affiliated with or endorsed by Bambu Lab. "Bambu Lab", "A1", "A1 mini" and "AMS lite" are
trademarks of their owners. Always watch the first layers of a print, and follow Bambu Lab's official documentation
for your printer.

## 📄 License

[MIT](LICENSE)
