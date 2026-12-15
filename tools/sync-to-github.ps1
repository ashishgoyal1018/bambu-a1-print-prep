<#
.SYNOPSIS
  Publish changes to this skill to GitHub automatically (Windows).

.DESCRIPTION
  Meant to run as a Claude Code Stop hook after every reply. It is quick when nothing changed.
  When files in this repository changed, it:
    1. refuses to publish anything that matches the privacy blocklist (.sync-blocklist plus built-in patterns);
    2. checks that the JSON files parse and the Python scripts compile;
    3. raises the patch version in .claude-plugin/plugin.json and marketplace.json;
    4. commits, pulls (rebase) and pushes.
  It prints one Claude Code hook message only when it published something or was blocked.
  Works in Windows PowerShell 5.1 and PowerShell 7. Personal files (my-setup.md, .sync-blocklist) are git-ignored.

.PARAMETER Repo
  The repository folder. Defaults to the folder above this script.

.PARAMETER DryRun
  Check and report, but do not commit or push.
#>
param(
  [string]$Repo = (Split-Path -Parent $PSScriptRoot),
  [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$log = Join-Path $Repo '.sync.log'

function Write-Log([string]$msg) {
  Add-Content -Path $log -Value ("{0} {1}" -f (Get-Date -Format 's'), $msg) -Encoding UTF8
}

function Send-HookMessage([string]$msg) {
  # A Claude Code hook can show a short message to the user via JSON on stdout.
  @{ systemMessage = $msg } | ConvertTo-Json -Compress
}

function Invoke-Git {
  $out = & git @args 2>&1
  if ($LASTEXITCODE -ne 0) { throw ("git {0} failed: {1}" -f ($args -join ' '), ($out | Out-String).Trim()) }
  return $out
}

# Drain the hook's JSON input so the caller never blocks on a full pipe.
if ([Console]::IsInputRedirected) { try { [void][Console]::In.ReadToEnd() } catch { } }

if (-not (Test-Path (Join-Path $Repo '.git'))) { exit 0 }
Set-Location $Repo

# Only one sync at a time.
$lock = Join-Path $Repo '.git\auto-sync.lock'
if ((Test-Path $lock) -and ((Get-Item $lock).LastWriteTime -gt (Get-Date).AddMinutes(-10))) { exit 0 }
Set-Content -Path $lock -Value $PID

try {
  $status = @(& git status --porcelain --untracked-files=all 2>$null | Where-Object { $_ })
  if ($status.Count -eq 0) { exit 0 }

  # Files that are added or changed (not deleted). Porcelain: 'XY path' or 'XY old -> new'.
  $changed = @()
  foreach ($line in $status) {
    $path = $line.Substring(3)
    if ($path -like '* -> *') { $path = ($path -split ' -> ')[-1] }
    $path = $path.Trim('"')
    if (Test-Path -LiteralPath $path -PathType Leaf) { $changed += $path }
  }

  # 1. Privacy guard.
  $patterns = @(
    '[A-Za-z]:\\Users\\[^\\\s"]+',            # Windows home folders
    '/Users/[^/\s"]+/', '/home/[^/\s"]+/',     # macOS / Linux home folders
    '\\AppData\\',
    '[A-Za-z0-9._%+-]+@(gmail|googlemail|yahoo|outlook|hotmail|icloud|live|rediffmail)\.[a-z.]+'
  )
  $literals = @()
  $blockFile = Join-Path $Repo '.sync-blocklist'
  if (Test-Path $blockFile) {
    $literals = @(Get-Content $blockFile -Encoding UTF8 | ForEach-Object { $_.Trim() } |
                  Where-Object { $_ -and -not $_.StartsWith('#') })
  }
  $hits = @()
  foreach ($f in $changed) {
    if ($f -like '*.sync*' -or $f -like 'tools/*' -or $f -like 'tools\*' -or $f -like 'tests/*' -or $f -like 'tests\*') { continue }
    $text = $null
    try { $text = [IO.File]::ReadAllText((Join-Path $Repo $f)) } catch { continue }
    if ($text.IndexOf([char]0) -ge 0) { continue }   # binary file
    foreach ($p in $patterns) { if ($text -match $p) { $hits += ("{0}: matches {1}" -f $f, $Matches[0]) } }
    foreach ($l in $literals) {
      if ($text.IndexOf($l, [StringComparison]::OrdinalIgnoreCase) -ge 0) { $hits += ("{0}: contains a blocklisted word" -f $f) }
    }
  }
  if ($hits.Count -gt 0) {
    $msg = "Skill NOT synced to GitHub: possible personal data in " + (($hits | Select-Object -Unique) -join '; ') +
           ". Move it to my-setup.md (never published) or remove it."
    Write-Log $msg
    Send-HookMessage $msg
    exit 0
  }

  # 2. Sanity checks.
  foreach ($j in @('.claude-plugin\plugin.json', '.claude-plugin\marketplace.json', 'hooks\hooks.json')) {
    $jp = Join-Path $Repo $j
    if (Test-Path $jp) {
      try { [void](Get-Content $jp -Raw -Encoding UTF8 | ConvertFrom-Json) }
      catch { $m = "Skill NOT synced: $j is not valid JSON."; Write-Log $m; Send-HookMessage $m; exit 0 }
    }
  }
  $py = $null
  foreach ($cand in @('py', 'python', 'python3')) {
    if (Get-Command $cand -ErrorAction SilentlyContinue) { $py = $cand; break }
  }
  if ($py) {
    $scripts = @(Get-ChildItem -Path (Join-Path $Repo 'skills') -Recurse -Filter *.py | ForEach-Object { $_.FullName })
    if ($scripts.Count -gt 0) {
      $pyArgs = @()
      if ($py -eq 'py') { $pyArgs += '-3' }
      $pyArgs += @('-c', 'import sys, ast; [ast.parse(open(p, encoding="utf-8").read(), p) for p in sys.argv[1:]]') + $scripts
      $out = & $py @pyArgs 2>&1
      if ($LASTEXITCODE -ne 0) {
        $m = "Skill NOT synced: a Python script has a syntax error: " + (($out | Out-String).Trim() -split "`n")[-1]
        Write-Log $m; Send-HookMessage $m; exit 0
      }
    }
  }

  if ($DryRun) {
    $m = "Dry run: would publish {0} changed file(s): {1}" -f $changed.Count, ($changed -join ', ')
    Write-Log $m; Write-Output $m; exit 0
  }

  # 3. Raise the patch version so plugin users get the update.
  $version = $null
  foreach ($j in @('.claude-plugin\plugin.json', '.claude-plugin\marketplace.json')) {
    $jp = Join-Path $Repo $j
    if (-not (Test-Path $jp)) { continue }
    $raw = [IO.File]::ReadAllText($jp)
    $rx = [regex]'"version"\s*:\s*"(\d+)\.(\d+)\.(\d+)"'
    $mm = $rx.Match($raw)
    if ($mm.Success) {
      if (-not $version) { $version = '{0}.{1}.{2}' -f $mm.Groups[1].Value, $mm.Groups[2].Value, ([int]$mm.Groups[3].Value + 1) }
      $raw = $rx.Replace($raw, ('"version": "{0}"' -f $version))
      [IO.File]::WriteAllText($jp, $raw, (New-Object Text.UTF8Encoding($false)))
    }
  }

  # 4. Commit, pull, push.
  $names = @($changed | Where-Object { $_ -notlike '.claude-plugin*' } | ForEach-Object { Split-Path $_ -Leaf } | Select-Object -Unique)
  $shown = ($names | Select-Object -First 4) -join ', '
  if ($names.Count -gt 4) { $shown += (' and {0} more' -f ($names.Count - 4)) }
  $subject = 'Update ' + $shown
  if ($version) { $subject += " (v$version)" }
  Invoke-Git add -A | Out-Null
  Invoke-Git commit -q -m $subject -m 'Published automatically by tools/sync-to-github.ps1.' | Out-Null
  $pull = & git pull -q --rebase --autostash 2>&1
  if ($LASTEXITCODE -ne 0) {
    & git rebase --abort 2>$null | Out-Null
    $m = "Skill committed locally but NOT pushed: pulling from GitHub failed (" + (($pull | Out-String).Trim()) + "). Resolve it in $Repo."
    Write-Log $m; Send-HookMessage $m; exit 0
  }
  Invoke-Git push -q | Out-Null
  $m = "Skill published to GitHub: $subject"
  Write-Log $m
  Send-HookMessage $m
}
catch {
  $m = "Skill sync to GitHub failed: " + $_.Exception.Message
  Write-Log $m
  Send-HookMessage $m
}
finally {
  Remove-Item -Path $lock -ErrorAction SilentlyContinue
}
