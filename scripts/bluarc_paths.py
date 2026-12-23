#!/usr/bin/env python3
"""
bluarc v2.0.0 — Shared Path Resolution & Multi-Language Project Discovery
Provides unified resolution for `blu-result/bluarc/` with backward compatibility
for legacy `.agents/` blueprints, plus language-agnostic manifest/entry-point
discovery across 25+ ecosystems.

Dependencies: Pure Python 3 standard library.
"""

import json
import re
from pathlib import Path

IGNORED_DIRS = {
    "node_modules", "vendor", ".git", ".svn", ".hg",
    "dist", "build", "out", "target", "bin", "obj",
    "coverage", ".nyc_output", ".next", ".nuxt", ".output",
    ".svelte-kit", ".astro", ".cache", ".turbo", ".parcel-cache",
    "tmp", "temp", "__pycache__", ".venv", "venv", "env",
    ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".agents", "blu-result", ".idea", ".vscode", ".gradle",
    "Pods", "DerivedData", "Library",
}

IGNORED_FILE_EXTS = {
    ".min.js", ".min.css", ".map", ".pyc", ".pyo",
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg", ".webp",
    ".woff", ".woff2", ".ttf", ".eot", ".otf",
    ".pdf", ".zip", ".tar", ".gz", ".7z", ".exe", ".dll", ".so", ".dylib", ".wasm",
}


def resolve_project_root(path_str: str = ".") -> Path:
    """Resolve the project root whether given a directory, blueprint file, or state dir."""
    p = Path(path_str).resolve()
    if p.is_file() and p.name == "codebase-map.md":
        if p.parent.name == "bluarc" and p.parent.parent.name == "blu-result":
            return p.parent.parent.parent
        if p.parent.name == ".agents":
            return p.parent.parent
        return p.parent
    if p.is_dir():
        if p.name == "bluarc" and p.parent.name == "blu-result":
            return p.parent.parent
        if p.name == ".agents":
            return p.parent
    return p


def get_state_dir(root_path: Path) -> Path:
    """
    Return the active bluarc state directory:
    - Prefers `blu-result/bluarc/` if present or if neither exists (new projects).
    - Falls back to `.agents/` when a legacy `.agents/codebase-map.md` exists and `blu-result/bluarc` does not.
    """
    new_dir = root_path / "blu-result" / "bluarc"
    legacy_dir = root_path / ".agents"
    if (new_dir / "codebase-map.md").is_file() or new_dir.is_dir():
        return new_dir
    if (legacy_dir / "codebase-map.md").is_file() or (legacy_dir / "sub-blueprints").is_dir():
        return legacy_dir
    return new_dir


def get_blueprint_path(root_path: Path) -> Path:
    return get_state_dir(root_path) / "codebase-map.md"


def get_sub_blueprints_dir(root_path: Path) -> Path:
    return get_state_dir(root_path) / "sub-blueprints"


def _detect_js_frameworks(pkg_path: Path) -> list:
    tech = []
    try:
        data = json.loads(pkg_path.read_text(encoding="utf-8", errors="replace"))
        deps = {}
        deps.update(data.get("dependencies", {}) or {})
        deps.update(data.get("devDependencies", {}) or {})
        dep_keys = {k.lower() for k in deps.keys()}
        checks = [
            ("typescript", "TypeScript"), ("next", "Next.js"), ("react", "React"),
            ("vue", "Vue.js"), ("nuxt", "Nuxt"), ("svelte", "Svelte"),
            ("astro", "Astro"), ("vite", "Vite"), ("express", "Express"),
            ("@nestjs/core", "NestJS"), ("fastify", "Fastify"), ("hono", "Hono"),
            ("prisma", "Prisma"), ("drizzle-orm", "Drizzle ORM"),
            ("@supabase/supabase-js", "Supabase"), ("tailwindcss", "Tailwind CSS"),
            ("electron", "Electron"), ("react-native", "React Native"), ("expo", "Expo"),
        ]
        for key, label in checks:
            if key in dep_keys and label not in tech:
                tech.append(label)
        if not tech:
            tech.append("Node.js / JavaScript")
    except Exception:
        tech.append("JavaScript / Node.js")
    return tech


def _detect_python_frameworks(root: Path) -> list:
    tech = ["Python"]
    combined = ""
    for fname in ("pyproject.toml", "requirements.txt", "Pipfile", "setup.py"):
        fpath = root / fname
        if fpath.is_file():
            try:
                combined += "\n" + fpath.read_text(encoding="utf-8", errors="replace").lower()
            except Exception:
                pass
    for key, label in [
        ("fastapi", "FastAPI"), ("django", "Django"), ("flask", "Flask"),
        ("streamlit", "Streamlit"), ("torch", "PyTorch"), ("tensorflow", "TensorFlow"),
        ("langchain", "LangChain"), ("sqlalchemy", "SQLAlchemy"), ("pydantic", "Pydantic"),
    ]:
        if key in combined:
            tech.append(label)
    return tech


def _detect_extension_languages(root: Path, max_files: int = 400) -> list:
    ext_map = {
        ".ts": "TypeScript", ".tsx": "TypeScript/React",
        ".js": "JavaScript", ".jsx": "JavaScript/React",
        ".py": "Python", ".rs": "Rust", ".go": "Go",
        ".php": "PHP", ".dart": "Dart", ".kt": "Kotlin", ".kts": "Kotlin",
        ".java": "Java", ".cs": "C#", ".swift": "Swift",
        ".rb": "Ruby", ".ex": "Elixir", ".exs": "Elixir",
        ".cpp": "C++", ".cc": "C++", ".c": "C",
        ".gd": "GDScript", ".lua": "Lua", ".sql": "SQL",
        ".tf": "Terraform", ".html": "HTML/CSS", ".ipynb": "Jupyter/Python",
    }
    counts = {}
    scanned = 0
    for item in root.rglob("*"):
        if scanned >= max_files:
            break
        if not item.is_file():
            continue
        try:
            rel_parts = set(item.relative_to(root).parts[:-1])
        except ValueError:
            continue
        if rel_parts & IGNORED_DIRS or any(p.startswith(".") for p in rel_parts):
            continue
        scanned += 1
        lang = ext_map.get(item.suffix.lower())
        if lang:
            counts[lang] = counts.get(lang, 0) + 1
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [lang for lang, _ in ordered[:4]]


def discover_project_profile(root: Path) -> dict:
    """
    Scan project root in a language-agnostic way to populate an initial blueprint:
    tech stack, entry points, directory tree, and inferred top-level modules.
    """
    tech_stack = []
    manifests = []

    # 1. Inspect manifests across ecosystems
    if (root / "package.json").is_file():
        manifests.append("package.json")
        tech_stack.extend(_detect_js_frameworks(root / "package.json"))
    if (root / "tsconfig.json").is_file() and "TypeScript" not in tech_stack:
        tech_stack.append("TypeScript")
    if (root / "deno.json").is_file() or (root / "deno.jsonc").is_file():
        manifests.append("deno.json")
        tech_stack.append("Deno")
    if (root / "bun.lockb").is_file() or (root / "bun.lock").is_file() or (root / "bunfig.toml").is_file():
        tech_stack.append("Bun")
    if any((root / f).is_file() for f in ("pyproject.toml", "requirements.txt", "Pipfile", "setup.py")):
        manifests.append("python-manifest")
        tech_stack.extend(_detect_python_frameworks(root))
    if (root / "Cargo.toml").is_file():
        manifests.append("Cargo.toml")
        tech_stack.append("Rust")
    if (root / "go.mod").is_file():
        manifests.append("go.mod")
        tech_stack.append("Go")
    if (root / "composer.json").is_file():
        manifests.append("composer.json")
        tech_stack.append("PHP")
        try:
            if "laravel" in (root / "composer.json").read_text(encoding="utf-8", errors="replace").lower():
                tech_stack.append("Laravel")
        except Exception:
            pass
    if (root / "pubspec.yaml").is_file():
        manifests.append("pubspec.yaml")
        try:
            pub = (root / "pubspec.yaml").read_text(encoding="utf-8", errors="replace").lower()
            tech_stack.append("Flutter / Dart" if "flutter" in pub else "Dart")
        except Exception:
            tech_stack.append("Dart")
    if (root / "pom.xml").is_file() or (root / "build.gradle").is_file() or (root / "build.gradle.kts").is_file():
        tech_stack.append("Java / Kotlin (JVM)")
    if list(root.glob("*.csproj")) or list(root.glob("*.sln")):
        tech_stack.append("C# / .NET")
    if (root / "Gemfile").is_file():
        tech_stack.append("Ruby")
    if (root / "Package.swift").is_file():
        tech_stack.append("Swift")
    if (root / "mix.exs").is_file():
        tech_stack.append("Elixir")
    if (root / "CMakeLists.txt").is_file() or (root / "meson.build").is_file():
        tech_stack.append("C / C++")
    if (root / "project.godot").is_file():
        tech_stack.append("Godot Engine")
    if (root / "ProjectSettings" / "ProjectVersion.txt").is_file():
        tech_stack.append("Unity (C#)")
    if (root / "supabase").is_dir():
        tech_stack.append("Supabase")
    if (root / "Dockerfile").is_file() or (root / "docker-compose.yml").is_file() or (root / "compose.yaml").is_file():
        tech_stack.append("Docker")
    if list(root.glob("*.tf")):
        tech_stack.append("Terraform")

    if not tech_stack:
        tech_stack.extend(_detect_extension_languages(root))
    if not tech_stack:
        tech_stack.append("Multi-Language / Custom")

    # Deduplicate while preserving order
    dedup_stack = []
    for item in tech_stack:
        if item not in dedup_stack:
            dedup_stack.append(item)

    # 2. Entry points detection across languages
    entry_candidates = [
        ("src/index.ts", "TypeScript Entry", "Application bootstrap / root export"),
        ("src/index.js", "Node.js Entry", "Application bootstrap"),
        ("src/main.ts", "TypeScript Entry", "Application entry point"),
        ("src/main.tsx", "React/Vite Entry", "Frontend DOM mount"),
        ("src/main.jsx", "React/Vite Entry", "Frontend DOM mount"),
        ("src/App.tsx", "Frontend App", "Root UI component"),
        ("src/App.jsx", "Frontend App", "Root UI component"),
        ("app/page.tsx", "Next.js App Router", "Primary web route page"),
        ("src/app/page.tsx", "Next.js App Router", "Primary web route page"),
        ("index.html", "Web Entry", "HTML document root"),
        ("main.py", "Python Script/API", "Primary Python entry point"),
        ("app.py", "Python App", "Primary Python web/app entry point"),
        ("manage.py", "Django CLI", "Django management entry point"),
        ("src/main.py", "Python Entry", "Primary package entry point"),
        ("src/main.rs", "Rust Binary", "Rust executable entry point"),
        ("src/lib.rs", "Rust Library", "Rust crate root"),
        ("main.go", "Go Entry", "Go main package entry point"),
        ("lib/main.dart", "Flutter/Dart Entry", "Mobile/UI app bootstrap"),
        ("Program.cs", ".NET Entry", "C# / .NET program entry point"),
        ("index.php", "PHP Entry", "Web front controller"),
        ("artisan", "Laravel CLI", "Laravel Artisan console entry"),
        ("Dockerfile", "Container", "Docker image build specification"),
    ]
    entry_points = []
    for rel, etype, purpose in entry_candidates:
        if (root / rel).is_file():
            entry_points.append({"name": Path(rel).name, "path": rel, "type": etype, "purpose": purpose})

    # Also check cmd/*/main.go
    cmd_dir = root / "cmd"
    if cmd_dir.is_dir():
        for main_go in sorted(cmd_dir.glob("*/main.go"))[:5]:
            rel = str(main_go.relative_to(root)).replace("\\", "/")
            entry_points.append({"name": f"cmd/{main_go.parent.name}", "path": rel, "type": "Go Binary", "purpose": "CLI / service entrypoint"})

    # 3. Directory tree (2 levels)
    tree_lines = [f"{root.name}/"]
    try:
        top_items = sorted(root.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
        visible_top = [
            p for p in top_items
            if p.name not in IGNORED_DIRS and not (p.name.startswith(".") and p.name not in (".github", ".cursor"))
        ]
        for idx, p in enumerate(visible_top[:20]):
            connector = "└──" if idx == len(visible_top[:20]) - 1 else "├──"
            suffix = "/" if p.is_dir() else ""
            tree_lines.append(f"{connector} {p.name}{suffix}")
            if p.is_dir():
                sub_items = sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
                visible_sub = [
                    sp for sp in sub_items
                    if sp.name not in IGNORED_DIRS and not sp.name.startswith(".")
                ][:8]
                indent = "    " if idx == len(visible_top[:20]) - 1 else "│   "
                for sidx, sp in enumerate(visible_sub):
                    sconn = "└──" if sidx == len(visible_sub) - 1 else "├──"
                    ssuf = "/" if sp.is_dir() else ""
                    tree_lines.append(f"{indent}{sconn} {sp.name}{ssuf}")
    except Exception:
        pass

    # 4. Initial [Inferred] Modules Discovery
    modules = []
    seen_paths = set()
    container_roots = ["apps", "packages", "services", "crates", "cmd", "internal", "pkg", "src/modules", "src/features", "lib/features", "supabase/functions"]

    for cr in container_roots:
        cr_path = root / cr
        if cr_path.is_dir():
            for child in sorted(cr_path.iterdir()):
                if child.name in IGNORED_DIRS or child.name.startswith("."):
                    continue
                rel = str(child.relative_to(root)).replace("\\", "/")
                if rel in seen_paths:
                    continue
                seen_paths.add(rel)
                mod_name = re.sub(r"[^a-zA-Z0-9_-]", "", child.stem.title().replace("-", "").replace("_", "")) or child.stem
                modules.append({
                    "name": mod_name,
                    "path": rel,
                    "responsibility": f"Inferred module under {cr}/",
                    "dependencies": "None",
                    "status": "[Inferred]",
                })
                if len(modules) >= 20:
                    break
        if len(modules) >= 20:
            break

    # Fallback: check top-level code folders (src, app, lib, components, routes, pages, api, etc.)
    if not modules:
        code_exts = {".py", ".ts", ".tsx", ".js", ".jsx", ".rs", ".go", ".php", ".dart", ".kt", ".java", ".cs", ".swift", ".rb", ".ex", ".gd", ".lua", ".sql", ".tf", ".html"}
        for child in sorted(root.iterdir()):
            if len(modules) >= 15:
                break
            if child.name in IGNORED_DIRS or child.name.startswith("."):
                continue
            if child.is_dir():
                # Check if directory contains code files
                has_code = any(
                    f.is_file() and f.suffix.lower() in code_exts
                    for f in child.rglob("*")
                    if not (set(f.relative_to(root).parts[:-1]) & IGNORED_DIRS)
                )
                if has_code:
                    rel = str(child.relative_to(root)).replace("\\", "/")
                    mod_name = re.sub(r"[^a-zA-Z0-9_-]", "", child.name.title().replace("-", "").replace("_", "")) or child.name
                    modules.append({
                        "name": mod_name,
                        "path": rel,
                        "responsibility": f"Inferred module directory `{rel}/`",
                        "dependencies": "None",
                        "status": "[Inferred]",
                    })
            elif child.is_file() and child.suffix.lower() in code_exts:
                rel = child.name
                mod_name = re.sub(r"[^a-zA-Z0-9_-]", "", child.stem.title().replace("-", "").replace("_", "")) or child.stem
                modules.append({
                    "name": mod_name,
                    "path": rel,
                    "responsibility": f"Top-level source file `{rel}`",
                    "dependencies": "None",
                    "status": "[Inferred]",
                })

    return {
        "tech_stack": dedup_stack,
        "manifests": manifests,
        "entry_points": entry_points,
        "tree": "\n".join(tree_lines),
        "modules": modules,
    }
