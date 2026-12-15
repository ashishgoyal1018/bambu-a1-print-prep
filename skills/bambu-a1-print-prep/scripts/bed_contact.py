"""How well will each part stick? Bed-contact area vs height, for parts in their print orientation.

usage: python -I bed_contact.py PART.stl [PART2.stl ...]      (needs numpy + trimesh: pip install numpy trimesh)

contact = area of the downward-facing faces lying on the bed (z within 0.15 mm of the part's lowest point).
Rule of thumb on the A1 and A1 mini (bed-slingers: the bed slides in Y and jerks the part):
   contact / height  < 3 mm2 per mm   -> RAFT (or re-orient); a brim alone is not enough
   3 .. 15                             -> BRIM (3-5 mm) and gentle travel (<=300 mm/s, <=4000 mm/s2)
   > 15                                -> fine as is
Reference: the cat head that came off the plate had 22.6 mm2 contact for 18.7 mm height (1.2).
"""
import sys

try:
    import trimesh
except ImportError:
    sys.exit('bed_contact.py needs trimesh and numpy: pip install numpy trimesh')

if len(sys.argv) < 2:
    sys.exit(__doc__)

for p in sys.argv[1:]:
    m = trimesh.load(p, force='mesh')
    z0 = m.bounds[0, 2]; h = m.extents[2]
    tc = m.triangles_center; n = m.face_normals
    on_bed = (tc[:, 2] < z0 + 0.15) & (n[:, 2] < -0.9)
    a = float(m.area_faces[on_bed].sum())
    r = a / h if h else 0
    verdict = 'RAFT (or re-orient)' if r < 3 else ('BRIM + gentle travel' if r < 15 else 'ok')
    print(f'{p}: height {h:.1f} mm, bed contact {a:.1f} mm2, ratio {r:.1f} -> {verdict}')
