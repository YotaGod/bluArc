# Installation & Platform Integration Guide

This guide provides instructions for installing and integrating **bluarc** across different operating systems (Linux, macOS, Windows) and agent environments (Google Antigravity, Anthropic Claude Code, OpenAI Codex).

---

## 1. Installation Scopes: Project vs. Global

bluarc supports two deployment scopes depending on your team's workflow:

| Scope | Location | Use Case |
| :--- | :--- | :--- |
| **Project Scope** *(Recommended)* | In the repository: `skills/bluarc/` and `blu-result/bluarc/codebase-map.md` | Team repositories where multiple developers and AI agents collaborate on the same shared architecture map. Checked into Git or gitignored as preferred. |
| **Global Scope** | User home config directory: `~/.gemini/antigravity/skills/` or `~/.claude/skills/` | Personal machine setup where you want bluarc active across all local repositories automatically without adding files to git. |

---

## 2. Automated Installation

### A. Linux & macOS (Bash)

The shell installer automatically detects installed AI agents and places skill files in the appropriate directories.

```bash
# Install to current repository (Project Scope)
curl -fsSL https://raw.githubusercontent.com/YotaGod/bluArc/main/install.sh | bash

# Install globally for all repositories
curl -fsSL https://raw.githubusercontent.com/YotaGod/bluArc/main/install.sh | bash -s -- --scope global

# Target a specific agent platform
curl -fsSL https://raw.githubusercontent.com/YotaGod/bluArc/main/install.sh | bash -s -- --agent antigravity --scope global
```

### B. Windows (PowerShell)

```powershell
# Install globally + project auto-detect (default)
iwr -useb https://raw.githubusercontent.com/YotaGod/bluArc/main/install.ps1 | iex

# Install globally for all repositories
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/YotaGod/bluArc/main/install.ps1))) -Scope global

# Target all supported AI IDEs at once (Cursor, Windsurf, Copilot, Cline, Claude, Codex, Gemini)
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/YotaGod/bluArc/main/install.ps1))) -Agent universal
```

### Installer CLI Flags

| Flag (Bash) | Parameter (PowerShell) | Description | Default |
| :--- | :--- | :--- | :--- |
| `--scope <all\|project\|global>` | `-Scope <all\|project\|global>` | Target installation scope | `all` |
| `--agent <all\|universal\|antigravity\|claude\|codex\|cursor\|windsurf\|copilot\|cline\|gemini>` | `-Agent <all\|universal\|...>` | Target agent/IDE (`universal` writes rules for all IDEs) | `all` (auto-detected) |
| `--dry-run` | `-DryRun` | Simulates install without writing files | `false` |
| `--upgrade` | `-Upgrade` | Overwrites existing bluarc skill files with latest version | `false` |

---

## 3. Platform-Specific Agent Configuration

### A. Google Antigravity

Antigravity natively discovers Agent Skills conforming to the Agent Skills Open Standard.

- **Project Scope**:
  Place the skill inside your workspace:
  ```
  my-project/
  └── skills/
      └── bluarc/
          ├── SKILL.md
          └── references/
  ```
- **Global Scope**:
  Place the skill inside your global Antigravity config:
  ```
  ~/.gemini/antigravity/skills/bluarc/    # Linux / macOS
  %USERPROFILE%\.gemini\antigravity\skills\bluarc\   # Windows
  ```
- **Agent Rule Integration**:
  To ensure Antigravity always reads the blueprint before coding tasks, add this snippet to your `.gemini/antigravity/rules.md` or workspace rules:
  ```markdown
  Before performing any architectural modifications, reading or editing code,
  always inspect `blu-result/bluarc/codebase-map.md` (or legacy `.agents/codebase-map.md`). After completing tasks with architectural
  impact, run the bluarc update protocol.
  ```

### B. Anthropic Claude Code

Claude Code reads instructions from `CLAUDE.md` and discovers custom tools and skills from `~/.claude/skills/`.

- **Project Scope**:
  Add the following directive to your project's `CLAUDE.md`:
  ```markdown
  ## Architecture & Codebase Memory (bluarc)
  This project uses bluarc to maintain an architectural map in `blu-result/bluarc/codebase-map.md`.
  - Always read `blu-result/bluarc/codebase-map.md` (or `.agents/codebase-map.md`) before refactoring or adding features.
  - Follow instructions in `skills/bluarc/SKILL.md` when executing `initialize`, `update`, or `validate`.
  ```
- **Global Scope**:
  Copy the `skills/bluarc` folder into `~/.claude/skills/bluarc`.

### C. OpenAI Codex & Generic Agents

Generic agents look for instruction files such as `AGENTS.md` in the workspace root.

- Add the following directive to your `AGENTS.md`:
  ```markdown
  # Codebase Memory System
  Refer to `blu-result/bluarc/codebase-map.md` (or `.agents/codebase-map.md`) for project architecture, conventions, and module boundaries.
  Consult `skills/bluarc/SKILL.md` for update and validation rules.
  ```

### D. Cursor, Windsurf, GitHub Copilot, Cline & Zero-CLI Web Builders

- **Cursor**: Installed to `.cursor/rules/bluarc.mdc` (`alwaysApply: true`).
- **Windsurf**: Installed to `.windsurfrules`.
- **GitHub Copilot**: Installed to `.github/copilot-instructions.md`.
- **Cline / Roo Code**: Installed to `.clinerules`.
- **Gemini CLI**: Installed to `GEMINI.md`.
- **MCP Server (Optional)**: Configure `bluarc mcp --path .` as a stdio MCP command in any MCP-compatible IDE to expose `bluarc_status`, `bluarc_init`, `bluarc_validate`, `bluarc_drift`, `bluarc_analyze`, `bluarc_dependencies`, and `bluarc_visualize`.
- **Zero-CLI / Web Builders (Lovable, Bolt.new, v0, Replit)**: Copy-paste the instruction block from `skills/bluarc/references/zero-cli-prompt.md` — no Python or terminal required.

---

## 4. Verifying the Installation

To verify that bluarc is recognized by your AI coding agent:
1. Open an agent session in your workspace.
2. Send the prompt:
   > *"Run bluarc status"*
3. The agent should respond by inspecting `blu-result/bluarc/codebase-map.md` (or `.agents/codebase-map.md`) or indicating that the blueprint is ready to be initialized via `bluarc initialize`.
