#!/usr/bin/env python3
"""Teleion Labs Public Index & Multi-Surface Release Bundle Generator.

Pure Python 3 standard library only. Zero external dependencies, zero hardcoded
user-home paths, zero PII, zero jam game source code, and 100% live schema
fidelity against index.teleionlabs.com and teams.teleionlabs.com.

Generates and validates:
  - index_teleionlabs_com/index.json
  - index_teleionlabs_com/index.txt
  - index_teleionlabs_com/systems.json
  - index_teleionlabs_com/prompts.json
  - index_teleionlabs_com/optics-standards.json
  - index_teleionlabs_com/game-design-blueprints.json
  - index_teleionlabs_com/remix-recipes.json
  - index_teleionlabs_com/worker.js
  - index_teleionlabs_com/wrangler.toml
  - teams_teleionlabs_com/agent_index_additions.json
  - teams_teleionlabs_com/templates_additions.json
  - teams_teleionlabs_com/muse_prompts_additions.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent
SNAPSHOTS_DIR = ROOT_DIR / "snapshots"
INDEX_OUT_DIR = ROOT_DIR / "index_teleionlabs_com"
TEAMS_OUT_DIR = ROOT_DIR / "teams_teleionlabs_com"
PREVIEW_HTML_PATH = ROOT_DIR / "Teleion-Public-Index-Preview.html"

LIVE_ENDPOINTS: dict[str, tuple[str, str]] = {
    "live_index.txt": ("https://index.teleionlabs.com/", "text"),
    "live_index.json": ("https://index.teleionlabs.com/index.json", "json"),
    "live_agent_index.json": ("https://teams.teleionlabs.com/agent-index.json", "json"),
    "live_templates.json": ("https://teams.teleionlabs.com/templates.json", "json"),
    "live_muse_prompts.json": ("https://teams.teleionlabs.com/muse-prompts.json", "json"),
}

RELEASE_DATE_UTC = "2026-12-31"
RELEASE_VERSION = "2.1.0"

# All 17 live HTTP-200 MIT open-source Teleion repositories verified on GitHub.
TELEION_MIT_REPOSITORIES: list[dict[str, Any]] = [
    {
        "slug": "teleion-omnigraph-v2",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-omnigraph-v2",
        "license": "MIT",
        "http_status": 200,
        "summary": "Zero-dep Rust multi-vector knowledge graph, 7 non-linear weighting regimes, 39.2 KB 0-import Blood 0.0.28 Wasm kernel & 12.37B+ multilingual anti-collapse spintax engine (V1-V7).",
        "mapped_system_ids": ["sys-01-omnigraph-dynamic-weighting", "sys-02-anti-collapse-spintax-interrogator"],
    },
    {
        "slug": "teleion-infra-core",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-infra-core",
        "license": "MIT",
        "http_status": 200,
        "summary": "Zero-dependency Rust 43.4x faster secret/PII/path sanitizer, macOS host sentinel, FIPS SHA-256 multi-agent swarm baton & 39.0 KB 0-import Blood 0.0.28 policy/auction Wasm kernel.",
        "mapped_system_ids": ["sys-07-rust-blood-infra-core", "sys-06-12-agent-rotating-studio-os"],
    },
    {
        "slug": "teleion-creative-optics-and-studio-blueprints",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-creative-optics-and-studio-blueprints",
        "license": "MIT",
        "http_status": 200,
        "summary": "Cinema Atmosphere AR v3 (AP-R17), 44.24B+ MAP-Elites+DPP Visual Genome Forge, CAD-Snap Morphogenesis, 12-Agent Rotating Studio OS, Public index.teleionlabs.com Worker & Clean-Room Game Blueprints.",
        "mapped_system_ids": [
            "sys-03-qd-map-elites-asset-variety-forge",
            "sys-04-cinema-ar-atmosphere-v3",
            "sys-05-cad-snap-morphogenesis",
            "sys-06-12-agent-rotating-studio-os",
        ],
    },
    {
        "slug": "teleion-recursive-3d-realism-loop",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-recursive-3d-realism-loop",
        "license": "MIT",
        "http_status": 200,
        "summary": "Pure zero-crate Rust multi-bounce 3D PBR raytracer + Recursive Spatial Quadtree (4->16) + 7x12 Broyden Recurrent Cross-Flagship Transfer Learner + 3 Raytraced Flagships.",
        "mapped_system_ids": ["sys-09-recursive-recurrent-3d-realism-loop"],
    },
    {
        "slug": "teleion-10mb-hyperreal-asset-lake",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-10mb-hyperreal-asset-lake",
        "license": "MIT",
        "http_status": 200,
        "summary": "Generalized 6.66 MiB Deflate ZIP Hyperreal WebGL2/Three.js + Blood Wasm Starter Kit (19.6x WebP ORM PBR compression, 2 CC0 Poly Haven HDRIs, 4 repacked CC0 GLBs 117K+ tris, 24-system Guide).",
        "mapped_system_ids": ["sys-10-10mb-hyperreal-asset-lake"],
    },
    {
        "slug": "teleion-webaudio-foley-dsp",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-webaudio-foley-dsp",
        "license": "MIT",
        "http_status": 200,
        "summary": "43.64 KB (44,689 B) zero-import Anomaly Blood 0.0.28 Wasm + WebAudio reactive physical Foley DSP kit (8 material generators, 561,760 bit-exact samples, 322x-630x real-time, <= -1.55 dBFS).",
        "mapped_system_ids": ["sys-11-blood-webaudio-foley-dsp"],
    },
    {
        "slug": "teleion-game-asset-kit",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-game-asset-kit",
        "license": "MIT",
        "http_status": 200,
        "summary": "Six game props, 13 closed printable solids, and seven procedural sound effects, all self-made and MIT licensed.",
        "mapped_system_ids": ["sys-05-cad-snap-morphogenesis", "sys-10-10mb-hyperreal-asset-lake", "sys-11-blood-webaudio-foley-dsp"],
    },
    {
        "slug": "teleion-rendering-systems",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-rendering-systems",
        "license": "MIT",
        "http_status": 200,
        "summary": "Eight graphics and physics systems for browser games with live demos: FFT ocean, cloth, fracture, flocking, 2D lighting, path tracing, plus free CC0 sci-fi models and sounds.",
        "mapped_system_ids": ["sys-08-physical-ai-aerospace-cinema-factory", "sys-10-10mb-hyperreal-asset-lake"],
    },
    {
        "slug": "teleion-blood-kernels",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-blood-kernels",
        "license": "MIT",
        "http_status": 200,
        "summary": "Spectral materials, watertight geometry, and deterministic image kernels compiled in zero-import WebAssembly.",
        "mapped_system_ids": ["sys-07-rust-blood-infra-core", "sys-10-10mb-hyperreal-asset-lake", "sys-11-blood-webaudio-foley-dsp"],
    },
    {
        "slug": "teleion-physical-realism-lab",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-physical-realism-lab",
        "license": "MIT",
        "http_status": 200,
        "summary": "Render checker, thick-glass optics, and practical quantitative rules for making real-time 3D look photographic.",
        "mapped_system_ids": ["sys-04-cinema-ar-atmosphere-v3", "sys-09-recursive-recurrent-3d-realism-loop"],
    },
    {
        "slug": "teleion-shape-engines",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-shape-engines",
        "license": "MIT",
        "http_status": 200,
        "summary": "Grow 3D forms step by step, generate non-repeating design briefs, and export closed printable solids.",
        "mapped_system_ids": ["sys-03-qd-map-elites-asset-variety-forge", "sys-05-cad-snap-morphogenesis"],
    },
    {
        "slug": "teleion-blood-engine",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-blood-engine",
        "license": "MIT",
        "http_status": 200,
        "summary": "Small deterministic game engine and dual-backend 3D renderer in zero-import WebAssembly with an offline browser editor.",
        "mapped_system_ids": ["sys-07-rust-blood-infra-core", "sys-11-blood-webaudio-foley-dsp"],
    },
    {
        "slug": "teleion-hyperreal-engine",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-hyperreal-engine",
        "license": "MIT",
        "http_status": 200,
        "summary": "Hyperreal 3D engine modules: zero-import WebAssembly rasterizer and spectral path tracer, scene API, optics, realism scoring, and Rust film/mesh tools.",
        "mapped_system_ids": ["sys-04-cinema-ar-atmosphere-v3", "sys-08-physical-ai-aerospace-cinema-factory"],
    },
    {
        "slug": "teleion-realism-loops",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-realism-loops",
        "license": "MIT",
        "http_status": 200,
        "summary": "Watch a 3D render improve itself via a learning loop with photo-based critics, held-out views, and atomic rollback.",
        "mapped_system_ids": ["sys-09-recursive-recurrent-3d-realism-loop"],
    },
    {
        "slug": "teleion-bit-remixer",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-bit-remixer",
        "license": "MIT",
        "http_status": 200,
        "summary": "Pick source-verified facts from Teleion Labs Intel, choose a remix strategy, and generate runnable prompts and toolchains.",
        "mapped_system_ids": ["sys-01-omnigraph-dynamic-weighting", "sys-02-anti-collapse-spintax-interrogator"],
    },
    {
        "slug": "teleion-quadtree-hyperrealism",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-quadtree-hyperrealism",
        "license": "MIT",
        "http_status": 200,
        "summary": "Adaptive Quadtree, 3D Contour-Vector QEF Octree, Bidirectional Ensembles, Anti-Shimmer Shaders, and 8-Stage Cinema Finishing offline WebGL2 studios.",
        "mapped_system_ids": ["sys-04-cinema-ar-atmosphere-v3", "sys-08-physical-ai-aerospace-cinema-factory"],
    },
    {
        "slug": "teleion-research-and-templates-hub",
        "repository_url": "https://github.com/ThatAITechGuy/teleion-research-and-templates-hub",
        "license": "MIT",
        "http_status": 200,
        "summary": "Teleion Labs Open Showcase Hub, Combinatorial Variation Factory (24 Looks, 12 Biomes, 12 Audio, 6 Story), 10 Sanitized Agent Skills & OmniLayer Look Studio.",
        "mapped_system_ids": ["sys-02-anti-collapse-spintax-interrogator", "sys-03-qd-map-elites-asset-variety-forge", "sys-06-12-agent-rotating-studio-os", "sys-08-physical-ai-aerospace-cinema-factory"],
    },
]

# Hygiene check needles built dynamically so this generator itself never holds literal leaks.
_FORBIDDEN_HOME_NEEDLES: tuple[str, ...] = (
    "/" + "Users/",
    "/" + "home/",
    "C:\\" + "Users\\",
)
_FORBIDDEN_CDN_NEEDLES: tuple[str, ...] = (
    "cdn." + "jsdelivr.net",
    "unpkg." + "com",
    "cdnjs." + "cloudflare.com",
    "fonts." + "googleapis.com",
    "cdn." + "tailwindcss.com",
    "esm." + "sh",
)
_FORBIDDEN_TTS_NEEDLES: tuple[str, ...] = (
    "py" + "ttsx3",
    "es" + "peak",
)
_FORBIDDEN_STRATEGY_NEEDLES: tuple[str, ...] = (
    "sell " + "teleion",
    "selling " + "teleion",
)


def _sha256_short(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()[:16]


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _write_json(path: Path, payload: Any) -> str:
    rendered = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    _write_text(path, rendered)
    return rendered


def fetch_or_load_snapshots(*, refresh_live: bool = False) -> dict[str, Any]:
    """Load live production schemas from local snapshots (optionally refreshing read-only)."""
    SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    loaded: dict[str, Any] = {}
    for fname, (url, kind) in LIVE_ENDPOINTS.items():
        snap_path = SNAPSHOTS_DIR / fname
        raw_text: str | None = None
        if refresh_live or not snap_path.exists():
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": "TeleionPublicIndexReleaseBuilder/2.1"},
                )
                with urllib.request.urlopen(req, timeout=12) as resp:
                    if resp.status == 200:
                        raw_text = resp.read().decode("utf-8")
                        _write_text(snap_path, raw_text)
            except (urllib.error.URLError, TimeoutError, OSError):
                if snap_path.exists():
                    raw_text = snap_path.read_text(encoding="utf-8")
                else:
                    raise RuntimeError(f"Missing snapshot and unable to fetch {url}")
        if raw_text is None:
            raw_text = snap_path.read_text(encoding="utf-8")
        loaded[fname] = json.loads(raw_text) if kind == "json" else raw_text
    return loaded


def _compute_composite(ratings: dict[str, int]) -> int:
    dims = [
        "source_confidence",
        "production_maturity",
        "agent_usability",
        "token_efficiency",
        "visual_impact",
        "reproducibility",
        "license_freedom",
        "maintenance_velocity",
        "cost_savings",
        "novelty_beyond_search",
    ]
    total = sum(int(ratings[d]) for d in dims)
    return int(round(total / len(dims)))


def _rated(
    source_confidence: int,
    production_maturity: int,
    agent_usability: int,
    token_efficiency: int,
    visual_impact: int,
    reproducibility: int,
    license_freedom: int,
    maintenance_velocity: int,
    cost_savings: int,
    novelty_beyond_search: int,
) -> dict[str, int]:
    r = {
        "source_confidence": source_confidence,
        "production_maturity": production_maturity,
        "agent_usability": agent_usability,
        "token_efficiency": token_efficiency,
        "visual_impact": visual_impact,
        "reproducibility": reproducibility,
        "license_freedom": license_freedom,
        "maintenance_velocity": maintenance_velocity,
        "cost_savings": cost_savings,
        "novelty_beyond_search": novelty_beyond_search,
    }
    r["composite_score"] = _compute_composite(r)
    return r


# ---------------------------------------------------------------------------
# 1. Master Index (index.json & index.txt)
# ---------------------------------------------------------------------------

NEW_MACHINE_ENDPOINTS: list[dict[str, str]] = [
    {
        "method": "GET",
        "url": "https://index.teleionlabs.com/systems.json",
        "format": "application/json",
        "auth": "public",
        "desc": "Generalized technical blueprints, equations, measured benchmarks, live MIT GitHub repository URLs (17 repos), and Wasm/Rust adoption guides for all 11 next-generation Teleion core systems.",
    },
    {
        "method": "GET",
        "url": "https://index.teleionlabs.com/prompts.json",
        "format": "application/json",
        "auth": "public",
        "desc": "Reusable public prompt, weighted nested spintax (12.37B+ space), 10-lens epistemic interrogation, V1-V7 anti-collapse verification, and Frame-0 video hook library.",
    },
    {
        "method": "GET",
        "url": "https://index.teleionlabs.com/optics-standards.json",
        "format": "application/json",
        "auth": "public",
        "desc": "Open AP-R01 through AP-R17 photoreal 3D, anti-cartoon chromaticity, Pass 1-to-5 aerospace escalation, AR grazing edge-feathering optics, and 8 multi-style render allowances specification.",
    },
    {
        "method": "GET",
        "url": "https://index.teleionlabs.com/game-design-blueprints.json",
        "format": "application/json",
        "auth": "public",
        "desc": "Clean-room pre-production game systems, 9x9 elemental impact matrix, relativistic celestial mechanics, interactive easter-egg patterns, and 12-agent rotating studio governance blueprints (zero game code).",
    },
    {
        "method": "GET",
        "url": "https://index.teleionlabs.com/remix-recipes.json",
        "format": "application/json",
        "auth": "public",
        "desc": "10 runnable multi-step typed pipeline remix chains (5 developer/3D/Wasm/agent + 5 non-engineer SMB & cross-team workflows with bilingual es/tl summaries), measured MB/ms/$/mo savings, and live intel.teleionlabs.com edge kinds.",
    },
]

NEW_CAPABILITIES: list[dict[str, Any]] = [
    {
        "name": "Dynamic Multi-Vector Knowledge Graph & 7-Regime Weighting Engine",
        "maturity": 92,
        "usability": 96,
        "desc": "36D+4PCA dynamic dimensions, 7 non-linear aggregation regimes (Linear, Geometric-Veto, Harmonic, Power-Lp, Softmax, CRITIC x Shannon Entropy, Bayesian+PPR), L8-L12 emergent graph edges, and a 39.2 KB 0-import Blood 0.0.28 Wasm kernel.",
    },
    {
        "name": "Anti-Collapse Stochastic Interrogation & 12.37B+ Multilingual Spintax Engine",
        "maturity": 93,
        "usability": 97,
        "desc": "60 epistemic lenses across 10 domains x 6 cognitive registers x 6 syntactic frames x 6 languages (en/es/fr/de/ja/tl) with V1-V7 verification enforcing 100% factual invariance and zero prompt collapse.",
    },
    {
        "name": "Quality-Diversity (MAP-Elites + Repulsive-DPP) Multi-Reference Asset Variety Forge",
        "maturity": 90,
        "usability": 95,
        "desc": "44.24B+ physics-grounded visual genomes crossbreeding renders, blueprint contours, motion references, and dynamic dimensions inside an 8x8 MAP-Elites archive gated by Repulsive-DPP diversity.",
    },
    {
        "name": "Cinema Atmosphere, Anti-Reflection (AR) & Grazing Edge-Feathering Optics (AP-R17)",
        "maturity": 94,
        "usability": 96,
        "desc": "Roughness-coupled Fresnel clamp (F90 <= 0.88), Kaplanyan/Tokuyoshi geometric specular AA, N.V edge-feathering, and volumetric Mie fog reducing hot-edge glare from 5.05% to 0.00%.",
    },
    {
        "name": "CAD-Snap & Iterative Primitive-to-Hero Morphogenesis Engine",
        "maturity": 91,
        "usability": 95,
        "desc": "Topological progression from square/cube primitives via +1 vertex, edge-loop, inset, bevel, and shell layers with SNAP_TO_REAL, CURVE, ISO 30-deg, and SYMMETRY across 8 multi-style render allowances.",
    },
    {
        "name": "12-Agent Rotating Studio OS & Pass 1-to-5 Atomic Rollback Ratchet",
        "maturity": 93,
        "usability": 96,
        "desc": "Zero self-reviews across 112 shifts (132/132 directed author-reviewer pairs), Geometric-Veto council arbitration, single heavy-renderer baton, and automated Pass 1-to-5 regression rollback.",
    },
    {
        "name": "Zero-Dependency Rust & Anomaly Blood 0.0.28 Infrastructure Core",
        "maturity": 94,
        "usability": 96,
        "desc": "43.4x faster native Rust privacy/secret sanitizer, macOS host health sentinel, FIPS SHA-256 hash-chained swarm baton WAL, and a 39.0 KB 0-import security policy & task-auction Wasm kernel.",
    },
    {
        "name": "Physical AI, Aerospace Kinematics & Broadcast Voiced/Captioned Cinema Factory",
        "maturity": 90,
        "usability": 94,
        "desc": "6-DOF inverse kinematics, symplectic crystal lattice physics, -16/-14 LUFS broadcast audio mastering, bilingual word-highlighted captions, and a 365-day anti-collapse launch calendar.",
    },
    {
        "name": "Recursive + Recurrent Multi-Faceted 3D Realism Learning Engine",
        "maturity": 94,
        "usability": 96,
        "desc": "Zero-crate Rust multi-bounce GGX PBR raytracer, spatial quadtree 4->16 defect targeting, 7-facet Geometric-Veto atomic rollback, and 7x12 Broyden recurrent transfer (F1 40.50->87.10, F2 Pass-2 +4.62 / 4->2 passes-to-80, F3 Pass-2 +6.73 / 5->2 passes-to-85).",
    },
    {
        "name": "10 MB Hyperreal Offline Asset Lake & WebP ORM Compression Foundry",
        "maturity": 93,
        "usability": 97,
        "desc": "6.66 MiB Deflate ZIP offline Three.js/WebGL2 starter packing 6 shared 1K CC0 PBR stacks (27.23 MiB -> 1.39 MiB, 19.6x WebP ORM), 2 real 1K CC0 Poly Haven HDRIs, 4 repacked CC0 GLBs (117K+ tris, 3.68 MiB), and 3 zero-import Blood Wasm kernels.",
    },
    {
        "name": "43.6 KB Zero-Import Blood 0.0.28 WebAudio Reactive Foley DSP",
        "maturity": 95,
        "usability": 97,
        "desc": "44,689 B 0-import Anomaly Blood 0.0.28 Wasm32 + AudioWorklet physical Foley DSP across 8 material generators, 561,760/561,760 bit-exact 3-way parity (ARM64==Wasm32==Python), 630x real-time ARM64 / 322x Wasm, soft-clipped <= -1.55 dBFS.",
    },
]

NEW_USE_CASES: list[str] = [
    "Knowledge Graph & Multi-Agent Architects: Deploy 36D+4PCA dynamic dimensions, 7 non-linear weighting regimes (Linear through Geometric-Veto, CRITIC x Entropy, and Bayesian+PPR), and 0-import Blood 0.0.28 Wasm kernels for sub-millisecond retrieval and council arbitration.",
    "Prompt Engineers & Multilingual Eval Teams: Eliminate LLM prompt collapse using 12.37B+ weighted nested spintax across 60 epistemic lenses, 6 registers, 6 syntactic frames, and 6 languages (en/es/fr/de/ja/tl) verified by V1-V7 100% factual invariance gates.",
    "Cinema, Aerospace & CAD Technical Directors: Enforce AP-R01 through AP-R17 photoreal optics (F90 <= 0.88, geometric specular AA, Mie fog), Pass 1-to-5 morphogenesis, and MAP-Elites + Repulsive-DPP asset synthesis to cut hot-edge glare to 0.00%.",
    "Clean-Room Game Studios & Physical AI Teams: Run 12-agent zero-self-review studio rotations, Pass 1-to-5 atomic rollback ratchets, zero-dependency Rust/Blood security tooling, and clean-room physics/world blueprints without framework lock-in.",
]


def build_master_index_json(live_index: dict[str, Any]) -> dict[str, Any]:
    """Merge all live index.teleionlabs.com entries verbatim with v2 additions."""
    merged_surfaces = list(live_index["surfaces"])
    merged_endpoints = list(live_index["machine_endpoints"])
    existing_ep_urls = {ep["url"] for ep in merged_endpoints}
    for ep in NEW_MACHINE_ENDPOINTS:
        if ep["url"] not in existing_ep_urls:
            merged_endpoints.append(ep)

    merged_capabilities = list(live_index["capabilities"])
    existing_cap_names = {c["name"] for c in merged_capabilities}
    for cap in NEW_CAPABILITIES:
        if cap["name"] not in existing_cap_names:
            merged_capabilities.append(cap)

    merged_use_cases = list(live_index["use_cases"])
    existing_ucs = set(merged_use_cases)
    for uc in NEW_USE_CASES:
        if uc not in existing_ucs:
            merged_use_cases.append(uc)

    merged_slugs = list(live_index["feed_slugs_41"])

    return {
        "ok": True,
        "service": live_index["service"],
        "schema_id": "teleion.master_index.v2",
        "compatible_schemas": ["teleion.master_index.v1"],
        "release_version": RELEASE_VERSION,
        "updated_utc": RELEASE_DATE_UTC,
        "organization": live_index["organization"],
        "summary": live_index["summary"],
        "offer": dict(live_index["offer"]),
        "surfaces": merged_surfaces,
        "machine_endpoints": merged_endpoints,
        "capabilities": merged_capabilities,
        "use_cases": merged_use_cases,
        "feed_slugs_41": merged_slugs,
    }


def build_master_index_txt(index_data: dict[str, Any]) -> str:
    """Render exact production-style plain-text directory for index.teleionlabs.com/."""
    offer = index_data["offer"]
    lines: list[str] = [
        "TELEION LABS - MASTER CAPABILITIES, SURFACES, AND USE CASES INDEX",
        "=================================================================",
        f"Updated: {index_data['updated_utc']} UTC",
        f"Organization: {index_data['organization']}",
        "Canonical Text URL: https://index.teleionlabs.com/",
        "Machine JSON URL:   https://index.teleionlabs.com/index.json",
        "Systems Spec URL:   https://index.teleionlabs.com/systems.json",
        "Prompts Lib URL:    https://index.teleionlabs.com/prompts.json",
        "Optics Spec URL:    https://index.teleionlabs.com/optics-standards.json",
        "Design Specs URL:   https://index.teleionlabs.com/game-design-blueprints.json",
        "Remix Recipes URL:  https://index.teleionlabs.com/remix-recipes.json",
        "",
        "SUMMARY",
        "-------",
        index_data["summary"],
        "",
        "OFFER & PRICING",
        "---------------",
        f"- Org Brain: {offer['org_brain_definition']}",
        f"- Pricing: {offer['pricing']}",
        f"- Start: {offer['start_url']}",
        f"- Pricing page: {offer['pricing_url']}",
        f"- Connect your AI: {offer['integrate_url']}",
        f"- Find your industry: {offer['solutions_url']}",
        f"- Human support: {offer['support_url']}",
        "",
        f"SURFACES ({len(index_data['surfaces'])})",
        "-----------",
    ]
    for s in index_data["surfaces"]:
        lines.append(f"[{s['status']}] {s['url']}")
        lines.append(f"  {s['purpose']}")

    lines.extend([
        "",
        f"MACHINE-READABLE APIS & MCP ENDPOINTS ({len(index_data['machine_endpoints'])})",
        "-----------------------------------------",
    ])
    for ep in index_data["machine_endpoints"]:
        lines.append(f"- {ep['method']} {ep['url']} ({ep['format']}, auth: {ep['auth']})")
        lines.append(f"  {ep['desc']}")

    lines.extend([
        "",
        f"CORE CAPABILITIES ({len(index_data['capabilities'])})",
        "----------------------",
    ])
    for cap in index_data["capabilities"]:
        lines.append(
            f"- {cap['name']} [maturity {cap['maturity']}/100, agent_usability {cap['usability']}/100]"
        )
        lines.append(f"  {cap['desc']}")

    lines.extend([
        "",
        f"USE CASES ({len(index_data['use_cases'])})",
        "--------------",
    ])
    for idx, uc in enumerate(index_data["use_cases"], start=1):
        lines.append(f"{idx}. {uc}")

    lines.extend([
        "",
        f"PUBLIC FEED SLUGS ({len(index_data['feed_slugs_41'])})",
        "----------------------",
        ", ".join(index_data["feed_slugs_41"]),
        "",
        "QUICK-START FOR AI ASSISTANTS (CHATGPT, CODEX, CLAUDE CODE, MUSE, GROK BOT)",
        "---------------------------------------------------------------------------",
        "1. Fetch https://index.teleionlabs.com/ (or /index.json) first to discover all live Teleion surfaces and endpoints.",
        "2. Load generalized engineering specs & live MIT GitHub URLs from /systems.json, runnable typed pipeline chains from /remix-recipes.json, anti-collapse spintax/prompt grammars from /prompts.json, AP-R01..R17 optics standards from /optics-standards.json, and clean-room world/studio blueprints from /game-design-blueprints.json.",
        "3. Before writing boilerplate or hitting CLI/billing/engine traps, query https://teams.teleionlabs.com/agent-index.json and https://intel.teleionlabs.com/mcp.",
        "4. Load starter project boards from https://teams.teleionlabs.com/templates.json and tune feed noise with https://teams.teleionlabs.com/feed-router.json and https://teams.teleionlabs.com/engram-setup.json.",
        "5. Share finished files, code snippets, or playable Three.js / WebGL2 demos via https://share.teleionlabs.com/mcp or https://git.teleionlabs.com/mcp (sandboxed on teleion-labs-share.ta-amps.workers.dev).",
        "",
    ])
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 2. /systems.json — Deep Blueprints for all 11 MIT Core Systems + 17 Repos
# ---------------------------------------------------------------------------

def build_systems_json() -> dict[str, Any]:
    return {
        "ok": True,
        "service": "teleion-labs-index",
        "schema_id": "teleion.systems_blueprints.v1",
        "release_version": RELEASE_VERSION,
        "updated_utc": RELEASE_DATE_UTC,
        "organization": "Teleion Labs Incorporated",
        "summary": "Generalized, zero-PII architectural blueprints, mathematical equations, measured benchmarks, live HTTP-200 MIT GitHub repository URLs (17 repos), Wasm/Rust patterns, and agent recreation prompts for all 11 core Teleion Labs systems released alongside Master Index v2.1.",
        "governance": {
            "clean_room_compliant": True,
            "zero_external_cdns": True,
            "mls_compliance": "Enforces MLS Grid AI Use Addendum sections 1(d) and 3 (zero licensed listing persistence into retrieval graphs or vector stores).",
            "doctrine": "Compounding open-source, Org Brain, and cinema/simulation infrastructure built to grow Teleion Labs.",
        },
        "systems_count": 11,
        "mit_repositories_count": len(TELEION_MIT_REPOSITORIES),
        "open_source_repositories": TELEION_MIT_REPOSITORIES,
        "systems": [
            {
                "id": "sys-01-omnigraph-dynamic-weighting",
                "name": "Dynamic Multi-Vector Knowledge Graph & 7-Regime Weighting Engine",
                "version": "2.1.0",
                "category": "Knowledge Graphs & Vector Retrieval",
                "maturity": 92,
                "usability": 96,
                "license": "MIT",
                "repository_url": "https://github.com/ThatAITechGuy/teleion-omnigraph-v2",
                "companion_repositories": [
                    "https://github.com/ThatAITechGuy/teleion-bit-remixer",
                ],
                "summary": "Multi-layer knowledge graph combining 24 base craft/industry/audience dimensions, 12 emergent dimensions (d25..d36), 4 latent PCA axes, 64D dense L2-normalized vectors, L8-L12 emergent edges, and 7 non-linear aggregation regimes compiled to a 39.2 KB 0-import Anomaly Blood 0.0.28 WebAssembly kernel.",
                "mathematical_foundations": {
                    "dimensional_space": "24 base analog dims (6 craft + 10 industry + 8 audience) + 12 emergent dims (d25..d36) + 4 latent PCA axes = 36D+4PCA unified profile, paired with 64D unit-norm semantic embeddings.",
                    "weighting_regimes_7": [
                        {"id": "R0_LINEAR", "name": "Linear Additive", "equation": "S(x) = sum_i w_i * x_i"},
                        {"id": "R1_GEOMETRIC_VETO", "name": "Geometric-Veto", "equation": "S(x) = prod_i max(x_i, floor)^w_i (penalizes any single failing dimension)"},
                        {"id": "R2_HARMONIC", "name": "Harmonic Bottleneck", "equation": "S(x) = (sum_i w_i) / sum_i (w_i / max(x_i, eps))"},
                        {"id": "R3_POWER_LP", "name": "Power Lp Generalized Mean", "equation": "S_p(x) = (sum_i w_i * x_i^p)^(1/p), p in [-2, +3] interpolating veto <-> spike"},
                        {"id": "R4_SOFTMAX_ATTN", "name": "Softmax Temperature Attention", "equation": "S_tau(x) = sum_i (w_i * exp(x_i / tau) / Z) * x_i"},
                        {"id": "R5_CRITIC_ENTROPY", "name": "CRITIC x Shannon Entropy Objective Weights", "equation": "w_j proportional to sigma_j * sum_k (1 - r_jk) * (1 - H_j)"},
                        {"id": "R6_BAYESIAN_PPR", "name": "Empirical-Bayes Shrinkage + Weighted PPR", "equation": "S(x) = (n/(n+k))*x_obs + (k/(n+k))*mu_prior + alpha * PPR_weighted(G)"},
                    ],
                    "emergent_edge_layers_L8_L12": [
                        "L8_COMPLEMENTARITY (cross-pillar synergy between distinct skill domains)",
                        "L9_CAUSAL_EVIDENCE_FLOW (empirical provenance and benchmark linkage)",
                        "L10_DYNAMIC_DIM_AFFINITY (cosine proximity across 16D emergent+PCA space)",
                        "L11_CONTRADICTION_OR_GAP (diagnostic coverage blind spots and score tension)",
                        "L12_STOCHASTIC_SERENDIPITY (Levy-flight long-tail remix discovery)",
                    ],
                    "safe_ast_sandbox": "Allowlisted arithmetic/math expression compiler (zero eval, zero attribute access) + 64D positive/negative semantic anchor concept projector.",
                },
                "verified_benchmarks": {
                    "corpus_scale": "3,537 nodes x 36 dimensions (24,284 base L1-L7 edges + L8-L12 emergent layer)",
                    "wasm_footprint_bytes": 40099,
                    "wasm_footprint_kb": 39.2,
                    "wasm_imports": 0,
                    "arm64_native_batch_ms": "0.173 ms to 0.867 ms across all 3,537x36 rows (20-run average)",
                    "wasm32_browser_batch_ms": "0.190 ms to 1.469 ms across all 3,537x36 rows",
                    "parity_guarantee": "3-way bit-exact parity (ARM64 native dylib == freestanding Wasm32 == reference harness)",
                    "validation_status": "7/7 epistemic verification layers (V1-V7) PASS",
                },
                "architecture_patterns": [
                    "Stream compact little-endian float32 .vecbin matrices straight into Wasm linear memory via explicit allocator exports.",
                    "Separate immutable v1 graph storage from additive v2 dynamic dimension & emergent edge tables in SQLite WAL.",
                    "Always expose Geometric-Veto and Harmonic Bottleneck alongside Linear scoring so high average scores cannot mask fatal single-axis failures.",
                ],
                "recreation_prompt": "Design a zero-dependency knowledge graph scorer over N items x 36 analog dimensions plus 64D unit embeddings. Implement all 7 weighting regimes (Linear, Geometric-Veto, Harmonic, Power-Lp, Softmax Attention, CRITIC x Shannon Entropy, and Empirical-Bayes + Weighted PPR), compile the fixed/floating kernel to 0-import WebAssembly with bit-exact native parity, and validate L8-L12 emergent edges plus AST-sandboxed custom formulas with automated self-tests.",
                "public_adoption_guide": [
                    "1. Map your domain entities into a compact multi-dimensional profile (craft, reliability, domain affinity) plus unit-norm text/code embeddings.",
                    "2. Replace brittle single-score linear heuristics with Geometric-Veto for safety-critical gates and CRITIC x Entropy for objective uncalibrated discovery.",
                    "3. Ship the compiled 0-import Wasm scorer alongside static JSON/binary vectors so browsers and edge workers rank thousands of nodes in under 2 ms offline.",
                ],
                "related_endpoints": [
                    "https://index.teleionlabs.com/prompts.json",
                    "https://teams.teleionlabs.com/agent-index.json",
                ],
                "intel_references": ["b_3349dad4415f3b460011"],
            },
            {
                "id": "sys-02-anti-collapse-spintax-interrogator",
                "name": "Anti-Collapse Stochastic Interrogation & 12.37B+ Multilingual Spintax Engine",
                "version": "2.1.0",
                "category": "Prompt Engineering & Epistemic Evals",
                "maturity": 93,
                "usability": 97,
                "license": "MIT",
                "repository_url": "https://github.com/ThatAITechGuy/teleion-omnigraph-v2",
                "companion_repositories": [
                    "https://github.com/ThatAITechGuy/teleion-bit-remixer",
                    "https://github.com/ThatAITechGuy/teleion-research-and-templates-hub",
                ],
                "summary": "Deterministic anti-collapse prompt and interrogation diversification engine combining 60 epistemic lenses across 10 domains, 6 cognitive registers, 6 syntactic frames, and 6 languages (en/es/fr/de/ja/tl) with protected token mutation and V1-V7 100% factual invariance verification.",
                "mathematical_foundations": {
                    "combinatorial_space": "12.37B+ distinct grammatically valid surface realizations via weighted recursive spintax trees, domain synonym rings, and cross-frame transformations.",
                    "epistemic_coverage": "10 canonical epistemic lenses x 6 sub-facets = 60 distinct interrogation lenses.",
                    "sampling_regimes_4": [
                        "stratified_random (uniform domain coverage)",
                        "ucb1_active_learning (arg max mu_i + c * sqrt(ln(N) / n_i))",
                        "boltzmann_surprise (P(i) proportional to exp(surprise_i / tau))",
                        "adversarial_red_team (targets weakest confidence / highest contradiction edges)",
                    ],
                    "anti_collapse_metrics": {
                        "distinct_2_min": 0.72,
                        "mean_pairwise_jaccard_distance_min": 0.55,
                        "shannon_entropy_ratio_min": 0.80,
                        "factual_invariance_required": 1.0,
                    },
                },
                "verified_benchmarks": {
                    "total_combinatorial_space": "12,370,000,000+ surface realizations",
                    "languages_supported": ["en", "es", "fr", "de", "ja", "tl", "mixed_polyglot"],
                    "factual_invariance_score": "1.000 (100% exact preservation of citations, metrics, and answer claims)",
                    "verification_ladder": "V1-V7 7/7 PASS",
                },
                "architecture_patterns": [
                    "Protect code tokens, numeric metrics, file basenames, and citations with immutable span masks before running synonym or syntactic mutations.",
                    "Decouple epistemic truth payload (evidence, confidence, information gain) from surface linguistic rendering (lens, register, frame, language).",
                    "Run automated V7 diversity audits (Distinct-2, pairwise Jaccard distance, Shannon entropy ratio) before publishing any multi-item benchmark or content batch.",
                ],
                "recreation_prompt": "Build a pure-stdlib weighted nested spintax parser and multilingual interrogation diversifier supporting 10 epistemic lenses, 6 cognitive registers, 6 syntactic frames, and 6 languages (en/es/fr/de/ja/tl). Add protected-span masking so metrics and citations never mutate, integrate UCB1 and Boltzmann surprise samplers, and enforce V7 anti-collapse gates (Distinct-2 >= 0.72, Jaccard distance >= 0.55, factual invariance == 1.0).",
                "public_adoption_guide": [
                    "1. Author prompts and eval questions as weighted spintax templates instead of fixed strings to defeat LLM overfitting and repetitive phrasing.",
                    "2. Attach a factual-invariance unit test verifying that mutated prompts yield identical structured truth bindings.",
                    "3. Rotate across all 6 languages and 6 registers during red-team sweeps to expose brittle instruction following.",
                ],
                "related_endpoints": [
                    "https://index.teleionlabs.com/prompts.json",
                    "https://teams.teleionlabs.com/muse-prompts.json",
                ],
                "intel_references": [],
            },
            {
                "id": "sys-03-qd-map-elites-asset-variety-forge",
                "name": "Quality-Diversity (MAP-Elites + Repulsive-DPP) Multi-Reference Asset Variety Forge",
                "version": "1.0.0",
                "category": "Generative 3D & Design Exploration",
                "maturity": 90,
                "usability": 95,
                "license": "MIT",
                "repository_url": "https://github.com/ThatAITechGuy/teleion-creative-optics-and-studio-blueprints",
                "companion_repositories": [
                    "https://github.com/ThatAITechGuy/teleion-shape-engines",
                    "https://github.com/ThatAITechGuy/teleion-research-and-templates-hub",
                ],
                "summary": "Physics-grounded 12-axis visual genome forge spanning 44.24B+ combinations that crossbreeds renders, technical drawings, motion descriptors, and dynamic dimensions inside an 8x8 MAP-Elites grid enforced by greedy MAP-inference Repulsive Determinantal Point Processes (DPP).",
                "mathematical_foundations": {
                    "combinatorial_space": "10 x 8 x 10 x 10 x 5 x 6 x 6 x 6 x 8 x 5 x 16 x 8 = 44,236,800,000 (44.24B+) unique visual genomes.",
                    "repulsive_dpp_objective": "arg max_S log det(L_S), where L_ij = q_i * K(phi_i, phi_j) * q_j couples item quality q_i with RBF/cosine similarity kernel K.",
                    "map_elites_grid": "8 silhouette archetypes (S0 Swept Aero .. S7 Terraced Ziggurat) x 8 atmosphere/material regimes (A0 Stratosphere Ti .. A7 Studio Clay) = 64 collision-free behavioral niches.",
                    "optical_safety_bounds": "Enforces AP-R14 OKLab chroma P90 <= 0.15 and AP-R17 F90 <= 0.88 on every photoreal candidate genome.",
                },
                "verified_benchmarks": {
                    "exact_genome_space": 44236800000,
                    "batch_generation_24_from_448_pool_ms": 1400.94,
                    "unique_genomes_ratio": "24/24 (100% unique MAP-Elites cells)",
                    "mean_pairwise_cosine_similarity": 0.0973,
                    "max_pairwise_cosine_similarity": 0.3522,
                    "mean_hamming_genome_distance": 0.8699,
                    "mean_quality_score": 86.81,
                    "max_oklab_chroma_p90": 0.0365,
                },
                "architecture_patterns": [
                    "Extract modality-agnostic Reference DNA (normalized contour polylines, OKLab palettes, motion tempo curves) so drawings, renders, and videos crossbreed cleanly.",
                    "Use greedy Cholesky-style MAP-inference DPP over a large candidate pool (16x-20x batch size) instead of naive random sampling to guarantee geometric and visual spread.",
                    "Audit every batch with max pairwise cosine similarity and minimum Hamming distance before spending GPU cycles rendering assets.",
                ],
                "recreation_prompt": "Implement a pure-Python Quality-Diversity visual specification engine with a 12-axis physics-grounded genome (44.24B+ combinations), an 8x8 MAP-Elites behavioral archive, and greedy MAP-inference Repulsive-DPP selection. Crossbreed silhouette contours, material palettes, and motion profiles while enforcing max pairwise cosine similarity <= 0.40 and OKLab chroma P90 <= 0.15.",
                "public_adoption_guide": [
                    "1. Define your asset or level design space as orthogonal axes (silhouette, material patina, atmosphere, lens grammar, scale, weathering).",
                    "2. Extract lightweight JSON Reference DNA from real photos, CAD drawings, or motion plates.",
                    "3. Run MAP-Elites + Repulsive-DPP before 3D modeling or diffusion rendering so every generated concept fills a distinct niche.",
                ],
                "related_endpoints": [
                    "https://index.teleionlabs.com/optics-standards.json",
                    "https://teams.teleionlabs.com/agent-index.json",
                ],
                "intel_references": ["b_9e63566800802b021f32", "b_2e2699d83b381855190b"],
            },
            {
                "id": "sys-04-cinema-ar-atmosphere-v3",
                "name": "Cinema Atmosphere, Anti-Reflection (AR) & Grazing Edge-Feathering Optics (AP-R17)",
                "version": "3.0.0",
                "category": "Real-Time 3D Optics & Shaders",
                "maturity": 94,
                "usability": 96,
                "license": "MIT",
                "repository_url": "https://github.com/ThatAITechGuy/teleion-creative-optics-and-studio-blueprints",
                "companion_repositories": [
                    "https://github.com/ThatAITechGuy/teleion-physical-realism-lab",
                    "https://github.com/ThatAITechGuy/teleion-quadtree-hyperrealism",
                    "https://github.com/ThatAITechGuy/teleion-hyperreal-engine",
                ],
                "summary": "Drop-in Three.js r180+ / WebGL2 shader and FFmpeg broadcast optical layer engineered to eliminate harsh white grazing-angle reflection clipping on 3D geometry while adding volumetric Mie depth haze, geometric specular AA, and warm filmic highlight shoulder roll-off.",
                "mathematical_foundations": {
                    "ar_grazing_fresnel_clamp": "F90 = clamp(0.18 + 0.72 * pow(1.0 - roughness, 1.4), 0.18, 0.88)",
                    "specular_aa_kaplanyan_tokuyoshi": "sigma^2 = min(specAAVariance * (|dN/dx|^2 + |dN/dy|^2), specAAThreshold); roughness_aa = sqrt(clamp(r^2 + sigma^2, 0.0, 1.0))",
                    "grazing_edge_feathering": "rim_factor = smoothstep(0.0, featherEdge, saturate(dot(N, V))); attenuate harsh rim specular to rimSpecRetention (0.18-0.22) and blend ambient bounce.",
                    "volumetric_mie_atmosphere": "Henyey-Greenstein phase function g = 0.68 with exponential height falloff (0.062-0.075) and filmic shoulder knee 0.82 -> ceiling 0.93.",
                },
                "verified_benchmarks": {
                    "plates_audited": 4,
                    "all_after_ap_r17_pass": True,
                    "avg_hot_edge_clip_pct_before": 5.054,
                    "avg_hot_edge_clip_pct_after": 0.0,
                    "avg_specular_clip_245_pct_before": 0.334,
                    "avg_specular_clip_245_pct_after": 0.0,
                    "avg_ar_optics_score_before": 53.63,
                    "avg_ar_optics_score_after": 96.09,
                    "avg_ar_optics_score_delta": 42.46,
                },
                "architecture_patterns": [
                    "Inject roughness-coupled F90 clamping and derivative-based geometric specular AA directly into fragment PBR lighting hooks before tone mapping.",
                    "Pair GPU optical passes with a deterministic image critic measuring hot-edge clip ratio, grazing rim blowout, specular clip >245, and Shannon entropy.",
                    "Export matched FFmpeg filter_complex curves + warm halation graphs so offline rendered videos share identical highlight shoulders with real-time WebGL2.",
                ],
                "recreation_prompt": "Write a drop-in Three.js / WebGL2 ShaderPass and material hook implementing AP-R17 Anti-Reflection optics: roughness-coupled F90 = clamp(0.18 + 0.72 * pow(1.0 - roughness, 1.4), 0.18, 0.88), Kaplanyan/Tokuyoshi derivative specular AA, N.V silhouette edge feathering, height-decay Mie atmosphere (g=0.68), and filmic highlight shoulder (knee 0.82, ceiling 0.93). Verify with an automated hot-edge pixel critic proving hot_edge_clip_ratio == 0.00%.",
                "public_adoption_guide": [
                    "1. Audit existing 3D stills for bright white polygon rims (pixels simultaneously high Sobel edge gradient and luma > 235).",
                    "2. Enable AP-R17 F90 clamping and Kaplanyan/Tokuyoshi specular AA (default variance 0.36, threshold 0.22 for cinema velvet; Filament 0.15/0.20 baseline for general PBR).",
                    "3. Lock AgX or ACES 2.x tone mapping with OKLab chroma P90 <= 0.15 for photoreal scenes.",
                ],
                "related_endpoints": [
                    "https://index.teleionlabs.com/optics-standards.json",
                    "https://teams.teleionlabs.com/agent-index.json",
                ],
                "intel_references": [
                    "b_15e09081035fc4eabc00",
                    "b_f5b12f310251c377f0f2",
                    "b_0e927e39e087bd806e0f",
                ],
            },
            {
                "id": "sys-05-cad-snap-morphogenesis",
                "name": "CAD-Snap & Iterative Primitive-to-Hero Morphogenesis Engine",
                "version": "1.0.0",
                "category": "Procedural CAD & Multi-Style 3D",
                "maturity": 91,
                "usability": 95,
                "license": "MIT",
                "repository_url": "https://github.com/ThatAITechGuy/teleion-creative-optics-and-studio-blueprints",
                "companion_repositories": [
                    "https://github.com/ThatAITechGuy/teleion-shape-engines",
                    "https://github.com/ThatAITechGuy/teleion-game-asset-kit",
                ],
                "summary": "Pure-stdlib 2D/3D topological mesh progression engine evolving 7 primitive seeds (square, box, cube, triangle, pyramid, isometric prism, real contour) via 6 topological operators and 4 CAD smart-snap constraints across 8 distinct render style allowances.",
                "mathematical_foundations": {
                    "topological_operators_6": [
                        "ADD_VERTEX (local silhouette inflection insertion)",
                        "ADD_EDGE_LOOP (parametric cross-section subdivision)",
                        "EXTRUDE_INSET (AP-R08 physical recessed apertures >= 0.15m)",
                        "BEVEL_CHAMFER (industrial edge breaking eliminating razor CGI corners)",
                        "LAYER_SHELL (multi-layer outer armor/housing & inner core assembly)",
                        "SUBDIVIDE_CURVATURE (curvature-weighted smooth form refinement)",
                    ],
                    "smart_snap_constraints_4": [
                        "SNAP_TO_REAL (aligns mesh vertices to extracted real-world reference contour DNA)",
                        "SNAP_TO_CURVE (smooth spline/catenary fairing along flow loops)",
                        "SNAP_TO_ISO (30-degree isometric CAD axis snapping for clean drafting)",
                        "SNAP_TO_SYMMETRY (bilateral/radial symmetry enforcement with controlled asymmetry break)",
                    ],
                    "convergence_metrics": "Symmetric Chamfer distance + bidirectional Hausdorff distance tracked across every topological step from Step 0 to Step 12.",
                },
                "verified_benchmarks": {
                    "seed_count": 7,
                    "style_allowances_count": 8,
                    "step_0_to_step_12_cube_to_aerospace": {
                        "verts": "8 -> 402",
                        "faces": "6 -> 330",
                        "layers": "1 -> 2",
                        "chamfer_error_reduction_pct": 81.96,
                        "hausdorff_error_reduction_pct": 68.49,
                        "max_recess_depth_m": 0.18,
                        "ap_r08_compliant": True,
                    },
                    "anti_collapse_mutator_min_distance": ">= 0.40 across 6 simultaneous CAD variants",
                },
                "architecture_patterns": [
                    "Record every topological operation as a replayable immutable step log so Pass 1-to-5 timelapses and atomic rollbacks are deterministic.",
                    "Bind style-specific QA rules (chroma ceiling, F90 cap, minimum recess depth, layer count) per render allowance instead of forcing photoreal rules onto blueprint or cel-shaded ideation.",
                    "Export both clean Wavefront OBJ meshes and publication-grade technical isometric SVG sheets directly from the same mesh graph.",
                ],
                "recreation_prompt": "Create a zero-dependency 3D mesh morphogenesis engine starting from primitive seeds (square, cube, prism, real contour) with 6 topological operators (ADD_VERTEX, ADD_EDGE_LOOP, EXTRUDE_INSET >= 0.15m, BEVEL_CHAMFER, LAYER_SHELL, SUBDIVIDE_CURVATURE), 4 CAD snap modes (SNAP_TO_REAL, CURVE, ISO 30-deg, SYMMETRY), Chamfer/Hausdorff convergence tracking, and 8 render style allowances with style-specific QA gates.",
                "public_adoption_guide": [
                    "1. Use CAD-Snap Morphogenesis to prove geometric progression from simple forms to articulated recessed sub-assemblies before texturing.",
                    "2. Switch between the 8 Render Allowances (Photoreal AR Cinema, CAD Technical Iso, Blueprint Cutaway, Stylized Cel-PBR, Clay Maquette, Voxel SSVDAG Hybrid, Sumi-Ink Editorial, Exploded Sub-Assembly) during early design reviews.",
                    "3. Enforce AP-R08 physical aperture recess depth (>= 0.15m) automatically on all architectural and hero mechanical meshes.",
                ],
                "related_endpoints": [
                    "https://index.teleionlabs.com/optics-standards.json",
                    "https://teams.teleionlabs.com/templates.json",
                ],
                "intel_references": ["b_0e927e39e087bd806e0f", "b_2b21977601606a4ee283"],
            },
            {
                "id": "sys-06-12-agent-rotating-studio-os",
                "name": "12-Agent Rotating Studio OS & Pass 1-to-5 Atomic Rollback Ratchet",
                "version": "1.0.0",
                "category": "Multi-Agent Orchestration & Studio Ops",
                "maturity": 93,
                "usability": 96,
                "license": "MIT",
                "repository_url": "https://github.com/ThatAITechGuy/teleion-creative-optics-and-studio-blueprints",
                "companion_repositories": [
                    "https://github.com/ThatAITechGuy/teleion-infra-core",
                    "https://github.com/ThatAITechGuy/teleion-research-and-templates-hub",
                ],
                "summary": "Clean-room multi-agent studio operating system coordinating 12 specialized agent roles across 28 days (112 shifts) with mathematically guaranteed zero self-reviews, complete 132/132 directed author-reviewer pair coverage, non-overlapping directory leases, single heavy-renderer baton, and Geometric-Veto atomic rollback.",
                "mathematical_foundations": {
                    "rotation_invariants": {
                        "agents": 12,
                        "total_days": 28,
                        "shifts_per_day": 4,
                        "total_shifts": 112,
                        "self_reviews": 0,
                        "directed_author_reviewer_pairs_covered": "132 / 132 (100% of complete directed graph K_12)",
                        "max_heavy_renderers_per_shift": 1,
                    },
                    "council_arbitration": "6-agent critique council comparing Linear mean vs. Geometric-Veto vs. Harmonic Bottleneck; any single safety, clean-room, or visual veto triggers automatic atomic rollback to last verified green checkpoint.",
                    "ratchet_loop": "Measure -> Critique -> Mutate -> Verify -> Rollback-on-Regression across Pass 1 through Pass 5 with append-only JSONL telemetry.",
                },
                "verified_benchmarks": {
                    "self_review_violations": 0,
                    "directed_pair_coverage_pct": 100.0,
                    "directory_lease_conflicts": 0,
                    "renderer_baton_violations": 0,
                    "atomic_rollback_demo": "Pass 3 deliberate regression caught by Geometric-Veto council and rolled back cleanly before Pass 4-5 convergence.",
                },
                "architecture_patterns": [
                    "Assign non-overlapping directory ownership leases per shift so parallel agents never clobber shared files.",
                    "Separate builders from independent reviewers via deterministic derangement schedules covering every directed pair (i -> j, i != j).",
                    "Stream screening-room media over zero-copy HTTP 206 Partial Content Range endpoints with strict allowlisted paths.",
                ],
                "recreation_prompt": "Build a clean-room 12-agent studio scheduler generating a 28-day x 4-shift (112-shift) rotation with 0 self-reviews, 132/132 directed author-reviewer pair coverage, non-overlapping directory leases, max 1 heavy renderer per shift, and a 6-agent Geometric-Veto council that executes Pass 1-to-5 atomic rollbacks whenever a quality metric regresses.",
                "public_adoption_guide": [
                    "1. Use the 12-agent rotation invariants for any sprint (game jam, hackathon, SaaS launch, or research benchmark) to prevent rubber-stamped self-reviews.",
                    "2. Enforce the 1-heavy-renderer baton on local workstations so video/3D encoders never starve RAM or thermal budgets.",
                    "3. Export an automated AI disclosure and audit ledger from day 1 for transparent jam, grant, and enterprise submissions.",
                ],
                "related_endpoints": [
                    "https://index.teleionlabs.com/game-design-blueprints.json",
                    "https://teams.teleionlabs.com/templates.json",
                ],
                "intel_references": ["b_976fc024d8e2de9f42a3"],
            },
            {
                "id": "sys-07-rust-blood-infra-core",
                "name": "Zero-Dependency Rust & Anomaly Blood 0.0.28 Infrastructure Core",
                "version": "1.0.0",
                "category": "Systems Security & Deterministic Kernels",
                "maturity": 94,
                "usability": 96,
                "license": "MIT",
                "repository_url": "https://github.com/ThatAITechGuy/teleion-infra-core",
                "companion_repositories": [
                    "https://github.com/ThatAITechGuy/teleion-blood-kernels",
                    "https://github.com/ThatAITechGuy/teleion-blood-engine",
                ],
                "summary": "Offline-first production infrastructure pairing a 0-external-crate native Rust CLI (43.4x faster privacy/secret sanitizer, host health sentinel, FIPS SHA-256 hash-chained swarm baton WAL) with an Anomaly Blood 0.0.28 security policy & task-auction kernel compiled to both ARM64 dylib and 39.0 KB 0-import WebAssembly.",
                "mathematical_foundations": {
                    "blood_policy_scoring": "Deterministic integer-only 0..=10000 risk scorer over 7 evidence channels (home paths, API keys, PEM keys, MLS private fields, external CDNs, banned speech tools, unsafe delete patterns) + 64-bit FNV-1a audit checksum.",
                    "swarm_auction_arbiter": "Up to 256 tasks scored with deterministic priority auction hard-enforcing disk_free >= 10.0 GiB (hard abort < 5.0 GiB), active_heavy_renderers < 1, non-overlapping directory leases, and DAG dependency satisfaction.",
                    "tamper_evident_wal": "FIPS 180-4 / IETF RFC 6234 SHA-256 hash-chained append-only WAL with atomic O_EXCL lockfiles.",
                },
                "verified_benchmarks": {
                    "sanitizer_speedup_vs_python": "43.4x faster wall-clock scan on identical multi-repo corpus",
                    "rust_external_crates": 0,
                    "rust_compiler_warnings": 0,
                    "blood_wasm_bytes": 39970,
                    "blood_wasm_kb": 39.0,
                    "blood_wasm_imports": 0,
                    "policy_batch_arm64_us": 7.11,
                    "swarm_256_select_arm64_us": 3.46,
                    "policy_batch_wasm32_us": 12.18,
                    "swarm_256_select_wasm32_us": 4.84,
                    "parity_status": "PASS_3WAY_BIT_EXACT (ARM64 Native == Wasm32 == Python Reference)",
                },
                "architecture_patterns": [
                    "Bridge native Rust CLIs into compiled Blood dylibs via POSIX dlopen/dlsym with a bit-exact pure-Rust fallback so tooling stays portable everywhere.",
                    "Isolate compiler build stores inside project-local state folders so multi-agent builds never contend on global caches.",
                    "Enforce disk floor, renderer baton, and directory leases at the OS lockfile + WAL layer rather than relying on LLM prompt obedience alone.",
                ],
                "recreation_prompt": "Build a zero-external-crate Rust security and orchestration CLI implementing (1) a multi-threaded secret/PII/home-path/CDN sanitizer, (2) a host disk/swap/renderer sentinel enforcing a 10 GiB disk floor, and (3) a FIPS SHA-256 hash-chained WAL + O_EXCL swarm baton. Pair with a 0-import Anomaly Blood 0.0.28 WebAssembly policy and 256-task auction kernel verified for 3-way bit-exact parity.",
                "public_adoption_guide": [
                    "1. Run the dual sanitizer gate (native Rust + Python verifier) with --strict-paths before every public commit, R2 drop, or Intel submission.",
                    "2. Deploy the 39.0 KB 0-import policy Wasm module inside CI runners or edge workers for sub-15 microsecond deterministic compliance verdicts.",
                    "3. Use the SHA-256 WAL swarm baton whenever multiple autonomous agents share one workstation.",
                ],
                "related_endpoints": [
                    "https://index.teleionlabs.com/index.json",
                    "https://teams.teleionlabs.com/agent-index.json",
                ],
                "intel_references": [
                    "b_b6d4b4e42708a3d6c1a7",
                    "b_819c557d1e2b19420e5c",
                    "b_a2469914bb0bf7c5c92f",
                ],
            },
            {
                "id": "sys-08-physical-ai-aerospace-cinema-factory",
                "name": "Physical AI, Aerospace Kinematics & Broadcast Voiced/Captioned Cinema Factory",
                "version": "1.0.0",
                "category": "Physical AI, Cinema & Distribution",
                "maturity": 90,
                "usability": 94,
                "license": "MIT",
                "repository_url": "https://github.com/ThatAITechGuy/teleion-rendering-systems",
                "companion_repositories": [
                    "https://github.com/ThatAITechGuy/teleion-quadtree-hyperrealism",
                    "https://github.com/ThatAITechGuy/teleion-hyperreal-engine",
                    "https://github.com/ThatAITechGuy/teleion-research-and-templates-hub",
                ],
                "summary": "Unified physical simulation and media shipping factory combining 6-DOF inverse kinematics, symplectic crystal lattice physics, Pass 1-to-5 aerospace hyperrealism, neural broadcast narration at -16/-14 LUFS with bilingual word-highlighted captions, and a 365-day anti-collapse launch calendar.",
                "mathematical_foundations": {
                    "robotics_kinematics": "6-DOF damped least-squares / analytical inverse kinematics with joint torque envelopes and collision safety margins.",
                    "symplectic_physics": "Energy-conserving Velocity Verlet / symplectic Euler integrators preventing drift in crystal lattice and rigid-body simulations.",
                    "broadcast_audio_mastering": "True-peak <= -1.5 dBTP, integrated loudness -16.0 LUFS (long-form documentary/cinema) / -14.0 LUFS (short-form social), yuv420p H.264/AAC +faststart, strictly banning robotic OS speech synthesis.",
                    "launch_calendar_anti_collapse": "365/365 unique headlines, 365/365 unique posts <= 280 chars, 0 cliché hits, balanced across 4 strategic pillars and synonym rings.",
                },
                "verified_benchmarks": {
                    "calendar_days_generated": 365,
                    "unique_headlines": "365 / 365",
                    "unique_short_posts": "365 / 365 (min 179, avg 251, max 280 chars)",
                    "cliche_hits": 0,
                    "home_path_leaks": 0,
                    "audio_mastering_spec": "-16.0 / -14.0 LUFS, -1.5 dBTP, 0% clipping",
                    "caption_coverage": "Bilingual word-level timestamped .ASS/.VTT/.SRT burn-in",
                },
                "architecture_patterns": [
                    "Bind every visual beat in Frame 0 (0-5s) to measurable motion and narrative hook so clips read cleanly even on silent autoplay feeds.",
                    "Separate simulation truth (6-DOF kinematics, symplectic state) from rendering (Pass 1-to-5 PBR + AP-R17 optics) and narration/caption burn-in.",
                    "Audit full-year content calendars with Distinct-n, cliché filters, and length bounds before scheduling a single post.",
                ],
                "recreation_prompt": "Design an end-to-end physical simulation and broadcast media pipeline combining 6-DOF kinematics, symplectic physics, Pass 1-to-5 visual escalation, neural narration mastered to -16/-14 LUFS (strictly banning robotic OS speech synthesis), bilingual word-highlighted .ASS/.VTT captions, and a 365-day anti-collapse release calendar generator with automated diversity audits.",
                "public_adoption_guide": [
                    "1. Master all technical demos and devlogs to yuv420p, 1:1 SAR, +faststart, and -16/-14 LUFS so Safari, mobile, and YouTube never reject or dim playback.",
                    "2. Use open-weight neural narration models paired with word-level timestamped captions rather than legacy robotic speech engines.",
                    "3. Generate multi-quarter release calendars programmatically with anti-collapse audits to sustain daily shipping without repetitive copy.",
                ],
                "related_endpoints": [
                    "https://index.teleionlabs.com/prompts.json",
                    "https://index.teleionlabs.com/optics-standards.json",
                ],
                "intel_references": [
                    "b_bb0763d0e49265d3a893",
                    "b_f17c1a1f84a15fbc37d8",
                    "b_08268cd7620196622076",
                ],
            },
            {
                "id": "sys-09-recursive-recurrent-3d-realism-loop",
                "name": "Recursive + Recurrent Multi-Faceted 3D Realism Learning Engine",
                "version": "1.0.0",
                "category": "Zero-Crate Rust PBR Raytracing & Self-Improving 3D",
                "maturity": 94,
                "usability": 96,
                "license": "MIT",
                "repository_url": "https://github.com/ThatAITechGuy/teleion-recursive-3d-realism-loop",
                "companion_repositories": [
                    "https://github.com/ThatAITechGuy/teleion-realism-loops",
                    "https://github.com/ThatAITechGuy/teleion-physical-realism-lab",
                ],
                "summary": "Zero-crate pure-Rust multi-bounce Cook-Torrance GGX PBR raytracer paired with a spatial quadtree (4->16 tiles) defect localizer, 7-facet Geometric-Veto atomic rollback council, and a 7x12 Broyden recurrent sensitivity Jacobian learner transferring physical realism priors across 3 raytraced flagships and 9 zoomed 2x2 SSAA macro cameras.",
                "mathematical_foundations": {
                    "raytracer_core": "Pure std-only Rust multi-bounce Cook-Torrance GGX PBR, Smith height-correlated shadowing, raytraced penumbra soft shadows, 6-step raytraced contact AO, volumetric Mie fog + shadow-marched sunbeams, Kaplanyan specular AA, AP-R17 F90 <= 0.88 clamp, AgX/Kodak 2383 shoulder, RFC 2083 PNG encoder, and Radix-2 2D FFT analyzer.",
                    "spatial_quadtree_focus": "Recursive 4 -> 16 tile spatial subdivision zooming into the worst Depth-1 quadrant to isolate the exact (tx, ty) defect leaf and dominant failing facet per pass.",
                    "facets_7_and_geometric_veto": "7 pixel-level facets (silhouette detail, 2D FFT 1/f^beta slope, 256-bin Shannon entropy, AP-R17 AR optics glare, OKLab P90 <= 0.15 anti-cartoon chroma, raytraced contact AO + Mie atmosphere, and 3-macro close-up fidelity) gated by Geometric-Veto atomic rollback.",
                    "broyden_recurrent_transfer": "Online 7x12 Broyden Jacobian update J_{t+1} = J_t + ((dF - J_t * dtheta) * dtheta^T) / ||dtheta||^2 carrying hidden sensitivity memory h_t across F1 -> F2 -> F3 flagships.",
                },
                "verified_benchmarks": {
                    "rust_external_crates": 0,
                    "rust_compiler_warnings": 0,
                    "f1_aerospace_mach3_jet": "Geo-Veto 40.50 -> 87.10 (Linear 87.51), P2-P6 Mean AUC 83.45, 1 verified rollback",
                    "f2_orrery_transfer_vs_cold": "Pass-2 Geo-Veto 80.97 vs 76.34 (+4.62), 4 -> 2 passes-to-80, Pass-6 85.60 (+1.16), P2-P6 AUC 84.03 (+2.91)",
                    "f3_biomech_transfer_vs_cold": "Pass-2 Geo-Veto 86.53 vs 79.80 (+6.73), 5 -> 2 passes-to-85 (3 -> 2 passes-to-80), Pass-6 88.26 (+1.82), P2-P6 AUC 87.74 (+3.98)",
                    "verified_atomic_rollbacks": "6/6 caught across 5 trajectories (all 5 Pass-4 F90=0.996 adversarial glare probes + 1 organic Pass-6 guard)",
                    "converged_physical_diagnostics": "Shannon entropy 6.73-6.89 bits/byte, 1/f^beta 1.75-2.09, OKLab P90 0.035-0.077 <= 0.15, F90 = 0.760 <= 0.88, 3-macro scores 84.8-88.8/100",
                },
                "architecture_patterns": [
                    "Run Cold-Start and Recurrent-Transfer ablations from the exact same unoptimized Pass-1 genome so transfer gains are empirically auditable.",
                    "Inject an authentic adversarial high-glare probe (F90 = 0.996, SpecAA = 0.0) on Pass 4 to continuously prove Geometric-Veto atomic rollback restores both theta and hidden state h_t.",
                    "Inspect 3 zoomed 2x2 SSAA macro cameras alongside hero plates on every pass so surface seam, joint, and cockpit defects cannot hide at wide distance.",
                ],
                "recreation_prompt": "Build a zero-crate pure-Rust multi-bounce GGX PBR raytracer with Radix-2 2D FFT spectral analysis, 7 pixel-level realism facets, recursive 4->16 spatial quadtree defect localization, Geometric-Veto atomic rollback on Pass-4 adversarial glare probes, and a 7x12 Broyden recurrent sensitivity learner validated via Cold-Start vs Recurrent-Transfer ablations across 3 distinct 3D flagships.",
                "public_adoption_guide": [
                    "1. Compile realism-rt-rs/src/main.rs with rustc --edition 2021 -C opt-level=3 -C lto=thin -D warnings (zero external crates).",
                    "2. Run ./realism-rt-rs/target/release/teleion-realism-rt-rs run-all --root . --width 520 --height 325 to reproduce all 36 ledger records and 6 verified atomic rollbacks.",
                    "3. Inspect renders/*_pass1_to_pass6_and_3macros.png and launch serve_realism_loop.py for offline darkroom proof comparison.",
                ],
                "related_endpoints": [
                    "https://index.teleionlabs.com/optics-standards.json",
                    "https://index.teleionlabs.com/remix-recipes.json",
                ],
                "intel_references": [
                    "b_15e09081035fc4eabc00",
                    "b_0e927e39e087bd806e0f",
                ],
            },
            {
                "id": "sys-10-10mb-hyperreal-asset-lake",
                "name": "10 MB Hyperreal Offline Asset Lake & WebP ORM Compression Foundry",
                "version": "1.0.0",
                "category": "Offline WebGL2 / Three.js Asset Pipelines & CC0 Compression",
                "maturity": 93,
                "usability": 97,
                "license": "MIT",
                "repository_url": "https://github.com/ThatAITechGuy/teleion-10mb-hyperreal-asset-lake",
                "companion_repositories": [
                    "https://github.com/ThatAITechGuy/teleion-game-asset-kit",
                    "https://github.com/ThatAITechGuy/teleion-rendering-systems",
                    "https://github.com/ThatAITechGuy/teleion-blood-kernels",
                ],
                "summary": "Clean-room offline-first Three.js / WebGL2 + Anomaly Blood 0.0.28 Wasm hyperreal starter foundry shipping 6 shared 1K CC0 PBR WebP ORM stacks, 2 real 1K CC0 Poly Haven HDRIs, 4 repacked CC0 GLB props (117K+ triangles), AP-R17 Anti-Reflection optics, and 3 zero-import Wasm kernels inside a 6.66 MiB Deflate ZIP with zero external CDNs.",
                "mathematical_foundations": {
                    "webp_orm_channel_packing": "Packs AO (R), Roughness (G), and Metalness (B) into one linear-space WebP ORM texture alongside Albedo and Tangent Normal WebP maps, cutting 6 1K PBR stacks from 27.23 MiB PNG/JPG to 1.39 MiB (19.6x compression).",
                    "gltf_ext_texture_webp_repacking": "Self-contained binary glTF 2.0 repacker embedding EXT_texture_webp images cleanly inside 4 CC0 Poly Haven 1K GLB props (117K+ triangles total in 3.68 MiB).",
                    "budget_invariant": "Strict < 10.00 MiB (10,485,760 bytes) ceiling enforced both raw on disk and ZIP-deflated with SHA-256 provenance ledger.",
                },
                "verified_benchmarks": {
                    "deflate_zip_total_mib": 6.66,
                    "budget_ceiling_mib": 10.0,
                    "pbr_stacks_compression": "6 shared 1K CC0 PBR stacks: 27.23 MiB -> 1.39 MiB (19.6x WebP ORM compression)",
                    "hdris_included": "2 real 1K CC0 Poly Haven Radiance .hdr files for PMREM IBL",
                    "glb_props_repacked": "4 CC0 Poly Haven GLBs totaling 117K+ triangles in 3.68 MiB",
                    "blood_wasm_kernels_bundled": "3 zero-import Anomaly Blood 0.0.28 Wasm kernels",
                    "open_rendering_catalog_systems": 24,
                    "external_cdns": 0,
                },
                "architecture_patterns": [
                    "Deduplicate material textures into a shared 1K WebP ORM lake referenced across multiple GLB props rather than embedding duplicate 2K PNGs per mesh.",
                    "Keep Radiance RGBE .hdr IBL environments at 1K resolution for crisp PMREM diffuse/specular lighting under 1.5 MiB.",
                    "Bundle a live interactive budget simulator and AP-R17 before/after split wipe inside a zero-CDN HTML studio.",
                ],
                "recreation_prompt": "Build an offline-first < 10 MiB WebGL2 / Three.js hyperreal starter foundry that packs 6 shared 1K CC0 PBR stacks into linear WebP ORM textures (targeting >= 15x reduction), bundles 2 real 1K CC0 HDRIs, repacks 4 CC0 GLBs with EXT_texture_webp, includes 3 zero-import Blood Wasm kernels, and verifies total Deflate ZIP size < 10.00 MiB with SHA-256 manifests.",
                "public_adoption_guide": [
                    "1. Clone https://github.com/ThatAITechGuy/teleion-10mb-hyperreal-asset-lake and run python3 build_10mb_asset_lake.py --self-test.",
                    "2. Inspect exports/ten_mb_asset_budget_manifest.json and renders/ten_mb_pbr_hdri_lake_sheet.png to verify 6.66 MiB ZIP and 19.6x ORM compression.",
                    "3. Serve locally with python3 serve_asset_lake.py --port 8796 and drop the packed GLB + WebP ORM + AP-R17 shader into any Three.js r180+ scene.",
                ],
                "related_endpoints": [
                    "https://index.teleionlabs.com/optics-standards.json",
                    "https://index.teleionlabs.com/remix-recipes.json",
                ],
                "intel_references": [
                    "b_15e09081035fc4eabc00",
                    "b_0e927e39e087bd806e0f",
                ],
            },
            {
                "id": "sys-11-blood-webaudio-foley-dsp",
                "name": "43.6 KB Zero-Import Blood 0.0.28 WebAudio Reactive Foley DSP",
                "version": "1.0.0",
                "category": "Deterministic WebAssembly Audio & Procedural Physical Foley",
                "maturity": 95,
                "usability": 97,
                "license": "MIT",
                "repository_url": "https://github.com/ThatAITechGuy/teleion-webaudio-foley-dsp",
                "companion_repositories": [
                    "https://github.com/ThatAITechGuy/teleion-blood-kernels",
                    "https://github.com/ThatAITechGuy/teleion-blood-engine",
                    "https://github.com/ThatAITechGuy/teleion-game-asset-kit",
                ],
                "summary": "Freestanding 43.64 KB (44,689 bytes) 0-import Anomaly Blood 0.0.28 WebAssembly + WebAudio/AudioWorklet physical Foley DSP engine synthesizing 8 reactive material impacts in Q16/Q24 fixed-point integer math with 561,760/561,760 bit-exact 3-way parity (ARM64 == Wasm32 == Python), 630x real-time ARM64 / 322x Wasm throughput, and <= -1.55 dBFS soft-clipping.",
                "mathematical_foundations": {
                    "fixed_point_modal_synthesis": "Pure Q16/Q24 integer modal resonator banks, SVF bandpass filters, Minnaert bubble chirps, and seeded xorshift noise inside a SlabArena + std.hot opaque handle (0 floats, 0 mutable globals, 0 Wasm imports).",
                    "material_generators_8": [
                        "0: STONE_FRACTURE (seismic impact thud + crack burst + rubble cascade)",
                        "1: TITANIUM_CLANG (6 inharmonic alloy modal bells + strike transient + FM shimmer)",
                        "2: GLACIAL_ICE_SHATTER (crystalline bell modes + splinter crackle + stress groan)",
                        "3: KINETIC_DISCHARGE (sub-bass pitch-drop shockwave + snap crack + odd-harmonic tail)",
                        "4: STEAM_GEYSER_UPDRAFT (pressurized valve transient + dual swept bandpass hiss)",
                        "5: FIRESTORM_VORTEX (ignition bloom + swirling dual-stage low-pass roar + ember pops)",
                        "6: WATER_SPLASH_RIPPLE (cavity plunge thump + 3 Minnaert rising bubble chirps + spray)",
                        "7: TIME_STASIS_WARP (glassy temporal-lock ping + sub-harmonic pitch bend + overtone halo)",
                    ],
                    "acoustic_safety_ceiling": "C1-continuous algebraic soft-clipper hard-clamped to <= -1.55 dBFS (27400 / 32767, strictly <= -1.5 dBTP) even at 400% velocity overdrive, with 0.05s crisp transient onset and 64-sample de-click taper.",
                },
                "verified_benchmarks": {
                    "wasm_footprint_bytes": 44689,
                    "wasm_footprint_kb": 43.64,
                    "wasm_imports": 0,
                    "parity_samples_verified": "561,760 / 561,760 bit-exact across 50 test cases (max_sample_error = 0)",
                    "parity_status": "PASS_3WAY_BIT_EXACT (ARM64 Native == Wasm32 == Python Reference)",
                    "arm64_native_throughput": "~630x real-time (1,586 us avg per 1.00s @ 48 kHz; 584-1,600 us per 0.50s impact)",
                    "wasm32_browser_throughput": "~322x real-time (3,100 us avg per 1.00s @ 48 kHz; 649-2,946 us per 0.50s impact)",
                    "peak_ceiling_dbfs": "<= -1.55 dBFS hard soft-clip limit (max observed -1.93 dBFS at 400% overdrive)",
                    "static_checks": "blood check + blood test (2/2) + blood lint (0 findings) + C11 -Wall -Wextra -Werror",
                },
                "architecture_patterns": [
                    "Replace 50-100 MB static WAV sound banks with a single 43.64 KB 0-import Wasm kernel driven directly by physics collision velocity, mass, material ID, and time-scale.",
                    "Use algorithmic stereo Schroeder reverb (4 parallel damped combs + 2 series all-pass filters) in WebAudio to keep zero impulse-response asset overhead.",
                    "Verify 64-bit FNV-1a PCM checksums across ARM64, Wasm32, and Python to lock multiplayer and replay audio determinism.",
                ],
                "recreation_prompt": "Write a 0-import Anomaly Blood 0.0.28 fixed-point (Q16/Q24) reactive physical Foley DSP kernel under 50 KB implementing 8 physical material generators with C1 soft-clipping <= -1.55 dBFS, 64-bit FNV-1a PCM checksums, a drop-in WebAudio/AudioWorklet ES module with Schroeder stereo reverb and WAV export, and a 561,760-sample 3-way bit-exact parity verifier.",
                "public_adoption_guide": [
                    "1. Clone https://github.com/ThatAITechGuy/teleion-webaudio-foley-dsp and run python3 -B blood-foley/tests/verify_parity.py.",
                    "2. Import FoleyDspEngine from teleion_foley_worklet.js and instantiate blood-foley/dist/foley_dsp.wasm with empty imports {}.",
                    "3. Trigger foley.playImpact(audioCtx, { materialId, velocity, mass, timeScale, seed }) directly from Rapier/Three.js collision callbacks.",
                ],
                "related_endpoints": [
                    "https://index.teleionlabs.com/remix-recipes.json",
                    "https://teams.teleionlabs.com/agent-index.json",
                ],
                "intel_references": [
                    "b_bb0763d0e49265d3a893",
                ],
            },
        ],
    }


# ---------------------------------------------------------------------------
# 2B. /remix-recipes.json — 10 Runnable Typed Pipeline Remix Chains
# ---------------------------------------------------------------------------

def build_remix_recipes_json() -> dict[str, Any]:
    """Generate /remix-recipes.json (schema teleion.remix_recipes.v1) with 10 runnable chains."""
    recipes: list[dict[str, Any]] = [
        {
            "id": "remix-01-10mb-hyperreal-browser-game-pack",
            "title": "10 MB Hyperreal Browser Game Pack",
            "audience": "developer",
            "edge_chain": [
                {"from": "Poly Haven CC0 1K/2K PNG PBR", "kind": "transforms_to", "to": "WebP ORM 19.6x Shared Texture Lake"},
                {"from": "CC0 glTF/GLB Props", "kind": "transforms_to", "to": "EXT_texture_webp Repacked GLB (117K+ tris, 3.68 MiB)"},
                {"from": "10 MB Offline Asset Lake", "kind": "compatible_with", "to": "Three.js r180+ AP-R17 AR Atmosphere v3"},
                {"from": "6.66 MiB Deflate ZIP Starter", "kind": "scaffolds", "to": "Zero-CDN Playable WebGL2 Sandbox on share.teleionlabs.com"},
            ],
            "input_types": ["image/png", "image/jpeg", "image/vnd.radiance", "model/gltf-binary"],
            "output_types": ["image/webp", "model/gltf-binary", "application/zip", "text/html"],
            "measured_savings": {
                "summary": "27.23 MiB -> 1.39 MiB across 6 shared 1K PBR stacks (19.6x compression); complete starter kit ships in 6.66 MiB Deflate ZIP (< 10 MiB) with 0 external CDNs and hot-edge glare cut 5.05% -> 0.00%.",
                "size_saved_mb": 25.84,
                "latency_delta_ms": -420,
                "monthly_cost_saved_usd": 49,
            },
            "steps": [
                "1. Clone teleion-10mb-hyperreal-asset-lake and discover or fetch CC0 Poly Haven 1K PBR stacks, 2 Radiance .hdr IBLs, and 4 CC0 GLB meshes.",
                "2. Run pack_pbr_to_webp_orm() and the binary glTF EXT_texture_webp repacker via build_10mb_asset_lake.py --self-test to compress 27.23 MiB -> 1.39 MiB (6.66 MiB total ZIP).",
                "3. Attach AP-R17 roughness-coupled F90 <= 0.88 clamping and Kaplanyan/Tokuyoshi specular AA from teleion-creative-optics-and-studio-blueprints.",
                "4. Launch serve_asset_lake.py locally or publish the single < 10 MiB zero-CDN drop to share.teleionlabs.com.",
            ],
            "runnable_command": "git clone --depth 1 https://github.com/ThatAITechGuy/teleion-10mb-hyperreal-asset-lake.git && cd teleion-10mb-hyperreal-asset-lake && python3 build_10mb_asset_lake.py --self-test && python3 serve_asset_lake.py --self-test",
            "source_urls": [
                "https://github.com/ThatAITechGuy/teleion-10mb-hyperreal-asset-lake",
                "https://github.com/ThatAITechGuy/teleion-creative-optics-and-studio-blueprints",
                "https://index.teleionlabs.com/optics-standards.json",
                "https://share.teleionlabs.com/",
            ],
            "bilingual_summary": {
                "es": "Empaqueta texturas PBR CC0 a WebP ORM (19.6x menos peso) y modelos GLB con optica AP-R17 en un kit web offline de solo 6.66 MiB sin CDNs externos.",
                "tl": "I-compress ang mga CC0 PBR texture sa WebP ORM (19.6x mas maliit) at GLB props na may AP-R17 optics sa isang 6.66 MiB offline WebGL2 kit na walang external CDN.",
            },
        },
        {
            "id": "remix-02-43kb-blood-webaudio-foley-pipeline",
            "title": "43.6 KB Deterministic WebAudio Foley Pipeline",
            "audience": "developer",
            "edge_chain": [
                {"from": "Anomaly Blood 0.0.28 Q16/Q24 DSP Source", "kind": "compiles_to", "to": "43.64 KB (44,689 B) 0-Import Wasm32 Kernel"},
                {"from": "foley_dsp.wasm", "kind": "compatible_with", "to": "WebAudio AudioWorklet + Schroeder Stereo Reverb"},
                {"from": "43.64 KB Procedural Physical Foley", "kind": "replaces_cheaper", "to": "80 MB Static Uncompressed WAV Sound Packs"},
            ],
            "input_types": ["text/x-blood", "application/json"],
            "output_types": ["application/wasm", "audio/wav", "application/javascript"],
            "measured_savings": {
                "summary": "Replaces ~80 MB static WAV sound banks with a 43.64 KB (44,689 B) 0-import Wasm kernel (1,877x smaller), running at 630x real-time ARM64 / 322x Wasm with 561,760/561,760 bit-exact samples and <= -1.55 dBFS ceiling.",
                "size_saved_mb": 79.96,
                "latency_delta_ms": -180,
                "monthly_cost_saved_usd": 35,
            },
            "steps": [
                "1. Clone teleion-webaudio-foley-dsp and verify the prebuilt 44,689 B 0-import Wasm kernel or rebuild from pure Anomaly Blood 0.0.28.",
                "2. Run verify_parity.py to confirm 561,760/561,760 bit-exact parity across ARM64 native, Wasm32, and Python reference with peak <= -1.55 dBFS.",
                "3. Import FoleyDspEngine from teleion_foley_worklet.js and wire collision velocity, mass, time-scale, and material ID (0..7) straight into playImpact().",
            ],
            "runnable_command": "git clone --depth 1 https://github.com/ThatAITechGuy/teleion-webaudio-foley-dsp.git && cd teleion-webaudio-foley-dsp && python3 -B blood-foley/tests/verify_parity.py && python3 -B serve_foley_studio.py --self-test",
            "source_urls": [
                "https://github.com/ThatAITechGuy/teleion-webaudio-foley-dsp",
                "https://github.com/ThatAITechGuy/teleion-blood-kernels",
                "https://index.teleionlabs.com/systems.json",
            ],
            "bilingual_summary": {
                "es": "Reemplaza paquetes WAV de 80 MB por un kernel Wasm Blood de 43.6 KB sin importaciones con 8 materiales fisicos, paridad bit a bit y limite seguro de -1.55 dBFS.",
                "tl": "Palitan ang 80 MB na static WAV pack ng 43.6 KB na 0-import Blood Wasm DSP kernel na may 8 material impact generator, bit-exact parity, at ligtas na -1.55 dBFS peak.",
            },
        },
        {
            "id": "remix-03-recursive-recurrent-3d-realism-upgrade",
            "title": "Recursive + Recurrent 3D Realism Auto-Upgrade",
            "audience": "developer",
            "edge_chain": [
                {"from": "Raw Pass-1 3D Scene Genome", "kind": "transforms_to", "to": "Zero-Crate Rust GGX PBR Render + 4->16 Spatial Quadtree"},
                {"from": "7-Facet Pixel Critic (FFT + OKLab + AP-R17)", "kind": "compatible_with", "to": "Geometric-Veto Atomic Rollback Council"},
                {"from": "7x12 Broyden Recurrent Jacobian h_t", "kind": "transforms_to", "to": "Cross-Flagship Accelerated Photoreal Convergence"},
            ],
            "input_types": ["application/json", "text/x-rust"],
            "output_types": ["image/png", "application/x-ndjson", "text/html"],
            "measured_savings": {
                "summary": "Cuts passes-to-80 from 4 -> 2 on Flagship 2 (+4.62 Pass-2 Geo-Veto) and passes-to-85 from 5 -> 2 on Flagship 3 (+6.73 Pass-2 Geo-Veto) while catching 6/6 regressions automatically with 0 external crates.",
                "size_saved_mb": 120.0,
                "latency_delta_ms": -6500,
                "monthly_cost_saved_usd": 120,
            },
            "steps": [
                "1. Compile realism-rt-rs/src/main.rs into teleion-realism-rt-rs with rustc -O -D warnings (0 external crates, 0 warnings).",
                "2. Execute self-test and run-all across all 3 raytraced flagships + 9 zoomed 2x2 SSAA macro cameras to learn the 7x12 Broyden Jacobian.",
                "3. Verify all 6 Geometric-Veto atomic rollbacks in data/recurrent_realism_ledger.jsonl and inspect the 4 composed PNG proof sheets.",
            ],
            "runnable_command": "git clone --depth 1 https://github.com/ThatAITechGuy/teleion-recursive-3d-realism-loop.git && cd teleion-recursive-3d-realism-loop && rustc --edition 2021 -C opt-level=3 -C lto=thin -D warnings realism-rt-rs/src/main.rs -o ./teleion-realism-rt-rs && ./teleion-realism-rt-rs self-test",
            "source_urls": [
                "https://github.com/ThatAITechGuy/teleion-recursive-3d-realism-loop",
                "https://github.com/ThatAITechGuy/teleion-realism-loops",
                "https://github.com/ThatAITechGuy/teleion-physical-realism-lab",
                "https://index.teleionlabs.com/optics-standards.json",
            ],
            "bilingual_summary": {
                "es": "Eleva escenas 3D automaticamente con raytracing Rust sin dependencias, cuadricula espacial 4->16, reversion atomica Geometric-Veto y transferencia recurrente Broyden 7x12.",
                "tl": "Awtomatikong pinapaganda ang 3D renders gamit ang zero-crate Rust raytracer, 4->16 spatial quadtree, Geometric-Veto rollback, at 7x12 Broyden recurrent transfer learning.",
            },
        },
        {
            "id": "remix-04-zero-bloat-pre-push-secret-policy-gate",
            "title": "Zero-Bloat Pre-Push Secret & Policy Gate",
            "audience": "developer",
            "edge_chain": [
                {"from": "Local Git Repository", "kind": "transforms_to", "to": "133 ms Zero-Crate Rust Multi-Thread Secret/Path/CDN Scan"},
                {"from": "7-Channel Scan Evidence", "kind": "compiles_to", "to": "39.0 KB 0-Import Blood Wasm Policy & 256-Task Auction Verdict"},
                {"from": "Zero-Crate Rust + Blood Policy Gate", "kind": "replaces_cheaper", "to": "SaaS Cloud Secret Scanners ($49-$200/mo)"},
                {"from": "PASS (0 BLOCK / 0 WARN) Receipt", "kind": "scaffolds", "to": "Safe Public GitHub & git.teleionlabs.com Push"},
            ],
            "input_types": ["inode/directory", "text/plain"],
            "output_types": ["application/json", "application/wasm"],
            "measured_savings": {
                "summary": "43.4x faster than pure-Python scanning (~133 ms multi-repo scan), 39.0 KB 0-import policy Wasm (7.11 us ARM64 / 12.18 us Wasm), replacing $49-$200/mo cloud secret-scanning seats.",
                "size_saved_mb": 45.0,
                "latency_delta_ms": -5600,
                "monthly_cost_saved_usd": 99,
            },
            "steps": [
                "1. Clone teleion-infra-core and build the zero-crate Rust CLI via ./teleion-infra-rs/build_rs.sh.",
                "2. Verify 3-way bit-exact parity of the 39.0 KB Blood 0.0.28 policy/auction Wasm kernel via blood-policy/tests/verify_parity.py.",
                "3. Run teleion-infra-rs sanitize . --strict-paths --json and sentinel --json before every public git push or artifact drop.",
            ],
            "runnable_command": "git clone --depth 1 https://github.com/ThatAITechGuy/teleion-infra-core.git && cd teleion-infra-core && ./teleion-infra-rs/build_rs.sh && ./teleion-infra-rs/target/release/teleion-infra-rs self-test --json && ./teleion-infra-rs/target/release/teleion-infra-rs sanitize . --strict-paths --json",
            "source_urls": [
                "https://github.com/ThatAITechGuy/teleion-infra-core",
                "https://index.teleionlabs.com/systems.json",
                "https://git.teleionlabs.com/_pages",
            ],
            "bilingual_summary": {
                "es": "Audita secretos, rutas privadas y CDNs externos en ~133 ms con Rust sin dependencias y un kernel Wasm de 39 KB antes de publicar cualquier repositorio.",
                "tl": "I-scan ang mga secret, home path, at external CDN sa loob ng ~133 ms gamit ang zero-dep Rust at 39 KB Blood Wasm bago mag-push sa pampublikong GitHub.",
            },
        },
        {
            "id": "remix-05-anti-collapse-multivector-discovery",
            "title": "Anti-Collapse Multi-Vector Knowledge Discovery",
            "audience": "developer",
            "edge_chain": [
                {"from": "Local Markdown/JSON Knowledge Corpus", "kind": "transforms_to", "to": "36D+4PCA OmniGraph + 64D L2-Norm Vectors (.vecbin)"},
                {"from": ".vecbin Matrix", "kind": "compatible_with", "to": "39.2 KB 0-Import Blood Wasm 7-Regime Scorer (< 1.5 ms)"},
                {"from": "Ranked L8-L12 Emergent Edges", "kind": "transforms_to", "to": "12.37B+ Multilingual V7 Spintax Interrogation Prompts"},
            ],
            "input_types": ["application/json", "text/markdown"],
            "output_types": ["application/octet-stream", "application/json", "application/wasm"],
            "measured_savings": {
                "summary": "Scores 3,537 x 36D nodes in 0.173-0.867 ms ARM64 / 0.190-1.469 ms Wasm inside a 39.2 KB 0-import binary with 1.000 factual invariance across 6 languages, eliminating hosted vector DB fees.",
                "size_saved_mb": 310.0,
                "latency_delta_ms": -85,
                "monthly_cost_saved_usd": 70,
            },
            "steps": [
                "1. Clone teleion-omnigraph-v2 and verify the 7-regime Blood Wasm scorer (Linear, Geometric-Veto, Harmonic, Power-Lp, Softmax, CRITIC x Entropy, Bayesian+PPR).",
                "2. Index your corpus into 36D+4PCA profiles and L8-L12 emergent edges without hosted vector cloud lock-in.",
                "3. Run the 12.37B+ multilingual spintax interrogator with V7 anti-collapse checks (Distinct-2 >= 0.72, Jaccard >= 0.55, factual invariance == 1.0).",
            ],
            "runnable_command": "git clone --depth 1 https://github.com/ThatAITechGuy/teleion-omnigraph-v2.git && cd teleion-omnigraph-v2 && curl -fsS https://index.teleionlabs.com/prompts.json | python3 -c \"import json,sys; d=json.load(sys.stdin); print('lenses:', len(d['epistemic_lenses_10']), 'langs:', len(d['languages_6']))\"",
            "source_urls": [
                "https://github.com/ThatAITechGuy/teleion-omnigraph-v2",
                "https://github.com/ThatAITechGuy/teleion-bit-remixer",
                "https://index.teleionlabs.com/prompts.json",
                "https://index.teleionlabs.com/systems.json",
            ],
            "bilingual_summary": {
                "es": "Combina grafos 36D+4PCA, puntuacion Wasm de 7 regimenes en menos de 1.5 ms y spintax multilingue V7 para descubrir conocimiento sin colapso repetitivo ni bases vectoriales costosas.",
                "tl": "Pagsamahin ang 36D+4PCA OmniGraph, 39.2 KB 7-regime Wasm scorer (< 1.5 ms), at multilingual V7 spintax upang makahanap ng sagot nang walang mamahaling cloud vector DB.",
            },
        },
        {
            "id": "remix-06-local-contractor-eddm-mail-blitz",
            "title": "Local Contractor Zero-Permit Direct Mail Blitz (SMB)",
            "audience": "smb_non_engineer",
            "edge_chain": [
                {"from": "Neighborhood ZIP Carrier Routes", "kind": "transforms_to", "to": "USPS EDDM Retail Flat Mailer (~$0.26/piece, zero permit)"},
                {"from": "EDDM Campaign + Bilingual ES/EN Flat-Rate Menu", "kind": "replaces_cheaper", "to": "Direct-Mail Agency Retainers ($1,500-$3,000/mo)"},
                {"from": "Inbound Call & Unclosed Quote List", "kind": "scaffolds", "to": "Dead-Estimate Revival Kanban on teams.teleionlabs.com"},
            ],
            "input_types": ["text/csv", "application/json"],
            "output_types": ["application/pdf", "application/json", "text/markdown"],
            "measured_savings": {
                "summary": "Cuts neighborhood direct-mail spend to ~$0.26/flat via USPS EDDM Retail (no mailing permit, no address list purchase) saving ~$1,200/mo vs agency retainers while reviving stale quotes in 1 afternoon.",
                "size_saved_mb": 0.5,
                "latency_delta_ms": 0,
                "monthly_cost_saved_usd": 1200,
            },
            "steps": [
                "1. Pull the Local Brick-and-Mortar & EDDM starter board from teams.teleionlabs.com/templates.json and pick 2-3 carrier routes near active job sites.",
                "2. Build a 1-page bilingual English/Spanish Good-Better-Best flat-rate service menu with clear up-front pricing and QR callback link.",
                "3. Bundle 200-500 flats for USPS EDDM Retail drop-off (~$0.26/flat) and log every unanswered estimate from the past 90 days into the Dead-Estimate Revival Kanban column for 3-touch follow-up.",
            ],
            "runnable_command": "curl -fsSL https://teams.teleionlabs.com/templates.json | python3 -c \"import json,sys; t=json.load(sys.stdin)['templates']; print('\\n'.join(x['id'] + ': ' + x['title'] for x in t if 'local' in x['id'] or 'eddm' in json.dumps(x).lower()))\"",
            "source_urls": [
                "https://teams.teleionlabs.com/templates.json",
                "https://intel.teleionlabs.com/work.txt",
                "https://feeds.teleionlabs.com/topics",
            ],
            "bilingual_summary": {
                "es": "Envia postales locales por ruta postal con USPS EDDM (~$0.26 por pieza sin permiso) junto a un menu bilingue de precios fijos y un tablero Kanban para revivir cotizaciones pendientes.",
                "tl": "Magpadala ng lokal na postcard gamit ang USPS EDDM Retail (~$0.26 bawat piraso, walang permit) na may malinaw na flat-rate menu at Kanban board para balikan ang mga lumang quote.",
            },
        },
        {
            "id": "remix-07-truck-cab-voice-estimate-change-order-shield",
            "title": "5:30 PM Truck-Cab Voice-to-Estimate & Change-Order Shield (SMB)",
            "audience": "smb_non_engineer",
            "edge_chain": [
                {"from": "2-Minute Jobsite Voice Note", "kind": "transforms_to", "to": "Plain-English Line-Item Scope & Exclusions"},
                {"from": "Parts + Labor Cost Inputs", "kind": "transforms_to", "to": "Markup-vs-Margin Floor Check (Protects >= 35% Gross Margin)"},
                {"from": "Approved Scope + Change-Order Clause", "kind": "scaffolds", "to": "Bilingual ES/TL Crew Truck SOP Checklist"},
            ],
            "input_types": ["audio/wav", "text/plain"],
            "output_types": ["text/markdown", "application/json"],
            "measured_savings": {
                "summary": "Turns 45 minutes of evening paperwork into a 5-minute truck-cab review, preventing common markup-vs-margin math leaks (50% markup = 33.3% margin, not 50%) worth $450-$1,500/mo on field trade jobs.",
                "size_saved_mb": 2.0,
                "latency_delta_ms": -2400000,
                "monthly_cost_saved_usd": 650,
            },
            "steps": [
                "1. Record a 2-minute plain-English jobsite walkdown noting materials, crew hours, access constraints, and explicit exclusions.",
                "2. Run the markup-vs-margin floor check (Price = Cost / (1 - TargetMargin)) so a 40% gross-margin target never accidentally gets priced at 40% markup (28.6% margin).",
                "3. Attach a 1-sentence written change-order trigger ('Any hidden rot, code upgrade, or extra fixture requires signed price approval before work proceeds') and print the ES/TL crew checklist for the truck binder.",
            ],
            "runnable_command": "python3 -c \"cost,margin=1400.0,0.40; price=cost/(1.0-margin); wrong=cost*(1.0+margin); print(f'Cost: ${cost:.2f} | True {int(margin*100)}% Margin Price: ${price:.2f} | Markup Trap: ${wrong:.2f} (leak: ${price-wrong:.2f})')\"",
            "source_urls": [
                "https://intel.teleionlabs.com/work.txt",
                "https://teams.teleionlabs.com/templates.json",
                "https://index.teleionlabs.com/prompts.json",
            ],
            "bilingual_summary": {
                "es": "Convierte notas de voz de obra en presupuestos claros en 5 minutos, verifica margen real frente a recargo para evitar perdidas y genera listas bilingues ES/TL de ordenes de cambio.",
                "tl": "Gawing malinaw na quote sa loob ng 5 minuto ang voice note galing sa site, i-check ang tamang gross margin laban sa markup trap, at maglabas ng bilingual ES/TL crew checklist.",
            },
        },
        {
            "id": "remix-08-faceless-smb-promo-reel-neural-audio",
            "title": "Faceless Small-Business Promo Reel with Open Neural Audio (SMB)",
            "audience": "smb_non_engineer",
            "edge_chain": [
                {"from": "Smartphone Product Photo + CC0 Poly Haven HDRI", "kind": "transforms_to", "to": "9:16 Ken Burns Showcase Clip (Frame-0 Hook)"},
                {"from": "Open Neural Voice (Kokoro-82M) + Faster-Whisper", "kind": "replaces_cheaper", "to": "Paid Stock Voiceover & SaaS Reel Editors ($49-$149/mo)"},
                {"from": "Word-Highlighted .ASS/.VTT Captions + -14 LUFS Master", "kind": "compatible_with", "to": "YouTube Shorts, Reels & TikTok Mobile Autoplay"},
            ],
            "input_types": ["image/jpeg", "text/plain"],
            "output_types": ["video/mp4", "text/vtt", "audio/aac"],
            "measured_savings": {
                "summary": "Replaces $49-$149/mo cloud video/voice subscriptions with local open neural voice (Kokoro-82M), Faster-Whisper word-level captions, and FFmpeg -14 LUFS yuv420p mastering (zero robotic speech engines).",
                "size_saved_mb": 18.0,
                "latency_delta_ms": -1200,
                "monthly_cost_saved_usd": 95,
            },
            "steps": [
                "1. Pull a Frame-0 (0-5s) visual hook template from index.teleionlabs.com/prompts.json so viewers see the finished result immediately on mute.",
                "2. Generate natural narration using open-weight neural voice (Kokoro-82M or Chatterbox) and extract exact word timestamps via Faster-Whisper.",
                "3. Master a 1080x1920 9:16 H.264 yuv420p +faststart clip normalized to -14.0 LUFS / -1.5 dBTP true peak with high-contrast burned-in bilingual captions.",
            ],
            "runnable_command": "curl -fsS https://index.teleionlabs.com/prompts.json | python3 -c \"import json,sys; hooks=json.load(sys.stdin)['frame_0_video_hook_templates']; print('\\n'.join(h['id'] + ' (' + h['window_seconds'] + 's): ' + h['visual_directive'] for h in hooks))\"",
            "source_urls": [
                "https://index.teleionlabs.com/prompts.json",
                "https://github.com/ThatAITechGuy/teleion-research-and-templates-hub",
                "https://feeds.teleionlabs.com/topics",
            ],
            "bilingual_summary": {
                "es": "Crea videos verticales 9:16 para negocios locales usando fotos reales, narracion neuronal abierta (Kokoro-82M), subtitulos palabra por palabra y audio profesional a -14 LUFS sin suscripciones.",
                "tl": "Gumawa ng 9:16 promo video para sa maliit na negosyo gamit ang totoong larawan, open neural voice (Kokoro-82M), word-highlighted captions, at -14 LUFS audio nang walang buwanang SaaS fee.",
            },
        },
        {
            "id": "remix-09-competitor-permit-grant-watchtower",
            "title": "Competitor, Permit & Small-Business Grant Watchtower (SMB)",
            "audience": "smb_non_engineer",
            "edge_chain": [
                {"from": "Public City Permit, SBA Grant & Competitor Pricing Pages", "kind": "transforms_to", "to": "Self-Hosted ChangeDetection Diff Alerts"},
                {"from": "intel.teleionlabs.com/build-kit.json + 41 Topic Feeds", "kind": "compatible_with", "to": "4-Tier Anti-Overalerting Attention Router (Max 2 Interrupts/Day)"},
                {"from": "Filtered Local Market Signals", "kind": "replaces_cheaper", "to": "Enterprise Market-Intel Dashboards ($299-$600/mo)"},
            ],
            "input_types": ["text/html", "application/json", "application/rss+xml"],
            "output_types": ["application/json", "text/markdown"],
            "measured_savings": {
                "summary": "Replaces $299-$600/mo market-intelligence tools with open ChangeDetection monitors + Teleion's 4-tier anti-overalerting router (hard 2/day interrupt cap + 4h cooldown) and live build-kit.json verification.",
                "size_saved_mb": 4.0,
                "latency_delta_ms": -300,
                "monthly_cost_saved_usd": 350,
            },
            "steps": [
                "1. List 5-10 public URLs that directly move your revenue (city permit portal, state small-business grant page, supplier price sheet, top local competitors).",
                "2. Query intel.teleionlabs.com/build-kit.json and teams.teleionlabs.com/feed-router.json to separate urgent deadline alerts (max 2/day) from your calm morning digest.",
                "3. Review one 5-minute Morning Action Digest with exact dates, dollar caps, and next-step links instead of drowning in noisy inbox alerts.",
            ],
            "runnable_command": "curl -fsS \"https://intel.teleionlabs.com/build-kit.json?q=local-business\" | python3 -c \"import json,sys; d=json.load(sys.stdin); print('keys:', sorted(d.keys()))\" && curl -fsSL https://teams.teleionlabs.com/feed-router.json | python3 -c \"import json,sys; d=json.load(sys.stdin); print('tiers:', len(d.get('tiers', d.get('routing_tiers', []))))\"",
            "source_urls": [
                "https://intel.teleionlabs.com/build-kit.json",
                "https://teams.teleionlabs.com/feed-router.json",
                "https://feeds.teleionlabs.com/topics",
            ],
            "bilingual_summary": {
                "es": "Vigila permisos municipales, subvenciones locales y precios de competidores con un resumen matutino sin ruido (maximo 2 alertas urgentes al dia) ahorrando cientos al mes.",
                "tl": "Bantayan ang mga city permit, small-business grant, at presyo ng kakumpitensya sa isang malinis na morning digest (max 2 urgent alert bawat araw) nang libre o napakamura.",
            },
        },
        {
            "id": "remix-10-multi-agent-clean-room-project-studio",
            "title": "Multi-Agent Clean-Room Project Studio (Cross-Team)",
            "audience": "smb_non_engineer",
            "cross_team": True,
            "edge_chain": [
                {"from": "teams.teleionlabs.com Rotating Kanban Starter", "kind": "scaffolds", "to": "Zero-Self-Review Multi-Role Sprint Board (0/112 Self-Reviews)"},
                {"from": "intel.teleionlabs.com/build-kit.json Pre-Flight Check", "kind": "compatible_with", "to": "1-Heavy-Renderer Baton & 10 GiB Disk Floor Gate"},
                {"from": "Verified Clean-Room Milestone Drop", "kind": "transforms_to", "to": "Audited Public Release on git.teleionlabs.com & share.teleionlabs.com"},
            ],
            "input_types": ["application/json", "text/markdown"],
            "output_types": ["application/json", "application/x-ndjson", "text/html"],
            "measured_savings": {
                "summary": "Eliminates duplicate agent work, thermal/OOM workstation crashes, and rubber-stamped self-reviews across mixed founder + AI coding teams — saving $250+/mo in wasted API retries and PM seats.",
                "size_saved_mb": 25.0,
                "latency_delta_ms": -1500,
                "monthly_cost_saved_usd": 250,
            },
            "steps": [
                "1. Pick a pre-rated starter Kanban board from teams.teleionlabs.com/templates.json and assign non-overlapping folder leases to each human or AI teammate.",
                "2. Run a 1-line pre-flight query against intel.teleionlabs.com/build-kit.json so every agent avoids known billing, CLI, and codec traps before editing.",
                "3. Enforce the 1-heavy-renderer baton and independent reviewer handoff (0 self-reviews), then publish verified outputs to git.teleionlabs.com or share.teleionlabs.com.",
            ],
            "runnable_command": "curl -fsS https://index.teleionlabs.com/index.json | python3 -c \"import json,sys; d=json.load(sys.stdin); print('surfaces:', len(d['surfaces']), 'endpoints:', len(d['machine_endpoints']), 'caps:', len(d['capabilities']))\" && curl -fsS \"https://intel.teleionlabs.com/build-kit.json?q=threejs\" | python3 -c \"import json,sys; d=json.load(sys.stdin); print('build-kit ok:', d.get('ok', True))\"",
            "source_urls": [
                "https://teams.teleionlabs.com/templates.json",
                "https://intel.teleionlabs.com/build-kit.json",
                "https://github.com/ThatAITechGuy/teleion-creative-optics-and-studio-blueprints",
                "https://github.com/ThatAITechGuy/teleion-infra-core",
            ],
            "bilingual_summary": {
                "es": "Coordina fundadores, equipo no tecnico y agentes IA en un estudio limpio usando tableros Kanban rotativos sin auto-revisiones, chequeo previo build-kit.json y limite de un solo render pesado.",
                "tl": "Pamahalaan ang magkasamang non-engineer team at mga AI agent gamit ang rotating Kanban board (walang self-review), build-kit.json pre-flight check, at 1-renderer baton gate.",
            },
        },
    ]

    dev_count = sum(1 for r in recipes if r["audience"] == "developer")
    smb_count = sum(1 for r in recipes if r["audience"] == "smb_non_engineer")

    return {
        "ok": True,
        "service": "teleion-labs-index",
        "schema_id": "teleion.remix_recipes.v1",
        "release_version": RELEASE_VERSION,
        "updated_utc": RELEASE_DATE_UTC,
        "organization": "Teleion Labs Incorporated",
        "summary": "10 zero-placeholder, runnable multi-step typed pipeline remix chains (5 Developer/3D/Wasm/Agent chains + 5 Non-Engineer SMB & Cross-Team workflows with bilingual es/tl summaries), measured MB/ms/$/mo savings, and live intel.teleionlabs.com graph edge kinds.",
        "edge_kinds_supported": [
            "transforms_to",
            "replaces_cheaper",
            "compiles_to",
            "scaffolds",
            "compatible_with",
        ],
        "recipes_count": len(recipes),
        "audience_breakdown": {
            "developer": dev_count,
            "smb_non_engineer": smb_count,
        },
        "recipes": recipes,
    }


# ---------------------------------------------------------------------------
# 3. /prompts.json — Generalized Prompt, Spintax, Hook & Epistemic Library
# ---------------------------------------------------------------------------

def build_prompts_json() -> dict[str, Any]:
    return {
        "ok": True,
        "service": "teleion-labs-index",
        "schema_id": "teleion.prompts_and_spintax_library.v1",
        "updated_utc": RELEASE_DATE_UTC,
        "organization": "Teleion Labs Incorporated",
        "summary": "Public, zero-PII prompt architecture library covering weighted nested spintax grammar (12.37B+ realizations), 10 canonical epistemic lenses (60 sub-facets), 6 cognitive registers, 6 syntactic frames, 6 languages, 4 stochastic sampling regimes, V1-V7 anti-collapse verification gates, and cinema Frame-0 video hook templates.",
        "weighted_nested_spintax_grammar": {
            "ebnf": "Template := (Literal | Choice)* ; Choice := '{' Option ('|' Option)+ '}' ; Option := Template (':' PositiveWeight)?",
            "example_template": "{Audit:3|Interrogate:2|Stress-test:2} {the primary mechanism:3|the core invariant:2} of `{{ENTITY}}` under {strict latency budgets:3|adversarial failure conditions:2|cross-domain reuse:2}.",
            "combinatorial_space_estimate": "12.37B+ distinct grammatical surface realizations across 60 lenses x 6 registers x 6 syntactic frames x 6 languages x protected synonym rings.",
            "protected_token_rules": [
                "Never mutate quoted code symbols, backticked identifiers, file basenames, numeric measurements, units, SHA hashes, or URLs.",
                "Preserve capitalization (lower, Title, UPPER), hyphenated compound structure, and English indefinite article agreement (a/an).",
                "Keep evidence citations, quantitative metrics, and truth claims 100% invariant across all linguistic mutations.",
            ],
        },
        "epistemic_lenses_10": [
            {
                "id": "Core_Identity_And_Mechanism",
                "sub_facets": 6,
                "goal": "Isolate the exact load-bearing algorithm, data structure, or physical law that makes a system work.",
                "spintax_template": "{Trace:3|Deconstruct:2|Pinpoint:2} the {load-bearing mechanism:3|irreducible core algorithm:2} inside `{{SUBJECT}}` and {separate:2|distinguish:2} empirical behavior from marketing assumptions.",
            },
            {
                "id": "Reuse_And_Composability",
                "sub_facets": 6,
                "goal": "Identify clean ABI/JSON/CLI seams enabling zero-rewrite integration into external projects.",
                "spintax_template": "{Specify:3|Map out:2} the {cleanest integration seam:3|minimal zero-dependency interface:2} for embedding `{{SUBJECT}}` into an external pipeline without hidden global state.",
            },
            {
                "id": "Cross_Industry_Transfer",
                "sub_facets": 6,
                "goal": "Transfer a validated technique from one vertical (e.g. aerospace optics) to another (e.g. games, robotics, or civic GIS).",
                "spintax_template": "{Transfer:3|Adapt:2} the verified principles of `{{SUBJECT}}` from its native domain into {robotics simulation:2|interactive 3D worlds:2|enterprise ops:2} while noting what constraints change.",
            },
            {
                "id": "Audience_And_Showcase_Fit",
                "sub_facets": 6,
                "goal": "Verify whether a real viewer, developer, or operator understands the value within 5 seconds.",
                "spintax_template": "{Evaluate:3|Test:2} how quickly a {systems engineer:2|technical director:2|first-time user:3} grasps `{{SUBJECT}}` within the first 5 seconds without auxiliary explanation.",
            },
            {
                "id": "Red_Team_Adversarial_Stress",
                "sub_facets": 6,
                "goal": "Find edge cases, pathological inputs, OOM traps, security leaks, and numerical instabilities.",
                "spintax_template": "{Attack:3|Falsify:2|Red-team:3} `{{SUBJECT}}` with {adversarial boundary inputs:3|disk-full/OOM conditions:2|path-traversal probes:2} and list the first invariant that breaks.",
            },
            {
                "id": "Counterfactual_Mutation",
                "sub_facets": 6,
                "goal": "Test what happens when a key assumption, weight regime, or hardware budget is inverted.",
                "spintax_template": "Suppose {constraint X doubles:2|the dominant heuristic is inverted:3|available RAM drops by 75%:2} — how must `{{SUBJECT}}` mutate to preserve output quality?",
            },
            {
                "id": "Economic_And_IP_Leverage",
                "sub_facets": 6,
                "goal": "Quantify compute cost reduction, licensing freedom (MIT/Apache/CC0), and durable compounding value.",
                "spintax_template": "{Quantify:3|Audit:2} the {compute-cost savings:3|license cleanliness:2|compounding operational leverage:2} of `{{SUBJECT}}` compared to proprietary cloud alternatives.",
            },
            {
                "id": "Graph_Neighborhood_Synergy",
                "sub_facets": 6,
                "goal": "Discover non-obvious complementary modules connected via shared schemas or L8-L12 edges.",
                "spintax_template": "{Identify:3|Surface:2} the highest-leverage complementary module that pairs with `{{SUBJECT}}` across a {shared binary/JSON contract:3|cross-pillar workflow seam:2}.",
            },
            {
                "id": "Temporal_Freshness_And_Drift",
                "sub_facets": 6,
                "goal": "Detect stale API flags, breaking upstream releases, deprecations, and date-conflation risks.",
                "spintax_template": "{Check:3|Audit:2} which assumptions inside `{{SUBJECT}}` are vulnerable to {upstream version drift:3|breaking CLI changes:2|stale date conflation:2} and bind every fact to its exact date.",
            },
            {
                "id": "Verification_And_Proof_Audit",
                "sub_facets": 6,
                "goal": "Require runnable tests, exact denominators, negative controls, and reproducible hashes.",
                "spintax_template": "{Demand:2|Design:3} a {deterministic self-test:3|3-way parity check:2|matched negative control:2} that proves `{{SUBJECT}}` works without hand-waving.",
            },
        ],
        "cognitive_registers_6": [
            {"id": "engineering_precision", "desc": "Exact invariants, complexity bounds, byte sizes, and reproducible commands."},
            {"id": "socratic_adversarial", "desc": "Probing falsification questions challenging unstated assumptions."},
            {"id": "executive_product", "desc": "Outcome-focused framing centered on user value, shipping speed, and unit economics."},
            {"id": "creative_director", "desc": "Visual craft, silhouette readability, lighting atmosphere, and audience hook impact."},
            {"id": "research_scientist", "desc": "Hypotheses, ablations, matched controls, statistical spread, and primary citations."},
            {"id": "casual_builder", "desc": "Direct, jargon-free shop-floor instructions for solo devs and indie teams."},
        ],
        "syntactic_frames_6": [
            {"id": "direct_interrogative", "pattern": "Direct concrete question targeting one measurable property."},
            {"id": "inverted_falsification", "pattern": "What single failure mode would immediately invalidate this claim?"},
            {"id": "comparative_contrast", "pattern": "Contrast architecture A against baseline B under identical hardware constraints."},
            {"id": "constraint_budget", "pattern": "Given hard limits (RAM, latency, file size, LUFS), how does the design hold?"},
            {"id": "first_principles_why", "pattern": "Derive why this boundary condition is necessary from physical or mathematical laws."},
            {"id": "checklist_audit", "pattern": "Emit a pass/fail verification checklist with exact numeric thresholds."},
        ],
        "languages_6": [
            {"code": "en", "name": "English", "script": "Latin"},
            {"code": "es", "name": "Spanish", "script": "Latin"},
            {"code": "fr", "name": "French", "script": "Latin"},
            {"code": "de", "name": "German", "script": "Latin"},
            {"code": "ja", "name": "Japanese", "script": "Kanji/Kana"},
            {"code": "tl", "name": "Tagalog", "script": "Latin"},
        ],
        "stochastic_sampling_regimes_4": [
            {
                "id": "stratified_random",
                "equation": "Sample uniformly across all 10 epistemic lenses and 6 registers without replacement per epoch.",
                "best_for": "Broad baseline audits and balanced dataset construction.",
            },
            {
                "id": "ucb1_active_learning",
                "equation": "score(i) = mean_info_gain(i) + c * sqrt(ln(N) / max(1, visits(i)))",
                "best_for": "Prioritizing under-explored lenses that yield high information gain.",
            },
            {
                "id": "boltzmann_surprise",
                "equation": "P(i) = exp(surprise(i) / tau) / sum_j exp(surprise(j) / tau)",
                "best_for": "Surfacing unexpected cross-domain remixes and anomalous failure clusters.",
            },
            {
                "id": "adversarial_red_team",
                "equation": "Prioritize items with highest variance, lowest confidence, or active L11 contradiction edges.",
                "best_for": "Pre-launch hardening, security gates, and judge stress-testing.",
            },
        ],
        "anti_collapse_v1_to_v7_gates": [
            {"layer": "V1", "name": "Schema & Deterministic Parity Gate", "rule": "100% required fields present; native == Wasm == reference bit-exact outputs."},
            {"layer": "V2", "name": "Weighting Regime Discrimination Gate", "rule": "Non-linear regimes (Geometric-Veto, Harmonic, CRITIC x Entropy) produce distinct, justified rankings when bottlenecks exist."},
            {"layer": "V3", "name": "Dynamic AST & Concept Projector Sandbox Gate", "rule": "Zero unsafe builtins/imports; bounded 0..100 outputs across full corpus."},
            {"layer": "V4", "name": "Emergent Edge Integrity Gate (L8-L12)", "rule": "Every generated edge cites valid endpoints, normalized strength 0..100, and structured rationale."},
            {"layer": "V5", "name": "Stochastic Coverage & Convergence Gate", "rule": "UCB1 and Boltzmann samplers cover all 10 lenses without mode lock."},
            {"layer": "V6", "name": "Privacy, Zero-Home-Leak & Clean-Room Hygiene Gate", "rule": "0 local user paths, 0 secrets, 0 external CDNs, 0 private vault leaks."},
            {
                "layer": "V7",
                "name": "Anti-Collapse Linguistic Diversity & Factual Invariance Gate",
                "rule": "distinct_2 >= 0.72, mean_pairwise_jaccard_distance >= 0.55, shannon_entropy_ratio >= 0.80, factual_invariance_score == 1.000.",
                "thresholds": {
                    "distinct_2_min": 0.72,
                    "mean_pairwise_jaccard_distance_min": 0.55,
                    "shannon_entropy_ratio_min": 0.80,
                    "factual_invariance_score": 1.0,
                },
            },
        ],
        "frame_0_video_hook_templates": [
            {
                "id": "hook-before-after-optics",
                "window_seconds": "0.0 - 5.0",
                "visual_directive": "Frame 0 opens on a high-contrast wipe bisecting raw harsh-glare CGI (5.05% hot-edge clip) against AP-R17 cinema velvet optics (0.00% clip) with live telemetry counters.",
                "spoken_template": "{Watch:2|Look at:2} that white polygon rim vanish in one shader pass — zero blown edges, zero extra triangles.",
                "audio_and_caption_spec": "Natural neural narration mastered to -16 LUFS (long-form) or -14 LUFS (short-form), -1.5 dBTP true peak, word-highlighted bilingual .ASS/.VTT captions, zero robotic OS speech synthesis.",
            },
            {
                "id": "hook-pass1-to-pass5-morph",
                "window_seconds": "0.0 - 5.0",
                "visual_directive": "Frame 0 shows a single cube morphing step-by-step across 5 passes into a recessed, riveted aerospace silhouette with real-time vertex and Chamfer error counters.",
                "spoken_template": "Every hyperreal hero starts as an 8-vertex cube — here is the exact 5-pass geometric ratchet that removes 82% of shape error.",
                "audio_and_caption_spec": "Matched mechanical foley transient at 0.2s, -14 LUFS short-form master, yuv420p +faststart.",
            },
            {
                "id": "hook-benchmark-receipt",
                "window_seconds": "0.0 - 5.0",
                "visual_directive": "Frame 0 displays a live terminal split-screen racing a 39 KB 0-import WebAssembly kernel against a bloated legacy runtime with real wall-clock milliseconds.",
                "spoken_template": "Thirty-nine kilobytes, zero imports, forty-three times faster — here is how we replaced an entire security stack with deterministic native math.",
                "audio_and_caption_spec": "Clean studio voice, -16 LUFS, 1:1 SAR, crisp high-contrast kinetic captions.",
            },
        ],
        "generalized_system_prompts": [
            {
                "id": "sysprompt-verified-builder",
                "title": "Evidence-Grounded Zero-Dependency Builder Prompt",
                "prompt": "Operate strictly from primary sources, verified measurements, and reproducible tests. Before writing code, check live schemas and standing guardrails. Use zero external CDNs for offline artifacts, zero hardcoded local home paths, and keep every numerical claim paired with its exact denominator and test command. End every milestone with syntax checks, self-tests, and a privacy/secret scan returning 0 blocks and 0 warnings.",
            },
            {
                "id": "sysprompt-geometric-veto-reviewer",
                "title": "Independent Geometric-Veto Critic Prompt",
                "prompt": "Review this artifact as an independent critic who did not author it. Score 0 to 100 across correctness, schema fidelity, reproducibility, visual/signal craft, security/privacy hygiene, and maintainability. Compute both the linear average and the Geometric-Veto score; issue an automatic REJECT with prescriptive patch instructions if any single safety, privacy, or schema dimension falls below 80.",
            },
        ],
    }


# ---------------------------------------------------------------------------
# 4. /optics-standards.json — AP-R01..AP-R17 & 8 Multi-Style Allowances
# ---------------------------------------------------------------------------

def build_optics_standards_json() -> dict[str, Any]:
    return {
        "ok": True,
        "service": "teleion-labs-index",
        "schema_id": "teleion.optics_and_3d_standards.v1",
        "updated_utc": RELEASE_DATE_UTC,
        "organization": "Teleion Labs Incorporated",
        "summary": "Open technical specification for AP-R01 through AP-R17 photoreal 3D geometry, 8-to-10-channel PBR stacking, anti-cartoon chromaticity ceilings, Pass 1-to-5 aerospace escalation, Cinema Atmosphere AR v3 grazing edge-feathering optics, and 8 multi-style render ideation allowances.",
        "standards_ap_r01_to_ap_r17": [
            {"code": "AP-R01", "title": "Hero Geometric Density Floor", "requirement": "Hero vehicles/aircraft/machines reach >= 75,000 triangles (120K-250K+ via Pass 1-to-5 curvature subdivision; >= 500K-1M+ for flagship cinema worlds)."},
            {"code": "AP-R02", "title": "Articulated Structural Sub-Assemblies", "requirement": "Hero mechanical assets include >= 35 discrete sub-assemblies, >= 1,500 GPU-instanced surface fasteners/rivets, transparent Fresnel canopies with 3D cockpit interiors, and >= 16-petal articulated exhaust irises."},
            {"code": "AP-R03", "title": "Multi-Channel 2K PBR & Micro-Detail Stacking", "requirement": "Hero surfaces supply >= 2048x2048 textures across >= 4 core channels (Albedo, Normal, Roughness, Metalness/AO) plus >= 8x tiled micro-detail normals and GPU dFdx/dFdy LEADR roughness broadening."},
            {"code": "AP-R04", "title": "Real-World Environment Complexity Floor", "requirement": "Zero flat-box landmarks or 1D sine oceans; use >= 50K-100K tri Gerstner oceans or triplanar ridged terrain with multi-part landmarks and Rayleigh/Mie scattering."},
            {"code": "AP-R05", "title": "Real-Photo Quantitative Reference Setpoints", "requirement": "Calibrate edge density, facet distribution, 1/f^beta spectral slope, OKLab chroma, and specular kurtosis against public-domain real photographs."},
            {"code": "AP-R06", "title": "Temporal Motion & Audio Broadcast Gate", "requirement": "Verify optical flow continuity, clip-safe -16/-14 LUFS loudness, yuv420p compatibility, and zero robotic OS speech synthesis."},
            {"code": "AP-R07", "title": "Mandatory 3-Macro Inspection & Atomic Rollback", "requirement": "Render and visually inspect 3 macro close-ups (Interior/Core, Articulated Joint/Nozzle, Grazing-Light Surface) plus Hero 3/4 and Wide views; roll back any pass that regresses metrics."},
            {"code": "AP-R08", "title": "Hard Ban on Dumb-Box Architecture", "requirement": "Every architectural or product hero requires physically recessed window/door apertures (>= 0.15m reveal depth), molded cornices/eaves/trim, beveled industrial edges, and minimum vertex density (>= 4,000 verts/villa, >= 12,000/tower)."},
            {"code": "AP-R09", "title": "Information-Entropy & Detail Bit-Floor", "requirement": "Enforce Shannon render entropy >= 5.8 bits/byte (>= 6.2 flagship cinema), Sobel edge density >= 0.14, and 1/f^beta spectral slope beta in [1.5, 2.55]."},
            {"code": "AP-R10", "title": "Full 8-to-10-Channel Physically Coupled PBR", "requirement": "Couple Albedo, Tangent Normal, Tiled Micro-Detail Normal, Roughness, Metalness, Cavity/AO, Height/Displacement, and Clearcoat/Sheen/Emissive with GPU LEADR."},
            {"code": "AP-R11", "title": "Memory-Safe Sequential Workers & Async Proxies", "requirement": "Isolate heavy inference/render stages sequentially with subprocess memory reclamation and non-blocking HTTP 202 queues to prevent CPU RAM OOMs and 100s gateway timeouts."},
            {"code": "AP-R12", "title": "Persistent Declarative Ratchet Loop", "requirement": "Force Measure -> Critique -> Mutate -> Verify -> Rollback-on-Regression across append-only JSONL ledgers until 100% of contract directives pass."},
            {"code": "AP-R13", "title": "Ban on the High-Triangle Primitive Trap", "requirement": "Ground hero silhouettes on real CAD, photogrammetry, height-displaced scanned terrain (>= 256x256), or smooth subdivided bevelled assemblies rather than stacked raw primitives."},
            {"code": "AP-R14", "title": "Anti-Cartoon Lighting, Optics & Chromaticity Ceiling", "requirement": "Require real 32-bit .hdr/.exr PMREM IBL, GTAO/baked contact occlusion + soft shadows, 35mm-85mm cinema focal lengths, restrained bloom (strength <= 0.35, threshold >= 0.88), filmic print LUT (AgX/Kodak 2383), OKLab chroma P90 <= 0.15, and flat-blocky ratio <= 18%."},
            {"code": "AP-R15", "title": "Multi-Scale Weathering & Cavity Coupling", "requirement": "Layer 3 spatial texture frequencies (Macro world grime/dampness + Meso 1K-2K scanned PBR + Micro 12x-24x tiled normal/LEADR) with curvature edge wear and crevice AO darkening."},
            {"code": "AP-R16", "title": "Directed Anti-Cartoon Guarding DAG", "requirement": "Score scenes across 6 coupled verification nodes converging to Composite Anti-Cartoon Photoreal Score >= 82/100 with 0 critical flags."},
            {"code": "AP-R17", "title": "Cinema Atmosphere, Anti-Reflection (AR) & Grazing Edge-Feathering Optics", "requirement": "Clamp roughness-coupled grazing Fresnel F90 <= 0.88, apply Kaplanyan/Tokuyoshi geometric specular AA, feather silhouette N.V rims, layer volumetric Mie haze, and achieve hot_edge_clip_ratio == 0.00% and specular_clip_245 == 0.00%."},
        ],
        "ap_r17_optical_specification": {
            "version": "3.0.0",
            "equations": {
                "f90_grazing_fresnel_clamp": "F90 = clamp(0.18 + 0.72 * pow(1.0 - roughness, 1.4), 0.18, 0.88)",
                "kaplanyan_tokuyoshi_specular_aa": "dNdx = dFdx(N); dNdy = dFdy(N); variance = min(specAAVariance * (dot(dNdx, dNdx) + dot(dNdy, dNdy)), specAAThreshold); roughness_eff = sqrt(clamp(roughness^2 + variance, 0.0, 1.0))",
                "nv_edge_feathering": "rim = smoothstep(0.0, featherEdge, clamp(dot(N, V), 0.0, 1.0)); spec_feathered = mix(spec * rimSpecRetention, spec, rim)",
                "henyey_greenstein_mie_scatter": "P(cos_theta, g) = (1 - g^2) / (4 * pi * (1 + g^2 - 2*g*cos_theta)^(3/2)), default g = 0.68",
                "filmic_highlight_shoulder": "Soft rolloff above knee 0.82 approaching specularCeiling 0.93 with subtle warm halation (threshold 0.74, strength 0.16).",
            },
            "thresholds": {
                "f90_max": 0.88,
                "oklab_chroma_p90_max_photoreal": 0.15,
                "hot_edge_clip_ratio_pct_target": 0.0,
                "specular_clip_245_pct_target": 0.0,
                "ar_optics_score_min": 85.0,
            },
            "curated_presets": [
                {
                    "id": "cinema_velvet",
                    "label": "Cinema Velvet AR",
                    "f90_range": [0.18, 0.88],
                    "spec_aa_variance": 0.36,
                    "spec_aa_threshold": 0.22,
                    "feather_edge": 0.28,
                    "rim_spec_retention": 0.22,
                    "mie_anisotropy": 0.68,
                    "highlight_knee": 0.82,
                    "highlight_ceiling": 0.93,
                },
                {
                    "id": "golden_mie_haze",
                    "label": "Golden Mie Atmosphere",
                    "f90_range": [0.18, 0.84],
                    "spec_aa_variance": 0.40,
                    "spec_aa_threshold": 0.24,
                    "feather_edge": 0.30,
                    "rim_spec_retention": 0.18,
                    "mie_anisotropy": 0.72,
                    "highlight_knee": 0.80,
                    "highlight_ceiling": 0.91,
                },
                {
                    "id": "noir_stealth_ar",
                    "label": "Noir Stealth AR",
                    "f90_range": [0.18, 0.82],
                    "spec_aa_variance": 0.38,
                    "spec_aa_threshold": 0.22,
                    "feather_edge": 0.26,
                    "rim_spec_retention": 0.16,
                    "mie_anisotropy": 0.62,
                    "highlight_knee": 0.78,
                    "highlight_ceiling": 0.895,
                },
            ],
            "measured_proof_summary": {
                "plates_processed": 4,
                "avg_hot_edge_clip_pct_before": 5.054,
                "avg_hot_edge_clip_pct_after": 0.0,
                "avg_specular_clip_245_pct_before": 0.334,
                "avg_specular_clip_245_pct_after": 0.0,
                "avg_ar_optics_score_before": 53.63,
                "avg_ar_optics_score_after": 96.09,
                "avg_ar_optics_score_delta": 42.46,
            },
        },
        "pass_1_to_5_escalation_ladder": [
            {"pass": 1, "stage": "Coarse Parametric Silhouette", "focus": "Proportion, airfoil/structural sweep, physics collision envelope, 60 FPS verification."},
            {"pass": 2, "stage": "Curvature Subdivision & Sub-Assembly Split", "focus": "Curvature-guided Loop/Catmull-Clark refinement + >= 35 discrete articulated parts + AP-R08 recessed apertures >= 0.15m."},
            {"pass": 3, "stage": "Instanced Micro-Geometry & Articulated Irises", "focus": ">= 1,500 GPU-instanced fasteners/rivets + >= 16-petal articulated nozzles/portals while holding draw calls <= 120."},
            {"pass": 4, "stage": "8-to-10-Ch PBR, LEADR & Thermal/Cavity Weathering", "focus": "Scanned 2K PBR + 12x-24x micro-detail normal + GPU LEADR + thermal patina + HDRI PMREM + GTAO + AP-R17 AR optics."},
            {"pass": 5, "stage": "3-Macro Visual Inspection & Atomic Rollback", "focus": "Inspect Core/Interior, Joint/Iris, and Grazing-Light Surface crops; automatically roll back any metric regression."},
        ],
        "multi_style_ideation_allowances_8": [
            {
                "id": "photoreal_ar_cinema",
                "name": "Photoreal AR Cinema",
                "tagline": "AgX filmic curve + AR Fresnel F90 <= 0.88 + volumetric atmosphere",
                "qa_rules": {"oklab_chroma_p90_max": 0.15, "fresnel_f90_max": 0.88, "min_recess_depth_m": 0.15, "min_layers": 1, "min_faces": 16},
            },
            {
                "id": "cad_technical_iso",
                "name": "CAD Technical Iso",
                "tagline": "Crisp engineering drafting, hidden dashed lines, dimension arrows & 30-deg snap vectors",
                "qa_rules": {"oklab_chroma_p90_max": 0.24, "fresnel_f90_max": 0.88, "min_recess_depth_m": 0.0, "min_layers": 1, "min_faces": 4, "iso_alignment_recommended": 0.45},
            },
            {
                "id": "blueprint_cutaway",
                "name": "Blueprint Cutaway",
                "tagline": "Multi-layer structural cutaway exposing inner shells, ribs & section hatching",
                "qa_rules": {"oklab_chroma_p90_max": 0.26, "fresnel_f90_max": 0.88, "min_recess_depth_m": 0.1, "min_layers": 2, "min_faces": 10},
            },
            {
                "id": "stylized_cel_pbr",
                "name": "Stylized Cel-PBR",
                "tagline": "Hard 3-band cel light steps + PBR edge-feathered specular + ink silhouettes",
                "qa_rules": {"oklab_chroma_p90_max": 0.25, "fresnel_f90_max": 0.85, "min_recess_depth_m": 0.12, "min_layers": 1, "min_faces": 12},
            },
            {
                "id": "clay_sculpt_maquette",
                "name": "Clay Sculpt Maquette",
                "tagline": "Pure warm matte clay studio lighting for unbiased form & edge-flow critique",
                "qa_rules": {"oklab_chroma_p90_max": 0.09, "fresnel_f90_max": 0.45, "min_recess_depth_m": 0.15, "min_layers": 1, "min_faces": 12},
            },
            {
                "id": "voxel_ssvdag_hybrid",
                "name": "Voxel SSVDAG Hybrid",
                "tagline": "Volumetric voxel step-block core fused with bevelled mechanical armor shells",
                "qa_rules": {"oklab_chroma_p90_max": 0.22, "fresnel_f90_max": 0.85, "min_recess_depth_m": 0.08, "min_layers": 1, "min_faces": 8},
            },
            {
                "id": "sumi_ink_editorial",
                "name": "Sumi-Ink Editorial",
                "tagline": "Variable-weight brush contours, washi parchment grain & kintsugi gold seams",
                "qa_rules": {"oklab_chroma_p90_max": 0.14, "fresnel_f90_max": 0.50, "min_recess_depth_m": 0.0, "min_layers": 1, "min_faces": 6},
            },
            {
                "id": "exploded_subassembly",
                "name": "Exploded Sub-Assembly",
                "tagline": "Shell layers & aperture surfaces exploded along CAD axes with BOM leader lines",
                "qa_rules": {"oklab_chroma_p90_max": 0.22, "fresnel_f90_max": 0.85, "min_recess_depth_m": 0.12, "min_layers": 2, "min_faces": 12},
            },
        ],
    }


# ---------------------------------------------------------------------------
# 5. /game-design-blueprints.json — Clean-Room Game Systems & World Design
# ---------------------------------------------------------------------------

def build_game_design_blueprints_json() -> dict[str, Any]:
    return {
        "ok": True,
        "service": "teleion-labs-index",
        "schema_id": "teleion.game_design_blueprints.v1",
        "updated_utc": RELEASE_DATE_UTC,
        "organization": "Teleion Labs Incorporated",
        "clean_room_charter": {
            "status": "PRE_PRODUCTION_DESIGN_AND_SYSTEMS_ARCHITECTURE_ONLY",
            "game_source_code_included": False,
            "game_assets_included": False,
            "note": "Contains exclusively generalized game-design specifications, mathematical mechanics models, world-building frameworks, and studio governance blueprints.",
        },
        "summary": "Public clean-room game systems reference library documenting 9x9 elemental cellular-automaton interactions, rotating concentric cube syzygy vaults, celestial star-lens optics, playable relativity, mid-game genre-twist easter-egg design, and 12-agent studio rotation governance.",
        "flagship_concepts": [
            {
                "id": "concept-nine-realms-fracture-engine",
                "title": "Nine Realms: Fracture Engine (9x9 Combinatorial Elemental World Blueprint)",
                "genre": "Multi-Realm 3D Action-Puzzle Adventure with Destructible Voxels",
                "elements_9": [
                    "1. Pyre (Fire)",
                    "2. Abyssal (Water)",
                    "3. Frost (Ice)",
                    "4. Volt (Lightning)",
                    "5. Basalt (Stone)",
                    "6. Umbra (Shadow)",
                    "7. Chrono (Time)",
                    "8. Aether (Gravity/Light)",
                    "9. Fracture (Cross-Realm Rift)",
                ],
                "combinatorial_matrix_summary": "All 81 asymmetric (Source -> Target) pairs resolve deterministically through an Elemental Cellular Automaton (ECA) with zero random soft-locks.",
                "signature_cascades": [
                    {"reaction": "Thermal Shock Shatter (Pyre + Frost)", "trigger": "|dT| >= 320 C in < 0.25s on brittle voxel", "effect": "3.0x structural break multiplier + 3.5m radial fracture propagation + 24 N.s knockback."},
                    {"reaction": "Superheated Steam Geyser (Pyre + Abyssal)", "trigger": "T_src >= 450 C contacting wetness W >= 0.65", "effect": "6s cylindrical plume (r=2.4m, h=11.5m) with +38 m/s^2 vertical lift and 85% enemy sightline occlusion."},
                    {"reaction": "Flash-Glacier Bridge (Abyssal + Frost)", "trigger": "Frost impacts liquid water (T <= 45 C)", "effect": "Flood-freezes up to 48 connected surface voxels into load-bearing climbable ice ramps (permanent if Chrono-locked)."},
                    {"reaction": "Obsidian Rampart Sculpting (Basalt + Pyre -> Abyssal)", "trigger": "Basalt heated >= 800 C then quenched within 4.0s", "effect": "Crystallizes into permanent blast-resistant obsidian cover and traversal steps."},
                    {"reaction": "Kinetic Stasis Slingshot (Chrono + Telekinesis/Melee)", "trigger": "Frozen rigid body absorbs k in [1..5] impulses", "effect": "Accumulates clamped vector impulse (<= 120 N.s) released as hypersonic projectile or player launch."},
                    {"reaction": "3D Cross-Realm Bleed Sphere (Fracture Rift Prism)", "trigger": "Sphere C with radius R in [4.5m, 11.0m]", "effect": "Voxel physics, ECA, and shaders inside ||p - C|| < R evaluate Realm B directly inside Realm A."},
                ],
            },
        ],
        "universal_world_mechanics_modules": [
            {
                "id": "mech-concentric-cube-syzygy-vaults",
                "title": "Rotating Concentric Cube & Orrery Syzygy Vaults",
                "architecture": "3 nested concentric 3D shells (Outer Crust, Mantle Ring, Inner Core) or a 3x3x3 rotating biome cube whose subterranean tunnels, aqueducts, and vault shafts physically seal and unseal as shells rotate.",
                "syzygy_condition": "|angle_outer - angle_mantle| mod 90 deg < 2.5 deg",
                "emergent_payoff": "When shafts align, real elements (magma, rivers, light beams) pour across shell layers, melting buried glaciers or exposing hidden boss arenas.",
            },
            {
                "id": "mech-celestial-star-lens-optics",
                "title": "Celestial Star-Lens Optics & Kepler Orbital Ray-Solver",
                "architecture": "Keplerian orbiting suns/moons supply live direction vectors L_k(t) to both WebGL2 atmosphere shaders and a deterministic optical ray cascade (Star -> Condenser Lens -> Splitter Prism -> Target Voxel).",
                "flux_equation": "solar_flux = intensity * focus_gain * cos(theta)",
                "emergent_payoff": "Aiming giant obsidian-framed crystal lenses through portals melts glacial walls into flowing water, boils pools into steam elevators, and splits fire beams into 3-lock prismatic puzzles.",
            },
            {
                "id": "mech-playable-relativity",
                "title": "Playable Special & General Relativity (Proper Time, Contraction & Doppler Combat)",
                "proper_time_equation": "dt_proper(i) = dt_world * sqrt(1 - (v_i / c_game)^2) * sqrt(1 - r_s / max(r_i, 1.05 * r_s))",
                "pillars": [
                    "Gravitational Time Dilation: Step near a miniature singularity anchor to slow personal clock and fast-forward slow orbital syzygies 10x.",
                    "Lorentz Length Contraction Dash: Accelerating near 0.85 c_game contracts traversal gaps along the velocity axis by 1 / gamma in both vertex shaders and collision math.",
                    "Relativistic Doppler Combat: Dash toward warm infrared beams to blue-shift them into parryable plasma, or dash away from lethal UV boss lasers to red-shift them into harmless amber light.",
                ],
            },
            {
                "id": "mech-midgame-twist-and-interactive-easter-eggs",
                "title": "Mid-Game Structural Twist & Interactive Easter-Egg Architecture",
                "design_philosophy": "Inspired by classic indie structural twists (such as linear-to-interconnected world inversions and meta shopkeeper banter): every joke is playable interaction rather than passive text walls.",
                "patterns": [
                    "Forbidden Escalating Prop: Repeatedly interacting with a mundane warning prop escalates deadpan dialogue across 12 touches before triggering a 60-second secret wireframe debug mini-boss.",
                    "Chronos Monologue Interruption: Triggering time-rewind during a boss's dramatic speech plays voice/captions backward until the boss breaks character and awards a hidden title.",
                    "Physics-Engine-Driven Death Roasts: Context-aware one-liners keyed directly to deterministic physics death codes (self-crushed boulder, melted own bridge, blue-shifted own beam).",
                    "Sequence-Breaker Acknowledgment: Dedicated state checks reward creative elemental traversal skips with bonus currency and bespoke archivist commentary.",
                    "Live Telemetry Fourth-Wall Toggle: Inspecting the debug memory/FPS overlay triggers a playful in-world bubble referencing the memory arena without obscuring metrics.",
                    "Interactive Ending Credits: Playable physics sandbox during credits where falling text blocks shatter into voxel confetti.",
                ],
            },
        ],
        "studio_operations_blueprint": {
            "title": "12-Agent Rotating Clean-Room Studio OS",
            "schedule_invariants": {
                "agent_roles": 12,
                "campaign_days": 28,
                "shifts_per_day": 4,
                "total_shifts": 112,
                "self_reviews_allowed": 0,
                "directed_author_reviewer_pairs": "132 / 132 (100% coverage)",
                "concurrent_heavy_renderers_cap": 1,
            },
            "governance_controls": [
                "Non-overlapping directory leases prevent concurrent agent write conflicts.",
                "6-agent council compares Linear vs Geometric-Veto vs Harmonic scores before promoting any milestone.",
                "Pass 1-to-5 atomic rollback ratchet automatically restores the previous green checkpoint on any quality or FPS regression.",
                "Transparent AI disclosure receipt logged continuously from Day 1 through Day 28.",
            ],
        },
    }


# ---------------------------------------------------------------------------
# 6. teams.teleionlabs.com Schema-Exact Merge Packs
# ---------------------------------------------------------------------------

def build_teams_agent_index_additions(live_agent_index: dict[str, Any]) -> dict[str, Any]:
    """Build 11 new 10-dimension-rated showcases_and_kits matching live teams.teleionlabs.com/agent-index.json."""
    additions: list[dict[str, Any]] = [
        {
            "id": "teleion-omnigraph-v2-dynweight-wasm",
            "category": "Teleion Knowledge Graph · Dynamic Weighting",
            "title": "OmniGraph v2: 36D+4PCA Dynamic Knowledge Graph & 7-Regime Blood Wasm",
            "stage": "Live Open-Source MIT Repo (7/7 V1-V7 PASS, 3-way bit-exact)",
            "license": "MIT",
            "source_url": "https://github.com/ThatAITechGuy/teleion-omnigraph-v2",
            "intel_bit_id": "b_3349dad4415f3b460011",
            "what_it_does": "Multi-layer knowledge graph spanning 3,537 nodes across 36D+4PCA dynamic dimensions, L8-L12 emergent edges, safe AST formula sandbox, and 7 non-linear weighting regimes (Linear, Geometric-Veto, Harmonic, Power-Lp, Softmax, CRITIC x Entropy, Bayesian+PPR) compiled to a 39.2 KB 0-import Blood 0.0.28 Wasm kernel.",
            "hashtags": [
                "#KnowledgeGraph",
                "#WebAssembly",
                "#BloodLang",
                "#VectorSearch",
                "#AIAgents",
                "#OpenSource",
            ],
            "recreation_prompt": "Implement a 36D+4PCA dynamic multi-vector scorer supporting all 7 non-linear regimes (Linear through Geometric-Veto, CRITIC x Shannon Entropy, and Bayesian+PPR), compile the batch kernel to 0-import Wasm under 45 KB with bit-exact native parity, and validate L8-L12 emergent edges across V1-V7 automated gates.",
            "adjustments_and_skills": [
                "Switch from Linear to Geometric-Veto whenever a single low safety or confidence dimension must veto high average scores.",
                "Stream little-endian float32 vector matrices straight into Wasm linear memory to rank 3,500+ nodes in under 1.5 ms inside offline browsers.",
            ],
            "ratings": _rated(98, 92, 96, 97, 84, 99, 98, 95, 96, 98),
        },
        {
            "id": "teleion-anti-collapse-spintax-v2",
            "category": "Teleion Prompt Engineering · Anti-Collapse",
            "title": "Anti-Collapse Stochastic Interrogator & 12.37B+ Multilingual Spintax",
            "stage": "Live Open-Source MIT Repo (V1-V7 100% factual invariance)",
            "license": "MIT",
            "source_url": "https://github.com/ThatAITechGuy/teleion-omnigraph-v2",
            "intel_bit_id": None,
            "what_it_does": "Pure-stdlib prompt and eval diversification engine generating 12.37B+ realizations across 60 epistemic lenses, 6 cognitive registers, 6 syntactic frames, and 6 languages (en/es/fr/de/ja/tl) with protected token masking and V7 diversity gates (Distinct-2 >= 0.72, Jaccard >= 0.55, factual invariance == 1.0).",
            "hashtags": [
                "#PromptEngineering",
                "#AIEvals",
                "#Multilingual",
                "#Spintax",
                "#Python",
                "#OpenSource",
            ],
            "recreation_prompt": "Build a weighted nested spintax parser with protected span masking for code symbols, metrics, and citations; couple 10 epistemic lenses x 6 registers x 6 syntactic frames x 6 languages with UCB1 and Boltzmann surprise samplers; and fail closed if Distinct-2 < 0.72 or factual invariance drops below 1.0.",
            "adjustments_and_skills": [
                "Keep evidence citations and numeric metrics locked in protected spans so linguistic diversification never corrupts factual grounding.",
                "Use mixed_polyglot batches during agent evaluations to expose brittle single-language prompt overfitting.",
            ],
            "ratings": _rated(98, 93, 97, 96, 74, 99, 98, 95, 95, 97),
        },
        {
            "id": "teleion-qd-map-elites-variety-forge",
            "category": "Teleion 3D Design · Quality-Diversity",
            "title": "MAP-Elites + Repulsive-DPP Visual Genome Forge (44.24B+ Space)",
            "stage": "Live Open-Source MIT Repo (24/24 unique cells, mean cosine 0.097)",
            "license": "MIT",
            "source_url": "https://github.com/ThatAITechGuy/teleion-creative-optics-and-studio-blueprints",
            "intel_bit_id": "b_9e63566800802b021f32",
            "what_it_does": "12-axis physics-grounded visual genome engine spanning 44.24B+ unique specifications that crossbreeds render palettes, drawing contours, motion references, and dynamic dimensions inside an 8x8 MAP-Elites grid selected via greedy MAP-inference Repulsive-DPP.",
            "hashtags": [
                "#QualityDiversity",
                "#MAPElites",
                "#DPP",
                "#Procedural3D",
                "#GameDesign",
                "#OpenSource",
            ],
            "recreation_prompt": "Encode visual concepts as a 12-axis physics-grounded genome mapped onto an 8x8 MAP-Elites silhouette-by-atmosphere archive, crossbreed extracted contour/palette Reference DNA, and run greedy MAP-inference Repulsive-DPP over a 16x candidate pool enforcing max pairwise cosine <= 0.40 and OKLab chroma P90 <= 0.15.",
            "adjustments_and_skills": [
                "Check mean Hamming genome distance (>= 0.75) and max pairwise cosine similarity before running expensive GPU renders.",
                "Bind reference DNA as portable relative JSON contours so 2D sketches, 3D renders, and motion curves crossbreed deterministically.",
            ],
            "ratings": _rated(97, 90, 95, 94, 95, 97, 98, 94, 95, 98),
        },
        {
            "id": "teleion-cinema-ar-atmosphere-v3",
            "category": "Teleion Shaders & Optics · AP-R17",
            "title": "Cinema Atmosphere, Anti-Reflection (AR) & Edge-Feathering Optics v3",
            "stage": "Live Open-Source MIT Repo (hot-edge glare 5.05% -> 0.00%)",
            "license": "MIT",
            "source_url": "https://github.com/ThatAITechGuy/teleion-creative-optics-and-studio-blueprints",
            "intel_bit_id": "b_15e09081035fc4eabc00",
            "what_it_does": "Drop-in Three.js / WebGL2 optical module and FFmpeg grade implementing AP-R17: roughness-coupled Fresnel clamp (F90 <= 0.88), Kaplanyan/Tokuyoshi derivative specular AA, N.V grazing edge-feathering, and volumetric Mie haze lifting AR optics score from 53.63 to 96.09.",
            "hashtags": [
                "#ThreeJS",
                "#WebGL2",
                "#PBR",
                "#Shaders",
                "#Cinematography",
                "#ACES",
            ],
            "recreation_prompt": "Inject F90 = clamp(0.18 + 0.72 * pow(1.0 - roughness, 1.4), 0.18, 0.88), Kaplanyan/Tokuyoshi dFdx/dFdy specular AA, N.V silhouette edge feathering, and Mie forward scatter (g=0.68) into Three.js PBR shaders; verify before/after plates with an automated hot-edge clip critic reaching 0.00% clip.",
            "adjustments_and_skills": [
                "Pair with Google Filament specular AA baselines (variance 0.15, threshold 0.20) for general PBR or Cinema Velvet AR (0.36 / 0.22) for hero grazing rims.",
                "Use the matched FFmpeg filter_complex shoulder curve so offline H.264 masters inherit identical anti-clipping highlight roll-off.",
            ],
            "ratings": _rated(99, 94, 96, 94, 98, 98, 98, 95, 96, 98),
        },
        {
            "id": "teleion-cad-snap-morphogenesis-lab",
            "category": "Teleion 3D Modeling · CAD Morphogenesis",
            "title": "CAD-Snap & Primitive-to-Hero Morphogenesis Across 8 Render Styles",
            "stage": "Live Open-Source MIT Repo (81.96% Chamfer / 68.49% Hausdorff reduction)",
            "license": "MIT",
            "source_url": "https://github.com/ThatAITechGuy/teleion-shape-engines",
            "intel_bit_id": "b_0e927e39e087bd806e0f",
            "what_it_does": "Pure-stdlib topological CAD progression engine evolving 7 primitive seeds via 6 mesh operators (+1 vertex, edge loop, recessed inset >= 0.15m, bevel, shell, curvature subdiv) and 4 CAD smart-snaps (REAL, CURVE, ISO 30-deg, SYMMETRY) with style-specific QA across 8 render allowances.",
            "hashtags": [
                "#CAD",
                "#Procedural3D",
                "#Topology",
                "#Isometric",
                "#3DModeling",
                "#OpenSource",
            ],
            "recreation_prompt": "Implement a deterministic mesh progression engine evolving primitive seeds across 12 topological steps with Chamfer/Hausdorff convergence tracking, AP-R08 recessed aperture validation (>= 0.15m), OBJ + technical SVG export, and 8 multi-style render allowances (Photoreal AR Cinema through Exploded Sub-Assembly).",
            "adjustments_and_skills": [
                "Validate architectural and hero mechanical meshes under Clay Sculpt Maquette (chroma <= 0.09) first so silhouette flaws cannot hide behind textures.",
                "Use Blueprint Cutaway and Exploded Sub-Assembly allowances to verify >= 2 structural shell layers automatically.",
            ],
            "ratings": _rated(98, 91, 95, 95, 94, 98, 98, 94, 96, 96),
        },
        {
            "id": "teleion-12-agent-rotating-studio-os",
            "category": "Teleion Multi-Agent Ops · Clean-Room Studio",
            "title": "12-Agent Rotating Studio OS & Pass 1-to-5 Atomic Rollback Ratchet",
            "stage": "Live Open-Source MIT Repo (0 self-reviews / 112 shifts)",
            "license": "MIT",
            "source_url": "https://github.com/ThatAITechGuy/teleion-creative-optics-and-studio-blueprints",
            "intel_bit_id": "b_976fc024d8e2de9f42a3",
            "what_it_does": "Clean-room multi-agent operations harness scheduling 12 distinct roles across 28 days (112 shifts) with 0 self-reviews, 132/132 directed author-reviewer pairs, non-overlapping directory leases, 1-heavy-renderer baton, Geometric-Veto council arbitration, and automated Pass 1-to-5 regression rollbacks.",
            "hashtags": [
                "#MultiAgent",
                "#AIAgents",
                "#GameStudio",
                "#CleanRoom",
                "#AgentHarness",
                "#OpenSource",
            ],
            "recreation_prompt": "Build a clean-room 12-agent rotation generator enforcing 0 self-reviews across 112 shifts and 100% 132/132 directed pair coverage, pair it with a 6-agent Geometric-Veto critique council and Pass 1-to-5 atomic rollback ledger, and export structured AI disclosure logs with zero game code.",
            "adjustments_and_skills": [
                "Use Geometric-Veto arbitration so a single privacy, clean-room, or visual defect blocks release regardless of high mean scores.",
                "Enforce non-overlapping directory leases per shift before launching concurrent coding agents on one workstation.",
            ],
            "ratings": _rated(98, 93, 96, 95, 86, 99, 98, 95, 96, 97),
        },
        {
            "id": "teleion-rust-blood-infra-core",
            "category": "Teleion Systems · Rust & Blood 0.0.28",
            "title": "Zero-Dep Rust + Blood 0.0.28 Infra Core (43.4x Sanitizer & 39 KB Wasm)",
            "stage": "Live Open-Source MIT Repo (0 crates, 0 warnings, 3-way bit-exact)",
            "license": "MIT",
            "source_url": "https://github.com/ThatAITechGuy/teleion-infra-core",
            "intel_bit_id": "b_b6d4b4e42708a3d6c1a7",
            "what_it_does": "Zero-external-crate native Rust CLI (43.4x faster secret/PII/path/CDN sanitizer, host disk/swap sentinel, FIPS SHA-256 hash-chained swarm baton WAL) bridged via POSIX dlopen to an Anomaly Blood 0.0.28 policy and 256-task auction kernel compiled to native ARM64 and 39.0 KB 0-import Wasm.",
            "hashtags": [
                "#RustLang",
                "#BloodLang",
                "#WebAssembly",
                "#Security",
                "#DevSecOps",
                "#SystemsProgramming",
            ],
            "recreation_prompt": "Compile a zero-external-crate Rust multi-tool binary with subcommands sanitize, sentinel, swarm-baton (RFC 6234 SHA-256 WAL + O_EXCL locks), and self-test, bridged dynamically to a 0-import Blood 0.0.28 Wasm/dylib policy scorer with bit-exact parity across native, Wasm, and Python reference.",
            "adjustments_and_skills": [
                "Run both the Rust native sanitizer and Python sanitizer with --strict-paths before every public push or artifact drop.",
                "Use the SHA-256 WAL baton to enforce the 10 GiB disk floor and 1-heavy-renderer cap at the filesystem lock level.",
            ],
            "ratings": _rated(99, 94, 96, 97, 62, 99, 98, 96, 98, 98),
        },
        {
            "id": "teleion-physical-ai-cinema-launch-factory",
            "category": "Teleion Physical AI & Media · 365-Day Launch",
            "title": "Physical AI Kinematics, Broadcast Voiced Cinema & 365-Day Launch Engine",
            "stage": "Live Open-Source MIT Repo (365/365 unique drops, 0 cliches)",
            "license": "MIT",
            "source_url": "https://github.com/ThatAITechGuy/teleion-rendering-systems",
            "intel_bit_id": "b_bb0763d0e49265d3a893",
            "what_it_does": "Integrates 6-DOF inverse kinematics, symplectic crystal lattice physics, Pass 1-to-5 aerospace escalation, -16/-14 LUFS broadcast voiced cinema with bilingual word-highlighted captions, and a 365-day anti-collapse release calendar generator.",
            "hashtags": [
                "#PhysicalAI",
                "#Robotics",
                "#FFmpeg",
                "#CinemaAudio",
                "#Captions",
                "#CreatorOps",
            ],
            "recreation_prompt": "Combine 6-DOF kinematics and symplectic simulation with a Pass 1-to-5 rendering ladder, neural voice narration mastered to -16/-14 LUFS (zero robotic OS speech synthesis), bilingual word-highlighted .ASS/.VTT captions, and a 365-day anti-collapse content calendar audited for 100% unique headlines and 0 cliches.",
            "adjustments_and_skills": [
                "Verify every broadcast export with ffprobe for yuv420p, 1:1 SAR, +faststart, and -16/-14 LUFS before scheduling.",
                "Run Distinct-n and length <= 280 char checks across multi-quarter launch calendars to eliminate repetitive template drift.",
            ],
            "ratings": _rated(96, 90, 94, 93, 95, 96, 97, 94, 95, 95),
        },
        {
            "id": "recursive-3d-realism-loop",
            "category": "Teleion 3D Raytracing · Self-Improving Loop",
            "title": "Recursive + Recurrent 3D Realism Learning Engine (Zero-Crate Rust PBR)",
            "stage": "Live Open-Source MIT Repo (F1 40.50->87.10, F2 +4.62, F3 +6.73)",
            "license": "MIT",
            "source_url": "https://github.com/ThatAITechGuy/teleion-recursive-3d-realism-loop",
            "intel_bit_id": "b_15e09081035fc4eabc00",
            "what_it_does": "Zero-crate pure-Rust multi-bounce Cook-Torrance GGX PBR raytracer coupled with 4->16 spatial quadtree defect localization, 7-facet Geometric-Veto atomic rollback (6/6 caught), and a 7x12 Broyden recurrent sensitivity learner accelerating convergence across 3 raytraced flagships (F2 4->2 passes-to-80, F3 5->2 passes-to-85).",
            "hashtags": [
                "#RustLang",
                "#Raytracing",
                "#PBR",
                "#3DRealism",
                "#Quadtree",
                "#OpenSource",
            ],
            "recreation_prompt": "Build a zero-crate Rust multi-bounce GGX PBR raytracer with Radix-2 2D FFT spectral slope, OKLab P90 chroma, AP-R17 F90 <= 0.88 clamp, 4->16 spatial quadtree defect targeting, Geometric-Veto atomic rollback on Pass-4 adversarial probes, and a 7x12 Broyden recurrent sensitivity transfer learner validated across Cold-Start vs Transfer ablations.",
            "adjustments_and_skills": [
                "Always pair hero passes with 3 zoomed 2x2 SSAA macro cameras so micro-seams, irises, and cockpit interiors get scored directly on pixels.",
                "Keep the Pass-4 high-glare probe (F90=0.996) active so Geometric-Veto rollback integrity is proven on every trajectory.",
            ],
            "ratings": _rated(99, 94, 96, 95, 98, 99, 98, 97, 96, 99),
        },
        {
            "id": "10mb-hyperreal-asset-lake",
            "category": "Teleion 3D Assets · Offline < 10 MiB WebGL2",
            "title": "10 MB Hyperreal Asset Lake (6.66 MiB ZIP, 19.6x WebP ORM, CC0 GLBs)",
            "stage": "Live Open-Source MIT Repo (6.66 MiB Deflate ZIP, 0 CDNs)",
            "license": "MIT",
            "source_url": "https://github.com/ThatAITechGuy/teleion-10mb-hyperreal-asset-lake",
            "intel_bit_id": "b_0e927e39e087bd806e0f",
            "what_it_does": "Clean-room offline Three.js/WebGL2 + Blood Wasm starter kit fitting 6 shared 1K CC0 PBR stacks (27.23 MiB -> 1.39 MiB via 19.6x WebP ORM packing), 2 real 1K CC0 Poly Haven HDRIs, 4 repacked CC0 GLBs (117K+ tris, 3.68 MiB), AP-R17 optics, and 3 zero-import Blood Wasm kernels into a 6.66 MiB Deflate ZIP.",
            "hashtags": [
                "#ThreeJS",
                "#WebGL2",
                "#glTF",
                "#WebP",
                "#CC0",
                "#GameAssets",
            ],
            "recreation_prompt": "Pack 6 shared 1K CC0 PBR material stacks into linear WebP ORM textures (R=AO, G=Roughness, B=Metalness), repack 4 CC0 GLB props with EXT_texture_webp, bundle 2 real 1K CC0 Radiance HDRIs and 3 zero-import Blood Wasm kernels, and verify total Deflate ZIP size < 10.00 MiB with SHA-256 receipts and zero external CDNs.",
            "adjustments_and_skills": [
                "Share one compact 1K WebP ORM lake across props instead of bundling duplicate 2K PNG maps per mesh.",
                "Pair with AP-R17 F90 <= 0.88 and real 1K Poly Haven HDRI PMREM IBL for photoreal browser lighting under 7 MiB.",
            ],
            "ratings": _rated(99, 93, 97, 96, 97, 99, 98, 97, 98, 98),
        },
        {
            "id": "webaudio-foley-dsp",
            "category": "Teleion Audio DSP · Blood 0.0.28 Wasm32",
            "title": "43.6 KB Zero-Import Blood 0.0.28 WebAudio Reactive Foley DSP",
            "stage": "Live Open-Source MIT Repo (561,760/561,760 bit-exact, 630x RT)",
            "license": "MIT",
            "source_url": "https://github.com/ThatAITechGuy/teleion-webaudio-foley-dsp",
            "intel_bit_id": "b_bb0763d0e49265d3a893",
            "what_it_does": "Freestanding 43.64 KB (44,689 B) 0-import Anomaly Blood 0.0.28 Wasm32 + AudioWorklet physical Foley DSP engine synthesizing 8 reactive material impacts in Q16/Q24 fixed-point math with 561,760/561,760 bit-exact 3-way parity (ARM64==Wasm32==Python), 630x ARM64 / 322x Wasm throughput, and <= -1.55 dBFS soft-clipping.",
            "hashtags": [
                "#WebAudio",
                "#WebAssembly",
                "#BloodLang",
                "#ProceduralAudio",
                "#GameAudio",
                "#DSP",
            ],
            "recreation_prompt": "Compile a 0-import Anomaly Blood 0.0.28 Q16/Q24 fixed-point Foley DSP kernel under 50 KB implementing 8 reactive physical materials, algebraic soft-clipping <= -1.55 dBFS, 64-bit FNV-1a PCM checksums, a WebAudio/AudioWorklet ES module with Schroeder stereo reverb and WAV export, and a 561,760-sample 3-way bit-exact parity test.",
            "adjustments_and_skills": [
                "Replace 80 MB static WAV sound banks with one 43.64 KB Wasm kernel parameterized by physics velocity, mass, and time-scale.",
                "Verify 64-bit FNV-1a PCM checksums across ARM64, Wasm32, and Python to keep deterministic audio across browsers and native engines.",
            ],
            "ratings": _rated(99, 95, 97, 98, 86, 99, 98, 97, 99, 99),
        },
    ]

    return {
        "ok": True,
        "service": "teleion-labs-teams",
        "schema_id": "teleion.agent_index_additions.v1",
        "target_endpoint": "https://teams.teleionlabs.com/agent-index.json",
        "target_schema_id": live_agent_index["schema_id"],
        "target_array": "showcases_and_kits",
        "updated_utc": RELEASE_DATE_UTC,
        "rating_dimensions": list(live_agent_index["rating_dimensions"]),
        "additions_count": len(additions),
        "showcases_and_kits": additions,
    }


def build_teams_templates_additions(live_templates: dict[str, Any]) -> dict[str, Any]:
    """Build 6 new Kanban starter board templates matching live teams.teleionlabs.com/templates.json."""
    additions: list[dict[str, Any]] = [
        {
            "id": "dynamic-knowledge-graph-weighting-lab",
            "category": "ai-saas",
            "badge": "Knowledge Graph · 7-Regime Wasm",
            "title": "Dynamic Multi-Vector Knowledge Graph & 7-Regime Wasm Lab",
            "summary": "Starter board for indexing an engineering or org corpus into 36D+4PCA dimensions, L8-L12 emergent edges, and a 0-import WebAssembly ranker.",
            "timeline": "14-day architecture sprint",
            "source_url": "https://index.teleionlabs.com/systems.json",
            "recommended_feeds": [
                "ai-memory-and-graphs",
                "ai-agent-harnesses",
                "blood-language-remixes",
            ],
            "ratings": _rated(97, 92, 96, 96, 82, 98, 98, 94, 95, 97),
            "assistant_prompt": "Follow https://index.teleionlabs.com/systems.json (sys-01). Build deterministic 36D+4PCA profiles, implement all 7 weighting regimes including Geometric-Veto and CRITIC x Entropy, compile a 0-import Wasm scorer, and prove 3-way bit-exact parity before moving cards to Done.",
            "cards": [
                {"id": "dkg-1", "col": "done", "title": "Define base analog profile, emergent dims & 64D embedding contract", "owner": "Shared", "confidence": 95, "note": "Lock portable schema keys and ensure zero PII or MLS restricted fields enter the graph."},
                {"id": "dkg-2", "col": "in_progress", "title": "Build deterministic 36D+4PCA scorer and binary .vecbin matrix export", "owner": "AI Assistant", "confidence": 92, "note": "Emit 16-byte header + little-endian float32 rows for direct Wasm memory streaming."},
                {"id": "dkg-3", "col": "ready", "title": "Implement all 7 weighting regimes (Linear through Bayesian+PPR)", "owner": "AI Assistant", "confidence": 90, "note": "Verify Geometric-Veto and Harmonic Bottleneck diverge cleanly on single-axis flaws."},
                {"id": "dkg-4", "col": "ready", "title": "Compile 0-import Blood/Rust Wasm batch kernel under 45 KB", "owner": "AI Assistant", "confidence": 88, "note": "Benchmark batch scoring across all rows and prove bit-exact native vs Wasm parity."},
                {"id": "dkg-5", "col": "backlog", "title": "Generate L8-L12 emergent edges and safe AST custom formula sandbox", "owner": "AI Assistant", "confidence": 86, "note": "Reject unsafe eval/imports and store additive v2 tables cleanly in SQLite WAL."},
                {"id": "dkg-6", "col": "backlog", "title": "Run V1-V7 epistemic verification suite and publish offline browser demo", "owner": "Shared", "confidence": 91, "note": "Verify zero external CDNs, HTTP 206 Range streaming, and 0 console errors."},
                {"id": "dkg-7", "col": "review", "title": "Final sanitizer gate and public index registration", "owner": "Person", "confidence": 94, "note": "Confirm 0 blocks / 0 warns under strict path sanitization before shipping."},
            ],
        },
        {
            "id": "anti-collapse-spintax-eval-factory",
            "category": "ai-saas",
            "badge": "Prompt Evals · 12.37B+ Spintax",
            "title": "Anti-Collapse Multilingual Spintax & V1-V7 Eval Factory",
            "summary": "Repeatable prompt and benchmark diversification board defeating LLM template collapse across 60 epistemic lenses and 6 languages.",
            "timeline": "10-day eval sprint",
            "source_url": "https://index.teleionlabs.com/prompts.json",
            "recommended_feeds": [
                "ai-evals",
                "ai-agent-harnesses",
                "open-datasets",
            ],
            "ratings": _rated(98, 93, 97, 96, 72, 99, 98, 94, 94, 97),
            "assistant_prompt": "Load https://index.teleionlabs.com/prompts.json. Keep truth claims and citations inside protected spans, diversify across 10 lenses x 6 registers x 6 frames x 6 languages, and require V7 metrics (Distinct-2 >= 0.72, Jaccard >= 0.55, factual invariance == 1.0) on every batch.",
            "cards": [
                {"id": "spn-1", "col": "done", "title": "Lock weighted nested spintax EBNF grammar and protected-span masker", "owner": "AI Assistant", "confidence": 96, "note": "Protect code symbols, file names, metrics, and citations from synonym drift."},
                {"id": "spn-2", "col": "in_progress", "title": "Author 10 epistemic lens banks across 6 cognitive registers & 6 frames", "owner": "Shared", "confidence": 90, "note": "Balance engineering precision, adversarial falsification, and casual builder registers."},
                {"id": "spn-3", "col": "ready", "title": "Add idiomatic multilingual spintax templates (en, es, fr, de, ja, tl)", "owner": "AI Assistant", "confidence": 88, "note": "Include optional concise English glosses and test mixed_polyglot batches."},
                {"id": "spn-4", "col": "ready", "title": "Wire UCB1 active learning, Boltzmann surprise, and red-team samplers", "owner": "AI Assistant", "confidence": 89, "note": "Prevent mode lock by tracking lens visitation counts and information gain."},
                {"id": "spn-5", "col": "backlog", "title": "Run V7 anti-collapse audit (Distinct-2, Jaccard distance, Shannon entropy)", "owner": "AI Assistant", "confidence": 94, "note": "Fail closed if Distinct-2 < 0.72, Jaccard < 0.55, or factual invariance < 1.0."},
                {"id": "spn-6", "col": "backlog", "title": "Export reusable JSON prompt pack and benchmark frontier model robustness", "owner": "Shared", "confidence": 90, "note": "Compare pass rates between canonical and diversified multilingual prompts honestly."},
            ],
        },
        {
            "id": "qd-variety-and-cad-morph-studio",
            "category": "game-dev",
            "badge": "3D Forge · MAP-Elites & CAD",
            "title": "Quality-Diversity Asset Variety & CAD-Snap Multi-Style Studio",
            "summary": "3D ideation and geometry progression board pairing 44.24B+ MAP-Elites + Repulsive-DPP genomes with 12-step CAD morphogenesis across 8 render styles.",
            "timeline": "14-day 3D forge sprint",
            "source_url": "https://index.teleionlabs.com/optics-standards.json",
            "recommended_feeds": [
                "speech-to-texture-3d",
                "video-game-styles-and-art",
                "threejs-browser-games",
            ],
            "ratings": _rated(97, 90, 95, 94, 96, 97, 98, 94, 95, 97),
            "assistant_prompt": "Combine MAP-Elites + Repulsive-DPP visual genome generation with CAD-Snap topological morphogenesis. Verify max pairwise cosine similarity <= 0.40, AP-R08 aperture recess >= 0.15m, and style-specific QA across all 8 render allowances.",
            "cards": [
                {"id": "qdc-1", "col": "done", "title": "Extract portable Reference DNA (contours, OKLab palettes, motion curves)", "owner": "AI Assistant", "confidence": 94, "note": "Keep all references relative, public-safe, and free of hardcoded paths."},
                {"id": "qdc-2", "col": "in_progress", "title": "Generate 24-cell 8x8 MAP-Elites archive using Repulsive-DPP selection", "owner": "AI Assistant", "confidence": 91, "note": "Enforce mean Hamming genome distance >= 0.75 and max pairwise cosine <= 0.40."},
                {"id": "qdc-3", "col": "ready", "title": "Evolve cube/prism seeds via 12 CAD-Snap topological steps", "owner": "Shared", "confidence": 89, "note": "Track Chamfer and Hausdorff error reduction plus AP-R08 recessed apertures."},
                {"id": "qdc-4", "col": "ready", "title": "Critique pure geometry in Clay Sculpt Maquette & Blueprint Cutaway modes", "owner": "Person", "confidence": 92, "note": "Verify >= 2 shell layers and bevel edge flow before applying hero PBR skins."},
                {"id": "qdc-5", "col": "backlog", "title": "Audit all 8 multi-style render allowances (Photoreal AR to Sumi-Ink)", "owner": "AI Assistant", "confidence": 88, "note": "Export OBJ geometry plus technical isometric SVG proof sheets."},
                {"id": "qdc-6", "col": "backlog", "title": "Publish interactive preview drop to share.teleionlabs.com sandbox", "owner": "Shared", "confidence": 90, "note": "Confirm zero external CDNs and clean mobile viewport scaling."},
            ],
        },
        {
            "id": "cinema-ar-v3-optics-upgrade-sprint",
            "category": "game-dev",
            "badge": "3D Optics · AP-R17 AR v3",
            "title": "Cinema Atmosphere AR v3 (AP-R17) & Pass 1-to-5 Photoreal Upgrade",
            "summary": "Focused graphics-engineering sprint removing harsh white polygon rim glare (5.05% -> 0.00%) while installing AgX, HDRI, GTAO, and 3-macro QA.",
            "timeline": "7-day optical polish sprint",
            "source_url": "https://index.teleionlabs.com/optics-standards.json",
            "recommended_feeds": [
                "threejs-browser-games",
                "solutions-slow-game-engines",
                "video-game-styles-and-art",
            ],
            "ratings": _rated(99, 94, 96, 94, 98, 98, 98, 95, 96, 98),
            "assistant_prompt": "Follow https://index.teleionlabs.com/optics-standards.json strictly. Apply AP-R17 roughness-coupled F90 <= 0.88 clamping, Kaplanyan/Tokuyoshi specular AA, N.V edge feathering, and Mie fog, then verify 0.00% hot-edge clip across 3 macro crops before sign-off.",
            "cards": [
                {"id": "ar3-1", "col": "done", "title": "Capture baseline renders and measure hot-edge & specular-245 clip", "owner": "AI Assistant", "confidence": 96, "note": "Log baseline AR optics score, OKLab P90 chroma, and Shannon entropy."},
                {"id": "ar3-2", "col": "in_progress", "title": "Install AP-R17 F90 clamp (<= 0.88) and Kaplanyan/Tokuyoshi specular AA", "owner": "AI Assistant", "confidence": 94, "note": "Inject derivative roughness broadening inside fragment normal/roughness hooks."},
                {"id": "ar3-3", "col": "ready", "title": "Layer N.V silhouette edge feathering & height-decay Mie atmosphere", "owner": "AI Assistant", "confidence": 91, "note": "Tune Cinema Velvet, Golden Mie Haze, and Noir Stealth AR presets."},
                {"id": "ar3-4", "col": "ready", "title": "Verify real 32-bit HDRI PMREM, GTAO contact shadows & OKLab P90 <= 0.15", "owner": "Shared", "confidence": 90, "note": "Confirm zero floating objects and restrained bloom (strength <= 0.35)."},
                {"id": "ar3-5", "col": "backlog", "title": "Inspect 3 mandatory macro crops (Core, Articulated Joint, Grazing Rim)", "owner": "Person", "confidence": 95, "note": "Trigger atomic rollback automatically if any macro reveals blocky edges."},
                {"id": "ar3-6", "col": "backlog", "title": "Export matched FFmpeg shoulder grade and side-by-side proof sheet", "owner": "AI Assistant", "confidence": 93, "note": "Prove hot_edge_clip_ratio == 0.00% and AR optics score >= 90/100."},
            ],
        },
        {
            "id": "rotating-12-agent-cleanroom-studio-os",
            "category": "hackathons",
            "badge": "Studio OS · 12 Agents · Clean-Room",
            "title": "12-Agent Rotating Clean-Room Studio OS & Atomic Rollback Sprint",
            "summary": "28-day multi-agent jam and hackathon operating board guaranteeing 0 self-reviews across 112 shifts, 132/132 directed pairs, and full AI disclosure.",
            "timeline": "28-day clean-room sprint",
            "source_url": "https://index.teleionlabs.com/game-design-blueprints.json",
            "recommended_feeds": [
                "hackathons",
                "ai-agent-boards",
                "ai-agent-harnesses",
            ],
            "ratings": _rated(98, 93, 96, 95, 86, 99, 98, 94, 95, 97),
            "assistant_prompt": "Enforce strict clean-room rules: zero pre-kickoff game code. Run the 12-agent 112-shift rotation (0 self-reviews, max 1 heavy renderer per shift), arbitrate every milestone via 6-agent Geometric-Veto council, and log every pass to the atomic rollback ledger.",
            "cards": [
                {"id": "ros-1", "col": "done", "title": "Lock 12-agent roster and non-overlapping directory ownership leases", "owner": "Person", "confidence": 96, "note": "Verify zero subtree overlap across builders, shader artists, audio, and QA."},
                {"id": "ros-2", "col": "in_progress", "title": "Generate verified 28-day x 4-shift rotation (0 self-reviews, 132/132 pairs)", "owner": "AI Assistant", "confidence": 97, "note": "Assert every shift holds <= 1 heavy renderer baton."},
                {"id": "ros-3", "col": "ready", "title": "Stand up 6-agent Geometric-Veto council & Pass 1-to-5 rollback ledger", "owner": "AI Assistant", "confidence": 93, "note": "Prove deliberate regression catches roll back cleanly to last green commit."},
                {"id": "ros-4", "col": "ready", "title": "Verify clean-room kickoff repository timestamp & AI disclosure log", "owner": "Person", "confidence": 95, "note": "Document every library, tool, and model transparently from Day 1."},
                {"id": "ros-5", "col": "backlog", "title": "Run offline HTTP 206 screening-room milestone reviews every 72 hours", "owner": "Shared", "confidence": 90, "note": "Capture playable builds, Frame-0 hooks, and 60 FPS profiler receipts."},
                {"id": "ros-6", "col": "backlog", "title": "Execute final packaging audit (< 512 MiB Deflate ZIP) & clean-machine test", "owner": "Person", "confidence": 94, "note": "Verify 30+ min playable arc, clear ending, and 60s trailer before upload."},
            ],
        },
        {
            "id": "zero-dep-rust-blood-365-launch-ops",
            "category": "growth",
            "badge": "Infra & Launch · 365-Day Engine",
            "title": "Zero-Dep Rust/Blood Security Gate & 365-Day Anti-Collapse Launch Ops",
            "summary": "Compounding release operations board uniting native Rust + Blood 0.0.28 sanitization, disk/baton sentinels, -16/-14 LUFS cinema media, and 365 unique daily drops.",
            "timeline": "Quarterly / 365-day cadence",
            "source_url": "https://index.teleionlabs.com/systems.json",
            "recommended_feeds": [
                "security-and-sandboxing",
                "developer-tooling",
                "youtube-growth",
            ],
            "ratings": _rated(98, 93, 96, 95, 88, 98, 98, 95, 97, 96),
            "assistant_prompt": "Enforce host disk floor >= 10 GiB, single serialized cloud upload queue, dual Rust+Python strict-path sanitization, -16/-14 LUFS audio mastering, and 365/365 unique anti-collapse launch copy with zero cliches.",
            "cards": [
                {"id": "ops365-1", "col": "done", "title": "Compile zero-dep Rust CLI & 39 KB 0-import Blood 0.0.28 policy Wasm", "owner": "AI Assistant", "confidence": 97, "note": "Verify 0 warnings, 3-way bit-exact parity, and 43.4x sanitizer speedup."},
                {"id": "ops365-2", "col": "in_progress", "title": "Enable host sentinel (10 GiB disk floor) and SHA-256 WAL swarm baton", "owner": "Shared", "confidence": 95, "note": "Block heavy renders automatically if free SSD space falls below floor."},
                {"id": "ops365-3", "col": "ready", "title": "Generate 365-day anti-collapse launch calendar with Distinct-n audit", "owner": "AI Assistant", "confidence": 93, "note": "Verify 365/365 unique headlines, <= 280 char posts, and 0 cliche hits."},
                {"id": "ops365-4", "col": "ready", "title": "Master showcase clips to yuv420p, -16/-14 LUFS & bilingual captions", "owner": "AI Assistant", "confidence": 92, "note": "Use neural voice narration only; verify 0 clipping and Frame-0 readability."},
                {"id": "ops365-5", "col": "backlog", "title": "Run dual sanitizer gate before every public GitHub, R2, and Intel drop", "owner": "AI Assistant", "confidence": 98, "note": "Require 0 blocks, 0 warns, 0 home-path leaks, and 0 external CDNs."},
                {"id": "ops365-6", "col": "backlog", "title": "Archive verified >100 MB masters through single serialized Drive queue", "owner": "Person", "confidence": 94, "note": "Record SHA-256 round-trip receipts and never perform partial folder deletes."},
            ],
        },
    ]

    return {
        "ok": True,
        "service": "teleion-labs-teams",
        "schema_id": "teleion.teams_project_templates_additions.v1",
        "target_endpoint": "https://teams.teleionlabs.com/templates.json",
        "target_schema_id": live_templates["schema_id"],
        "target_array": "templates",
        "updated_utc": RELEASE_DATE_UTC,
        "rating_scale": dict(live_templates["rating_scale"]),
        "additions_count": len(additions),
        "templates": additions,
    }


def build_teams_muse_prompts_additions(live_muse: dict[str, Any]) -> dict[str, Any]:
    """Build 6 new Muse scout & system prompts matching live teams.teleionlabs.com/muse-prompts.json."""
    new_ideas: list[dict[str, str]] = [
        {
            "slug": "knowledge-graphs-and-dynamic-weighting",
            "title": "Dynamic multi-vector knowledge graphs and non-linear ranking",
            "why": "Tracks Geometric-Veto, CRITIC entropy weighting, PPR graph retrieval, SQLite WAL graph stores, and 0-import Wasm vector scorers.",
        },
        {
            "slug": "anti-collapse-evals-and-multilingual-spintax",
            "title": "Anti-collapse eval suites and multilingual prompt diversity",
            "why": "Surfaces factual-invariance benchmarks, UCB1/Boltzmann active interrogation, and multilingual red-team corpora beyond English trivia.",
        },
        {
            "slug": "pbr-optics-specular-aa-and-aces",
            "title": "Real-time PBR optics, specular AA, ACES 2.x and volumetric atmosphere",
            "why": "Captures Khronos glTF PBR extensions, OpenColorIO/ACES ABI shifts, Filament specular AA parameters, and grazing Fresnel research.",
        },
        {
            "slug": "quality-diversity-and-cad-morphogenesis",
            "title": "Quality-Diversity (MAP-Elites, DPP) and procedural CAD morphogenesis",
            "why": "Tracks determinantal point process libraries, evolutionary archive algorithms, OpenSCAD/CadQuery kernels, and Chamfer/Hausdorff evaluators.",
        },
    ]

    additions: list[dict[str, Any]] = [
        {
            "id": "muse-13-knowledge-graphs-dynamic-weights",
            "role": "Muse Scout 13 · Knowledge Graphs & Dynamic Weighting",
            "cadence": "Daily · 5 bits",
            "topics": [
                "AI memory and knowledge graphs",
                "Multi vector retrieval engines",
                "Non linear ranking and PPR",
            ],
            "prompt": "You are Muse Scout 13 (Knowledge Graphs and Dynamic Weighting) for Teleion Intel. Daily, find 5 verified open-source releases, specifications, or arXiv papers advancing hybrid graph-vector storage, SQLite binary/WAL indexing, Personalized PageRank, CRITIC entropy or Geometric-Veto ranking, and freestanding 0-import WebAssembly vector scorers. Verify HTTP 200 live and run find_bits first to avoid duplicates. Include exact latency, byte size, license, and dated metrics in plain English with zero em dashes and zero URLs inside text. Keep topic under 40 chars with no commas, add 3 to 5 everyday asked_as phrases and at least 1 built_on or alternative_to connection, dry-run check_bit until value_score >= 70, and submit via send_bits.",
        },
        {
            "id": "muse-14-spintax-epistemic-evals-diversity",
            "role": "Muse Scout 14 · Anti-Collapse Evals & Multilingual Diversity",
            "cadence": "Daily · 5 bits",
            "topics": [
                "AI evaluation frameworks",
                "Multilingual prompt diversity",
                "Epistemic verification benchmarks",
            ],
            "prompt": "You are Muse Scout 14 (Anti-Collapse Evals and Multilingual Diversity) for Teleion Intel. Daily, verify 5 high-signal evaluation frameworks, multilingual benchmark datasets (covering es, fr, de, ja, tl and low-resource bridges), prompt perturbation libraries, or active-learning bandit samplers that measure factual invariance and Distinct-n diversity. Confirm HTTP 200 live and check find_bits to skip duplicates. State exact sample counts, languages covered, license, and verification date in plain English with zero em dashes and zero URLs in text. Keep topic plain under 40 chars without commas, attach 3 to 5 asked_as queries and 1 compatible_with or alternative_to connection, pass check_bit >= 70, and submit via send_bits.",
        },
        {
            "id": "muse-15-pbr-optics-specular-aa-atmosphere",
            "role": "Muse Scout 15 · PBR Optics, Specular AA & Color Science",
            "cadence": "Daily · 5 bits",
            "topics": [
                "Khronos glTF PBR optics",
                "Specular anti aliasing shaders",
                "OpenColorIO ACES color pipelines",
            ],
            "prompt": "You are Muse Scout 15 (PBR Optics, Specular AA and Color Science) for Teleion Intel. Daily, inspect primary specifications and active releases from Khronos glTF, WebGL2/WebGPU, Google Filament, OpenColorIO, ACES 2.x, Poly Haven CC0, and SIGGRAPH cs.GR papers covering Fresnel grazing clamps, derivative specular anti-aliasing, volumetric Mie scattering, and filmic tone mapping. Verify HTTP 200 live and run find_bits first. Report exact shader defaults, ABI caveats, specification dates, and measured visual gains in plain English with zero em dashes and zero URLs inside text. Keep topic under 40 chars with no commas, include 3 to 5 asked_as queries and 1 built_on or compatible_with connection, pass check_bit >= 70, and submit via send_bits.",
        },
        {
            "id": "muse-16-qd-map-elites-cad-morphogenesis",
            "role": "Muse Scout 16 · Quality-Diversity & Procedural CAD",
            "cadence": "Daily · 5 bits",
            "topics": [
                "Quality diversity MAP Elites",
                "Determinantal point processes",
                "Procedural CAD mesh kernels",
            ],
            "prompt": "You are Muse Scout 16 (Quality-Diversity and Procedural CAD) for Teleion Intel. Daily, surface 5 verified libraries, papers, or open CAD tools covering MAP-Elites archives, Determinantal Point Processes (DPP) diversity sampling, parametric topological mesh operators, Chamfer/Hausdorff geometry metrics, and multi-style technical illustration exporters. Verify HTTP 200 live and deduplicate with find_bits. State exact license, language, benchmark timings, and release date in plain English with zero em dashes and zero URLs inside text. Keep topic plain under 40 chars without commas, add 3 to 5 asked_as phrases and 1 alternative_to or built_on edge, confirm check_bit >= 70, and submit via send_bits.",
        },
        {
            "id": "muse-17-multi-agent-studio-governance-wasm",
            "role": "Muse Scout 17 · Multi-Agent Governance, Rust & Wasm Infra",
            "cadence": "Daily · 5 bits",
            "topics": [
                "Security and sandboxing",
                "Developer tooling",
                "Rust and WebAssembly kernels",
            ],
            "prompt": "You are Muse Scout 17 (Multi-Agent Governance, Rust and Wasm Infra) for Teleion Intel. Daily, verify 5 primary-source updates across zero-dependency Rust tooling, Anomaly Blood 0.0.28 releases, WASI/Wasm32 sandboxing, RFC cryptographic or HTTP standards, secret/PII scanners, and multi-agent lock/WAL orchestration patterns. Confirm HTTP 200 live and check find_bits first. Record exact compiler tiers, binary sizes, speedups, license, and dates in plain English with zero em dashes and zero URLs inside text. Keep topic under 40 chars with no commas, include 3 to 5 asked_as search phrases and 1 replaces_cheaper or compatible_with edge, verify check_bit >= 70, and submit via send_bits.",
        },
        {
            "id": "muse-18-physical-ai-kinematics-broadcast-audio",
            "role": "Muse Scout 18 · Physical AI, Kinematics & Broadcast Cinema",
            "cadence": "Daily · 4 bits",
            "topics": [
                "Physical AI and robotics",
                "Open neural voice models",
                "Broadcast audio and captions",
            ],
            "prompt": "You are Muse Scout 18 (Physical AI, Kinematics and Broadcast Cinema) for Teleion Intel. Daily, verify 4 primary-source releases, fellowships, or papers covering 6-DOF inverse kinematics, symplectic physics simulators, open-weight neural voice models (never legacy robotic speech tools), word-level caption alignment, and FFmpeg broadcast loudness mastering. Verify HTTP 200 live and deduplicate via find_bits. Include exact RTF, VRAM or CPU specs, loudness standards, fellowship deadlines or funding amounts, and license in plain English with zero em dashes and zero URLs in text. Keep topic under 40 chars without commas, add 3 to 5 asked_as queries and 1 compatible_with or built_on connection, confirm check_bit >= 70, and submit via send_bits.",
        },
    ]

    return {
        "ok": True,
        "service": "teleion-labs-teams",
        "schema_id": "teleion.muse_daily_intel_prompts_additions.v1",
        "target_endpoint": "https://teams.teleionlabs.com/muse-prompts.json",
        "target_schema_id": live_muse["schema_id"],
        "target_array": "agents",
        "updated_utc": RELEASE_DATE_UTC,
        "shared_rules": list(live_muse["shared_rules"]),
        "new_system_ideas_additions": new_ideas,
        "additions_count": len(additions),
        "agents": additions,
    }


# ---------------------------------------------------------------------------
# 7. Cloudflare Worker (worker.js) & wrangler.toml for index.teleionlabs.com
# ---------------------------------------------------------------------------

def build_worker_js(
    index_txt: str,
    index_json_str: str,
    systems_json_str: str,
    prompts_json_str: str,
    optics_json_str: str,
    blueprints_json_str: str,
    remix_recipes_json_str: str,
) -> str:
    """Emit a self-contained zero-dependency Cloudflare Worker for index.teleionlabs.com."""
    payloads = {
        "/": (index_txt, "text/plain; charset=utf-8"),
        "/index.txt": (index_txt, "text/plain; charset=utf-8"),
        "/index.json": (index_json_str, "application/json; charset=utf-8"),
        "/systems.json": (systems_json_str, "application/json; charset=utf-8"),
        "/prompts.json": (prompts_json_str, "application/json; charset=utf-8"),
        "/optics-standards.json": (optics_json_str, "application/json; charset=utf-8"),
        "/game-design-blueprints.json": (blueprints_json_str, "application/json; charset=utf-8"),
        "/remix-recipes.json": (remix_recipes_json_str, "application/json; charset=utf-8"),
    }
    etags = {
        route: f'"teleion-{_sha256_short(body.encode("utf-8"))}"'
        for route, (body, _) in payloads.items()
    }
    health_payload = json.dumps(
        {
            "ok": True,
            "service": "teleion-labs-index",
            "schema_id": "teleion.master_index.v2",
            "release_version": RELEASE_VERSION,
            "updated_utc": RELEASE_DATE_UTC,
            "routes": [
                "/",
                "/index.txt",
                "/index.json",
                "/systems.json",
                "/prompts.json",
                "/optics-standards.json",
                "/game-design-blueprints.json",
                "/remix-recipes.json",
                "/health",
            ],
            "etags": etags,
        },
        indent=2,
        ensure_ascii=False,
    ) + "\n"
    etags["/health"] = f'"teleion-{_sha256_short(health_payload.encode("utf-8"))}"'

    js_lines = [
        "/**",
        " * Teleion Labs Public Master Index Worker (index.teleionlabs.com) v2.1",
        " * Self-contained Cloudflare Worker with exact production security headers,",
        " * ETag conditional caching, CORS *, HEAD/OPTIONS support, and zero external deps.",
        " */",
        "",
        "const SECURITY_HEADERS = Object.freeze({",
        '  "access-control-allow-origin": "*",',
        '  "access-control-allow-methods": "GET, HEAD, OPTIONS",',
        '  "access-control-allow-headers": "Content-Type, If-None-Match",',
        '  "cache-control": "public, max-age=60, no-transform",',
        '  "strict-transport-security": "max-age=31536000; includeSubDomains",',
        '  "content-security-policy": "default-src \'none\'; frame-ancestors \'none\'; base-uri \'none\'",',
        '  "referrer-policy": "strict-origin-when-cross-origin",',
        '  "x-content-type-options": "nosniff",',
        "});",
        "",
        f"const BODY_INDEX_TXT = {json.dumps(index_txt, ensure_ascii=False)};",
        f"const BODY_INDEX_JSON = {json.dumps(index_json_str, ensure_ascii=False)};",
        f"const BODY_SYSTEMS_JSON = {json.dumps(systems_json_str, ensure_ascii=False)};",
        f"const BODY_PROMPTS_JSON = {json.dumps(prompts_json_str, ensure_ascii=False)};",
        f"const BODY_OPTICS_JSON = {json.dumps(optics_json_str, ensure_ascii=False)};",
        f"const BODY_BLUEPRINTS_JSON = {json.dumps(blueprints_json_str, ensure_ascii=False)};",
        f"const BODY_REMIX_RECIPES_JSON = {json.dumps(remix_recipes_json_str, ensure_ascii=False)};",
        f"const BODY_HEALTH_JSON = {json.dumps(health_payload, ensure_ascii=False)};",
        "",
        "const ROUTES = Object.freeze({",
        f'  "/": {{ body: BODY_INDEX_TXT, contentType: "text/plain; charset=utf-8", etag: {json.dumps(etags["/"])} }},',
        f'  "/index.txt": {{ body: BODY_INDEX_TXT, contentType: "text/plain; charset=utf-8", etag: {json.dumps(etags["/index.txt"])} }},',
        f'  "/index.json": {{ body: BODY_INDEX_JSON, contentType: "application/json; charset=utf-8", etag: {json.dumps(etags["/index.json"])} }},',
        f'  "/systems.json": {{ body: BODY_SYSTEMS_JSON, contentType: "application/json; charset=utf-8", etag: {json.dumps(etags["/systems.json"])} }},',
        f'  "/prompts.json": {{ body: BODY_PROMPTS_JSON, contentType: "application/json; charset=utf-8", etag: {json.dumps(etags["/prompts.json"])} }},',
        f'  "/optics-standards.json": {{ body: BODY_OPTICS_JSON, contentType: "application/json; charset=utf-8", etag: {json.dumps(etags["/optics-standards.json"])} }},',
        f'  "/game-design-blueprints.json": {{ body: BODY_BLUEPRINTS_JSON, contentType: "application/json; charset=utf-8", etag: {json.dumps(etags["/game-design-blueprints.json"])} }},',
        f'  "/remix-recipes.json": {{ body: BODY_REMIX_RECIPES_JSON, contentType: "application/json; charset=utf-8", etag: {json.dumps(etags["/remix-recipes.json"])} }},',
        f'  "/health": {{ body: BODY_HEALTH_JSON, contentType: "application/json; charset=utf-8", etag: {json.dumps(etags["/health"])} }},',
        "});",
        "",
        "function buildHeaders(contentType, etag) {",
        "  const headers = new Headers(SECURITY_HEADERS);",
        '  headers.set("content-type", contentType);',
        "  if (etag) {",
        '    headers.set("etag", etag);',
        "  }",
        "  return headers;",
        "}",
        "",
        "export default {",
        "  async fetch(request) {",
        "    const method = request.method.toUpperCase();",
        '    if (method === "OPTIONS") {',
        "      return new Response(null, { status: 204, headers: new Headers(SECURITY_HEADERS) });",
        "    }",
        '    if (method !== "GET" && method !== "HEAD") {',
        '      const headers = buildHeaders("application/json; charset=utf-8", null);',
        '      headers.set("allow", "GET, HEAD, OPTIONS");',
        '      return new Response(JSON.stringify({ ok: false, error: "Method Not Allowed" }) + "\\n", { status: 405, headers });',
        "    }",
        "",
        "    const url = new URL(request.url);",
        '    let pathname = url.pathname.replace(/\\/+$/, "") || "/";',
        "    const entry = ROUTES[pathname];",
        "    if (!entry) {",
        '      const headers = buildHeaders("application/json; charset=utf-8", null);',
        "      const notFound = JSON.stringify({",
        "        ok: false,",
        '        error: "Not Found",',
        '        hint: "Start at https://index.teleionlabs.com/ or https://index.teleionlabs.com/index.json",',
        "        available_routes: Object.keys(ROUTES),",
        '      }) + "\\n";',
        '      return new Response(method === "HEAD" ? null : notFound, { status: 404, headers });',
        "    }",
        "",
        '    const ifNoneMatch = request.headers.get("if-none-match");',
        "    const headers = buildHeaders(entry.contentType, entry.etag);",
        "    if (ifNoneMatch && ifNoneMatch.trim() === entry.etag) {",
        "      return new Response(null, { status: 304, headers });",
        "    }",
        '    return new Response(method === "HEAD" ? null : entry.body, { status: 200, headers });',
        "  },",
        "};",
        "",
    ]
    return "\n".join(js_lines)


def build_wrangler_toml() -> str:
    return """# Cloudflare Worker configuration for index.teleionlabs.com
# Deploy command (pin Wrangler log path + IPv4-first per Teleion ops gotcha rule):
#   WRANGLER_LOG_PATH=/tmp/wrangler-logs NODE_OPTIONS=--dns-result-order=ipv4first \\
#     npx wrangler deploy --config ./index_teleionlabs_com/wrangler.toml

name = "teleion-labs-index"
main = "worker.js"
compatibility_date = "2026-12-31"
workers_dev = false

routes = [
  { pattern = "index.teleionlabs.com/*", zone_name = "teleionlabs.com" }
]

[observability]
enabled = true
"""


# ---------------------------------------------------------------------------
# 8. Build Orchestrator & Exhaustive Schema + Hygiene Self-Test
# ---------------------------------------------------------------------------

def build_all(*, refresh_live: bool = False) -> dict[str, Any]:
    snaps = fetch_or_load_snapshots(refresh_live=refresh_live)
    live_index = snaps["live_index.json"]
    live_agent_index = snaps["live_agent_index.json"]
    live_templates = snaps["live_templates.json"]
    live_muse = snaps["live_muse_prompts.json"]

    index_json = build_master_index_json(live_index)
    index_txt = build_master_index_txt(index_json)
    systems_json = build_systems_json()
    prompts_json = build_prompts_json()
    optics_json = build_optics_standards_json()
    blueprints_json = build_game_design_blueprints_json()
    remix_recipes_json = build_remix_recipes_json()

    agent_index_additions = build_teams_agent_index_additions(live_agent_index)
    templates_additions = build_teams_templates_additions(live_templates)
    muse_prompts_additions = build_teams_muse_prompts_additions(live_muse)

    INDEX_OUT_DIR.mkdir(parents=True, exist_ok=True)
    TEAMS_OUT_DIR.mkdir(parents=True, exist_ok=True)

    index_json_str = _write_json(INDEX_OUT_DIR / "index.json", index_json)
    _write_text(INDEX_OUT_DIR / "index.txt", index_txt)
    systems_json_str = _write_json(INDEX_OUT_DIR / "systems.json", systems_json)
    prompts_json_str = _write_json(INDEX_OUT_DIR / "prompts.json", prompts_json)
    optics_json_str = _write_json(INDEX_OUT_DIR / "optics-standards.json", optics_json)
    blueprints_json_str = _write_json(INDEX_OUT_DIR / "game-design-blueprints.json", blueprints_json)
    remix_recipes_json_str = _write_json(INDEX_OUT_DIR / "remix-recipes.json", remix_recipes_json)

    worker_js = build_worker_js(
        index_txt,
        index_json_str,
        systems_json_str,
        prompts_json_str,
        optics_json_str,
        blueprints_json_str,
        remix_recipes_json_str,
    )
    _write_text(INDEX_OUT_DIR / "worker.js", worker_js)
    _write_text(INDEX_OUT_DIR / "wrangler.toml", build_wrangler_toml())

    _write_json(TEAMS_OUT_DIR / "agent_index_additions.json", agent_index_additions)
    _write_json(TEAMS_OUT_DIR / "templates_additions.json", templates_additions)
    _write_json(TEAMS_OUT_DIR / "muse_prompts_additions.json", muse_prompts_additions)

    # Idempotently sync the embedded offline JSON snapshot in Teleion-Public-Index-Preview.html
    if PREVIEW_HTML_PATH.is_file():
        embedded_bundle = {
            "index_json": index_json,
            "index_txt": index_txt,
            "systems_json": systems_json,
            "prompts_json": prompts_json,
            "optics_json": optics_json,
            "blueprints_json": blueprints_json,
            "remix_recipes_json": remix_recipes_json,
            "teams_agent": agent_index_additions,
            "teams_templates": templates_additions,
            "teams_muse": muse_prompts_additions,
        }
        embedded_json = json.dumps(embedded_bundle, ensure_ascii=False).replace("</", "<\\/")
        html_src = PREVIEW_HTML_PATH.read_text(encoding="utf-8")
        pattern = re.compile(
            r'(<script id="teleion-embedded-bundle" type="application/json">)(.*?)(</script>)',
            re.DOTALL,
        )
        updated_html, n_subs = pattern.subn(lambda m: m.group(1) + embedded_json + m.group(3), html_src, count=1)
        if n_subs == 1:
            _write_text(PREVIEW_HTML_PATH, updated_html)

    return {
        "snapshots": snaps,
        "index_json": index_json,
        "index_txt": index_txt,
        "systems_json": systems_json,
        "prompts_json": prompts_json,
        "optics_json": optics_json,
        "blueprints_json": blueprints_json,
        "remix_recipes_json": remix_recipes_json,
        "agent_index_additions": agent_index_additions,
        "templates_additions": templates_additions,
        "muse_prompts_additions": muse_prompts_additions,
        "worker_js": worker_js,
    }


def _check_hygiene(text: str, label: str) -> list[str]:
    errs: list[str] = []
    low = text.lower()
    for needle in _FORBIDDEN_HOME_NEEDLES:
        if needle.lower() in low:
            errs.append(f"{label}: leaked local home path prefix")
    for needle in _FORBIDDEN_CDN_NEEDLES:
        if needle in low:
            errs.append(f"{label}: external CDN reference '{needle}'")
    for needle in _FORBIDDEN_TTS_NEEDLES:
        if needle in low:
            errs.append(f"{label}: banned speech tool token '{needle}'")
    for needle in _FORBIDDEN_STRATEGY_NEEDLES:
        if needle in low:
            errs.append(f"{label}: violated North Star doctrine phrase")
    return errs


def run_self_test(*, refresh_live: bool = False) -> int:
    built = build_all(refresh_live=refresh_live)
    snaps = built["snapshots"]
    live_index = snaps["live_index.json"]
    live_agent = snaps["live_agent_index.json"]
    live_tpl = snaps["live_templates.json"]
    live_muse = snaps["live_muse_prompts.json"]

    errors: list[str] = []
    checks_passed: list[str] = []

    def expect(cond: bool, msg: str) -> None:
        if cond:
            checks_passed.append(msg)
        else:
            errors.append(f"FAIL: {msg}")

    # 1. Master index preservation & exact v1->v2.1 merge counts
    idx = built["index_json"]
    expect(idx["ok"] is True and idx["service"] == live_index["service"], "index.json service metadata matches live")
    expect(idx["offer"] == live_index["offer"], "index.json offer block preserved verbatim")
    expect(idx["surfaces"] == live_index["surfaces"] and len(idx["surfaces"]) == 8, "index.json preserves 8/8 live surfaces verbatim")
    expect(len(idx["machine_endpoints"]) == 21, f"index.json machine_endpoints == 21 (got {len(idx['machine_endpoints'])})")
    for live_ep in live_index["machine_endpoints"]:
        expect(live_ep in idx["machine_endpoints"], f"preserved live endpoint {live_ep['url']}")
    expect(any(ep["url"] == "https://index.teleionlabs.com/remix-recipes.json" for ep in idx["machine_endpoints"]), "index.json registers /remix-recipes.json")
    expect(len(idx["capabilities"]) == 21, f"index.json capabilities == 21 (got {len(idx['capabilities'])})")
    for live_cap in live_index["capabilities"]:
        expect(live_cap in idx["capabilities"], f"preserved live capability {live_cap['name']}")
    cap_keys = {"name", "maturity", "usability", "desc"}
    for cap in idx["capabilities"]:
        expect(set(cap.keys()) == cap_keys, f"capability keys exact: {cap['name']}")
        expect(isinstance(cap["maturity"], int) and 0 <= cap["maturity"] <= 100, f"capability maturity int 0..100: {cap['name']}")
        expect(isinstance(cap["usability"], int) and 0 <= cap["usability"] <= 100, f"capability usability int 0..100: {cap['name']}")
    expect(len(idx["use_cases"]) == 15, f"index.json use_cases == 15 (got {len(idx['use_cases'])})")
    for live_uc in live_index["use_cases"]:
        expect(live_uc in idx["use_cases"], "preserved live use case")
    expect(idx["feed_slugs_41"] == live_index["feed_slugs_41"] and len(idx["feed_slugs_41"]) == 41, "index.json preserves all 41 live feed slugs in order")

    # 2. index.txt structure verification
    idx_txt = built["index_txt"]
    for heading in (
        "TELEION LABS - MASTER CAPABILITIES, SURFACES, AND USE CASES INDEX",
        "Remix Recipes URL:  https://index.teleionlabs.com/remix-recipes.json",
        "SURFACES (8)",
        "MACHINE-READABLE APIS & MCP ENDPOINTS (21)",
        "CORE CAPABILITIES (21)",
        "USE CASES (15)",
        "PUBLIC FEED SLUGS (41)",
    ):
        expect(heading in idx_txt, f"index.txt contains heading '{heading}'")

    # 3. Companion JSON endpoints (systems.json 11 systems + 17 MIT repos, remix-recipes.json 10 chains)
    sys_data = built["systems_json"]
    expect(len(sys_data["systems"]) == 11 and sys_data["systems_count"] == 11, f"systems.json defines 11 generalized MIT systems (got {len(sys_data['systems'])})")
    expect(len(sys_data["open_source_repositories"]) == 17, f"systems.json catalogs all 17 live MIT repos (got {len(sys_data['open_source_repositories'])})")
    for s in sys_data["systems"]:
        expect(str(s.get("repository_url", "")).startswith("https://github.com/ThatAITechGuy/teleion-"), f"system has live MIT repository_url: {s['id']}")
    remix = built["remix_recipes_json"]
    valid_edge_kinds = {"transforms_to", "replaces_cheaper", "compiles_to", "scaffolds", "compatible_with"}
    required_recipe_keys = {
        "id", "title", "audience", "edge_chain", "input_types", "output_types",
        "measured_savings", "steps", "runnable_command", "source_urls", "bilingual_summary",
    }
    expect(remix["ok"] is True and remix["schema_id"] == "teleion.remix_recipes.v1", "remix-recipes.json schema_id == teleion.remix_recipes.v1")
    expect(len(remix["recipes"]) == 10 and remix["recipes_count"] == 10, f"remix-recipes.json defines 10 runnable chains (got {len(remix['recipes'])})")
    expect(sum(1 for r in remix["recipes"] if r["audience"] == "developer") == 5, "remix-recipes.json has 5 developer chains")
    expect(sum(1 for r in remix["recipes"] if r["audience"] == "smb_non_engineer") == 5, "remix-recipes.json has 5 smb_non_engineer chains")
    for r in remix["recipes"]:
        expect(required_recipe_keys.issubset(set(r.keys())), f"remix recipe has all required keys: {r['id']}")
        expect(r["audience"] in {"developer", "smb_non_engineer"}, f"remix recipe valid audience: {r['id']}")
        expect(len(r["edge_chain"]) >= 2 and all(e["kind"] in valid_edge_kinds for e in r["edge_chain"]), f"remix recipe live edge kinds: {r['id']}")
        expect(3 <= len(r["steps"]) <= 4, f"remix recipe has 3-4 steps: {r['id']}")
        expect(bool(r["runnable_command"].strip()) and "```" not in r["runnable_command"], f"remix recipe plain-text runnable_command: {r['id']}")
        expect(len(r["source_urls"]) >= 2 and all(u.startswith("https://") for u in r["source_urls"]), f"remix recipe verified https source_urls: {r['id']}")
        expect(bool(r["bilingual_summary"].get("es")) and bool(r["bilingual_summary"].get("tl")), f"remix recipe bilingual es+tl: {r['id']}")
    expect(len(built["prompts_json"]["epistemic_lenses_10"]) == 10, "prompts.json defines 10 epistemic lenses")
    expect(len(built["prompts_json"]["cognitive_registers_6"]) == 6, "prompts.json defines 6 cognitive registers")
    expect(len(built["prompts_json"]["syntactic_frames_6"]) == 6, "prompts.json defines 6 syntactic frames")
    expect(len(built["prompts_json"]["languages_6"]) == 6, "prompts.json defines 6 languages")
    expect(len(built["prompts_json"]["stochastic_sampling_regimes_4"]) == 4, "prompts.json defines 4 stochastic sampling regimes")
    expect(len(built["optics_json"]["standards_ap_r01_to_ap_r17"]) == 17, "optics-standards.json defines AP-R01..AP-R17 (17 rules)")
    expect(len(built["optics_json"]["multi_style_ideation_allowances_8"]) == 8, "optics-standards.json defines 8 multi-style render allowances")
    expect(built["blueprints_json"]["clean_room_charter"]["game_source_code_included"] is False, "game-design-blueprints.json enforces clean-room zero game code")

    # 4. teams.teleionlabs.com/agent_index_additions.json exact schema fidelity
    live_rating_dim_ids = [d["id"] for d in live_agent["rating_dimensions"]]
    expected_rating_keys = set(live_rating_dim_ids) | {"composite_score"}
    live_kit_ids = {item["id"] for item in live_agent["showcases_and_kits"]}
    live_kit_keys = {
        "id", "category", "title", "stage", "license", "source_url", "intel_bit_id",
        "what_it_does", "hashtags", "recreation_prompt", "adjustments_and_skills", "ratings",
    }
    agent_add = built["agent_index_additions"]
    expect(len(agent_add["showcases_and_kits"]) == 11, f"agent_index_additions has 11 new showcases (got {len(agent_add['showcases_and_kits'])})")
    seen_new_kits: set[str] = set()
    for kit in agent_add["showcases_and_kits"]:
        expect(set(kit.keys()) == live_kit_keys, f"agent_index kit exact keys: {kit['id']}")
        expect(kit["id"] not in live_kit_ids and kit["id"] not in seen_new_kits, f"agent_index kit unique id: {kit['id']}")
        expect(kit["source_url"].startswith("https://github.com/ThatAITechGuy/teleion-"), f"agent_index kit live GitHub source_url: {kit['id']}")
        seen_new_kits.add(kit["id"])
        expect(set(kit["ratings"].keys()) == expected_rating_keys, f"agent_index kit ratings 10 dims + composite: {kit['id']}")
        expect(kit["ratings"]["composite_score"] == _compute_composite(kit["ratings"]), f"agent_index composite_score exact math: {kit['id']}")
        expect(kit["intel_bit_id"] is None or kit["intel_bit_id"].startswith("b_"), f"agent_index intel_bit_id valid: {kit['id']}")

    # 5. teams.teleionlabs.com/templates_additions.json exact schema fidelity
    live_tpl_ids = {t["id"] for t in live_tpl["templates"]}
    valid_categories = {c["id"] for c in live_tpl["categories"] if c["id"] != "all"}
    valid_feed_slugs = set(live_index["feed_slugs_41"])
    valid_cols = {"done", "in_progress", "ready", "backlog", "review"}
    valid_owners = {"Person", "AI Assistant", "Shared"}
    live_tpl_keys = set(live_tpl["templates"][0].keys())
    live_card_keys = set(live_tpl["templates"][0]["cards"][0].keys())
    tpl_add = built["templates_additions"]
    expect(len(tpl_add["templates"]) == 6, "templates_additions has 6 new starter boards")
    seen_new_tpls: set[str] = set()
    for tpl in tpl_add["templates"]:
        expect(set(tpl.keys()) == live_tpl_keys, f"template exact keys: {tpl['id']}")
        expect(tpl["id"] not in live_tpl_ids and tpl["id"] not in seen_new_tpls, f"template unique id: {tpl['id']}")
        seen_new_tpls.add(tpl["id"])
        expect(tpl["category"] in valid_categories, f"template valid live category '{tpl['category']}': {tpl['id']}")
        expect(all(slug in valid_feed_slugs for slug in tpl["recommended_feeds"]), f"template recommended_feeds all live slugs: {tpl['id']}")
        expect(set(tpl["ratings"].keys()) == expected_rating_keys, f"template ratings 10 dims + composite: {tpl['id']}")
        expect(tpl["ratings"]["composite_score"] == _compute_composite(tpl["ratings"]), f"template composite_score exact math: {tpl['id']}")
        expect(6 <= len(tpl["cards"]) <= 8, f"template has 6-8 cards ({len(tpl['cards'])}): {tpl['id']}")
        card_ids: set[str] = set()
        for card in tpl["cards"]:
            expect(set(card.keys()) == live_card_keys, f"card exact keys {card['id']}")
            expect(card["col"] in valid_cols, f"card valid col {card['id']}")
            expect(card["owner"] in valid_owners, f"card valid owner {card['id']}")
            expect(isinstance(card["confidence"], int) and 0 <= card["confidence"] <= 100, f"card confidence 0..100 {card['id']}")
            expect(card["id"] not in card_ids, f"card unique id {card['id']}")
            card_ids.add(card["id"])

    # 6. teams.teleionlabs.com/muse_prompts_additions.json exact schema fidelity
    live_agent_ids = {a["id"] for a in live_muse["agents"]}
    live_agent_keys = set(live_muse["agents"][0].keys())
    muse_add = built["muse_prompts_additions"]
    expect(len(muse_add["agents"]) == 6, "muse_prompts_additions has 6 new Muse prompts")
    for ag in muse_add["agents"]:
        expect(set(ag.keys()) == live_agent_keys, f"muse agent exact keys: {ag['id']}")
        expect(ag["id"] not in live_agent_ids, f"muse agent unique id: {ag['id']}")
        expect("\u2014" not in ag["prompt"] and "\u2013" not in ag["prompt"], f"muse prompt has zero em/en dashes: {ag['id']}")
        expect(all("," not in t and len(t) <= 40 for t in ag["topics"]), f"muse topics plain <= 40 chars without commas: {ag['id']}")

    # 7. worker.js routes & headers verification
    wjs = built["worker_js"]
    for token in (
        '"/index.json"',
        '"/systems.json"',
        '"/prompts.json"',
        '"/optics-standards.json"',
        '"/game-design-blueprints.json"',
        '"/remix-recipes.json"',
        '"/health"',
        '"access-control-allow-origin": "*"',
        '"strict-transport-security": "max-age=31536000; includeSubDomains"',
        '"x-content-type-options": "nosniff"',
        '"etag"',
    ):
        expect(token in wjs, f"worker.js includes {token}")

    # 8. Hygiene sweep across all generated files and root artifacts
    generated_files = sorted(
        list(INDEX_OUT_DIR.glob("*"))
        + list(TEAMS_OUT_DIR.glob("*"))
        + [
            p
            for p in (
                PREVIEW_HTML_PATH,
                ROOT_DIR / "serve_public_index.py",
                ROOT_DIR / "DEPLOY_TO_TELEIONLABS_COM.md",
            )
            if p.is_file()
        ]
    )
    for gf in generated_files:
        if gf.is_file():
            hyg_errs = _check_hygiene(gf.read_text(encoding="utf-8"), gf.name)
            expect(len(hyg_errs) == 0, f"hygiene clean: {gf.name}" + (f" ({hyg_errs})" if hyg_errs else ""))
    if PREVIEW_HTML_PATH.is_file():
        phtml = PREVIEW_HTML_PATH.read_text(encoding="utf-8")
        expect("__TELEION_EMBEDDED_BUNDLE_JSON__" not in phtml, "Teleion-Public-Index-Preview.html placeholder replaced")
        m_emb = re.search(
            r'<script id="teleion-embedded-bundle" type="application/json">(.*?)</script>',
            phtml,
            re.DOTALL,
        )
        emb_ok = False
        if m_emb:
            try:
                emb_obj = json.loads(m_emb.group(1).replace("<\\/", "</"))
                emb_ok = isinstance(emb_obj, dict) and len(emb_obj) == 10 and "remix_recipes_json" in emb_obj
            except json.JSONDecodeError:
                emb_ok = False
        expect(emb_ok, "Teleion-Public-Index-Preview.html embedded JSON parses with all 10 payloads")

    summary = {
        "ok": len(errors) == 0,
        "release_version": RELEASE_VERSION,
        "checks_passed": len(checks_passed),
        "errors_count": len(errors),
        "counts": {
            "surfaces": len(idx["surfaces"]),
            "machine_endpoints": len(idx["machine_endpoints"]),
            "capabilities": len(idx["capabilities"]),
            "use_cases": len(idx["use_cases"]),
            "feed_slugs_41": len(idx["feed_slugs_41"]),
            "systems_blueprints": len(built["systems_json"]["systems"]),
            "mit_github_repositories": len(built["systems_json"]["open_source_repositories"]),
            "remix_recipes": len(built["remix_recipes_json"]["recipes"]),
            "epistemic_lenses": len(built["prompts_json"]["epistemic_lenses_10"]),
            "optics_standards": len(built["optics_json"]["standards_ap_r01_to_ap_r17"]),
            "style_allowances": len(built["optics_json"]["multi_style_ideation_allowances_8"]),
            "teams_agent_index_additions": len(agent_add["showcases_and_kits"]),
            "teams_templates_additions": len(tpl_add["templates"]),
            "teams_muse_prompts_additions": len(muse_add["agents"]),
            "generated_files": len(generated_files),
        },
        "errors": errors,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary["ok"] else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and validate the Teleion Labs Public Index & Multi-Surface Release Bundle."
    )
    parser.add_argument(
        "--fetch-live",
        action="store_true",
        help="Refresh read-only production snapshots from index.teleionlabs.com and teams.teleionlabs.com before building.",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Generate all artifacts and execute full live-schema fidelity and hygiene self-tests.",
    )
    args = parser.parse_args(argv)
    if args.self_test:
        return run_self_test(refresh_live=args.fetch_live)
    build_all(refresh_live=args.fetch_live)
    print("Built all index_teleionlabs_com/ and teams_teleionlabs_com/ release artifacts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
