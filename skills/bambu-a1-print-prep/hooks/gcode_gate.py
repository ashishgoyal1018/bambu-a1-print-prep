"""Stop hook: pre-flight gate for sliced prints. Runs after every Claude reply.

Finds .gcode.3mf files in the session's working folder that are new or changed (modified in the last 24 h and not
yet checked in that exact version) and runs the skill's check_gcode3mf.py on each one. The planned pause count comes
from the file's own Metadata/custom_gcode_per_layer.xml, and the printer (A1 or A1 mini) is detected from the file.

If any file FAILS, the hook blocks the end of the turn so Claude has to fix it. On a second stop in a row it only
warns, so it can never loop.

Settings (environment variables):
  BAMBU_GCODE_GATE=0          turn the gate off
  BAMBU_PRINTER=a1|a1mini     the printer you own (otherwise detected from each file)
  BAMBU_HAS_AMS=1             you have an AMS lite, so filament changes during a print are allowed
Standard library only.
"""
import json
import os
import re
import subprocess
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.join(os.path.dirname(HERE), 'scripts', 'check_gcode3mf.py')
STATE = os.path.join(os.path.expanduser('~'), '.claude', 'hooks_state', 'bambu_gcode_gate.json')
SKIP_DIRS = {'.git', 'node_modules', '__pycache__', '.venv', 'venv', '.cache'}
MAX_AGE = 24 * 3600
MAX_DEPTH = 6


def planned_pauses(path):
    try:
        xml = zipfile.ZipFile(path).read('Metadata/custom_gcode_per_layer.xml').decode('utf-8', 'ignore')
    except (KeyError, OSError, zipfile.BadZipFile):
        return 0
    return len(re.findall(r'<layer\b[^>]*\btype="[01]"', xml))   # 1 = pause, 0 = filament change


def find_files(root, state):
    now, todo = time.time(), []
    base_depth = root.rstrip(os.sep).count(os.sep)
    for d, dirs, files in os.walk(root):
        if d.count(os.sep) - base_depth >= MAX_DEPTH:
            dirs[:] = []
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith('.')]
        for f in files:
            if f.lower().endswith('.gcode.3mf'):
                p = os.path.join(d, f)
                st = os.stat(p)
                key = f'{st.st_mtime:.0f}:{st.st_size}'
                if now - st.st_mtime < MAX_AGE and state.get(p, {}).get('key') != key:
                    todo.append((p, key))
    return todo


def main():
    if os.environ.get('BAMBU_GCODE_GATE', '1') == '0':
        return
    try:
        inp = json.load(sys.stdin)
    except Exception:
        inp = {}
    root = inp.get('cwd') or os.getcwd()
    again = bool(inp.get('stop_hook_active'))
    try:
        with open(STATE) as fh:
            state = json.load(fh)
    except Exception:
        state = {}

    todo = find_files(root, state)
    if not todo:
        return
    extra = []
    if os.environ.get('BAMBU_PRINTER'):
        extra += ['--printer', os.environ['BAMBU_PRINTER']]
    if os.environ.get('BAMBU_HAS_AMS', '0') == '1':
        extra.append('--ams')

    fails, passed = [], []
    for p, key in todo:
        cmd = [sys.executable, '-I', CHECK, p, '--expect-pauses', str(planned_pauses(p))] + extra
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=110)
        out = (r.stdout + r.stderr).strip()
        ok = r.returncode == 0
        state[p] = {'key': key, 'ok': ok, 'checked': time.strftime('%Y-%m-%d %H:%M')}
        (passed if ok else fails).append((os.path.relpath(p, root), out))
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, 'w') as fh:
        json.dump(state, fh, indent=1)

    if fails:
        detail = '\n'.join(f'- {name}:\n{out}' for name, out in fails)
        msg = (f'Print pre-flight gate (skill bambu-a1-print-prep): {len(fails)} sliced file(s) FAILED.\n{detail}\n'
               'Fix the project and re-slice, or move the bad file out of the delivery folder. '
               'Do not tell the user it is ready.')
        print(json.dumps({'systemMessage': msg} if again else {'decision': 'block', 'reason': msg}))
    else:
        print(json.dumps({'systemMessage': f'Print pre-flight gate: {len(passed)} sliced file(s) checked, all PASS '
                                           '(own start code, bed limits, temperature, planned pauses only).'}))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:   # never break the session because of the gate itself
        print(json.dumps({'systemMessage': f'Print pre-flight gate could not run: {e}'}))
