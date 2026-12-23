---
name: bluarc
description: Maintains a persistent, verified architectural blueprint of a software codebase. Use when analyzing, creating, modifying, debugging, refactoring, or documenting a project. Reads the existing blueprint before code-related work and updates it after architectural changes.
license: MIT
metadata:
  version: "2.0.0"
  author: "bluarc"
---

# bluarc (Blu Architecture): AI Codebase Memory & Architecture Tracking System

`bluarc` acts as the persistent cognitive map and architectural memory for AI coding agents operating across multiple sessions. It maintains `blu-result/bluarc/codebase-map.md`, an accurate, token-efficient, and verified blueprint of the repository (while also supporting reading legacy `.agents/codebase-map.md` for backward compatibility).

---

## 1. Core Principles

1. **Read Before Coding**
   Before touching any code, the agent MUST read `blu-result/bluarc/codebase-map.md` (falling back to `.agents/codebase-map.md` if present for backward compatibility) to load the current system architecture, active module boundaries, data flows, and project conventions into its context.

2. **Understand Before Modifying**
   Evaluate how planned changes ripple through dependencies. Never modify a component in isolation without consulting its registered consumers and dependencies.

3. **Incremental Mapping**
   Keep documentation fast and token-efficient. Do not rebuild the entire blueprint for localized changes; update only the modules and sections affected by recent modifications.

4. **Update After Coding**
   Whenever an architectural change is made (new files, deleted files, modified module contracts, added dependencies, altered routes, or schema changes), synchronize `blu-result/bluarc/codebase-map.md` before concluding the task.

5. **Verify Before Finishing**
   Every claim in the blueprint must be verified against real source files on disk. Confirm file paths exist, exported symbols match, and module statuses accurately reflect verification levels.

6. **Source Code Is Truth**
   When discrepancies arise between existing documentation and source code, source code wins. Update the blueprint to match the reality of the implementation.

7. **Token Efficiency**
   The blueprint is read on every subsequent agent run. Keep explanations dense, structured, and factual. Prefer tables, lists, and concise flow descriptors over verbose prose. Avoid dumping raw code snippets or trivial implementation details.

8. **Hierarchical Context-Aware Loading (v2.0.0)**
   bluarc v2.0.0 uses a four-level hierarchical architecture. Agents MUST follow this loading sequence:
   - **Level 1** (`blu-result/bluarc/codebase-map.md`, or legacy `.agents/codebase-map.md`): ALWAYS read first. Contains global architecture, domain index, tech stack. Keep content concise — target 500–700 tokens.
   - **Level 2** (`blu-result/bluarc/sub-blueprints/<domain>.md`): Load ONLY the domain touched by the current prompt. Never load all domains simultaneously.
   - **Level 3** (`blu-result/bluarc/sub-blueprints/<domain>/<module>.md`): Load ONLY when making interface-level or contract-breaking changes to a specific module.
   - **Level 4** (Section appended to Level 3 file): Load ONLY when user explicitly asks for implementation details.
   **Rule**: Load the minimum sufficient level. Each additional level = additional tokens consumed for the entire session.

9. **Evidence-Based Dependency Recording**
   Cross-service dependencies MUST be recorded with a Confidence label: `Confirmed` (source code evidence with file:line citation), `Inferred` (architecture pattern, no code inspection), or `Unverified` (mentioned in docs, unverified). Never record a dependency without evidence. If a circular dependency is detected (A → B → A), flag it as `[CIRCULAR DEPENDENCY - REVIEW REQUIRED]` and report it in Section 14.

---

## 2. Operating Modes

`bluarc` operates in two complementary modes: **Automatic Lifecycle** (ambient guardrails during code tasks) and **Explicit Intents** (direct commands invoked by the user or agent).

### A. Automatic Lifecycle

```
[Task Initiated]
       │
       ▼
┌─────────────────────────┐
│       BEFORE TASK       │ ──> Check for blu-result/bluarc/codebase-map.md (or legacy .agents/codebase-map.md)
│     (Pre-execution)     │     • Exists: Read relevant sections into context.
└─────────────────────────┘     • Missing: Run initial discovery or prompt user.
       │
       ▼
┌─────────────────────────┐
│       DURING TASK       │ ──> Implement user request while observing module
│       (Execution)       │     boundaries, conventions, and dependencies.
└─────────────────────────┘
       │
       ▼
┌─────────────────────────┐
│       AFTER TASK        │ ──> Run `git status` / inspect file diffs.
│    (Post-execution)     │     • Architectural change detected? Update blu-result/bluarc/.
└─────────────────────────┘     • Run verification check on touched entries.
```

#### Detailed Lifecycle Steps:
- **BEFORE TASK (Pre-execution)**:
  1. Inspect whether `blu-result/bluarc/codebase-map.md` exists (fallback: `.agents/codebase-map.md` for backward compatibility).
  2. If present, read the **Architecture Overview**, **Module Registry**, **Project Conventions**, and the specific modules relevant to the prompt.
  3. If absent, identify whether the current workspace is initialized. If starting a new project or onboarding an existing one, ensure `blu-result/` exists in the target project root (create `blu-result/bluarc/` if missing) and initialize the blueprint before major restructuring.
- **DURING TASK (Execution)**:
  1. Respect registered architectural boundaries, import conventions, and database patterns.
  2. Note any created, moved, renamed, or deleted files for the post-task update phase.
- **AFTER TASK (Post-execution)**:
  1. Run git diff or file inspection to see altered paths.
  2. Classify if changes are *architectural* (structural, dependency, public API, schema) or *internal* (pure private bugfix or refactor within existing contracts).
  3. If architectural, ensure `blu-result/bluarc/` exists, update affected sections in `blu-result/bluarc/codebase-map.md`, and refresh `Mapping Health`.
  4. **Gitignore Safety**: Check `.gitignore` in the target project root. If `blu-result/` is not listed, optionally append `blu-result/` to `.gitignore` depending on user preference (whether the blueprint should be committed or ignored).

---

### B. Explicit Commands & Intents

When the user or prompt specifically requests a `bluarc` action, execute the corresponding protocol:

| Intent / Command | Trigger Scenario | Action Protocol |
| :--- | :--- | :--- |
| `initialize` | First-time setup on repository | Ensure `blu-result/bluarc/` exists in project root, run directory scan, identify frameworks/entry points, populate `blu-result/bluarc/codebase-map.md` using [blueprint-template.md](file:///skills/bluarc/references/blueprint-template.md), and check `.gitignore` for `blu-result/` (optional based on user preference). |
| `update` | Architectural changes made | Run Git-aware diff analysis and update only modified modules and affected flows per [update-rules.md](file:///skills/bluarc/references/update-rules.md). |
| `rebuild` | Drastic drift or complete rework | Re-scan the full project following [mapping-rules.md](file:///skills/bluarc/references/mapping-rules.md) and generate a fresh blueprint from scratch. |
| `validate` | Quality assurance & audit | Cross-check all file paths, module entries, and dependencies against filesystem using [validation-rules.md](file:///skills/bluarc/references/validation-rules.md). Report discrepancies. |
| `impact [module]` | Pre-refactoring risk evaluation | Look up target module in **Module Registry** and **Dependency Mapping**. Trace all upstream consumers, data flows, and external integrations to provide a blast-radius report. |
| `status` | Brief architectural overview | Report blueprint health status, last updated timestamp, total tracked modules, and verification ratio from Section 15. |

---

## 3. Operational References

Detailed specifications are modularized in the `references/` directory. Consult the appropriate reference for specific procedures:

- **[Blueprint Template](file:///skills/bluarc/references/blueprint-template.md)**: Standard 15-section schema for `blu-result/bluarc/codebase-map.md`. Includes guidelines for omitting irrelevant sections (e.g. API or Database for CLI apps).
- **[Mapping Rules](file:///skills/bluarc/references/mapping-rules.md)**: Depth guidelines (Levels 1–3), status tag definitions (`[Verified]`, `[Inferred]`, `[Unverified]`, `[Stale]`), and comprehensive ignore rules.
- **[Update Rules](file:///skills/bluarc/references/update-rules.md)**: Decision matrix for architectural vs. non-architectural changes, Git-aware inspection workflows, and non-Git fallback procedures.
- **[Validation Rules](file:///skills/bluarc/references/validation-rules.md)**: Audit checklists, broken reference checks, stale entry pruning, and health score calculations.
- **[Zero-CLI & Vibe-Coder Prompt](file:///skills/bluarc/references/zero-cli-prompt.md)**: Copy-paste instructions for using `bluarc` in any browser builder or AI IDE (Cursor, Windsurf, Copilot, Cline, Lovable, Bolt, v0, Replit) without Python/CLI.

---

## 4. Safety & Integrity Rules

1. **Zero Secret Leakage**
   NEVER write passwords, API keys, JWT secrets, private tokens, connection strings with embedded credentials, or private certificate contents into `blu-result/bluarc/codebase-map.md`. Replace all secrets with descriptive placeholders (e.g., `process.env.STRIPE_SECRET_KEY`).

2. **No Destructive Git Operations**
   When executing Git commands to inspect changes (`git status`, `git diff`), NEVER execute mutating or destructive Git commands like `git reset --hard`, `git clean -fd`, `git checkout .`, `git restore .`, or `git push --force`.

3. **No Ungrounded Assumptions**
   Do not guess framework configurations or architectural layers. If an entry point or purpose cannot be definitively determined from source code, tag it with `[Unverified]` or `[Inferred]` until confirmed.

4. **Directory Isolation & Output Rule**
   Before saving any blueprint or artifact, check if `blu-result/` exists at the target project root and create it if missing. All `bluarc` architectural state MUST reside within `blu-result/bluarc/` (e.g., `blu-result/bluarc/codebase-map.md` and `blu-result/bluarc/sub-blueprints/`). Do not scatter miscellaneous tracking files throughout source directories. Check `.gitignore` for `blu-result/` (optional for `bluarc`, depending on whether the user wants blueprints committed or ignored).
