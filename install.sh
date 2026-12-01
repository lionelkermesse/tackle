#!/usr/bin/env bash
# tackle installer: detects AI coding agents, lets you pick, installs the tackle skills for each.
# Claude Code gets the plugin (/tackle:spec …); other agents get pointer skills (tackle-spec …)
# that read the real files from TACKLE_HOME, so editing those updates every agent at once.
set -euo pipefail

HOME_DIR="$(cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SKILLS=(tickets spec rework impl review analyse secaudit)
MARK=".tackle-shim"

# id|label|detect|global skills dir|soft   (dirs from the vercel-labs/skills agent table)
# detect: cmd:a,b = any command on PATH; dir:path = folder exists. soft=1: never pre-selected.
PROVIDERS=(
  "claude|Claude Code|cmd:claude|$HOME/.claude/skills|0"
  "codex|Codex CLI|cmd:codex|$HOME/.agents/skills|0"
  "gemini|Gemini CLI|cmd:gemini|$HOME/.gemini/skills|0"
  "antigravity|Google Antigravity|cmd:agy,antigravity;dir:$HOME/.gemini/antigravity|$HOME/.gemini/config/skills|1"
  "cursor|Cursor|cmd:cursor,cursor-agent|$HOME/.cursor/skills|0"
  "opencode|opencode|cmd:opencode|$HOME/.config/opencode/skills|0"
  "copilot|GitHub Copilot CLI|cmd:copilot;dir:$HOME/.copilot|$HOME/.copilot/skills|1"
  "windsurf|Windsurf|cmd:windsurf|$HOME/.codeium/windsurf/skills|0"
  "qwen|Qwen Code|cmd:qwen|$HOME/.qwen/skills|0"
  "kiro|Kiro CLI|cmd:kiro-cli,kiro|$HOME/.kiro/skills|0"
  "amp|Sourcegraph Amp|cmd:amp|$HOME/.config/agents/skills|0"
  "goose|Block Goose|cmd:goose|$HOME/.config/goose/skills|0"
  "droid|Factory Droid|cmd:droid|$HOME/.factory/skills|0"
  "crush|Crush|cmd:crush|$HOME/.config/crush/skills|0"
  "devin|Devin (terminal)|cmd:devin|$HOME/.config/devin/skills|0"
  "vibe|Mistral Vibe|cmd:vibe|$HOME/.vibe/skills|0"
  "roo|Roo Code|dir:$HOME/.roo|$HOME/.roo/skills|1"
  "junie|JetBrains Junie|dir:$HOME/.junie|$HOME/.junie/skills|1"
  "universal|Other agents reading ~/.agents/skills (Cline, Warp, Zed, Pi, …)|none|$HOME/.agents/skills|1"
)

DRY=0 YES=0 ALL=0 UNINSTALL=0 LIST=0 ONLY=""
usage() {
  cat <<EOF
Usage: install.sh [--only id,id] [--all] [-y] [--dry-run] [--list] [--uninstall]
  (no flag)   detect agents, show a list, let you choose
  --only      install for these agent ids only (see --list)
  --all       every agent in the list, detected or not
  -y, --yes   no prompt: install for the detected agents
  --dry-run   print what would happen, change nothing
  --list      list supported agents and what was detected
  --uninstall remove tackle from the selected agents
Tackle home (the real files): $HOME_DIR
EOF
}
while [ $# -gt 0 ]; do
  case "$1" in
    --only) ONLY="${2:-}"; shift ;;
    --only=*) ONLY="${1#*=}" ;;
    --all) ALL=1 ;;
    -y|--yes) YES=1 ;;
    --dry-run) DRY=1 ;;
    --list) LIST=1 ;;
    --uninstall) UNINSTALL=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1"; usage; exit 2 ;;
  esac
  shift
done

run() { if [ "$DRY" = 1 ]; then echo "  [dry-run] $*"; else "$@"; fi; }
field() { echo "$1" | cut -d'|' -f"$2"; }

detected() {
  local spec="$1" part kind val c
  [ "$spec" = none ] && return 1
  IFS=';' read -ra parts <<<"$spec"
  for part in "${parts[@]}"; do
    kind="${part%%:*}"; val="${part#*:}"
    if [ "$kind" = cmd ]; then
      IFS=',' read -ra cmds <<<"$val"
      for c in "${cmds[@]}"; do command -v "$c" >/dev/null 2>&1 && return 0; done
    elif [ "$kind" = dir ] && [ -d "$val" ]; then return 0; fi
  done
  return 1
}

# sanity: the folder this script lives in must be the tackle plugin
for s in "${SKILLS[@]}"; do
  [ -f "$HOME_DIR/skills/$s/SKILL.md" ] || { echo "Missing $HOME_DIR/skills/$s/SKILL.md — run install.sh from the tackle folder."; exit 1; }
done
[ -f "$HOME_DIR/.claude-plugin/plugin.json" ] || { echo "Missing .claude-plugin/plugin.json in $HOME_DIR"; exit 1; }

# warn if the real files sit inside an agent's skills dir (agents could load them twice)
for p in "${PROVIDERS[@]}"; do
  d="$(field "$p" 4)"
  case "$HOME_DIR/" in "$d"/*) echo "⚠️  Tackle home is inside $d — agents scanning that folder may see the skills twice. Recommended home: ~/.local/share/tackle"; break ;; esac
done

# build the list
ids=(); labels=(); dets=(); softs=(); dirs=(); detects=()
for p in "${PROVIDERS[@]}"; do
  ids+=("$(field "$p" 1)"); labels+=("$(field "$p" 2)"); detects+=("$(field "$p" 3)")
  dirs+=("$(field "$p" 4)"); softs+=("$(field "$p" 5)")
  if detected "$(field "$p" 3)"; then dets+=(1); else dets+=(0); fi
done
n=${#ids[@]}

print_list() {
  local i mark
  for ((i=0; i<n; i++)); do
    mark=" "; [ "${dets[$i]}" = 1 ] && mark="✓"
    printf "  %2d) [%s] %-12s %-62s → %s\n" $((i+1)) "$mark" "${ids[$i]}" "${labels[$i]}" "${dirs[$i]/#$HOME/\~}"
  done
}

if [ "$LIST" = 1 ]; then echo "Supported agents (✓ = detected):"; print_list; exit 0; fi

# selection
sel=()
if [ -n "$ONLY" ]; then
  IFS=',' read -ra want <<<"$ONLY"
  for w in "${want[@]}"; do
    found=0; for ((i=0; i<n; i++)); do [ "${ids[$i]}" = "$w" ] && { sel+=("$i"); found=1; }; done
    [ $found = 1 ] || { echo "Unknown agent id: $w (see --list)"; exit 2; }
  done
elif [ "$ALL" = 1 ]; then
  for ((i=0; i<n; i++)); do sel+=("$i"); done
else
  default=(); for ((i=0; i<n; i++)); do [ "${dets[$i]}" = 1 ] && [ "${softs[$i]}" = 0 ] && default+=("$i"); done
  if [ "$YES" = 1 ] || [ ! -t 0 ]; then
    [ "$YES" = 1 ] || { echo "Not a terminal: pass -y, --only or --all."; exit 2; }
    sel=("${default[@]}")
  else
    echo "tackle — choose the agents to $([ "$UNINSTALL" = 1 ] && echo uninstall from || echo install for) (✓ = detected on this machine):"
    print_list
    pre=""; for i in "${default[@]}"; do pre+="$((i+1)) "; done
    echo
    echo "Enter = detected (${pre:-none})  ·  numbers e.g. 1 3 5  ·  a = all  ·  q = quit"
    read -r -p "> " ans
    case "$ans" in
      q|Q) echo "Nothing done."; exit 0 ;;
      "") sel=("${default[@]}") ;;
      a|A) for ((i=0; i<n; i++)); do sel+=("$i"); done ;;
      *) for k in $ans; do
           [[ "$k" =~ ^[0-9]+$ ]] && [ "$k" -ge 1 ] && [ "$k" -le "$n" ] || { echo "Invalid choice: $k"; exit 2; }
           sel+=($((k-1)))
         done ;;
    esac
  fi
fi
[ ${#sel[@]} -gt 0 ] || { echo "No agent selected. Nothing done."; exit 0; }

desc_of() { sed -n '2,10{s/^description: //p}' "$HOME_DIR/skills/$1/SKILL.md" | head -1; }

install_claude() {
  local dir="$1" link="$1/tackle"
  run mkdir -p "$dir"
  if [ -L "$link" ]; then
    [ "$(readlink "$link")" = "$HOME_DIR" ] && { echo "  already linked"; return; }
    echo "  ⚠️  $link points to $(readlink "$link") — replacing it with $HOME_DIR"; run rm "$link"
  elif [ -e "$link" ]; then
    echo "  ⛔ $link exists and is not a link — left untouched (move it away and re-run)"; return
  fi
  run ln -s "$HOME_DIR" "$link"
  echo "  plugin linked → commands$(printf ' /tackle:%s' "${SKILLS[@]}")"
}

install_shims() {
  local dir="$1" s d
  run mkdir -p "$dir"
  for s in "${SKILLS[@]}"; do
    d="$dir/tackle-$s"
    if [ -e "$d" ] && [ ! -f "$d/$MARK" ]; then echo "  ⛔ $d exists and is not a tackle pointer — skipped"; continue; fi
    if [ "$DRY" = 1 ]; then echo "  [dry-run] write $d/SKILL.md"; continue; fi
    mkdir -p "$d"
    cat >"$d/SKILL.md" <<EOF
---
name: tackle-$s
description: $(desc_of "$s")
---

# tackle-$s

Pointer installed by the tackle installer. **Read \`$HOME_DIR/skills/$s/SKILL.md\` in full and follow it exactly.** Treat what the user wrote after invoking this skill (ticket ref, MR number, flags) as that file's \`\$ARGUMENTS\`. That file's own directory — what it calls \`<skill-dir>\` or "this skill's directory", and where its helper files and scripts live — is \`$HOME_DIR/skills/$s/\`. Where it names a sibling as \`tackle:<name>\`, that is the \`tackle-<name>\` skill here.
EOF
    echo "$HOME_DIR" >"$d/$MARK"
  done
  echo "  skills:$(printf ' tackle-%s' "${SKILLS[@]}")"
}

uninstall_claude() {
  local link="$1/tackle"
  if [ -L "$link" ] && [ "$(readlink "$link")" = "$HOME_DIR" ]; then run rm "$link"; echo "  plugin link removed"
  else echo "  no tackle link from this home"; fi
}
uninstall_shims() {
  local s d
  for s in "${SKILLS[@]}"; do
    d="$1/tackle-$s"
    [ -f "$d/$MARK" ] && run rm -rf "$d"
  done
  echo "  pointer skills removed"
}

done_dirs=" "
for i in "${sel[@]}"; do
  id="${ids[$i]}"; dir="${dirs[$i]}"
  echo "• ${labels[$i]} ($id) → ${dir/#$HOME/\~}"
  case "$done_dirs" in *" $dir "*) echo "  same folder as an agent above — already handled"; continue ;; esac
  done_dirs+="$dir "
  if [ "$id" = claude ]; then
    if [ "$UNINSTALL" = 1 ]; then uninstall_claude "$dir"; else install_claude "$dir"; fi
  else
    if [ "$UNINSTALL" = 1 ]; then uninstall_shims "$dir"; else install_shims "$dir"; fi
  fi
  if [ "$id" = opencode ] && [ "$UNINSTALL" = 0 ]; then
    td="${TICKET_DIR:-$HOME/Documents/tickets}"; [ -z "${TICKET_DIR:-}" ] && [ -d "$HOME/Documents/clickUp" ] && [ ! -d "$HOME/Documents/tickets" ] && td="$HOME/Documents/clickUp"; td="${td/#$HOME/\~}"
    echo "  ℹ️  opencode asks before reading outside the project. To let it read tackle without asking, add to"
    echo "     ~/.config/opencode/opencode.json → \"permission\": { \"external_directory\": {"
    echo "       \"${HOME_DIR/#$HOME/\~}/**\": \"allow\", \"$td/**\": \"allow\" } }"
    if [ -L "$HOME/.claude/skills/tackle" ]; then
      echo "  ℹ️  opencode also reads ~/.claude/skills, so it lists tackle twice (spec… and tackle-spec…)."
      echo "     To keep only tackle-*: export OPENCODE_DISABLE_CLAUDE_CODE_SKILLS=1 (hides every Claude skill from opencode)."
    fi
  fi
done

echo
if [ "$DRY" = 1 ]; then echo "Dry run — nothing changed."
elif [ "$UNINSTALL" = 1 ]; then echo "Uninstalled. The real files in $HOME_DIR were not touched."
else
  echo "Done. Real files: $HOME_DIR (edit there; every agent picks up changes, no reinstall needed)."
  echo "Restart open agent sessions. In Claude Code: /tackle:spec <REF>. Elsewhere: invoke the tackle-spec skill (e.g. /tackle-spec <REF> or \"use tackle-spec for <REF>\")."
fi
