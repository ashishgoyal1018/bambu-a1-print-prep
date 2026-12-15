# Keep your skill and GitHub in sync automatically

For maintainers and anyone who forks this repository: make your clone the live skill that Claude Code uses, and
publish every change Claude makes to it, with no manual steps.

## How it works

```
Claude edits the skill  ─►  ~/.claude/skills/bambu-a1-print-prep   (a link to your clone)
                                       │
          after every Claude reply,    ▼
          the Stop hook runs  tools/sync-to-github.ps1 (Windows) or tools/sync-to-github.sh (macOS/Linux)
                                       │
           nothing changed? ──► exits in a moment, says nothing
           something changed:
             1. privacy guard   ──► blocks if a file has a home-folder path, a personal email, or a blocklisted word
             2. sanity checks   ──► blocks if a JSON file is broken or a Python script has a syntax error
             3. version bump    ──► 1.0.4 → 1.0.5 in plugin.json and marketplace.json, so plugin users get the update
             4. commit, pull --rebase, push
                                       │
                                       ▼
           Claude Code shows:  "Skill published to GitHub: Update lessons.md (v1.0.5)"
                          or:  "Skill NOT synced to GitHub: possible personal data in SKILL.md: ..."
```

## Private files (never published)

| File | What it's for |
|---|---|
| `skills/bambu-a1-print-prep/my-setup.md` | Your printer, filaments, presets and preferences. Claude reads it first. Start from `my-setup.example.md`. |
| `.sync-blocklist` | Words that must never be published, one per line: your Windows user name, computer name, Bambu account folder IDs, family and friends' names. |
| `.sync.log` | What the sync did and when. |

All three are in `.gitignore`.

## Setup on Windows (one time)

Requirements: [Git for Windows](https://git-scm.com/download/win) (`winget install --id Git.Git -e`) and push access
to the repository (your own repository, or your fork).

```powershell
cd $env:USERPROFILE\Downloads
Invoke-WebRequest https://raw.githubusercontent.com/ashishgoyal1018/bambu-a1-print-prep/main/tools/setup-auto-sync.ps1 -OutFile setup-auto-sync.ps1
powershell -ExecutionPolicy Bypass -File .\setup-auto-sync.ps1
```

For a fork, add `-RepoUrl https://github.com/YOU/bambu-a1-print-prep.git`. Other options: `-Dest` (where to clone,
default `D:\Projects\bambu-a1-print-prep`), `-OldSkill` (an older private copy of the skill to retire),
`-SetupFile` (a ready `my-setup.md` to install, default `Downloads\my-setup.md`).

The script:
1. clones the repository (or updates an existing clone);
2. sets a commit name and your GitHub **no-reply** email for this repository only, so your real email is never published;
3. links `%USERPROFILE%\.claude\skills\bambu-a1-print-prep` to the clone's skill folder (a junction);
4. moves an older private copy of the skill to `%USERPROFILE%\.claude\skills-backup\`, so Claude loads only one copy;
5. creates `my-setup.md` and `.sync-blocklist` (filled with your user name, computer name and Bambu account IDs);
6. backs up `%USERPROFILE%\.claude\settings.json`, removes hooks that pointed at the old skill, and adds the reminder,
   the pre-flight gate and the sync hook (other hooks, such as a OneDrive backup, are kept);
7. checks that GitHub accepts your pushes (a browser window may ask you to sign in once) and does a dry run.

Restart Claude Code afterwards. It is safe to run the script again.

## Setup on macOS / Linux

```bash
git clone https://github.com/YOU/bambu-a1-print-prep.git ~/code/bambu-a1-print-prep
ln -s ~/code/bambu-a1-print-prep/skills/bambu-a1-print-prep ~/.claude/skills/bambu-a1-print-prep
cp ~/.claude/skills/bambu-a1-print-prep/my-setup.example.md ~/.claude/skills/bambu-a1-print-prep/my-setup.md
printf '%s\n' "$USER" "$(hostname)" > ~/code/bambu-a1-print-prep/.sync-blocklist
```

Then add to the `Stop` hooks in `~/.claude/settings.json`:

```json
{ "type": "command", "command": "bash \"$HOME/code/bambu-a1-print-prep/tools/sync-to-github.sh\"", "timeout": 120 }
```

## Everyday use

- Just work with Claude. When it improves the skill, the next reply ends with "Skill published to GitHub".
- **Blocked?** Read the message: move the personal detail into `my-setup.md`, or delete it. The next reply retries.
- **Turn it off for a while:** remove the `sync-to-github` entry from `settings.json`, or rename `tools/sync-to-github.ps1`.
- **Check by hand:** `powershell -ExecutionPolicy Bypass -File tools\sync-to-github.ps1 -DryRun`
  (or `tools/sync-to-github.sh --dry-run`).
- **Edited on GitHub directly?** The next sync pulls those changes first (rebase). If both sides changed the same lines,
  it stops with a message and leaves your commit local; fix it with `git pull --rebase` in the clone.
