# bluarc (Blu Architecture) — AI Codebase Memory & Architecture Tracking System

[![Version](https://img.shields.io/badge/version-2.0.0-blue.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Standard](https://img.shields.io/badge/Agent%20Skills-Open%20Standard-purple.svg)](skills/bluarc/SKILL.md)
[![Supported Agents](https://img.shields.io/badge/Agents-Codex%20%7C%20Claude%20%7C%20Antigravity%20%7C%20Cursor%20%7C%20Windsurf%20%7C%20Copilot%20%7C%20Cline-orange.svg)](docs/installation.md)

> **Persistent Architectural Memory for AI Coding Agents.**  
> Never let your AI agent forget how your codebase works between sessions.

![bluarc architecture overview: 4-level hierarchical codebase memory, supported stacks, and editor workflows](docs/assets/bluarc-overview.svg)

---

*Jump to: [Ringkasan Bahasa Indonesia](#-ringkasan-bahasa-indonesia) | [Documentation Index](docs/) | [Blueprint Template](skills/bluarc/references/blueprint-template.md)*

---

## 📌 The Problem

Modern AI coding agents (such as Google Antigravity, Anthropic Claude Code, and OpenAI Codex) excel at localized code generation and refactoring. However, in long-lived or complex projects, they suffer from three critical bottlenecks:

1. **Context Amnesia Across Sessions**: Every new prompt or conversation starts from zero context, requiring agents to blindly guess project conventions or crawl dozens of source files repeatedly.
2. **Token Burn from Re-Scanning**: Re-reading file trees and multi-thousand-line source files on every prompt exhausts token limits and increases latency.
3. **Architectural Hallucinations**: Without an explicit architectural map, agents accidentally violate layering, create circular dependencies, or invent duplicate helper modules that already exist elsewhere.

---

## 💡 The Solution: bluarc

**bluarc** maintains a persistent, verified, token-efficient architectural blueprint at `blu-result/bluarc/codebase-map.md` (with backward-compatible reading of legacy `.agents/codebase-map.md`). It provides:

- **Source Code Is Ground Truth**: Every tracked module and route is tied to verifiable source files on disk.
- **Hybrid Operating Mode**: Ambient automatic lifecycle (`BEFORE TASK` -> `DURING TASK` -> `AFTER TASK`) alongside explicit commands (`initialize`, `update`, `rebuild`, `validate`, `impact`, `status`).
- **Balanced Mapping Depth**: Level 1 (Topology), Level 2 (Module Boundaries & Responsibilities), and Level 3 (Critical Schemas & Data Flows) without micro-noise.
- **Git-Aware Incremental Sync**: Detects modifications via `git diff` and updates only affected sections, saving thousands of tokens per task.
- **Multi-Agent & Zero-CLI Compatibility**: Works natively with Google Antigravity, Claude Code, OpenAI Codex, Cursor, Windsurf, GitHub Copilot, Cline/Roo Code, Gemini CLI, and web builders (Lovable, Bolt.new, v0, Replit) via skill hooks, MCP (`bluarc mcp`), or copy-paste prompts.

---

## 🔄 How It Works

```
              ┌──────────────────────────────────────────────┐
              │                USER REQUEST                  │
              └──────────────────────┬───────────────────────┘
                                     │
                                     ▼
        ┌──────────────────────────────────────────────────────────┐
        │  1. READ BEFORE CODING                                   │
        │     Agent consults `blu-result/bluarc/codebase-map.md`   │
        │     to load topology, module boundaries, and conventions.│
        └────────────────────────────┬─────────────────────────────┘
                                     │
                                     ▼
        ┌──────────────────────────────────────────────────────────┐
        │  2. UNDERSTAND BEFORE MODIFYING                          │
        │     Agent traces dependencies and blast radius of        │
        │     the proposed changes.                                │
        └────────────────────────────┬─────────────────────────────┘
                                     │
                                     ▼
        ┌──────────────────────────────────────────────────────────┐
        │  3. CODE & EXECUTE                                       │
        │     Implement requested feature or bugfix while         │
        │     respecting architectural layers and conventions.     │
        └────────────────────────────┬─────────────────────────────┘
                                     │
                                     ▼
        ┌──────────────────────────────────────────────────────────┐
        │  4. VERIFY AGAINST DISK                                  │
        │     Confirm new files, exported symbols, and paths.      │
        └────────────────────────────┬─────────────────────────────┘
                                     │
                                     ▼
        ┌──────────────────────────────────────────────────────────┐
        │  5. UPDATE ARCHITECTURAL MEMORY                          │
        │     If changes are architectural, incrementally update   │
        │     `blu-result/bluarc/codebase-map.md` and refresh.     │
        └──────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start & Installation

### Option A: Install via Shell Script (Linux & macOS)

```bash
# Install to current repository (Project Scope)
curl -fsSL https://raw.githubusercontent.com/YotaGod/bluArc/main/install.sh | bash

# Install globally for all agent sessions (Global Scope)
curl -fsSL https://raw.githubusercontent.com/YotaGod/bluArc/main/install.sh | bash -s -- --scope global
```

### Option B: Install via PowerShell (Windows)

```powershell
# Install globally + current project (auto-detects Cursor/Windsurf/Copilot/Cline/Claude/Codex/Antigravity)
iwr -useb https://raw.githubusercontent.com/YotaGod/bluArc/main/install.ps1 | iex

# Install rules for ALL supported AI coding tools at once (Cursor, Windsurf, Copilot, Cline, Claude, Codex, Gemini)
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/YotaGod/bluArc/main/install.ps1))) -Agent universal
```

### Option C: Zero-CLI / Web Builders (Lovable, Bolt.new, v0, Replit, Chat)

No terminal or Python required — copy the universal prompt block from [zero-cli-prompt.md](skills/bluarc/references/zero-cli-prompt.md) into your tool's custom instructions or system prompt.

*For custom agents, MCP setup (`bluarc mcp`), and dry-run flags, see the [Installation Guide](docs/installation.md).*

---

## 🕹️ Operating Modes & Commands Reference

In addition to running automatically in the background during coding tasks, you can invoke `bluarc` directly in your prompt:

| Command / Intent | What It Does | Example Prompt |
| :--- | :--- | :--- |
| `initialize` | Scans repository and creates the initial `blu-result/bluarc/codebase-map.md`. | `"Run bluarc initialize on this repository"` |
| `update` | Analyzes uncommitted/recent changes and syncs touched modules. | `"bluarc update"` or `"Sync architectural map"` |
| `rebuild` | Performs a fresh full-repository scan and regenerates the blueprint. | `"bluarc rebuild blueprint from scratch"` |
| `validate` | Audits blueprint against files on disk and self-heals discrepancies. | `"bluarc validate codebase map"` |
| `impact [module]` | Traces upstream consumers, dependencies, and blast radius of a module. | `"bluarc impact src/modules/auth"` |
| `status` | Reports blueprint health, tracked modules, and verification ratio. | `"bluarc status"` |
| `visualize` | Generates read-only architecture diagrams (SVG, Graphviz DOT, or Mermaid) from `blu-result/bluarc/codebase-map.md`. | `bluarc visualize --format svg` |

*For complete usage guidelines and examples, see the [Usage Guide](docs/usage.md).*

---

## 📋 Example Blueprint Snippet

Below is a preview of the structured memory maintained in `blu-result/bluarc/codebase-map.md`:

````markdown
# Codebase Blueprint: E-Commerce API

## 4. Architecture Overview
- **Style**: Modular Monolith with Domain-Driven Design (DDD)
- **Layers**: Controller (HTTP) -> Service (Domain) -> Repository (Drizzle ORM)

## 5. Module Registry
| Module | Path | Responsibility | Dependencies | Status |
| :--- | :--- | :--- | :--- | :--- |
| `Auth` | `src/modules/auth` | JWT issuance & Argon2 password hashing | `User`, `Config`, `Db` | [Verified] |
| `Orders` | `src/modules/orders` | Checkout state machine & inventory lock | `Payments`, `Inventory` | [Verified] |
| `Payments`| `src/modules/payments` | Stripe checkout session orchestration | `Config`, `Db` | [Verified] |

## 6. Dependency Mapping
```mermaid
graph TD
    Auth --> User
    Orders --> Payments
    Orders --> Inventory
    Payments --> StripeAPI((Stripe API))
```

## 15. Mapping Health
- **Last Updated**: 2026-11-27 08:30 UTC
- **Health Status**: Healthy (Verification Ratio: 100%)
````

---

## 🌐 Language-Agnostic Architecture

bluarc is completely **language-agnostic and framework-agnostic**. It operates strictly on universal software engineering concepts: filesystem topology, module boundaries, entry points, public interface contracts, and data flows.

Whether your repository is built with:
- **Systems & Backend**: Go, Rust, Python, Java/Kotlin, C#, C++, Elixir, PHP
- **Web & Mobile**: TypeScript/JavaScript, Dart (Flutter), Swift, React Native
- **Frameworks**: Spring Boot, Django, FastAPI, Next.js, Express, Laravel, Gin, Actix

bluarc maps your codebase with identical fidelity. The fixtures included in `tests/fixtures/` (`simple-node-app`, `laravel-app`, and `react-app`) serve as architectural paradigm demonstrators (Layered Monolith, Server-Side MVC, and Client-Side SPA), not language constraints.

---

## ⚠️ Known Limitations (v2.0.0)

While bluarc v2.0.0 resolves v1.x single-file bottlenecks via Hierarchical L1–L4 blueprints, multi-language auto-discovery, and Zero-CLI/MCP integrations, users should note:

1. **Optional Python 3 Requirement for CLI/MCP**:
   - *Limitation*: Running local terminal utilities (`bluarc status`, `validate`, `drift`, `visualize`, `mcp`) requires Python 3.
   - *Mitigation*: Zero-CLI AI mode ([zero-cli-prompt.md](skills/bluarc/references/zero-cli-prompt.md)) works without Python in any IDE or browser builder.
2. **Git CLI Dependency & Fallback Latency**:
   - *Limitation*: Fast incremental diffing uses Git (`git status --short`, `git diff --stat`).
   - *Mitigation*: In non-git environments, `scripts/scanner.py` falls back to hash/mtime filesystem caching.
3. **Static SVG Layout Density on Extreme Graphs**:
   - *Limitation*: `bluarc visualize` renders a pure-stdlib layered SVG grid without force-directed edge routing, so hundreds of cross-tier edges can overlap.
   - *Mitigation*: Use `--format dot` (Graphviz) or `--format mermaid` for complex multi-hundred-edge diagrams.

---

## 📂 Repository Structure

```
bluarc/
├── install.sh                                # Cross-platform Linux/macOS universal installer
├── install.ps1                               # Cross-platform Windows PowerShell iex-safe installer
├── .github/workflows/                        # CI validation & drift-check workflows
├── skills/
│   └── bluarc/
│       ├── SKILL.md                          # Open Standard Agent Skill definition (v2.0.0)
│       └── references/
│           ├── blueprint-template.md         # 15-section Level 1 canonical template
│           ├── sub-blueprint-template.md     # Level 2/3 sub-blueprint schema
│           ├── mapping-rules.md              # Hierarchical L1-L4 rules & ignore filters
│           ├── update-rules.md               # Git-aware incremental diff & dependency rules
│           ├── validation-rules.md           # Integrity audit & drift classification rules
│           └── zero-cli-prompt.md            # Copy-paste prompt for web/Zero-CLI builders
├── scripts/
│   ├── bluarc.py                             # Unified CLI engine (init, status, validate, drift, analyze, dependencies, visualize, mcp)
│   ├── bluarc_paths.py                       # Unified blu-result/ path resolver & multi-lang discovery
│   ├── validate-blueprint.py                 # Structural, Mermaid, path, staleness & drift validator
│   ├── scanner.py                            # Git + filesystem fallback change scanner
│   ├── watcher.py                            # Domain-scoped background file watcher
│   ├── graph_export.py                       # JSON/YAML architecture graph exporter
│   ├── visualizer.py                         # Pure-stdlib SVG / DOT / Mermaid diagram generator
│   ├── mcp_server.py                         # Pure-stdlib stdio MCP server
│   ├── install.sh / install.ps1              # Installer copies synced with root
│   └── bluarc / bluarc.ps1 / bluarc.cmd      # Cross-platform CLI launchers
├── docs/
│   ├── assets/
│   │   └── bluarc-overview.svg               # Visual architecture & stack/tool overview
│   ├── architecture.md                       # Technical whitepaper & L1-L4 design
│   ├── installation.md                       # Cross-platform & multi-IDE setup guide
│   ├── roadmap.md                            # Release history & future roadmap
│   └── usage.md                              # CLI, visualization, MCP & Zero-CLI guide
├── tests/                                    # Multi-language fixtures & test scenarios
├── CHANGELOG.md                              # Version history (Keep a Changelog)
├── CONTRIBUTING.md                           # Open-source contribution guidelines
├── LICENSE                                   # MIT License
└── README.md                                 # Project documentation root
```

---

## 🇮🇩 Ringkasan Bahasa Indonesia

**bluarc (Blu Architecture)** adalah sistem pelacak memori arsitektur berbasis standar keagenan terbuka (Open Agent Skills) untuk semua AI coding tools (Antigravity, Claude Code, Codex, Cursor, Windsurf, Copilot, Cline, Gemini CLI, hingga Lovable/Bolt/v0/Replit).

### Mengapa bluarc Dibutuhkan?
- **Mencegah Hilang Konteks**: AI agent sering lupa struktur arsitektur pada percakapan/sesi baru, menyebabkan regenerasi kode yang melanggar arsitektur.
- **Hemat Token & Waktu**: Loading hierarkis Level 1–4 menghilangkan kebutuhan memindai ulang seluruh direktori pada setiap tugas.
- **Verifikasi Real-Time**: Informasi arsitektur pada `blu-result/bluarc/codebase-map.md` (atau `.agents/codebase-map.md` legacy) selalu diverifikasi langsung terhadap kode sumber di disk.

### Fitur Utama:
1. **Mode Hibrida + Zero-CLI**: Bekerja otomatis di latar belakang, via CLI/MCP (`bluarc init`, `status`, `validate`, `drift`, `analyze`, `dependencies`, `visualize`, `mcp`), atau murni lewat instruksi file tanpa Python.
2. **Pemetaan Hierarkis (L1–L4)**: Mendukung proyek kecil hingga enterprise monorepo tanpa membebani token konteks.
3. **Language-Agnostic Penuh**: Auto-discovery dan drift detection mendukung 25+ ekosistem bahasa (JS/TS, Python, Rust, Go, PHP, Flutter/Dart, Java/Kotlin, C#/.NET, Swift, Ruby, Elixir, C/C++, Godot/Unity, Docker, Terraform, Supabase).
4. **Visualisasi & Drift Detection**: Menghasilkan diagram SVG/DOT/Mermaid read-only dan mendeteksi perubahan struktural lintas bahasa.
5. **Dukungan Multi-Agent Universal**: Kompatibel dengan Antigravity, Claude Code, Codex, Cursor, Windsurf, GitHub Copilot, Cline/Roo Code, Gemini CLI, dan web builders.

### Keterbatasan Diketahui (v2.0.0):
- **CLI/MCP butuh Python 3**: Untuk menjalankan perintah terminal (`bluarc ...`) diperlukan Python 3, namun mode skill AI/Zero-CLI tetap berjalan penuh tanpa Python.
- **Fallback Non-Git**: Pemindaian tanpa CLI Git menggunakan hash/timestamp filesystem dengan latensi sedikit lebih tinggi.

---

## 🗺️ Roadmap

- [x] **v1.0.0**: Core Skill, 15-Section Blueprint Template, Mapping Rules, Update Engine, Cross-platform Installers (`install.sh`, `install.ps1`), Headless Python Validator, Fixtures & Test Scenarios.
- [x] **v1.1.0**: Advanced Filesystem Fallback Scanner (`scripts/scanner.py`), Automated Mermaid Syntax Validator & Table Fallback, Staleness/Drift Detection (`--check-staleness`), Official GitHub Actions CI Workflows (`.github/workflows/`).
- [x] **v1.2.0**: Distributed Sub-Blueprints (`blu-result/bluarc/sub-blueprints/`), Context-Aware Progressive Loading, Unified `bluarc` CLI Engine, Background File Watcher (`scripts/watcher.py`).
- [x] **v2.0.0**: Hierarchical L1–L4 Mapping, Architecture Drift Engine, Graph Export & SVG/DOT/Mermaid Visualizer, Multi-Language Auto-Discovery, Universal Multi-IDE Installer, Zero-CLI Prompt & Stdio MCP Server.

*See full details in [Roadmap Documentation](docs/roadmap.md).*

---

## 🤝 Contributing & License

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on submitting pull requests and reporting issues.

Distributed under the **MIT License**. See [LICENSE](LICENSE) for details.
