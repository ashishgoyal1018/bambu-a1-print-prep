<#
.SYNOPSIS
  One-time setup on Windows: use this GitHub repository as your live Claude Code skill, and publish every change to
  it automatically.

.DESCRIPTION
  1. Clones the repository (or uses an existing clone) at -Dest.
  2. Links %USERPROFILE%\.claude\skills\bambu-a1-print-prep to the clone's skill folder (a junction), so every edit
     Claude makes to the skill lands in the repository.
  3. Moves an older private copy of the skill (-OldSkill) to %USERPROFILE%\.claude\skills-backup, so Claude doesn't
     load two copies.
  4. Creates my-setup.md (your printer and filaments; never published) and .sync-blocklist (words that must never be
     published: your Windows user name, Bambu account folder IDs, your git email).
  5. Updates %USERPROFILE%\.claude\settings.json (backed up first): replaces hooks that point at the old skill and adds
     the reminder, the pre-flight gate and the GitHub sync hook.
  6. Runs a dry-run sync to show it works.
  Safe to run again.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File tools\setup-auto-sync.ps1
  powershell -ExecutionPolicy Bypass -File setup-auto-sync.ps1 -Dest D:\Projects\bambu-a1-print-prep -SetupFile $HOME\Downloads\my-setup.md
#>
param(
  [string]$Dest = 'D:\Projects\bambu-a1-print-prep',
  [string]$RepoUrl = 'https://github.com/ashishgoyal1018/bambu-a1-print-prep.git',
  [string]$OldSkill = (Join-Path $env:USERPROFILE '.claude\skills\bambu-a1-mini-print-prep'),
  [string]$SetupFile = (Join-Path $env:USERPROFILE 'Downloads\my-setup.md'),
  [string]$ClaudeDir = (Join-Path $env:USERPROFILE '.claude'),
  [string]$GitName = '',
  [string]$GitEmail = ''
)
$ErrorActionPreference = 'Stop'
function Step([string]$m) { Write-Host "`n== $m" -ForegroundColor Cyan }
function Ok([string]$m) { Write-Host "   OK  $m" -ForegroundColor Green }
function Note([string]$m) { Write-Host "   ..  $m" }
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$skillName = 'bambu-a1-print-prep'

Step 'Checking Git'
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
  throw "Git is not installed. Install it with:  winget install --id Git.Git -e   then open a new PowerShell and run this again."
}
Ok (git --version)

Step "Getting the repository at $Dest"
if (Test-Path (Join-Path $Dest '.git')) {
  Ok 'already cloned'
  & git -C $Dest pull -q --rebase --autostash
} else {
  $parent = Split-Path -Parent $Dest
  if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Path $parent | Out-Null }
  & git clone -q $RepoUrl $Dest
  if ($LASTEXITCODE -ne 0) { throw "git clone failed" }
  Ok 'cloned'
}
$skillSrc = Join-Path $Dest "skills\$skillName"
if (-not (Test-Path (Join-Path $skillSrc 'SKILL.md'))) { throw "No skill found at $skillSrc" }

Step 'Git identity for the automatic commits (this repository only)'
function Ask([string]$prompt) { try { return (Read-Host $prompt) } catch { return '' } }
$name = $GitName
if (-not $name) { $name = (& git -C $Dest config user.name) }
if (-not $name) { $name = (& git config --global user.name) }
if (-not $name) { $name = Ask '   Your name for GitHub commits' }
if (-not $name) { $name = $ghUser }
& git -C $Dest config user.name $name
$ghUser = ([regex]::Match($RepoUrl, 'github\.com[/:]([^/]+)/')).Groups[1].Value
$email = $GitEmail
if (-not $email) { $email = (& git -C $Dest config user.email) }
if (-not $email -or $email -notlike '*noreply*') {
  Note 'Use your GitHub no-reply address so your real email is never published.'
  Note 'Find it at https://github.com/settings/emails (looks like 12345678+name@users.noreply.github.com).'
  $email = Ask "   GitHub no-reply email [press Enter for $ghUser@users.noreply.github.com]"
  if (-not $email) { $email = "$ghUser@users.noreply.github.com" }
}
& git -C $Dest config user.email $email
Ok "$name <$email>"

Step 'Linking the skill into Claude Code'
$skillsDir = Join-Path $ClaudeDir 'skills'
$backupDir = Join-Path $ClaudeDir 'skills-backup'
if (-not (Test-Path $skillsDir)) { New-Item -ItemType Directory -Path $skillsDir | Out-Null }
$link = Join-Path $skillsDir $skillName
if (Test-Path $link) {
  $item = Get-Item $link -Force
  if ($item.LinkType -eq 'Junction' -or $item.LinkType -eq 'SymbolicLink') {
    $item.Delete()
  } else {
    if (-not (Test-Path $backupDir)) { New-Item -ItemType Directory -Path $backupDir | Out-Null }
    Move-Item $link (Join-Path $backupDir "$skillName-$stamp")
    Note "moved an existing folder to skills-backup\$skillName-$stamp"
  }
}
New-Item -ItemType Junction -Path $link -Target $skillSrc | Out-Null
Ok "$link  ->  $skillSrc"

if ((Test-Path $OldSkill) -and ((Resolve-Path $OldSkill).Path -ne (Resolve-Path $link).Path)) {
  if (-not (Test-Path $backupDir)) { New-Item -ItemType Directory -Path $backupDir | Out-Null }
  $oldBackup = Join-Path $backupDir ((Split-Path $OldSkill -Leaf) + "-$stamp")
  Move-Item $OldSkill $oldBackup
  Ok "old private skill moved to $oldBackup (Claude now loads only the GitHub version)"
}

Step 'Your private setup (my-setup.md, never published)'
$mySetup = Join-Path $skillSrc 'my-setup.md'
if (Test-Path $mySetup) {
  Ok 'my-setup.md already exists'
} elseif (Test-Path $SetupFile) {
  Copy-Item $SetupFile $mySetup
  Ok "copied from $SetupFile"
} else {
  Copy-Item (Join-Path $skillSrc 'my-setup.example.md') $mySetup
  Note "created from the example. Edit $mySetup with your printer and filaments."
}

Step 'Privacy blocklist (.sync-blocklist, never published)'
$blockFile = Join-Path $Dest '.sync-blocklist'
$words = New-Object System.Collections.Generic.List[string]
if (Test-Path $blockFile) { Get-Content $blockFile | ForEach-Object { if ($_.Trim()) { $words.Add($_.Trim()) } } }
else { $words.Add('# One word or phrase per line. The sync refuses to publish any file that contains one.') }
$auto = @($env:USERNAME, $env:COMPUTERNAME)
$bambuUser = Join-Path $env:APPDATA 'BambuStudio\user'
if (Test-Path $bambuUser) { $auto += @(Get-ChildItem $bambuUser -Directory | ForEach-Object { $_.Name }) }
$globalEmail = (& git config --global user.email)
if ($globalEmail -and $globalEmail -notlike '*noreply*') { $auto += $globalEmail }
foreach ($w in $auto) {
  if ($w -and $w.Length -ge 4 -and -not ($words -contains $w)) { $words.Add($w) }
}
Set-Content -Path $blockFile -Value $words -Encoding UTF8
Ok ("{0} entries. Add friends' and family names or anything else private to {1}" -f ($words.Count - 1), $blockFile)

Step 'Registering the hooks in settings.json'
$settingsPath = Join-Path $ClaudeDir 'settings.json'
if (Test-Path $settingsPath) {
  Copy-Item $settingsPath "$settingsPath.bak-$stamp"
  Ok "backup: settings.json.bak-$stamp"
  $settings = Get-Content $settingsPath -Raw -Encoding UTF8 | ConvertFrom-Json
} else {
  $settings = New-Object PSObject
}
if (-not ($settings.PSObject.Properties.Name -contains 'hooks')) {
  $settings | Add-Member -NotePropertyName hooks -NotePropertyValue (New-Object PSObject)
}
$fwdLink = $link -replace '\\', '/'
$fwdDest = $Dest -replace '\\', '/'
$ours = @{
  'UserPromptSubmit' = @(
    [ordered]@{ type = 'command'; command = "py -3 -I `"$fwdLink/hooks/print_prep_reminder.py`""; timeout = 10 }
  )
  'Stop' = @(
    [ordered]@{ type = 'command'; command = "py -3 -I `"$fwdLink/hooks/gcode_gate.py`""; timeout = 120 },
    [ordered]@{ type = 'command'; command = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$fwdDest/tools/sync-to-github.ps1`""; timeout = 120 }
  )
}
foreach ($evt in $ours.Keys) {
  $groups = @()
  if ($settings.hooks.PSObject.Properties.Name -contains $evt) { $groups = @($settings.hooks.$evt) }
  $kept = @()
  foreach ($g in $groups) {
    $hs = @($g.hooks | Where-Object {
      $_.command -notmatch 'bambu-a1-mini-print-prep|bambu-a1-print-prep|sync-to-github'
    })
    if ($hs.Count -gt 0) { $g.hooks = $hs; $kept += $g }
  }
  $kept += [ordered]@{ hooks = $ours[$evt] }
  if ($settings.hooks.PSObject.Properties.Name -contains $evt) { $settings.hooks.$evt = $kept }
  else { $settings.hooks | Add-Member -NotePropertyName $evt -NotePropertyValue $kept }
}
$json = $settings | ConvertTo-Json -Depth 32
[IO.File]::WriteAllText($settingsPath, $json, (New-Object Text.UTF8Encoding($false)))
Ok 'reminder, pre-flight gate and GitHub sync hooks registered'

Step 'Checking that GitHub accepts your pushes'
Note 'If a browser window opens, sign in to GitHub and allow Git Credential Manager.'
& git -C $Dest push --dry-run -q 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) { Ok 'push access works' } else { Note 'push check failed: run "git push" in the folder once to sign in.' }

Step 'Test run (nothing is published)'
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Dest 'tools\sync-to-github.ps1') -DryRun
Ok 'done'

Write-Host "`nAll set. Restart Claude Code. From now on, when the skill changes, the next Claude reply publishes it to GitHub" -ForegroundColor Green
Write-Host "and shows 'Skill published to GitHub: ...'. Your private setup stays in $mySetup." -ForegroundColor Green
