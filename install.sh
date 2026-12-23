#!/usr/bin/env bash
# ==============================================================================
# bluarc v2.0 - Universal Cross-Platform Installer (Linux & macOS)
# Installs persistent architectural memory skill, CLI, MCP server & agent rules.
# ==============================================================================

set -euo pipefail

if [ -t 1 ]; then
    COLOR_RESET="\033[0m"
    COLOR_BOLD="\033[1m"
    COLOR_GREEN="\033[32m"
    COLOR_BLUE="\033[34m"
    COLOR_YELLOW="\033[33m"
    COLOR_RED="\033[31m"
    COLOR_CYAN="\033[36m"
else
    COLOR_RESET=""
    COLOR_BOLD=""
    COLOR_GREEN=""
    COLOR_BLUE=""
    COLOR_YELLOW=""
    COLOR_RED=""
    COLOR_CYAN=""
fi

log_info() {
    printf "${COLOR_BLUE} [INFO] ${COLOR_RESET}%s\n" "$1"
}

log_success() {
    printf "${COLOR_GREEN} [OK]   ${COLOR_RESET}%s\n" "$1"
}

log_warning() {
    printf "${COLOR_YELLOW} [WARN] ${COLOR_RESET}%s\n" "$1"
}

log_error() {
    printf "${COLOR_RED} [ERR]  ${COLOR_RESET}%s\n" "$1" >&2
}

log_dryrun() {
    printf "${COLOR_CYAN} [DRY]  ${COLOR_RESET}%s\n" "$1"
}

SCOPE="all"
AGENT="all"
CUSTOM_TARGET_DIR=""
DRY_RUN=false
UPGRADE=false
REPO_RAW_BASE="https://raw.githubusercontent.com/YotaGod/bluArc/main"

SKILL_REL_DIR="skills/bluarc"
SKILL_FILES=(
    "SKILL.md"
    "references/blueprint-template.md"
    "references/sub-blueprint-template.md"
    "references/mapping-rules.md"
    "references/update-rules.md"
    "references/validation-rules.md"
    "references/zero-cli-prompt.md"
)

CLI_FILES=(
    "scripts/bluarc"
    "scripts/bluarc.cmd"
    "scripts/bluarc.ps1"
    "scripts/bluarc.py"
    "scripts/bluarc_paths.py"
    "scripts/validate-blueprint.py"
    "scripts/scanner.py"
    "scripts/watcher.py"
    "scripts/graph_export.py"
    "scripts/visualizer.py"
    "scripts/mcp_server.py"
)

show_help() {
    cat << EOF
${COLOR_BOLD}bluarc v2.0 Installer${COLOR_RESET} - AI Codebase Memory System

${COLOR_BOLD}USAGE:${COLOR_RESET}
    curl -fsSL ${REPO_RAW_BASE}/install.sh | bash
    ./install.sh [OPTIONS]

${COLOR_BOLD}OPTIONS:${COLOR_RESET}
    --scope <all|global|project>  Installation scope (default: all)
    --agent <all|universal|codex|claude|antigravity|cursor|windsurf|copilot|cline|gemini>
    --target-dir <path>           Specify custom target directory
    --dry-run                     Preview actions without modifying disk
    --upgrade                     Safely overwrite existing files
    --uninstall                   Remove installed bluarc skill & instructions
    -h, --help                    Show this help message and exit
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        --scope)
            SCOPE="$2"
            shift 2
            ;;
        --agent)
            AGENT="$2"
            shift 2
            ;;
        --target-dir)
            CUSTOM_TARGET_DIR="$2"
            shift 2
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --upgrade)
            UPGRADE=true
            shift
            ;;
        --uninstall)
            UNINSTALL=true
            shift
            ;;
        -h|--help)
            show_help
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            show_help
            exit 1
            ;;
    esac
done

printf "\n${COLOR_CYAN}==========================================================${COLOR_RESET}\n"
printf "${COLOR_CYAN}          bluarc v2.0 - AI Codebase Memory System         ${COLOR_RESET}\n"
printf "${COLOR_CYAN}==========================================================${COLOR_RESET}\n\n"

# Source detection
SCRIPT_DIR=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

LOCAL_SOURCE_DIR=""
if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/${SKILL_REL_DIR}/SKILL.md" ]; then
    LOCAL_SOURCE_DIR="$SCRIPT_DIR"
elif [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/../${SKILL_REL_DIR}/SKILL.md" ]; then
    LOCAL_SOURCE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
elif [ -f "./${SKILL_REL_DIR}/SKILL.md" ]; then
    LOCAL_SOURCE_DIR="$(pwd)"
fi

if [ -n "$LOCAL_SOURCE_DIR" ]; then
    log_info "Source: Local repository (${LOCAL_SOURCE_DIR})"
else
    log_info "Source: Remote repository (${REPO_RAW_BASE})"
fi

fetch_or_copy_file() {
    local rel_file="$1"
    local dest_file="$2"
    local dest_dir
    dest_dir="$(dirname "$dest_file")"

    if [ "$DRY_RUN" = true ]; then
        log_dryrun "Write $dest_file"
        return 0
    fi

    mkdir -p "$dest_dir"

    if [ -n "$LOCAL_SOURCE_DIR" ] && [ -f "${LOCAL_SOURCE_DIR}/${rel_file}" ]; then
        local src_file="${LOCAL_SOURCE_DIR}/${rel_file}"
        if [ "$src_file" != "$dest_file" ]; then
            cp "$src_file" "$dest_file"
        fi
    else
        local remote_url="${REPO_RAW_BASE}/${rel_file}"
        if command -v curl >/dev/null 2>&1; then
            curl -fsSL "$remote_url" -o "$dest_file"
        elif command -v wget >/dev/null 2>&1; then
            wget -q "$remote_url" -O "$dest_file"
        else
            log_error "Neither curl nor wget is available to fetch remote files."
            exit 1
        fi
    fi
}

# 1. Install CLI (only for global/all scope)
HOME_DIR="${HOME:-~}"
CLI_BIN_DIR="${HOME_DIR}/.bluarc/bin"
if [ "${UNINSTALL:-false}" != true ] && [ "$SCOPE" != "project" ] && [ -z "$CUSTOM_TARGET_DIR" ]; then
    log_info "Installing bluarc CLI to: ${CLI_BIN_DIR}"
    if [ "$DRY_RUN" != true ]; then
        mkdir -p "$CLI_BIN_DIR"
    fi

    for cli_file in "${CLI_FILES[@]}"; do
        base_name="$(basename "$cli_file")"
        dest_path="${CLI_BIN_DIR}/${base_name}"
        fetch_or_copy_file "$cli_file" "$dest_path"
        if [ "$DRY_RUN" != true ]; then
            chmod +x "$dest_path" 2>/dev/null || true
        fi
    done
    log_success "CLI tools installed to ${CLI_BIN_DIR}"

    # Add CLI_BIN_DIR to PATH in shell profile if missing
    add_to_path() {
        local profile_file="$1"
        local export_line="export PATH=\"\$HOME/.bluarc/bin:\$PATH\""
        if [ "$DRY_RUN" != true ] && [ -f "$profile_file" ]; then
            if ! grep -qF ".bluarc/bin" "$profile_file"; then
                printf "\n# bluarc CLI\n%s\n" "$export_line" >> "$profile_file"
                log_success "Added bluarc to PATH in $profile_file"
            fi
        fi
    }
    add_to_path "${HOME_DIR}/.bashrc"
    add_to_path "${HOME_DIR}/.zshrc"
fi

# 2. Install Skills
INSTALL_DIRS=()
if [ -n "$CUSTOM_TARGET_DIR" ]; then
    INSTALL_DIRS+=("$CUSTOM_TARGET_DIR")
else
    if [ "$SCOPE" = "all" ] || [ "$SCOPE" = "global" ]; then
        case "$AGENT" in
            all|universal)
                INSTALL_DIRS+=(
                    "$HOME_DIR/.agents/skills/bluarc"
                    "$HOME_DIR/.claude/skills/bluarc"
                    "$HOME_DIR/.gemini/antigravity/skills/bluarc"
                )
                if [ -d "$HOME_DIR/.cursor" ]; then
                    INSTALL_DIRS+=("$HOME_DIR/.cursor/skills/bluarc")
                fi
                ;;
            codex)
                INSTALL_DIRS+=("$HOME_DIR/.agents/skills/bluarc")
                ;;
            claude)
                INSTALL_DIRS+=("$HOME_DIR/.claude/skills/bluarc")
                ;;
            antigravity|gemini)
                INSTALL_DIRS+=("$HOME_DIR/.gemini/antigravity/skills/bluarc")
                ;;
            cursor)
                INSTALL_DIRS+=("$HOME_DIR/.cursor/skills/bluarc")
                ;;
        esac
    fi
    if [ "$SCOPE" = "all" ] || [ "$SCOPE" = "project" ]; then
        if [ -d "./.git" ] || [ -f "./package.json" ] || [ -f "./pyproject.toml" ] || [ -f "./Cargo.toml" ] || [ -f "./go.mod" ] || [ -f "./pubspec.yaml" ] || [ "$SCOPE" = "project" ]; then
            INSTALL_DIRS+=("./skills/bluarc")
        fi
    fi
fi

# 2b. Uninstall if requested
if [ "${UNINSTALL:-false}" = true ]; then
    for target_dir in "${INSTALL_DIRS[@]}"; do
        if [ -d "$target_dir" ]; then
            if [ "$DRY_RUN" = true ]; then
                log_info "[DRY-RUN] Would remove skill directory: $target_dir"
            else
                rm -rf "$target_dir"
                log_success "Removed skill directory: $target_dir"
            fi
        fi
    done
    if [ "$SCOPE" != "project" ] && [ -z "$CUSTOM_TARGET_DIR" ] && [ -d "$CLI_BIN_DIR" ]; then
        if [ "$DRY_RUN" = true ]; then
            log_info "[DRY-RUN] Would remove CLI bin directory: $CLI_BIN_DIR"
        else
            rm -rf "$CLI_BIN_DIR"
            log_success "Removed CLI bin directory: $CLI_BIN_DIR"
        fi
    fi
    if [ "$SCOPE" = "project" ] || [ "$SCOPE" = "all" ]; then
        for instr in "AGENTS.md" "CLAUDE.md" "GEMINI.md" ".cursor/rules/bluarc.mdc" ".windsurfrules" ".clinerules" ".github/copilot-instructions.md"; do
            if [ -f "$instr" ] && grep -qF "<!-- bluarc:start -->" "$instr"; then
                if [ "$DRY_RUN" = true ]; then
                    log_info "[DRY-RUN] Would remove bluarc block from $instr"
                else
                    python3 -c "import pathlib, re; p=pathlib.Path('$instr'); t=p.read_text(encoding='utf-8'); t=re.sub(r'\r?\n?<!-- bluarc:start -->.*?<!-- bluarc:end -->\r?\n?', '\n', t, flags=re.S).strip(); p.unlink() if not t else p.write_text(t+'\n', encoding='utf-8')" 2>/dev/null || (sed -i.bak '/<!-- bluarc:start -->/,/<!-- bluarc:end -->/d' "$instr" && rm -f "${instr}.bak")
                    log_success "Removed bluarc instructions from $instr"
                fi
            fi
        done
    fi
    log_success "bluarc uninstall completed."
    exit 0
fi

for target_dir in "${INSTALL_DIRS[@]}"; do
    log_info "Installing bluarc skill to: ${target_dir}"
    for skill_file in "${SKILL_FILES[@]}"; do
        rel_path="${SKILL_REL_DIR}/${skill_file}"
        dest_path="${target_dir}/${skill_file}"
        fetch_or_copy_file "$rel_path" "$dest_path"
    done
    log_success "Installed skill files to ${target_dir}"
done

# 3. Bootstrap instructions
BOOTSTRAP_MARKER_START="<!-- bluarc:start -->"
BOOTSTRAP_MARKER_END="<!-- bluarc:end -->"
BOOTSTRAP_CONTENT="${BOOTSTRAP_MARKER_START}
## Codebase Architecture & Memory (bluarc v2.0.0)
This project uses **bluarc** to maintain persistent architectural memory using a 4-level hierarchical blueprint system.

### Mandatory Loading Protocol
1. **ALWAYS read \`blu-result/bluarc/codebase-map.md\` first** (Level 1 - Global Architecture; fallback: \`.agents/codebase-map.md\`).
2. **Identify the domain** touched by the current task from the Sub-Blueprints Index.
3. **Load ONLY \`blu-result/bluarc/sub-blueprints/<domain>.md\`** (Level 2) for the relevant domain. Never load all domains.
4. **Load \`blu-result/bluarc/sub-blueprints/<domain>/<module>.md\`** (Level 3) ONLY if making interface/contract-level changes.
5. **Level 4 detail** is loaded ONLY on explicit user request for implementation details.

### Operational Rules
- Respect registered layer boundaries, export contracts, and dependency flows across any language or framework.
- Record cross-service dependencies with Confidence labels: Confirmed | Inferred | Unverified.
- Flag circular dependencies as [CIRCULAR DEPENDENCY - REVIEW REQUIRED].
- Never auto-apply destructive blueprint changes from drift detection reports.

### CLI & MCP Tools Available (Optional; Zero-CLI file mode also supported)
- \`bluarc status\` - Architecture health summary and mode detection.
- \`bluarc validate --check-drift\` - Drift detection across all modules.
- \`bluarc analyze <module>\` - Hierarchical context for a specific module.
- \`bluarc dependencies [--module <name>]\` - Full dependency map.
- \`bluarc visualize [--format svg|dot|mermaid]\` - Generate architecture diagram.
- \`bluarc mcp\` - Stdio MCP server for AI IDEs.
- For complete protocols, consult \`skills/bluarc/SKILL.md\`.
${BOOTSTRAP_MARKER_END}"

apply_bootstrap() {
    local target_file="$1"
    local prefix="${2:-}"
    if [ "$DRY_RUN" = true ]; then
        log_dryrun "Bootstrap instructions in $target_file"
        return 0
    fi
    mkdir -p "$(dirname "$target_file")"
    if [ ! -f "$target_file" ]; then
        printf "%s%s\n" "$prefix" "$BOOTSTRAP_CONTENT" > "$target_file"
        log_success "Created and bootstrapped $target_file"
        return 0
    fi
    if grep -qF "$BOOTSTRAP_MARKER_START" "$target_file"; then
        local tmp_file
        tmp_file="$(mktemp)"
        awk -v start="$BOOTSTRAP_MARKER_START" -v end="$BOOTSTRAP_MARKER_END" -v content="$BOOTSTRAP_CONTENT" '
            $0 ~ start { in_block=1; print content; next }
            $0 ~ end { in_block=0; next }
            !in_block { print $0 }
        ' "$target_file" > "$tmp_file"
        mv "$tmp_file" "$target_file"
        log_success "Updated bluarc instructions in $target_file"
    else
        printf "\n\n%s\n" "$BOOTSTRAP_CONTENT" >> "$target_file"
        log_success "Added bluarc instructions to $target_file"
    fi
}

CURSOR_PREFIX="---
description: bluarc persistent codebase architecture memory and hierarchy rules
globs:
alwaysApply: true
---

"

IN_PROJECT=false
if [ "$SCOPE" = "project" ] || { [ "$SCOPE" = "all" ] && { [ -d "./.git" ] || [ -f "./package.json" ] || [ -f "./pyproject.toml" ] || [ -f "./Cargo.toml" ] || [ -f "./go.mod" ] || [ -f "./pubspec.yaml" ]; }; }; then
    IN_PROJECT=true
fi

if [ "$IN_PROJECT" = true ]; then
    case "$AGENT" in
        all)
            apply_bootstrap "AGENTS.md"
            apply_bootstrap "CLAUDE.md"
            [ -f "GEMINI.md" ] && apply_bootstrap "GEMINI.md"
            { [ -d ".cursor" ] || [ -f ".cursorrules" ]; } && apply_bootstrap ".cursor/rules/bluarc.mdc" "$CURSOR_PREFIX"
            { [ -f ".windsurfrules" ] || [ -d ".windsurf" ]; } && apply_bootstrap ".windsurfrules"
            { [ -f ".clinerules" ] || [ -f ".roomodes" ]; } && apply_bootstrap ".clinerules"
            [ -d ".github" ] && apply_bootstrap ".github/copilot-instructions.md"
            ;;
        universal)
            apply_bootstrap "AGENTS.md"
            apply_bootstrap "CLAUDE.md"
            apply_bootstrap "GEMINI.md"
            apply_bootstrap ".cursor/rules/bluarc.mdc" "$CURSOR_PREFIX"
            apply_bootstrap ".windsurfrules"
            apply_bootstrap ".clinerules"
            apply_bootstrap ".github/copilot-instructions.md"
            ;;
        codex) apply_bootstrap "AGENTS.md" ;;
        claude) apply_bootstrap "CLAUDE.md" ;;
        gemini|antigravity) apply_bootstrap "GEMINI.md" ;;
        cursor) apply_bootstrap ".cursor/rules/bluarc.mdc" "$CURSOR_PREFIX" ;;
        windsurf) apply_bootstrap ".windsurfrules" ;;
        cline) apply_bootstrap ".clinerules" ;;
        copilot) apply_bootstrap ".github/copilot-instructions.md" ;;
    esac
fi

# 4. Check Python
if command -v python3 >/dev/null 2>&1; then
    log_success "Python detected: $(command -v python3)"
elif command -v python >/dev/null 2>&1; then
    log_success "Python detected: $(command -v python)"
else
    log_warning "Python 3 not detected on PATH. Skill files still work in Zero-CLI AI mode."
fi

printf "\n${COLOR_GREEN}==========================================================${COLOR_RESET}\n"
printf "${COLOR_GREEN}     [SUCCESS] bluarc installation completed!             ${COLOR_RESET}\n"
printf "${COLOR_GREEN}==========================================================${COLOR_RESET}\n\n"
printf "Next Steps:\n"
printf "  1. Restart your terminal (or run: export PATH=\"\$HOME/.bluarc/bin:\$PATH\")\n"
printf "  2. Run: ${COLOR_CYAN}bluarc init && bluarc status${COLOR_RESET}\n"
printf "  3. In ANY AI tool, prompt: ${COLOR_CYAN}\"Initialize bluarc on this codebase\"${COLOR_RESET}\n\n"
