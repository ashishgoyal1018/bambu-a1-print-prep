#!/usr/bin/env bash
# Publish changes to this skill to GitHub automatically (macOS / Linux / Git Bash).
# Same behaviour as sync-to-github.ps1: privacy guard, sanity checks, patch-version bump, commit, pull --rebase, push.
# Usage: tools/sync-to-github.sh [--dry-run]      (as a Claude Code Stop hook, or by hand)
set -u
repo="$(cd "$(dirname "$0")/.." && pwd)"
dry=0; [ "${1:-}" = "--dry-run" ] && dry=1
log="$repo/.sync.log"
say() { printf '%s %s\n' "$(date +%Y-%m-%dT%H:%M:%S)" "$1" >> "$log"; }
hookmsg() { python3 -c 'import json,sys; print(json.dumps({"systemMessage": sys.argv[1]}))' "$1" 2>/dev/null \
            || printf '{"systemMessage": "%s"}\n' "$(printf '%s' "$1" | sed 's/["\\]/ /g')"; }

[ -t 0 ] || cat >/dev/null 2>&1          # drain the hook's JSON input
[ -d "$repo/.git" ] || exit 0
cd "$repo" || exit 0

lock="$repo/.git/auto-sync.lock"
if [ -f "$lock" ] && [ -n "$(find "$lock" -mmin -10 2>/dev/null)" ]; then exit 0; fi
echo $$ > "$lock"; trap 'rm -f "$lock"' EXIT

status="$(git status --porcelain --untracked-files=all)"
[ -z "$status" ] && exit 0

changed=()
while IFS= read -r line; do
  p="${line:3}"; p="${p##* -> }"; p="${p%\"}"; p="${p#\"}"
  [ -f "$p" ] && changed+=("$p")
done <<< "$status"

# 1. Privacy guard
pat='[A-Za-z]:\\Users\\[^\\[:space:]"]+|/Users/[^/[:space:]"]+/|/home/[^/[:space:]"]+/|\\AppData\\|[A-Za-z0-9._%+-]+@(gmail|googlemail|yahoo|outlook|hotmail|icloud|live|rediffmail)\.[a-z.]+'
hits=()
for f in "${changed[@]}"; do
  case "$f" in .sync*|tools/*|tests/*) continue ;; esac
  grep -Iq . "$f" 2>/dev/null || continue            # skip binary / empty
  m="$(grep -oE "$pat" "$f" | head -1)"; [ -n "$m" ] && hits+=("$f: matches $m")
  if [ -f .sync-blocklist ]; then
    while IFS= read -r w; do
      w="${w%%$'\r'}"; [ -z "$w" ] && continue; case "$w" in \#*) continue ;; esac
      grep -qiF -- "$w" "$f" && hits+=("$f: contains a blocklisted word")
    done < .sync-blocklist
  fi
done
if [ ${#hits[@]} -gt 0 ]; then
  msg="Skill NOT synced to GitHub: possible personal data in $(printf '%s; ' "${hits[@]}" | sort -u | tr -d '\n')Move it to my-setup.md (never published) or remove it."
  say "$msg"; hookmsg "$msg"; exit 0
fi

# 2. Sanity checks
py="$(command -v python3 || command -v python || true)"
if [ -n "$py" ]; then
  for j in .claude-plugin/plugin.json .claude-plugin/marketplace.json hooks/hooks.json; do
    [ -f "$j" ] || continue
    "$py" -c 'import json,sys; json.load(open(sys.argv[1], encoding="utf-8"))' "$j" 2>/dev/null \
      || { msg="Skill NOT synced: $j is not valid JSON."; say "$msg"; hookmsg "$msg"; exit 0; }
  done
  scripts=$(find skills -name '*.py' 2>/dev/null)
  if [ -n "$scripts" ] && ! "$py" -c 'import sys, ast; [ast.parse(open(p, encoding="utf-8").read(), p) for p in sys.argv[1:]]' $scripts 2>/dev/null; then
    msg="Skill NOT synced: a Python script has a syntax error."; say "$msg"; hookmsg "$msg"; exit 0
  fi
fi

if [ $dry -eq 1 ]; then
  msg="Dry run: would publish ${#changed[@]} changed file(s): ${changed[*]}"; say "$msg"; echo "$msg"; exit 0
fi

# 3. Raise the patch version
version=""
for j in .claude-plugin/plugin.json .claude-plugin/marketplace.json; do
  [ -f "$j" ] || continue
  cur="$(grep -oE '"version"[[:space:]]*:[[:space:]]*"[0-9]+\.[0-9]+\.[0-9]+"' "$j" | head -1 | grep -oE '[0-9]+\.[0-9]+\.[0-9]+')"
  [ -z "$cur" ] && continue
  if [ -z "$version" ]; then version="${cur%.*}.$(( ${cur##*.} + 1 ))"; fi
  sed -E -i.bak "s/\"version\"([[:space:]]*):([[:space:]]*)\"[0-9]+\.[0-9]+\.[0-9]+\"/\"version\"\1:\2\"$version\"/" "$j" && rm -f "$j.bak"
done

# 4. Commit, pull, push
names="$(printf '%s\n' "${changed[@]}" | grep -v '^\.claude-plugin' | xargs -n1 basename 2>/dev/null | sort -u)"
count=$(printf '%s\n' "$names" | grep -c .)
shown="$(printf '%s\n' "$names" | head -4 | paste -sd, - | sed 's/,/, /g')"
[ "$count" -gt 4 ] && shown="$shown and $((count - 4)) more"
subject="Update $shown"; [ -n "$version" ] && subject="$subject (v$version)"
git add -A && git commit -q -m "$subject" -m "Published automatically by tools/sync-to-github.sh." \
  || { msg="Skill sync failed: git commit failed."; say "$msg"; hookmsg "$msg"; exit 0; }
if ! out="$(git pull -q --rebase --autostash 2>&1)"; then
  git rebase --abort >/dev/null 2>&1
  msg="Skill committed locally but NOT pushed: pulling from GitHub failed ($out). Resolve it in $repo."
  say "$msg"; hookmsg "$msg"; exit 0
fi
if ! out="$(git push -q 2>&1)"; then
  msg="Skill committed locally but NOT pushed: $out"; say "$msg"; hookmsg "$msg"; exit 0
fi
msg="Skill published to GitHub: $subject"; say "$msg"; hookmsg "$msg"
