# Adding the hooks by hand

If you installed the skill by copying the folder (not as a plugin), you can still add both hooks. Add this to the
`"hooks"` block of `~/.claude/settings.json` (Windows: `%USERPROFILE%\.claude\settings.json`), merging with any
hooks you already have:

```json
{
  "hooks": {
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "bash \"$HOME/.claude/skills/bambu-a1-print-prep/hooks/run_python.sh\" print_prep_reminder.py",
            "timeout": 10
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "bash \"$HOME/.claude/skills/bambu-a1-print-prep/hooks/run_python.sh\" gcode_gate.py",
            "timeout": 120
          }
        ]
      }
    ]
  }
}
```

`run_python.sh` finds Python 3 as `python3`, `python` or `py -3`, so the same lines work on macOS, Linux and Windows
(Claude Code runs hook commands through Git Bash on Windows). If no Python 3 is found, the hooks do nothing.

## What they do

- **`print_prep_reminder.py`** (UserPromptSubmit): when your message mentions 3D printing (slicing, STL/3MF,
  filament, Bambu, infill, MakerWorld and similar), it adds a short reminder for Claude to load and follow this skill.
  Plain "print" on its own does not trigger it.
- **`gcode_gate.py`** (Stop): after each reply, it checks every `.gcode.3mf` in the working folder that is new or
  changed in the last 24 hours with `check_gcode3mf.py`, expecting exactly the pauses planned in the file. If a file
  fails, Claude cannot end its reply until it fixes the file. On a second stop in a row it only warns. It remembers
  checked files in `~/.claude/hooks_state/bambu_gcode_gate.json`.

## Settings

| Variable | Effect |
|---|---|
| `BAMBU_PRINT_PREP_REMINDER=0` | Turn off the reminder |
| `BAMBU_GCODE_GATE=0` | Turn off the gate |
| `BAMBU_PRINTER=a1` or `a1mini` | Check every file against your printer |
| `BAMBU_HAS_AMS=1` | Allow filament changes during a print (AMS lite) |

To remove the hooks, delete their entries from `settings.json`.
