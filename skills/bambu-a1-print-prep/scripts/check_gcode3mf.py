"""Pre-flight check of a sliced Bambu Studio .gcode.3mf for a Bambu Lab A1 mini or A1.

usage:
  python -I check_gcode3mf.py FILE.gcode.3mf [--expect-pauses N] [--printer a1mini|a1] [--ams]

Fails (exit code 1) on problems that have already ruined real prints:
  * start/end G-code that is not the A1 family's own (generic or X1/P1 code moves off the bed and heats wrongly)
  * the file was sliced for a different printer than the one you said (--printer)
  * any XY move outside the printer's reachable range
  * the nozzle never reaching the filament's print temperature
  * pauses that were not planned (--expect-pauses, counted over all plates)
  * filament/tool changes in the middle of the print when you have no AMS lite (pass --ams if you have one)

Also reports, per plate, the brim and raft settings and the time, weight and layer count to quote to the user.
The layer count is read from the G-code header: supports with their own layer height add layers, so never compute it.
Standard library only. Exit codes: 0 PASS, 1 FAIL, 2 usage error.
"""
import re
import sys
import zipfile

# Reachable XY range per printer. The A1 mini values are measured from Bambu's own start G-code
# (purge at X -13.5, cutter and wiper moves down to X -31). The A1 values are derived from its 256 mm bed
# with the same margins; please open an issue if a genuine A1 file trips them.
PRINTERS = {
    'a1mini': {'name': 'A1 mini', 'x': (-31.0, 182.0), 'y': (-5.0, 185.0), 'bed': 180},
    'a1': {'name': 'A1', 'x': (-48.0, 262.0), 'y': (-5.0, 262.0), 'bed': 256},
}


def detect_printer(hdr, gcode):
    model = hdr.get('printer_model', '') + ' ' + hdr.get('printer_settings_id', '')
    if re.search(r'A1\s*mini', model, re.I) or ';===== machine: A1 mini' in gcode:
        return 'a1mini'
    if re.search(r'\bA1\b', model) or re.search(r';===== machine: A1\b(?! mini)', gcode):
        return 'a1'
    return None


def check_plate(name, g, printer_arg, has_ams):
    lines = g.splitlines()
    hdr = {m[0]: m[1].strip() for m in re.findall(r'^; (\w+) = (.*)$', g, re.M)}
    fails, notes = [], []

    detected = detect_printer(hdr, g)
    printer = printer_arg or detected
    if printer is None:
        fails.append("could not tell which printer this was sliced for (no A1 / A1 mini in printer_model and no A1 "
                     "start G-code). It was probably sliced with a generic or other-printer profile.")
        printer = 'a1mini'
    elif printer_arg and detected and detected != printer_arg:
        fails.append(f"sliced for the {PRINTERS[detected]['name']}, but you said the printer is the "
                     f"{PRINTERS[printer_arg]['name']}")
    p = PRINTERS[printer]

    # 1. the machine start code must be the A1 family's own
    marker = ';===== machine: A1 mini' if printer == 'a1mini' else ';===== machine: A1'
    if marker not in g:
        fails.append(f"start G-code is not the {p['name']}'s own (missing '{marker}'). Rebuild the printer settings from "
                     f"'Bambu Lab {p['name']} 0.4 nozzle' with its 'include' templates resolved (see references/lessons.md, lesson 1)")

    # 2. every XY move inside the printer's range
    ex = [l.split(';')[0].strip() for l in lines if l and not l.startswith(';')]
    xs, ys = [], []
    for l in ex:
        if l.startswith(('G0', 'G1', 'G2', 'G3')):
            xs += [float(v) for v in re.findall(r'\bX(-?\d+\.?\d*)', l)]
            ys += [float(v) for v in re.findall(r'\bY(-?\d+\.?\d*)', l)]
    (x0, x1), (y0, y1) = p['x'], p['y']
    if xs and (min(xs) < x0 or max(xs) > x1):
        fails.append(f"X moves {min(xs):.1f}..{max(xs):.1f} are outside {x0:g}..{x1:g} for the {p['name']}")
    if ys and (min(ys) < y0 or max(ys) > y1):
        fails.append(f"Y moves {min(ys):.1f}..{max(ys):.1f} are outside {y0:g}..{y1:g} (the bed is {p['bed']} mm)")

    # 3. the nozzle reaches the filament's print temperature
    want = hdr.get('nozzle_temperature', '').split(',')[0].strip()
    temps = set()
    for l in ex:
        if l.startswith(('M104', 'M109')):
            m = re.search(r'\bS(\d+)', l)
            if m:
                temps.add(m[1])
    if want and want not in temps:
        fails.append(f'nozzle never set to {want} C (temperatures set: {sorted(temps, key=int)})')

    # 4. pauses and tool changes
    pauses = sum(1 for l in ex if l.startswith(('M400 U1', 'M601', 'M600')))
    body = g.split('; MACHINE_START_GCODE_END', 1)[-1].split('; MACHINE_END_GCODE_START', 1)[0]
    tool_changes = [l for l in body.splitlines() if re.match(r'^T(\d|[1-9]\d)\b', l) or re.match(r'^M620 S\d+A', l)]
    if tool_changes and not has_ams:
        fails.append(f'{len(tool_changes)} filament/tool change(s) during the print, but there is no AMS lite: '
                     f'{tool_changes[:3]} (pass --ams if you have one)')

    # 5. information for the user
    feats = {}
    for l in lines:
        if l.startswith('; FEATURE:'):
            f = l[10:].strip()
            feats[f] = feats.get(f, 0) + 1
    t = re.search(r'total estimated time: ([^\n;]+)', g)
    w = re.search(r'total filament weight \[g\] : ([\d.,]+)', g)
    n = re.search(r'total layer number: (\d+)', g)
    notes.append(f"printer: {p['name']}" + ('' if printer_arg else ' (detected)'))
    notes.append(f"brim sections: {feats.get('Brim', 0)}, raft_layers: {hdr.get('raft_layers', '?')}, "
                 f"brim_type: {hdr.get('brim_type', '?')}")
    notes.append(f"time {t[1].strip() if t else '?'}, weight {w[1] if w else '?'} g, layers {n[1] if n else '?'} "
                 f"(quote these three to the user); layer height {hdr.get('layer_height', '?')}, nozzle {want or '?'} C, "
                 f"travel {hdr.get('travel_speed', '?')} mm/s @ {hdr.get('travel_acceleration', '?')} mm/s2")
    return fails, notes, pauses


def main(argv):
    args = list(argv)
    if not args or args[0] in ('-h', '--help'):
        print(__doc__)
        return 2
    path = args[0]
    try:
        expect = int(args[args.index('--expect-pauses') + 1]) if '--expect-pauses' in args else 0
        printer = args[args.index('--printer') + 1].lower().replace(' ', '').replace('-', '').replace('_', '') \
            if '--printer' in args else None
    except (IndexError, ValueError):
        print(__doc__)
        return 2
    if printer is not None and printer not in PRINTERS:
        print(f'unknown printer {printer!r}: use a1mini or a1')
        return 2
    has_ams = '--ams' in args

    try:
        z = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as e:
        print('FAIL', path)
        print('  FAIL: cannot open as a .gcode.3mf:', e)
        return 1
    plates = sorted((n for n in z.namelist() if re.fullmatch(r'Metadata/plate_\d+\.gcode', n)),
                    key=lambda n: int(re.search(r'\d+', n)[0]))
    if not plates:
        print('FAIL', path)
        print('  FAIL: no Metadata/plate_N.gcode inside: this is a project file, not a sliced file. Slice it first.')
        return 1

    all_fails, total_pauses, report = [], 0, []
    for name in plates:
        fails, notes, pauses = check_plate(name, z.read(name).decode('utf-8', 'ignore'), printer, has_ams)
        total_pauses += pauses
        label = name.split('/')[-1].replace('.gcode', '')
        all_fails += [f'{label}: {f}' for f in fails]
        report += [f'{label}: {n}' for n in notes]
        if name + '.md5' not in z.namelist():
            report.append(f'{label}: no .md5 checksum (Bambu Studio usually writes one)')
    if total_pauses != expect:
        all_fails.append(f'{total_pauses} pause(s) in the G-code, expected {expect} (use --expect-pauses N)')

    print('FAIL' if all_fails else 'PASS', path)
    for f in all_fails:
        print('  FAIL:', f)
    for n in report:
        print('  info:', n)
    return 1 if all_fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
