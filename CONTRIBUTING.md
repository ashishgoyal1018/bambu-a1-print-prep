# Contributing

Thanks for helping make A1 and A1 mini prints more reliable.

## Most wanted

1. **A1 owners:** run `scripts/check_gcode3mf.py` on a few files sliced in Bambu Studio for the A1 and open an issue
   with the output (especially the X/Y range if it fails). That lets us confirm the A1's bed limits.
2. **New lessons from real prints.** Use the same shape as `references/lessons.md`: what happened, why, the measured
   numbers (sliced time and grams, `filament_breakdown.py` output), and the fix.
3. **Measured settings** for other filaments (PETG, TPU, silk PLA, matte PLA) on these printers.

## Rules for changes

- Back claims with measurements or Bambu Lab's documentation. Say which printer, nozzle, plate and filament.
- Keep `SKILL.md` short: it is loaded into Claude's context. Put details in `references/`.
- Scripts use the Python standard library only (except `bed_contact.py`) and support Python 3.9+.
- Add or update a test in `tests/` for every script change, and run `pytest -q` before opening a pull request.
- Don't include personal data, private file paths, or model files you don't have the right to share.

## Development

```bash
pip install -r requirements-dev.txt
pytest -q
```
