# Zero-CLI & Universal Vibe-Coder Bootstrap Prompts

Use this guide when working in **any AI coding tool without local CLI/Python setup** — including browser-based builders (**Lovable, Bolt.new, v0, Replit Agent, Firebase Studio**) and IDE assistants (**Cursor, Windsurf, Cline, Roo Code, GitHub Copilot, Aider, Zed, Trae, Kiro, ChatGPT, Claude Web**).

> **Zero-CLI Guarantee**: `bluarc` is fundamentally a **file-based Markdown protocol**. Python CLI scripts are optional accelerators; any AI agent that can read and edit project files can run the entire `bluarc` workflow directly from the prompt below.

---

## 1. Universal Custom Instruction (Copy-Paste to Any Tool)

Paste this block into your tool's **Custom Instructions / Project Rules / System Prompt** (`.cursor/rules/bluarc.mdc`, `.windsurfrules`, `.clinerules`, `.github/copilot-instructions.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or Lovable/Bolt/v0 knowledge settings):

```markdown
<!-- bluarc:start -->
## Persistent Architecture Memory (bluarc Zero-CLI Protocol)
Maintain a concise, source-verified architecture blueprint at `blu-result/bluarc/codebase-map.md` (if `.agents/codebase-map.md` already exists, read/update that instead).

1. **BEFORE CODING**: Read `blu-result/bluarc/codebase-map.md` first (Level 1). If distributed sub-blueprints exist under `blu-result/bluarc/sub-blueprints/`, load ONLY the domain file relevant to the user's request — never load all domains at once.
2. **IF MISSING ON EXISTING PROJECT**: Scan manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `pubspec.yaml`, `composer.json`, etc.) and entry points, then create `blu-result/bluarc/codebase-map.md` with: Project Overview, Entry Points, Directory Structure, Architecture Style, Module Registry (`| Module | Path | Responsibility | Dependencies | Status |` using `[Verified]` or `[Inferred]`), Dependency Graph (Mermaid or table), Data Flows, API/DB Mapping, Conventions, and Mapping Health.
3. **LANGUAGE-AGNOSTIC**: Map whatever stack the project uses (Web, Mobile/Flutter/Swift/Kotlin, Rust, Go, Python, PHP, C#/.NET, Godot/Unity, Serverless/Edge, SQL/IaC). Never hardcode web-only assumptions.
4. **DURING CODING**: Respect registered module boundaries, contracts, and conventions. Never guess dependencies — cite source evidence (`Confirmed`, `Inferred`, `Unverified`). Never commit secrets.
5. **AFTER ARCHITECTURAL CHANGES**: When adding/removing/renaming modules, routes, DB tables, or dependencies, update `blu-result/bluarc/codebase-map.md` (and refresh Mapping Health) before replying.
<!-- bluarc:end -->
```

---

## 2. Quick Vibe-Coder Chat Prompts (No Installation Needed)

### Initialize on an existing ("half-built") project
> *"Read the codebase structure and manifests, then create `blu-result/bluarc/codebase-map.md` following the bluarc format (Overview, Entry Points, Module Registry with `[Verified]`/`[Inferred]`, Dependency Graph, Data Flows, DB/API Mapping, and Mapping Health)."*

### Start a new feature without breaking existing code
> *"Read `blu-result/bluarc/codebase-map.md` first so you understand our architecture and dependencies. Then implement `<feature>`, and update `blu-result/bluarc/codebase-map.md` afterward if any modules, routes, or schemas changed."*

### Audit drift after rapid vibe coding
> *"Compare our actual source files against `blu-result/bluarc/codebase-map.md`. Report any new, moved, or changed modules as Drift, and update the blueprint only after verifying the code on disk."*
