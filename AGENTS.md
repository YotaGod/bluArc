<!-- bluarc:start -->
## Codebase Architecture & Memory (bluarc v2.0.0)
This project uses **bluarc** to maintain persistent architectural memory using a 4-level hierarchical blueprint system.

### Mandatory Loading Protocol
1. **ALWAYS read `blu-result/bluarc/codebase-map.md` first** (Level 1 - Global Architecture; fallback: `.agents/codebase-map.md`).
2. **Identify the domain** touched by the current task from the Sub-Blueprints Index.
3. **Load ONLY `blu-result/bluarc/sub-blueprints/<domain>.md`** (Level 2) for the relevant domain. Never load all domains.
4. **Load `blu-result/bluarc/sub-blueprints/<domain>/<module>.md`** (Level 3) ONLY if making interface/contract-level changes.
5. **Level 4 detail** is loaded ONLY on explicit user request for implementation details.

### Operational Rules
- Respect registered layer boundaries, export contracts, and dependency flows across any language or framework.
- Record cross-service dependencies with Confidence labels: Confirmed | Inferred | Unverified.
- Flag circular dependencies as [CIRCULAR DEPENDENCY - REVIEW REQUIRED].
- Never auto-apply destructive blueprint changes from drift detection reports.

### CLI & MCP Tools Available (Optional; Zero-CLI file mode also supported)
- `bluarc status` - Architecture health summary and mode detection.
- `bluarc validate --check-drift` - Drift detection across all modules.
- `bluarc analyze <module>` - Hierarchical context for a specific module.
- `bluarc dependencies [--module <name>]` - Full dependency map.
- `bluarc visualize [--format svg|dot|mermaid]` - Generate architecture diagram.
- `bluarc mcp` - Stdio MCP server for AI IDEs.
- For complete protocols, consult `skills/bluarc/SKILL.md`.
<!-- bluarc:end -->
