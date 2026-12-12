#!/bin/zsh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
MARKETPLACE_DIR="$REPO_ROOT/marketplace"
SKILLS_SOURCE_DIRS=("$REPO_ROOT/skills" "$REPO_ROOT/skills-macos")
CODEX_HOME_DIR="${CODEX_HOME:-$HOME/.codex}"
CODEX_SKILLS_DIR="$CODEX_HOME_DIR/skills"
SUBAGENT_INSTALLER="$REPO_ROOT/skills/codex-subagent-team/scripts/install-agents.sh"
PLUGINS=(build-web-apps test-android-apps zotero hyperframes token-usage-inspector)

if [[ -n "${PLUGIN_MANAGER_CODEX_BIN:-}" ]]; then
  CODEX_CLI="$PLUGIN_MANAGER_CODEX_BIN"
elif command -v codex >/dev/null 2>&1; then
  CODEX_CLI="$(command -v codex)"
elif [[ -x "/Applications/ChatGPT.app/Contents/Resources/codex" ]]; then
  CODEX_CLI="/Applications/ChatGPT.app/Contents/Resources/codex"
else
  echo "Codex CLI not found. Install Codex or set PLUGIN_MANAGER_CODEX_BIN." >&2
  exit 1
fi

if [[ ! -x "$CODEX_CLI" ]]; then
  echo "Codex CLI is not executable: $CODEX_CLI" >&2
  exit 1
fi

mkdir -p "$CODEX_SKILLS_DIR"
installed_skill_count=0
for skills_source_dir in "${SKILLS_SOURCE_DIRS[@]}"; do
  [[ -d "$skills_source_dir" ]] || continue
  for skill_dir in "$skills_source_dir"/*; do
    [[ -d "$skill_dir" && -f "$skill_dir/SKILL.md" ]] || continue
    skill_name="$(basename "$skill_dir")"
    target_dir="$CODEX_SKILLS_DIR/$skill_name"
    if [[ ! -e "$target_dir" && ! -L "$target_dir" && ( "$skill_name" == "personal-frontend-builder" || "$skill_name" == "code-promo-video" ) ]]; then
      ln -s "$skill_dir" "$target_dir"
      echo "Linked shared Skill: $skill_name"
      (( installed_skill_count += 1 ))
      continue
    fi
    if [[ -L "$target_dir" ]]; then
      if [[ "$(cd -P "$target_dir" && pwd)" != "$(cd -P "$skill_dir" && pwd)" ]]; then
        echo "Skill link points elsewhere: $target_dir" >&2
        exit 1
      fi
      echo "Shared Skill already linked: $skill_name"
      (( installed_skill_count += 1 ))
      continue
    fi
    mkdir -p "$target_dir"
    if [[ "$skill_name" == "ima-skill" ]]; then
      for module in notes knowledge-base; do
        old="$target_dir/$module/SKILL.md"
        if [[ -f "$old" && ! -L "$old" && ! -L "$target_dir/$module" ]] && head -n 1 "$old" | grep -Eq '^# (Notes|Knowledge Base) '; then
          mv -n "$old" "$target_dir/$module/guide.previous.md"
        fi
      done
    fi
    cp -R "$skill_dir"/. "$target_dir"/
    echo "Installed Skill: $skill_name"
    (( installed_skill_count += 1 ))
  done
done

if [[ ! -x "$SUBAGENT_INSTALLER" ]]; then
  echo "Subagent installer is missing or not executable: $SUBAGENT_INSTALLER" >&2
  exit 1
fi
"$SUBAGENT_INSTALLER"

"$CODEX_CLI" plugin marketplace add "$MARKETPLACE_DIR" --json
for plugin in "${PLUGINS[@]}"; do
  "$CODEX_CLI" plugin add "$plugin@plugin-management" --json
done

echo "Installed $installed_skill_count Skills, 4 managed Subagents, and ${#PLUGINS[@]} plugins from $REPO_ROOT"
