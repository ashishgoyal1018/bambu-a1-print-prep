"""No AMS lite? Can this multi-colour model print with layer-by-layer colour changes (pauses), and in which orientation?

usage: python -I color_layers.py COLOUR=part.stl[,part2.stl] COLOUR2=other.stl [...] [--layer 0.16] [--first 0.2]
example: python -I color_layers.py white=base.stl translucent=letters.stl,border.stl

Give every part in its ASSEMBLED position (export each colour's parts from the same project without moving them).
For each of the 6 "which side faces up" orientations it reports:
  * conflict layers: layers where two colours would have to print side by side (impossible without an AMS lite)
  * colour order bottom -> top and the number of filament swaps (each swap = one pause, M400 U1)
  * the Z (top_z) of the first layer of each new colour: put the pause there in Metadata/custom_gcode_per_layer.xml
  * bed contact (mm2) and height, for stability (see bed_contact.py rules)
The best orientation has 0 conflicts, the fewest swaps and the largest contact. If none has 0 conflicts, the colours
can't be separated by layers: print each colour on its own plate (or split the model into per-colour parts).
Standard library only (binary and ASCII STL).
"""
import math, struct, sys

def read_stl(path):
    data = open(path, 'rb').read()
    tris = []
    if len(data) >= 84:
        n = struct.unpack('<I', data[80:84])[0]
        if 84 + 50 * n == len(data):
            for i in range(n):
                v = struct.unpack('<12f', data[84 + 50 * i: 84 + 50 * i + 48])
                tris.append((v[3:6], v[6:9], v[9:12]))
            return tris
    pts = [tuple(map(float, l.split()[1:4])) for l in data.decode('utf-8', 'ignore').splitlines() if l.strip().startswith('vertex')]
    return [tuple(pts[i:i + 3]) for i in range(0, len(pts) - 2, 3)]

# proper rotations that put the named axis up
ORIENT = {
    '+Z up (as given)': lambda x, y, z: (x, y, z),
    '-Z up (flipped)':  lambda x, y, z: (x, -y, -z),
    '+X up':            lambda x, y, z: (y, z, x),
    '-X up':            lambda x, y, z: (y, -z, -x),
    '+Y up':            lambda x, y, z: (z, x, y),
    '-Y up':            lambda x, y, z: (z, -x, -y),
}

def merged_z(tris):
    iv = sorted((min(t[0][2], t[1][2], t[2][2]), max(t[0][2], t[1][2], t[2][2])) for t in tris)
    out = []
    for a, b in iv:
        if out and a <= out[-1][1] + 1e-6: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out

def occupied(ivs, z):
    return any(a < z < b for a, b in ivs)

def contact(all_tris, z0):
    area = 0.0
    for p, q, r in all_tris:
        if max(p[2], q[2], r[2]) > z0 + 0.15: continue
        ux, uy, uz = q[0] - p[0], q[1] - p[1], q[2] - p[2]
        vx, vy, vz = r[0] - p[0], r[1] - p[1], r[2] - p[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        L = math.sqrt(nx * nx + ny * ny + nz * nz)
        if L and nz / L < -0.9: area += L / 2
    return area

def main():
    args = sys.argv[1:]
    lh = float(args[args.index('--layer') + 1]) if '--layer' in args else 0.16
    first = float(args[args.index('--first') + 1]) if '--first' in args else 0.2
    colours = {}
    for a in args:
        if '=' in a and not a.startswith('--'):
            name, files = a.split('=', 1)
            colours[name] = [t for f in files.split(',') for t in read_stl(f)]
    if len(colours) < 2: print(__doc__); sys.exit(2)
    results = []
    for oname, rot in ORIENT.items():
        rc = {c: [tuple(rot(*v) for v in t) for t in tris] for c, tris in colours.items()}
        allt = [t for ts in rc.values() for t in ts]
        z0 = min(v[2] for t in allt for v in t); z1 = max(v[2] for t in allt for v in t)
        ivs = {c: [[a - z0, b - z0] for a, b in merged_z(ts)] for c, ts in rc.items()}
        layers, top = [], first
        while top - 1e-9 <= z1 - z0 + lh:
            mid = (top - first / 2) if not layers else top - lh / 2
            layers.append((round(top, 3), [c for c in ivs if occupied(ivs[c], mid)]))
            top += lh
        conflicts = [t for t, cs in layers if len(cs) > 1]
        seq, pauses = [], []
        for t, cs in layers:
            if len(cs) == 1 and (not seq or seq[-1] != cs[0]):
                if seq: pauses.append((t, cs[0]))
                seq.append(cs[0])
        a = contact(allt, z0); h = z1 - z0
        results.append((len(conflicts), len(pauses), -a / max(h, 1e-6), oname, conflicts, seq, pauses, a, h))
    results.sort()
    for i, (nc, npz, _, oname, conflicts, seq, pauses, a, h) in enumerate(results):
        tag = 'BEST ' if i == 0 and nc == 0 else ''
        print(f'{tag}{oname}: height {h:.1f} mm, bed contact {a:.0f} mm2 (ratio {a / max(h, 1e-6):.1f}), '
              f'conflict layers {nc}' + (f' (z {conflicts[0]}..{conflicts[-1]})' if nc else ''))
        if nc == 0:
            print(f'    colour order: {" -> ".join(seq)}; swaps/pauses: {npz}')
            for t, c in pauses: print(f'    pause before layer top_z={t}: load {c}')
    if results[0][0]:
        print('\nNo orientation separates the colours by layers. Print each colour on its own plate (same colour together), '
              'or split the model into per-colour parts that glue or snap together.')

if __name__ == '__main__':
    main()
