#!/usr/bin/env python3
"""
bluarc v2.0.0 - Architecture Visualizer Engine
Generates standalone SVG diagrams, Graphviz DOT files, and Mermaid MMD files
from bluarc architecture blueprints and dependency maps.

Dependencies: Pure Python 3 standard library (xml.etree.ElementTree, json, math).
No external pip packages required.
"""

import sys
import os
import re
import json
import math
import argparse
from pathlib import Path
from datetime import datetime, timezone
import xml.etree.ElementTree as ET

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

# Attempt importing graph_export & path helpers
try:
    from scripts.graph_export import build_graph, resolve_root
except ImportError:
    try:
        from graph_export import build_graph, resolve_root
    except ImportError:
        build_graph = None
        resolve_root = None

try:
    import bluarc_paths
except ImportError:
    bluarc_paths = None


def escape_xml(text: str) -> str:
    """Safely escape text for XML/SVG rendering."""
    if not text:
        return ""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


# ------------------------------------------------------------------------------
# Architectural Tier Heuristics
# ------------------------------------------------------------------------------
TIER_CLIENT = 0
TIER_GATEWAY = 1
TIER_SERVICE = 2
TIER_LIB = 3
TIER_INFRA = 4

TIER_NAMES = {
    TIER_CLIENT: "Frontend & Clients",
    TIER_GATEWAY: "Gateways & API Routers",
    TIER_SERVICE: "Core Domain & Services",
    TIER_LIB: "Shared Libraries & Packages",
    TIER_INFRA: "Infrastructure & Data Stores",
}


def classify_node_tier(node: dict) -> int:
    """Classify a node into an architectural tier (0 to 4) across web, mobile, desktop, game, and cloud."""
    ntype = node.get("type", "").lower()
    path = node.get("path", "").lower().replace("\\", "/")
    name = node.get("name", "").lower()
    domain = node.get("domain", "").lower()
    combined = f"{path} {name} {domain}"

    # Tier 0: Frontend / Mobile / Desktop UI / Client
    if ntype == "frontend" or any(x in combined for x in [
        "frontend", "dashboard", "portal", "client", "web", "ui", "page",
        "screens", "views", "widgets", "components", "flutter", "android",
        "ios", "mobile", "src-tauri", "electron", "scenes",
    ]):
        return TIER_CLIENT

    # Tier 1: Gateway / Router / Edge / Entrypoints
    if any(x in combined for x in [
        "gateway", "router", "routes", "proxy", "bff", "ingress",
        "controller", "supabase/functions", "lambda", "workers", "edge",
    ]):
        return TIER_GATEWAY

    # Tier 4: Infrastructure / Storage / Database / Migrations
    if ntype == "infra" or any(x in combined for x in [
        "infra", "terraform", "k8s", "helm", "docker", "deploy",
        "database", "db", "storage", "redis", "postgres", "prisma",
        "drizzle", "migrations", "schema",
    ]):
        return TIER_INFRA

    # Tier 3: Shared Libraries / Packages / Crates / Utilities
    if ntype == "lib" or any(x in combined for x in [
        "package", "lib", "shared", "common", "util", "sdk", "crates", "pkg/", "internal/",
    ]):
        return TIER_LIB

    # Tier 2: Services / Core Domain / CLI / Game / ML Logic
    return TIER_SERVICE


# Status styling metadata
STATUS_THEMES = {
    "Verified": {
        "fill": "#F0FDF4",
        "stroke": "#16A34A",
        "badge_bg": "#DCFCE7",
        "badge_fg": "#15803D",
        "text_main": "#14532D",
        "label": "Verified",
        "dot_color": "#16A34A",
        "dot_fill": "#F0FDF4",
    },
    "Inferred": {
        "fill": "#EFF6FF",
        "stroke": "#2563EB",
        "badge_bg": "#DBEAFE",
        "badge_fg": "#1D4ED8",
        "text_main": "#1E3A8A",
        "label": "Inferred",
        "dot_color": "#2563EB",
        "dot_fill": "#EFF6FF",
    },
    "Unverified": {
        "fill": "#F9FAFB",
        "stroke": "#9CA3AF",
        "badge_bg": "#F3F4F6",
        "badge_fg": "#4B5563",
        "text_main": "#374151",
        "label": "Unverified",
        "dot_color": "#9CA3AF",
        "dot_fill": "#F9FAFB",
    },
    "Stale": {
        "fill": "#FEF2F2",
        "stroke": "#DC2626",
        "badge_bg": "#FEE2E2",
        "badge_fg": "#B91C1C",
        "text_main": "#7F1D1D",
        "label": "Stale",
        "dot_color": "#DC2626",
        "dot_fill": "#FEF2F2",
    },
}

EDGE_THEMES = {
    "api": {"stroke": "#2563EB", "dash": "none", "width": 2, "label_bg": "#DBEAFE", "label_fg": "#1E40AF"},
    "import": {"stroke": "#4B5563", "dash": "none", "width": 1.5, "label_bg": "#F3F4F6", "label_fg": "#374151"},
    "event": {"stroke": "#7C3AED", "dash": "5,4", "width": 1.8, "label_bg": "#EDE9FE", "label_fg": "#5B21B6"},
    "db-shared": {"stroke": "#D97706", "dash": "none", "width": 2, "label_bg": "#FEF3C7", "label_fg": "#92400E"},
    "lib": {"stroke": "#059669", "dash": "none", "width": 1.5, "label_bg": "#D1FAE5", "label_fg": "#065F46"},
}


# ------------------------------------------------------------------------------
# SVG Layout Engine
# ------------------------------------------------------------------------------
class SvgLayoutEngine:
    """
    Computes hierarchical grid placement for architectural nodes and routes
    smooth cubic bezier connector curves between them.
    """

    def __init__(self, nodes: list, edges: list, max_cols: int = 5):
        self.nodes = nodes
        self.edges = edges
        self.max_cols = max_cols

        # Node geometry
        self.node_w = 210
        self.node_h = 76
        self.gap_x = 45
        self.gap_y = 65
        self.tier_padding_y = 40

        # Global positioning map: node_id -> {x, y, w, h, center_x, center_y, tier}
        self.pos = {}

        # Build alias lookup map for edges matching paths or names
        self.node_lookup = {}
        for n in self.nodes:
            self.node_lookup[n["id"].lower()] = n["id"]
            self.node_lookup[n["name"].lower()] = n["id"]
            if n.get("path"):
                clean_p = n["path"].strip("/\\").lower()
                self.node_lookup[clean_p] = n["id"]
                # Also without src/ or apps/
                for prefix in ["src/", "apps/", "services/", "packages/"]:
                    if clean_p.startswith(prefix):
                        self.node_lookup[clean_p[len(prefix):]] = n["id"]

    def resolve_node_id(self, identifier: str) -> str:
        """Resolve a raw edge source or target to a canonical node ID."""
        if not identifier:
            return ""
        clean = identifier.strip().strip("`").strip()
        low = clean.lower()
        if low in self.node_lookup:
            return self.node_lookup[low]
        # Partial match
        for key, nid in self.node_lookup.items():
            if low == key or low in key or key in low:
                return nid
        return clean

    def compute_layout(self):
        """Partition nodes into tiers and sub-rows, assigning absolute coordinates."""
        tiers = {t: [] for t in range(5)}
        for n in self.nodes:
            tier = classify_node_tier(n)
            tiers[tier].append(n)

        # Sort nodes within tier: by domain, then name
        for t in tiers:
            tiers[t].sort(key=lambda item: (item.get("domain", ""), item.get("name", "")))

        # Start calculating positions
        margin_left = 60
        margin_top = 110  # Space for title header
        current_y = margin_top

        self.tier_bounds = {}

        for t in range(5):
            t_nodes = tiers[t]
            if not t_nodes:
                continue

            tier_start_y = current_y

            # Chunk into sub-rows if count > max_cols
            chunks = [t_nodes[i:i + self.max_cols] for i in range(0, len(t_nodes), self.max_cols)]

            for chunk_idx, chunk in enumerate(chunks):
                row_y = current_y
                row_node_count = len(chunk)
                row_width = row_node_count * self.node_w + (row_node_count - 1) * self.gap_x

                # Left coordinate for first node in row
                start_x = margin_left

                for col_idx, n in enumerate(chunk):
                    x = start_x + col_idx * (self.node_w + self.gap_x)
                    y = row_y
                    self.pos[n["id"]] = {
                        "x": x,
                        "y": y,
                        "w": self.node_w,
                        "h": self.node_h,
                        "center_x": x + self.node_w / 2,
                        "center_y": y + self.node_h / 2,
                        "tier": t,
                        "node": n,
                    }

                current_y += self.node_h + self.gap_y

            tier_end_y = current_y - self.gap_y + self.tier_padding_y
            self.tier_bounds[t] = {
                "name": TIER_NAMES.get(t, f"Tier {t}"),
                "start_y": tier_start_y - 25,
                "end_y": tier_end_y,
            }
            current_y = tier_end_y + 20

        # Calculate bounding box
        if self.pos:
            max_x = max(p["x"] + p["w"] for p in self.pos.values())
            max_y = current_y + 80  # Extra bottom space for legend
        else:
            max_x = 800
            max_y = 600

        self.canvas_width = max(max_x + margin_left, 960)
        self.canvas_height = max_y


# ------------------------------------------------------------------------------
# SVG Generator Function
# ------------------------------------------------------------------------------
def generate_svg(graph_data: dict) -> str:
    """Generate standalone SVG diagram from architecture graph data."""
    nodes = graph_data.get("nodes", [])
    raw_edges = graph_data.get("edges", [])
    project = graph_data.get("project", {})
    project_name = project.get("name", "Architecture Map")

    layout = SvgLayoutEngine(nodes, raw_edges)
    layout.compute_layout()

    # Collect and canonicalize valid edges
    edges_to_draw = []
    seen = set()
    for e in raw_edges:
        src = layout.resolve_node_id(e.get("source", ""))
        tgt = layout.resolve_node_id(e.get("target", ""))
        if src in layout.pos and tgt in layout.pos and src != tgt:
            key = (src, tgt, e.get("type", "api"))
            if key not in seen:
                seen.add(key)
                edges_to_draw.append({
                    "src": src,
                    "tgt": tgt,
                    "type": e.get("type", "api"),
                    "label": e.get("label", ""),
                    "confidence": e.get("confidence", "Inferred"),
                })

    svg_lines = []
    width = layout.canvas_width
    height = layout.canvas_height

    svg_lines.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
                     f'width="100%" height="100%" style="background-color: #FFFFFF; font-family: -apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, Helvetica, Arial, sans-serif;">')

    # SVG Defs (Gradients, Drop Shadows, Arrow Markers)
    svg_lines.append('  <defs>')
    svg_lines.append('    <filter id="card-shadow" x="-6%" y="-8%" width="112%" height="120%" filterUnits="userSpaceOnUse">')
    svg_lines.append('      <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#0F172A" flood-opacity="0.08" />')
    svg_lines.append('    </filter>')

    # Markers for each edge type
    for etype, styling in EDGE_THEMES.items():
        stroke = styling["stroke"]
        svg_lines.append(
            f'    <marker id="arrow-{etype}" markerWidth="8" markerHeight="8" refX="7" refY="3.5" orient="auto">'
            f'<polygon points="0 0, 8 3.5, 0 7" fill="{stroke}" />'
            f'</marker>'
        )
    svg_lines.append('  </defs>')

    # 1. Header Card
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    svg_lines.append('  <!-- Header -->')
    svg_lines.append(f'  <text x="60" y="46" font-size="22" font-weight="700" fill="#0F172A">{escape_xml(project_name)}</text>')
    svg_lines.append(f'  <text x="60" y="70" font-size="13" fill="#64748B">bluarc v2.0.0 Architecture Map • '
                     f'{len(nodes)} modules • {len(edges_to_draw)} dependencies • Generated {timestamp}</text>')

    # Header Divider Line
    svg_lines.append(f'  <line x1="60" y1="84" x2="{width - 60}" y2="84" stroke="#E2E8F0" stroke-width="1.5" />')

    # 2. Tier Background Bounding Bands
    svg_lines.append('  <!-- Architectural Tier Backgrounds -->')
    for t, bounds in layout.tier_bounds.items():
        by = bounds["start_y"]
        bh = max(bounds["end_y"] - by, 30)
        bw = width - 120
        svg_lines.append(f'  <rect x="50" y="{by}" width="{bw}" height="{bh}" rx="12" fill="#F8FAFC" stroke="#E2E8F0" stroke-dasharray="4,4" stroke-width="1" />')
        svg_lines.append(f'  <text x="65" y="{by + 18}" font-size="11" font-weight="700" fill="#94A3B8" letter-spacing="0.5">'
                         f'{escape_xml(bounds["name"].upper())}</text>')

    # 3. Render Edges (Connector Curves)
    svg_lines.append('  <!-- Edges & Dependency Connectors -->')
    for e in edges_to_draw:
        p1 = layout.pos[e["src"]]
        p2 = layout.pos[e["tgt"]]
        theme = EDGE_THEMES.get(e["type"], EDGE_THEMES["api"])

        x1, y1 = p1["center_x"], p1["center_y"]
        x2, y2 = p2["center_x"], p2["center_y"]

        # Connect from bottom of src to top of tgt if flowing downward
        if p2["tier"] > p1["tier"]:
            sx, sy = p1["center_x"], p1["y"] + p1["h"]
            tx, ty = p2["center_x"], p2["y"]
            cy1 = sy + (ty - sy) * 0.4
            cy2 = ty - (ty - sy) * 0.4
            path_d = f"M {sx:.1f} {sy:.1f} C {sx:.1f} {cy1:.1f}, {tx:.1f} {cy2:.1f}, {tx:.1f} {ty:.1f}"
            mid_x, mid_y = (sx + tx) / 2, (sy + ty) / 2
        elif p2["tier"] < p1["tier"]:
            # Upward edge: route via side curve
            sx, sy = p1["x"], p1["center_y"]
            tx, ty = p2["x"], p2["center_y"]
            cx1 = min(sx, tx) - 50
            cx2 = cx1
            path_d = f"M {sx:.1f} {sy:.1f} C {cx1:.1f} {sy:.1f}, {cx2:.1f} {ty:.1f}, {tx:.1f} {ty:.1f}"
            mid_x, mid_y = cx1, (sy + ty) / 2
        else:
            # Same tier: slight arc
            sx, sy = p1["center_x"], p1["y"] + p1["h"]
            tx, ty = p2["center_x"], p2["y"] + p2["h"]
            cy = max(sy, ty) + 35
            path_d = f"M {sx:.1f} {sy:.1f} Q {(sx+tx)/2:.1f} {cy:.1f}, {tx:.1f} {ty:.1f}"
            mid_x, mid_y = (sx + tx) / 2, cy

        stroke_dash = f'stroke-dasharray="{theme["dash"]}"' if theme["dash"] != "none" else ""
        marker = f'marker-end="url(#arrow-{e["type"]})"'

        svg_lines.append(
            f'  <path d="{path_d}" fill="none" stroke="{theme["stroke"]}" stroke-width="{theme["width"]}" '
            f'{stroke_dash} {marker} opacity="0.85" />'
        )

        # Label pill if edge has a label
        raw_label = e.get("label", "").strip("`").strip()
        if raw_label and raw_label != f"{e['src']}->{e['tgt']}":
            label_text = raw_label[:24] + ("…" if len(raw_label) > 24 else "")
            lbl_w = len(label_text) * 6.5 + 10
            lbl_h = 16
            svg_lines.append(
                f'  <rect x="{mid_x - lbl_w/2:.1f}" y="{mid_y - lbl_h/2:.1f}" width="{lbl_w:.1f}" height="{lbl_h}" '
                f'rx="4" fill="{theme["label_bg"]}" stroke="{theme["stroke"]}" stroke-width="0.75" />'
            )
            svg_lines.append(
                f'  <text x="{mid_x:.1f}" y="{mid_y + 3.5:.1f}" text-anchor="middle" font-size="9" '
                f'font-weight="600" fill="{theme["label_fg"]}">{escape_xml(label_text)}</text>'
            )

    # 4. Render Nodes (Structured Cards)
    svg_lines.append('  <!-- Nodes & Module Cards -->')
    for nid, p in layout.pos.items():
        n = p["node"]
        status = n.get("status", "Unverified")
        theme = STATUS_THEMES.get(status, STATUS_THEMES["Unverified"])

        x, y, w, h = p["x"], p["y"], p["w"], p["h"]

        # Card container with shadow
        svg_lines.append(
            f'  <g id="node-{escape_xml(nid)}" transform="translate({x:.1f}, {y:.1f})">'
        )
        # Background card
        svg_lines.append(
            f'    <rect width="{w}" height="{h}" rx="8" fill="{theme["fill"]}" '
            f'stroke="{theme["stroke"]}" stroke-width="1.75" filter="url(#card-shadow)" />'
        )

        # Top Type Badge
        ntype = n.get("type", "module").upper()
        svg_lines.append(
            f'    <text x="12" y="20" font-size="9" font-weight="700" fill="#64748B" letter-spacing="0.5">{escape_xml(ntype)}</text>'
        )

        # Top-Right Status Badge
        badge_text = theme["label"]
        bw = len(badge_text) * 5.8 + 10
        svg_lines.append(
            f'    <rect x="{w - bw - 10}" y="9" width="{bw}" height="15" rx="3" fill="{theme["badge_bg"]}" />'
        )
        svg_lines.append(
            f'    <text x="{w - bw/2 - 10}" y="20" text-anchor="middle" font-size="9" font-weight="700" fill="{theme["badge_fg"]}">'
            f'{escape_xml(badge_text)}</text>'
        )

        # Module Name
        name = n.get("name", nid)
        display_name = name[:20] + ("…" if len(name) > 20 else "")
        svg_lines.append(
            f'    <text x="12" y="42" font-size="13" font-weight="700" fill="{theme["text_main"]}">{escape_xml(display_name)}</text>'
        )

        # Subtitle: Domain / Path
        path_str = n.get("path", "")
        domain_str = n.get("domain", "")
        if path_str:
            sub = path_str
        elif domain_str and domain_str != "root":
            sub = f"domain: {domain_str}"
        else:
            sub = "root module"

        sub_display = sub[:26] + ("…" if len(sub) > 26 else "")
        svg_lines.append(
            f'    <text x="12" y="60" font-size="10" fill="#64748B">{escape_xml(sub_display)}</text>'
        )

        svg_lines.append('  </g>')

    # 5. Legend at Bottom
    legend_y = height - 50
    svg_lines.append('  <!-- Legend -->')
    svg_lines.append(f'  <g id="legend" transform="translate(60, {legend_y})">')
    svg_lines.append('    <text x="0" y="16" font-size="11" font-weight="700" fill="#475569">STATUS:</text>')

    lx = 60
    for st, st_theme in STATUS_THEMES.items():
        svg_lines.append(
            f'    <rect x="{lx}" y="4" width="14" height="14" rx="3" fill="{st_theme["badge_bg"]}" stroke="{st_theme["stroke"]}" stroke-width="1.5" />'
        )
        svg_lines.append(
            f'    <text x="{lx + 20}" y="15" font-size="11" fill="#334155">{st_theme["label"]}</text>'
        )
        lx += len(st_theme["label"]) * 7 + 45

    # Edge legend
    svg_lines.append(f'    <text x="{lx + 20}" y="16" font-size="11" font-weight="700" fill="#475569">EDGES:</text>')
    lx += 80
    edge_legends = [("API Call", "api"), ("Import", "import"), ("Event Bus", "event"), ("Shared DB", "db-shared")]
    for elabel, etype in edge_legends:
        etheme = EDGE_THEMES[etype]
        dash_attr = f'stroke-dasharray="{etheme["dash"]}"' if etheme["dash"] != "none" else ""
        svg_lines.append(
            f'    <line x1="{lx}" y1="11" x2="{lx + 18}" y2="11" stroke="{etheme["stroke"]}" stroke-width="{etheme["width"]}" {dash_attr} />'
        )
        svg_lines.append(
            f'    <text x="{lx + 24}" y="15" font-size="11" fill="#334155">{elabel}</text>'
        )
        lx += len(elabel) * 6.5 + 40

    svg_lines.append('  </g>')

    svg_lines.append('</svg>')
    return "\n".join(svg_lines)


# ------------------------------------------------------------------------------
# Graphviz DOT Generator
# ------------------------------------------------------------------------------
def generate_dot(graph_data: dict) -> str:
    """Generate Graphviz .dot syntax for high-res PNG rendering."""
    nodes = graph_data.get("nodes", [])
    edges = graph_data.get("edges", [])
    project = graph_data.get("project", {})
    name = project.get("name", "Architecture")

    lines = [
        f'digraph "{re.sub(r"[^a-zA-Z0-9_]", "_", name)}" {{',
        '  rankdir="TB";',
        '  compound=true;',
        '  splines="spline";',
        '  bgcolor="#FFFFFF";',
        '  node [fontname="Segoe UI, Helvetica, Arial, sans-serif", shape="box", style="rounded,filled", margin="0.2,0.15"];',
        '  edge [fontname="Segoe UI, Helvetica, Arial, sans-serif", fontsize=9];',
        '',
    ]

    # Partition by tier
    tiers = {t: [] for t in range(5)}
    for n in nodes:
        t = classify_node_tier(n)
        tiers[t].append(n)

    for t, t_nodes in tiers.items():
        if not t_nodes:
            continue
        cluster_id = f"cluster_tier_{t}"
        tname = TIER_NAMES.get(t, f"Tier {t}")
        lines.append(f'  subgraph {cluster_id} {{')
        lines.append(f'    label="{tname}";')
        lines.append('    style="dashed";')
        lines.append('    color="#CBD5E1";')
        lines.append('    fontcolor="#64748B";')
        lines.append('    fontsize=11;')

        for n in t_nodes:
            nid = n["id"]
            nname = n.get("name", nid)
            status = n.get("status", "Unverified")
            theme = STATUS_THEMES.get(status, STATUS_THEMES["Unverified"])
            ntype = n.get("type", "module").upper()

            label = f"{{ [{ntype}] {nname} | {status} }}"
            lines.append(
                f'    "{nid}" [label="{label}", shape="record", fillcolor="{theme["fill"]}", color="{theme["stroke"]}", fontcolor="{theme["text_main"]}"];'
            )
        lines.append('  }')
        lines.append('')

    # Edges
    lines.append('  // Dependencies')
    for e in edges:
        src = e.get("source", "")
        tgt = e.get("target", "")
        etype = e.get("type", "api")
        label = e.get("label", "")
        theme = EDGE_THEMES.get(etype, EDGE_THEMES["api"])

        edge_attrs = [f'color="{theme["stroke"]}"']
        if theme["dash"] != "none":
            edge_attrs.append('style="dashed"')
        if label and label != f"{src}->{tgt}":
            clean_lbl = re.sub(r'["\n]', "", label)
            edge_attrs.append(f'label="{clean_lbl}"')
            edge_attrs.append(f'fontcolor="{theme["label_fg"]}"')

        attr_str = ", ".join(edge_attrs)
        lines.append(f'  "{src}" -> "{tgt}" [{attr_str}];')

    lines.append('}')
    return "\n".join(lines)


# ------------------------------------------------------------------------------
# Mermaid MMD Generator
# ------------------------------------------------------------------------------
def generate_mermaid(graph_data: dict) -> str:
    """Generate standalone Mermaid flowchart .mmd diagram."""
    nodes = graph_data.get("nodes", [])
    edges = graph_data.get("edges", [])

    lines = [
        "flowchart TB",
        "",
    ]

    # Partition by tier into subgraphs
    tiers = {t: [] for t in range(5)}
    for n in nodes:
        t = classify_node_tier(n)
        tiers[t].append(n)

    for t, t_nodes in tiers.items():
        if not t_nodes:
            continue
        tname = TIER_NAMES.get(t, f"Tier_{t}")
        clean_tid = f"Tier_{t}"
        lines.append(f'  subgraph {clean_tid} ["{tname}"]')
        for n in t_nodes:
            nid = n["id"]
            nname = n.get("name", nid)
            status = n.get("status", "Unverified")
            lines.append(f'    {nid}["{nname}<br/><small>[{status}]</small>"]')
        lines.append("  end")
        lines.append("")

    # Edges
    lines.append("  %% Dependencies")
    for e in edges:
        src = e.get("source", "")
        tgt = e.get("target", "")
        etype = e.get("type", "api")
        label = e.get("label", "").strip("`").strip()

        arrow = "-->"
        if etype == "event":
            arrow = "-.-> "
        elif etype == "db-shared":
            arrow = "==> "

        if label and label != f"{src}->{tgt}":
            clean_lbl = re.sub(r'[\|"\[\]]', "", label)
            lines.append(f'  {src} {arrow}|"{clean_lbl}"| {tgt}')
        else:
            lines.append(f'  {src} {arrow} {tgt}')

    # Class definitions for styling
    lines.append("")
    lines.append("  %% Status Styles")
    lines.append("  classDef verified fill:#F0FDF4,stroke:#16A34A,stroke-width:2px,color:#14532D;")
    lines.append("  classDef inferred fill:#EFF6FF,stroke:#2563EB,stroke-width:2px,color:#1E3A8A;")
    lines.append("  classDef unverified fill:#F9FAFB,stroke:#9CA3AF,stroke-width:1.5px,color:#374151;")
    lines.append("  classDef stale fill:#FEF2F2,stroke:#DC2626,stroke-width:2px,color:#7F1D1D;")

    for n in nodes:
        st = n.get("status", "Unverified").lower()
        if st in ("verified", "inferred", "unverified", "stale"):
            lines.append(f"  class {n['id']} {st};")

    return "\n".join(lines)


# ------------------------------------------------------------------------------
# High-Level Visualizer Facade
# ------------------------------------------------------------------------------
def export_visualization(
    project_root: str = ".",
    fmt: str = "svg",
    output_path: str = "",
    include_sub_blueprints: bool = True,
) -> dict:
    """
    Export architecture visualization diagram in specified format.
    Returns dict with metadata: {status, output_file, format, node_count, edge_count, file_url}.
    """
    root = bluarc_paths.resolve_project_root(project_root) if bluarc_paths else Path(project_root).resolve()
    if not bluarc_paths and (root / "codebase-map.md").is_file():
        if root.name == "bluarc" and root.parent.name == "blu-result":
            root = root.parent.parent
        elif root.name == ".agents":
            root = root.parent

    # Acquire graph data
    if build_graph:
        graph = build_graph(root, include_sub_blueprints=include_sub_blueprints)
    else:
        # Fallback to direct call via python subprocess
        import subprocess
        script_dir = Path(__file__).resolve().parent
        ge_script = script_dir / "graph_export.py"
        cmd = [sys.executable, str(ge_script), "--path", str(root), "--format", "json"]
        if include_sub_blueprints:
            cmd.append("--include-sub-blueprints")
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"Failed to extract architecture graph: {proc.stderr}")
        graph = json.loads(proc.stdout)

    # Determine default output file
    ext_map = {"svg": ".svg", "dot": ".dot", "mermaid": ".mmd"}
    target_ext = ext_map.get(fmt.lower(), ".svg")

    if not output_path:
        if bluarc_paths:
            out_dir = bluarc_paths.get_state_dir(root)
        else:
            new_dir = root / "blu-result" / "bluarc"
            legacy_dir = root / ".agents"
            out_dir = new_dir if ((new_dir / "codebase-map.md").is_file() or not (legacy_dir / "codebase-map.md").is_file()) else legacy_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        target_file = out_dir / f"architecture{target_ext}"
    else:
        target_file = Path(output_path).resolve()
        target_file.parent.mkdir(parents=True, exist_ok=True)

    # Generate content based on format
    fmt_lower = fmt.lower()
    if fmt_lower == "dot":
        content = generate_dot(graph)
    elif fmt_lower == "mermaid":
        content = generate_mermaid(graph)
    else:
        content = generate_svg(graph)

    # Write output file
    target_file.write_text(content, encoding="utf-8")

    # Generate local file link
    file_uri = target_file.as_uri()

    return {
        "status": "success",
        "format": fmt_lower,
        "output_file": str(target_file),
        "file_uri": file_uri,
        "node_count": len(graph.get("nodes", [])),
        "edge_count": len(graph.get("edges", [])),
        "project_name": graph.get("project", {}).get("name", root.name),
    }


def main():
    parser = argparse.ArgumentParser(
        description="bluarc Architecture Visualizer Engine — Generate SVG, DOT, or Mermaid diagrams."
    )
    parser.add_argument("--path", default=".", help="Project directory or blueprint path")
    parser.add_argument("--format", choices=["svg", "dot", "mermaid"], default="svg", help="Output format (default: svg)")
    parser.add_argument("--output", default="", help="Custom output file path")
    parser.add_argument("--no-sub-blueprints", action="store_true", help="Exclude sub-blueprints")

    args = parser.parse_args()

    try:
        res = export_visualization(
            project_root=args.path,
            fmt=args.format,
            output_path=args.output,
            include_sub_blueprints=not args.no_sub_blueprints,
        )
        print("=" * 60)
        print(" bluarc v2.0.0 — Architecture Visualizer")
        print("=" * 60)
        print(f"Project:      {res['project_name']}")
        print(f"Nodes:        {res['node_count']} modules")
        print(f"Edges:        {res['edge_count']} dependencies")
        print(f"Format:       {res['format'].upper()}")
        print(f"Output File:  {res['output_file']}")
        print(f"Direct Link:  {res['file_uri']}")
        print("=" * 60)
        print("✔ Visualization generated successfully.")
    except Exception as exc:
        print(f"[ERR] Failed to generate visualization: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
