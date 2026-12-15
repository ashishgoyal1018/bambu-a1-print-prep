"""Build small synthetic .gcode.3mf files and STL meshes for the tests."""
import struct
import zipfile

A1MINI_START = ';===== machine: A1 mini =========================\nM104 S220\nG1 X-13.5 Y0 E5\n'
A1_START = ';===== machine: A1 =========================\nM104 S220\nG1 X-13.5 Y0 E5\n'
GENERIC_START = ';===== generic start =====\nM104 S205\nG1 X10 Y200 E5\n'


def gcode(start=A1MINI_START, model='Bambu Lab A1 mini', moves=None, pauses=0, tool_changes=0,
          nozzle=220, weight='12.34', layers=100):
    moves = moves or ['G1 X50 Y50 E120', 'G1 X60 Y60 E80']
    body = ['; FEATURE: Outer wall'] + moves[:1] + ['; FEATURE: Sparse infill'] + moves[1:]
    body += ['M400 U1'] * pauses + ['T1'] * tool_changes
    return '\n'.join([
        '; HEADER_BLOCK_START',
        '; total estimated time: 1h 2m 3s',
        f'; total filament weight [g] : {weight}',
        f'; total layer number: {layers}',
        '; HEADER_BLOCK_END',
        f'; printer_model = {model}',
        f'; nozzle_temperature = {nozzle},{nozzle}',
        '; layer_height = 0.12',
        '; filament_diameter = 1.75',
        '; filament_density = 1.24',
        '; wall_loops = 2',
        '; sparse_infill_density = 15%',
        '; sparse_infill_pattern = grid',
        start,
        '; MACHINE_START_GCODE_END',
        *body,
        '; MACHINE_END_GCODE_START',
        'M104 S0',
    ]) + '\n'


def write_3mf(path, plates, pauses_xml=0):
    with zipfile.ZipFile(path, 'w') as z:
        for i, g in enumerate(plates, 1):
            z.writestr(f'Metadata/plate_{i}.gcode', g)
            z.writestr(f'Metadata/plate_{i}.gcode.md5', 'x')
        if pauses_xml:
            layers = ''.join(f'<layer top_z="{2 + i}" type="1" extruder="1" color="#FFFFFF" extra="" gcode="M400 U1"/>'
                             for i in range(pauses_xml))
            z.writestr('Metadata/custom_gcode_per_layer.xml',
                       f'<?xml version="1.0"?><custom_gcodes_per_layer><plate>{layers}</plate></custom_gcodes_per_layer>')
    return path


def box_tris(x0, y0, z0, x1, y1, z1):
    """12 triangles of an axis-aligned box, outward normals."""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
             (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    return [(v[a], v[b], v[c]) for a, b, c in faces]


def write_stl(path, tris):
    with open(path, 'wb') as f:
        f.write(b'\0' * 80 + struct.pack('<I', len(tris)))
        for t in tris:
            f.write(struct.pack('<3f', 0, 0, 0))
            for p in t:
                f.write(struct.pack('<3f', *p))
            f.write(b'\0\0')
    return path
