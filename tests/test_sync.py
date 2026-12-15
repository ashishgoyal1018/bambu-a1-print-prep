"""Tests for the auto-sync tools: tools/sync-to-github.sh, tools/sync-to-github.ps1 and tools/setup-auto-sync.ps1.

Each test builds a throw-away 'GitHub' (a local bare repository) and a clone of this project, so nothing leaves the
machine. The PowerShell tests run where pwsh or Windows PowerShell is installed (Windows, and GitHub's Linux and macOS
runners); the setup test runs on Windows only, because it creates a junction.
"""
import json
import os
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIT_ENV = {'GIT_AUTHOR_NAME': 'Test', 'GIT_AUTHOR_EMAIL': 'test@users.noreply.github.com',
           'GIT_COMMITTER_NAME': 'Test', 'GIT_COMMITTER_EMAIL': 'test@users.noreply.github.com'}


def git(*args, cwd):
    return subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True, text=True,
                          env=dict(os.environ, **GIT_ENV)).stdout


def powershell():
    for exe in ('pwsh', 'powershell'):
        if shutil.which(exe):
            return exe
    return None


def make_project(tmp_path):
    """A bare 'remote' holding a copy of this project, and a working clone of it."""
    src = tmp_path / 'src'
    shutil.copytree(ROOT, src, ignore=shutil.ignore_patterns('.git', '__pycache__', '.pytest_cache', '.sync*'))
    git('init', '-q', '-b', 'main', cwd=src)
    git('add', '-A', cwd=src)
    git('commit', '-q', '-m', 'init', cwd=src)
    remote = tmp_path / 'remote.git'
    git('clone', '-q', '--bare', str(src), str(remote), cwd=tmp_path)
    work = tmp_path / 'work'
    git('clone', '-q', str(remote), str(work), cwd=tmp_path)
    git('config', 'user.name', 'Test', cwd=work)
    git('config', 'user.email', 'test@users.noreply.github.com', cwd=work)
    return remote, work


def run_sync(kind, work, *extra):
    if kind == 'sh':
        if not shutil.which('bash') or os.name == 'nt':
            pytest.skip('bash version is tested on macOS and Linux')
        cmd = ['bash', str(work / 'tools' / 'sync-to-github.sh'), *extra]
    else:
        exe = powershell()
        if not exe:
            pytest.skip('PowerShell not installed')
        cmd = [exe, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(work / 'tools' / 'sync-to-github.ps1'),
               *(['-DryRun'] if '--dry-run' in extra else [])]
    r = subprocess.run(cmd, cwd=work, input='{}', capture_output=True, text=True, env=dict(os.environ, **GIT_ENV))
    return r.stdout.strip(), r


def remote_log(remote):
    return git('log', '--format=%s', 'main', cwd=remote).splitlines()


def version(work):
    with open(work / '.claude-plugin' / 'plugin.json', encoding='utf-8') as fh:
        return json.load(fh)['version']


@pytest.mark.parametrize('kind', ['sh', 'ps1'])
def test_nothing_changed_does_nothing(tmp_path, kind):
    remote, work = make_project(tmp_path)
    out, r = run_sync(kind, work)
    assert out == '', (out, r.stderr)
    assert remote_log(remote) == ['init']


@pytest.mark.parametrize('kind', ['sh', 'ps1'])
def test_change_is_published_with_version_bump(tmp_path, kind):
    remote, work = make_project(tmp_path)
    before = version(work)
    lessons = work / 'skills' / 'bambu-a1-print-prep' / 'references' / 'lessons.md'
    lessons.write_text(lessons.read_text(encoding='utf-8') + '\n## 11. A new lesson\n', encoding='utf-8')
    out, r = run_sync(kind, work)
    assert 'Skill published to GitHub' in json.loads(out)['systemMessage'], (out, r.stderr)
    major, minor, patch = before.split('.')
    assert version(work) == f'{major}.{minor}.{int(patch) + 1}'
    log = remote_log(remote)
    assert log[0].startswith('Update lessons.md') and f'(v{version(work)})' in log[0]
    with open(work / '.claude-plugin' / 'marketplace.json', encoding='utf-8') as fh:
        assert json.load(fh)['plugins'][0]['version'] == version(work)


@pytest.mark.parametrize('kind', ['sh', 'ps1'])
def test_private_setup_file_is_never_published(tmp_path, kind):
    remote, work = make_project(tmp_path)
    (work / 'skills' / 'bambu-a1-print-prep' / 'my-setup.md').write_text(
        'My filaments: C:\\Users\\Someone\\stuff, me@gmail.com', encoding='utf-8')
    out, r = run_sync(kind, work)
    assert out == '', (out, r.stderr)
    assert remote_log(remote) == ['init']


@pytest.mark.parametrize('kind', ['sh', 'ps1'])
@pytest.mark.parametrize('leak', ['Presets live in C:\\Users\\Someone\\AppData\\Roaming', 'Mail me at someone@gmail.com',
                                  'My friend Zorblax likes pink'])
def test_personal_data_blocks_the_push(tmp_path, kind, leak):
    remote, work = make_project(tmp_path)
    (work / '.sync-blocklist').write_text('# private words\nZorblax\n', encoding='utf-8')
    skill = work / 'skills' / 'bambu-a1-print-prep' / 'SKILL.md'
    skill.write_text(skill.read_text(encoding='utf-8') + '\n' + leak + '\n', encoding='utf-8')
    before = version(work)
    out, r = run_sync(kind, work)
    assert 'NOT synced' in json.loads(out)['systemMessage'], (out, r.stderr)
    assert remote_log(remote) == ['init']
    assert version(work) == before


@pytest.mark.parametrize('kind', ['sh', 'ps1'])
def test_broken_python_blocks_the_push(tmp_path, kind):
    remote, work = make_project(tmp_path)
    script = work / 'skills' / 'bambu-a1-print-prep' / 'scripts' / 'bed_contact.py'
    script.write_text(script.read_text(encoding='utf-8') + '\ndef broken(:\n', encoding='utf-8')
    out, r = run_sync(kind, work)
    assert 'syntax error' in json.loads(out)['systemMessage'], (out, r.stderr)
    assert remote_log(remote) == ['init']


@pytest.mark.parametrize('kind', ['sh', 'ps1'])
def test_dry_run_publishes_nothing(tmp_path, kind):
    remote, work = make_project(tmp_path)
    (work / 'skills' / 'bambu-a1-print-prep' / 'references' / 'new.md').write_text('hello', encoding='utf-8')
    out, r = run_sync(kind, work, '--dry-run')
    assert 'Dry run' in out, (out, r.stderr)
    assert remote_log(remote) == ['init']


def test_repository_content_passes_the_privacy_guard():
    """The published files themselves must never trip the guard, or every later sync would be blocked."""
    import re
    pat = re.compile(r'[A-Za-z]:\\Users\\[^\\\s"]+|/Users/[^/\s"]+/|/home/[^/\s"]+/|\\AppData\\|'
                     r'[A-Za-z0-9._%+-]+@(gmail|googlemail|yahoo|outlook|hotmail|icloud|live|rediffmail)\.[a-z.]+', re.I)
    bad = []
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in ('.git', '__pycache__', '.pytest_cache', 'tools', 'tests')]
        for f in files:
            if f.startswith('.sync') or f == 'my-setup.md':
                continue
            p = os.path.join(d, f)
            try:
                text = open(p, encoding='utf-8').read()
            except (UnicodeDecodeError, OSError):
                continue
            m = pat.search(text)
            if m:
                bad.append(f'{os.path.relpath(p, ROOT)}: {m.group(0)}')
    assert not bad, bad


@pytest.mark.skipif(os.name != 'nt', reason='the setup script creates a Windows junction')
def test_windows_setup_end_to_end(tmp_path):
    remote, _ = make_project(tmp_path)
    claude = tmp_path / 'claude'
    old = claude / 'skills' / 'bambu-a1-mini-print-prep'
    (old / 'hooks').mkdir(parents=True)
    (old / 'SKILL.md').write_text('old private skill', encoding='utf-8')
    settings = {
        'modelSettings': {'x': {'autoCompactWindow': 1000000}},
        'hooks': {
            'Stop': [{'hooks': [
                {'type': 'command', 'command': 'powershell.exe -File "C:/x/sync-skills-to-onedrive.ps1"', 'async': True},
                {'type': 'command', 'command': 'py -3 -I "C:/x/skills/bambu-a1-mini-print-prep/hooks/gcode_gate.py"'},
            ]}],
            'UserPromptSubmit': [{'hooks': [
                {'type': 'command', 'command': 'py -3 -I "C:/x/skills/bambu-a1-mini-print-prep/hooks/print_prep_reminder.py"'},
            ]}],
        },
    }
    (claude / 'settings.json').write_text(json.dumps(settings), encoding='utf-8')
    setup_file = tmp_path / 'my-setup.md'
    setup_file.write_text('# my private setup', encoding='utf-8')
    dest = tmp_path / 'clone'
    r = subprocess.run([powershell(), '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        os.path.join(ROOT, 'tools', 'setup-auto-sync.ps1'),
                        '-Dest', str(dest), '-RepoUrl', str(remote), '-OldSkill', str(old),
                        '-SetupFile', str(setup_file), '-ClaudeDir', str(claude),
                        '-GitName', 'Test', '-GitEmail', 'test@users.noreply.github.com'],
                       input='\n\n', capture_output=True, text=True, env=dict(os.environ, **GIT_ENV))
    assert r.returncode == 0, r.stdout + r.stderr

    link = claude / 'skills' / 'bambu-a1-print-prep'
    assert (link / 'SKILL.md').exists() and (link / 'my-setup.md').read_text(encoding='utf-8') == '# my private setup'
    assert not old.exists() and any((claude / 'skills-backup').iterdir())
    assert (dest / '.sync-blocklist').exists()

    cfg = json.loads((claude / 'settings.json').read_text(encoding='utf-8'))
    assert cfg['modelSettings']['x']['autoCompactWindow'] == 1000000
    stop = [h['command'] for g in cfg['hooks']['Stop'] for h in g['hooks']]
    ups = [h['command'] for g in cfg['hooks']['UserPromptSubmit'] for h in g['hooks']]
    assert any('sync-skills-to-onedrive' in c for c in stop)          # unrelated hook kept
    assert not any('bambu-a1-mini-print-prep' in c for c in stop + ups)  # old hooks replaced
    assert any('gcode_gate.py' in c for c in stop) and any('sync-to-github.ps1' in c for c in stop)
    assert any('print_prep_reminder.py' in c for c in ups)
    assert list(claude.glob('settings.json.bak-*'))

    # running it again is safe and doesn't duplicate hooks
    r2 = subprocess.run([powershell(), '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                         os.path.join(ROOT, 'tools', 'setup-auto-sync.ps1'),
                         '-Dest', str(dest), '-RepoUrl', str(remote), '-OldSkill', str(old),
                         '-SetupFile', str(setup_file), '-ClaudeDir', str(claude),
                        '-GitName', 'Test', '-GitEmail', 'test@users.noreply.github.com'],
                        input='\n\n', capture_output=True, text=True, env=dict(os.environ, **GIT_ENV))
    assert r2.returncode == 0, r2.stdout + r2.stderr
    cfg2 = json.loads((claude / 'settings.json').read_text(encoding='utf-8'))
    stop2 = [h['command'] for g in cfg2['hooks']['Stop'] for h in g['hooks']]
    assert sum('sync-to-github.ps1' in c for c in stop2) == 1
