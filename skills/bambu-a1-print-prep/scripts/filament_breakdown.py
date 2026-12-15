"""Where does the filament go? Grams per feature type in a sliced Bambu .gcode.3mf (or plain .gcode).

usage: python -I filament_breakdown.py FILE.gcode.3mf [FILE2 ...]

Counts only extrusion moves (moves with X/Y and positive E), so retract/unretract and the start-up flush
are listed separately. Grams use the file's own filament_diameter and filament_density.
Standard library only.
"""
import math, re, sys, zipfile

GROUPS = {
    'walls': ('Outer wall', 'Inner wall', 'Overhang wall', 'Floating vertical shell'),
    'infill (inside)': ('Sparse infill', 'Internal solid infill'),
    'skins (top/bottom/bridge)': ('Top surface', 'Bottom surface', 'Bridge', 'Internal Bridge'),
    'gap fill': ('Gap infill',),
    'supports / raft': ('Support', 'Support interface', 'Support transition', 'Raft'),
    'brim / skirt': ('Brim', 'Skirt'),
}

def load(p):
    """Yield (label, gcode) for every plate in a .gcode.3mf, or the single plain .gcode file."""
    if p.lower().endswith('.3mf'):
        z = zipfile.ZipFile(p)
        plates = sorted((n for n in z.namelist() if re.fullmatch(r'Metadata/plate_\d+\.gcode', n)),
                        key=lambda n: int(re.search(r'\d+', n)[0]))
        if not plates:
            sys.exit(f'{p}: no sliced plate inside (this is a project file; slice it first)')
        for n in plates:
            yield n.split('/')[-1].replace('.gcode', ''), z.read(n).decode('utf-8', 'ignore')
    else:
        yield 'gcode', open(p, encoding='utf-8', errors='ignore').read()

def breakdown(g):
    hdr = {m[0]: m[1].strip() for m in re.findall(r'^; (\w+) = (.*)$', g, re.M)}
    d = float(hdr.get('filament_diameter', '1.75').split(',')[0])
    rho = float(hdr.get('filament_density', '1.24').split(',')[0])
    g_per_mm = math.pi * (d / 2) ** 2 * rho / 1000
    feat, per, started, outside = None, {}, False, 0.0
    for l in g.splitlines():
        l = l.strip()
        if l.startswith('; MACHINE_START_GCODE_END'): started = True
        if l.startswith('; FEATURE:'): feat = l[10:].strip(); continue
        if not l.startswith(('G1', 'G2', 'G3')) or ' E' not in l: continue   # G2/G3 = arc moves
        c = l.split(';')[0]
        m = re.search(r'\bE(-?[\d.]+)', c)
        if not m: continue
        e = float(m[1])
        if e <= 0 or not re.search(r'\b[XY]-?[\d.]', c):
            if not started and e > 0: outside += e
            continue
        if started and feat: per[feat] = per.get(feat, 0) + e
    total = re.search(r'total filament weight \[g\] : ([\d.]+)', g)
    t = re.search(r'total estimated time: ([^\n;]+)', g)
    return per, g_per_mm, outside * g_per_mm, (float(total[1]) if total else None), (t[1].strip() if t else '?'), hdr

def main(paths):
    if not paths:
        sys.exit(__doc__)
    for p in paths:
        for label, g in load(p):
            per, k, flush, total, t, hdr = breakdown(g)
            print(f'{p} [{label}]\n  slicer: {t}, {total} g | walls {hdr.get("wall_loops")}, '
                  f'infill {hdr.get("sparse_infill_density")} {hdr.get("sparse_infill_pattern")}, '
                  f'layer {hdr.get("layer_height")}, supports {hdr.get("enable_support")}')
            used = set()
            for name, feats in GROUPS.items():
                gsum = sum(per.get(f, 0) for f in feats) * k
                used |= set(feats)
                if gsum > 0.005:
                    print(f'  {name:28s} {gsum:7.2f} g')
            rest = sum(v for f, v in per.items() if f not in used) * k
            if rest > 0.005:
                others = ', '.join(sorted(f for f in per if f not in used))
                print(f'  {"other (" + others + ")":28s} {rest:7.2f} g')
            print(f'  {"start-up flush (not in parts)":28s} {flush:7.2f} g')


if __name__ == '__main__':
    main(sys.argv[1:])
