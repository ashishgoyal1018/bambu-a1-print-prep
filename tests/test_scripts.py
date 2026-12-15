import json
import os
import subprocess
import sys

import pytest

from helpers import A1_START, GENERIC_START, box_tris, gcode, write_3mf, write_stl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, 'skills', 'bambu-a1-print-prep')
SCRIPTS = os.path.join(SKILL, 'scripts')
HOOKS = os.path.join(SKILL, 'hooks')


def run(script, *args, stdin=None, env=None, cwd=None):
    folder = HOOKS if script in ('gcode_gate.py', 'print_prep_reminder.py') else SCRIPTS
    e = dict(os.environ, **(env or {}))
    return subprocess.run([sys.executable, '-I', os.path.join(folder, script), *map(str, args)],
                          input=stdin, capture_output=True, text=True, env=e, cwd=cwd)


# ---------- check_gcode3mf.py ----------

def test_good_a1mini_file_passes(tmp_path):
    f = write_3mf(tmp_path / 'ok.gcode.3mf', [gcode()])
    r = run('check_gcode3mf.py', f)
    assert r.returncode == 0, r.stdout
    assert r.stdout.startswith('PASS')
    assert 'weight 12.34 g, layers 100' in r.stdout
    assert 'printer: A1 mini (detected)' in r.stdout


def test_generic_start_code_fails(tmp_path):
    f = write_3mf(tmp_path / 'bad.gcode.3mf', [gcode(start=GENERIC_START, model='Generic', moves=['G1 X10 Y265 E1'])])
    r = run('check_gcode3mf.py', f)
    assert r.returncode == 1
    assert 'could not tell which printer' in r.stdout


def test_move_off_the_a1mini_bed_fails(tmp_path):
    f = write_3mf(tmp_path / 'bad.gcode.3mf', [gcode(moves=['G1 X50 Y265 E1', 'G1 X60 Y60 E1'])])
    r = run('check_gcode3mf.py', f)
    assert r.returncode == 1
    assert 'Y moves' in r.stdout and 'the bed is 180 mm' in r.stdout


def test_a1_file_with_big_moves_passes(tmp_path):
    f = write_3mf(tmp_path / 'a1.gcode.3mf', [gcode(start=A1_START, model='Bambu Lab A1',
                                                    moves=['G1 X240 Y240 E1', 'G1 X10 Y10 E1'])])
    r = run('check_gcode3mf.py', f)
    assert r.returncode == 0, r.stdout
    assert 'printer: A1 (detected)' in r.stdout


def test_printer_mismatch_fails(tmp_path):
    f = write_3mf(tmp_path / 'a1.gcode.3mf', [gcode(start=A1_START, model='Bambu Lab A1')])
    r = run('check_gcode3mf.py', f, '--printer', 'a1mini')
    assert r.returncode == 1
    assert 'sliced for the A1, but you said the printer is the A1 mini' in r.stdout


def test_wrong_temperature_fails(tmp_path):
    f = write_3mf(tmp_path / 't.gcode.3mf', [gcode().replace('M104 S220', 'M104 S205')])
    r = run('check_gcode3mf.py', f)
    assert r.returncode == 1
    assert 'nozzle never set to 220 C' in r.stdout


def test_pauses_must_match_the_plan(tmp_path):
    f = write_3mf(tmp_path / 'p.gcode.3mf', [gcode(pauses=1)])
    assert run('check_gcode3mf.py', f).returncode == 1
    assert run('check_gcode3mf.py', f, '--expect-pauses', 1).returncode == 0


def test_pauses_are_counted_over_all_plates(tmp_path):
    f = write_3mf(tmp_path / 'two.gcode.3mf', [gcode(pauses=1), gcode(pauses=1)])
    r = run('check_gcode3mf.py', f, '--expect-pauses', 2)
    assert r.returncode == 0, r.stdout
    assert 'plate_2' in r.stdout


def test_tool_changes_need_an_ams(tmp_path):
    f = write_3mf(tmp_path / 'tc.gcode.3mf', [gcode(tool_changes=1)])
    assert 'no AMS lite' in run('check_gcode3mf.py', f).stdout
    assert run('check_gcode3mf.py', f, '--ams').returncode == 0


def test_project_file_without_gcode_fails(tmp_path):
    f = write_3mf(tmp_path / 'project.3mf', [])
    r = run('check_gcode3mf.py', f)
    assert r.returncode == 1 and 'Slice it first' in r.stdout


def test_usage_error(tmp_path):
    assert run('check_gcode3mf.py').returncode == 2
    f = write_3mf(tmp_path / 'ok.gcode.3mf', [gcode()])
    assert run('check_gcode3mf.py', f, '--printer', 'x1c').returncode == 2


# ---------- filament_breakdown.py ----------

def test_filament_breakdown_reports_groups(tmp_path):
    f = write_3mf(tmp_path / 'b.gcode.3mf', [gcode()])
    r = run('filament_breakdown.py', f)
    assert r.returncode == 0, r.stderr
    assert '[plate_1]' in r.stdout
    assert 'walls' in r.stdout and 'infill (inside)' in r.stdout
    assert 'start-up flush' in r.stdout


# ---------- color_layers.py ----------

def test_letters_on_a_base_need_one_pause(tmp_path):
    base = write_stl(tmp_path / 'base.stl', box_tris(0, 0, 0, 40, 20, 3))
    letters = write_stl(tmp_path / 'letters.stl', box_tris(5, 5, 3, 35, 15, 4.2))
    r = run('color_layers.py', f'white=base.stl', f'pink=letters.stl', '--layer', 0.12, cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    first = r.stdout.splitlines()[0]
    assert first.startswith('BEST') and 'conflict layers 0' in first
    assert 'swaps/pauses: 1' in r.stdout


def test_enclosed_colour_is_impossible(tmp_path):
    outer = write_stl(tmp_path / 'outer.stl', box_tris(0, 0, 0, 30, 30, 30))
    inner = write_stl(tmp_path / 'inner.stl', box_tris(10, 10, 10, 20, 20, 20))
    r = run('color_layers.py', 'white=outer.stl', 'pink=inner.stl', cwd=tmp_path)
    assert 'No orientation separates the colours' in r.stdout


# ---------- bed_contact.py ----------

def test_bed_contact_verdicts(tmp_path):
    pytest.importorskip('trimesh')
    wide = write_stl(tmp_path / 'wide.stl', box_tris(0, 0, 0, 40, 40, 5))
    pin = write_stl(tmp_path / 'pin.stl', box_tris(0, 0, 0, 3, 3, 30))
    r = run('bed_contact.py', wide, pin)
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert lines[0].endswith('ok')
    assert 'RAFT' in lines[1]


# ---------- hooks ----------

@pytest.mark.parametrize('prompt,fires', [
    ('Make this MakerWorld model ready to print on my A1 mini', True),
    ('Which infill should I use for PETG?', True),
    ('Why did my first layer come off the bed?', True),
    ('print the logs from the server', False),
    ('Write a YouTube script about karma', False),
    ('Put the total in cell A1', False),
])
def test_reminder_hook(prompt, fires):
    r = run('print_prep_reminder.py', stdin=json.dumps({'prompt': prompt}))
    assert r.returncode == 0
    if fires:
        out = json.loads(r.stdout)
        assert 'bambu-a1-print-prep' in out['hookSpecificOutput']['additionalContext']
    else:
        assert r.stdout.strip() == ''


def test_reminder_hook_can_be_turned_off():
    r = run('print_prep_reminder.py', stdin=json.dumps({'prompt': 'slice this STL'}),
            env={'BAMBU_PRINT_PREP_REMINDER': '0'})
    assert r.stdout.strip() == ''


def test_gate_blocks_a_bad_file_once(tmp_path):
    home = tmp_path / 'home'
    work = tmp_path / 'work'
    work.mkdir()
    write_3mf(work / 'bad.gcode.3mf', [gcode(moves=['G1 X50 Y250 E1', 'G1 X1 Y1 E1'])])
    env = {'HOME': str(home), 'USERPROFILE': str(home)}
    r = run('gcode_gate.py', stdin=json.dumps({'cwd': str(work)}), env=env)
    out = json.loads(r.stdout)
    assert out['decision'] == 'block' and 'FAILED' in out['reason']
    # unchanged file: already checked, so nothing to say
    r2 = run('gcode_gate.py', stdin=json.dumps({'cwd': str(work)}), env=env)
    assert r2.stdout.strip() == ''


def test_gate_only_warns_on_a_second_stop(tmp_path):
    home = tmp_path / 'home'
    work = tmp_path / 'work'
    work.mkdir()
    write_3mf(work / 'bad.gcode.3mf', [gcode(moves=['G1 X50 Y250 E1', 'G1 X1 Y1 E1'])])
    env = {'HOME': str(home), 'USERPROFILE': str(home)}
    r = run('gcode_gate.py', stdin=json.dumps({'cwd': str(work), 'stop_hook_active': True}), env=env)
    out = json.loads(r.stdout)
    assert 'decision' not in out and 'FAILED' in out['systemMessage']


def test_gate_uses_planned_pauses(tmp_path):
    home = tmp_path / 'home'
    work = tmp_path / 'work'
    work.mkdir()
    write_3mf(work / 'paused.gcode.3mf', [gcode(pauses=1)], pauses_xml=1)
    env = {'HOME': str(home), 'USERPROFILE': str(home)}
    out = json.loads(run('gcode_gate.py', stdin=json.dumps({'cwd': str(work)}), env=env).stdout)
    assert 'all PASS' in out['systemMessage']


def test_hooks_json_points_at_real_files():
    with open(os.path.join(ROOT, 'hooks', 'hooks.json')) as fh:
        cfg = json.load(fh)
    for event in ('UserPromptSubmit', 'Stop'):
        cmd = cfg['hooks'][event][0]['hooks'][0]['command']
        rel = cmd.split('${CLAUDE_PLUGIN_ROOT}/')[1].split('"')[0]
        assert os.path.exists(os.path.join(ROOT, rel)), rel
        script = cmd.rsplit(' ', 1)[1]
        assert os.path.exists(os.path.join(HOOKS, script)), script


def test_skill_frontmatter():
    with open(os.path.join(SKILL, 'SKILL.md'), encoding='utf-8') as fh:
        text = fh.read()
    assert text.startswith('---\nname: bambu-a1-print-prep\ndescription: ')
    desc = text.split('description: ', 1)[1].split('\n', 1)[0]
    assert len(desc) <= 1024
    for ref in ('references/lessons.md', 'references/settings.md', 'references/colours-without-ams.md',
                'references/bambu-studio-cli.md', 'references/maintenance.md'):
        assert ref in text and os.path.exists(os.path.join(SKILL, ref))
