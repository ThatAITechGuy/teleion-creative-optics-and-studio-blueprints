#!/usr/bin/env python3
"""Teleion CAD-Morph Ideation Engine (Pure Python 3 Stdlib).

Real 2D/3D topological mesh engine implementing:
- 7 primitive & real-contour seeds (square, box, cube, triangle, pyramid,
  isometric_prism, real_contour from reference_dna_bank.json read-only)
- 6 iterative topological operators:
    ADD_VERTEX, ADD_EDGE_LOOP, EXTRUDE_INSET, BEVEL_CHAMFER,
    LAYER_SHELL, SUBDIVIDE_CURVATURE
- 4 live CAD & Isometric smart-snapping operators:
    SNAP_TO_REAL, SNAP_TO_CURVE, SNAP_TO_ISO, SNAP_TO_SYMMETRY (+ asymmetry break)
- Quantitative symmetric Chamfer & Hausdorff convergence tracking
- 8 Multi-Style Anti-Collapse Render Allowances with style-specific QA rules
- Repulsive Anti-Collapse Ideation Mutator (6 distinct variations, min_distance >= 0.40)
- Wavefront OBJ + Publication-Grade Technical SVG CAD Sheet exporters

Zero external dependencies. Zero home-path leaks. Clean-room general CAD studio.
"""

from __future__ import annotations

import argparse
import copy
import itertools
import json
import math
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

Vec3 = Tuple[float, float, float]

ENGINE_VERSION = "1.0.0"
RELATIVE_REF_BANK_PATH = "../teleion-qd-asset-variety-forge/data/reference_dna_bank.json"


# ---------------------------------------------------------------------------
# Vector Math Helpers (Pure Stdlib)
# ---------------------------------------------------------------------------


def v_add(a: Sequence[float], b: Sequence[float]) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_sub(a: Sequence[float], b: Sequence[float]) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_mul(a: Sequence[float], s: float) -> Vec3:
    return (a[0] * s, a[1] * s, a[2] * s)


def v_dot(a: Sequence[float], b: Sequence[float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_cross(a: Sequence[float], b: Sequence[float]) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_len(a: Sequence[float]) -> float:
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def v_dist(a: Sequence[float], b: Sequence[float]) -> float:
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    dz = a[2] - b[2]
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def v_norm(a: Sequence[float]) -> Vec3:
    mag = v_len(a)
    if mag < 1e-9:
        return (0.0, 0.0, 1.0)
    return (a[0] / mag, a[1] / mag, a[2] / mag)


def v_lerp(a: Sequence[float], b: Sequence[float], t: float) -> Vec3:
    inv = 1.0 - t
    return (
        a[0] * inv + b[0] * t,
        a[1] * inv + b[1] * t,
        a[2] * inv + b[2] * t,
    )


def clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if abs(edge1 - edge0) < 1e-9:
        return 0.0
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# 8 Multi-Style Anti-Collapse Render Allowances & Style-Aware QA Matrix
# ---------------------------------------------------------------------------

STYLE_ALLOWANCES: List[Dict[str, Any]] = [
    {
        "id": "photoreal_ar_cinema",
        "name": "Photoreal AR Cinema",
        "short": "AR Cinema",
        "tagline": "AgX filmic curve + AR Fresnel F90 <= 0.88 + volumetric atmosphere",
        "palette": {
            "bg_top": "#0d131c",
            "bg_bottom": "#1c2633",
            "grid": "#243447",
            "fill_primary": "#788594",
            "fill_secondary": "#384654",
            "fill_shell": "#9faab5",
            "fill_recess": "#161e28",
            "stroke": "#1b2430",
            "accent": "#d49a56",
            "callout": "#cfd9e3",
        },
        "render_profile": {
            "tone_curve": "agx_filmic",
            "ar_fresnel_f90_cap": 0.88,
            "bloom_cap": 0.30,
            "hidden_dashed": False,
            "explode_factor": 0.0,
            "voxel_grid": 0,
            "cutaway_plane": False,
            "line_weight": 0.75,
        },
        "qa_rules": {
            "oklab_chroma_p90_max": 0.15,
            "fresnel_f90_max": 0.88,
            "min_recess_depth_m": 0.15,
            "min_layers": 1,
            "min_faces": 16,
            "style_note": "Enforces filmic AgX specular rolloff, AR Fresnel <= 0.88, and AP-R08 physical recess >= 0.15m.",
        },
        "style_vec": [0.95, 0.12, 0.48, 0.10],
    },
    {
        "id": "cad_technical_iso",
        "name": "CAD Technical Iso",
        "short": "CAD Iso",
        "tagline": "Crisp engineering drafting, hidden dashed lines, dimension arrows & snap vectors",
        "palette": {
            "bg_top": "#0b131e",
            "bg_bottom": "#0e1928",
            "grid": "#1a3048",
            "fill_primary": "#172d44",
            "fill_secondary": "#102133",
            "fill_shell": "#224464",
            "fill_recess": "#0b1826",
            "stroke": "#7bd0ff",
            "accent": "#f5b041",
            "callout": "#a8e0ff",
        },
        "render_profile": {
            "tone_curve": "orthographic_flat",
            "ar_fresnel_f90_cap": 0.40,
            "bloom_cap": 0.0,
            "hidden_dashed": True,
            "explode_factor": 0.0,
            "voxel_grid": 0,
            "cutaway_plane": False,
            "line_weight": 1.35,
        },
        "qa_rules": {
            "oklab_chroma_p90_max": 0.24,
            "fresnel_f90_max": 0.88,
            "min_recess_depth_m": 0.0,
            "min_layers": 1,
            "min_faces": 4,
            "iso_alignment_recommended": 0.45,
            "style_note": "Prioritizes crisp edge hierarchy, hidden dashed rear topology, and 30-deg isometric dimension legibility.",
        },
        "style_vec": [0.15, 0.96, 0.18, 0.08],
    },
    {
        "id": "blueprint_cutaway",
        "name": "Blueprint Cutaway",
        "short": "Blueprint",
        "tagline": "Multi-layer structural cutaway exposing inner shells, ribs & section hatching",
        "palette": {
            "bg_top": "#092340",
            "bg_bottom": "#0d325a",
            "grid": "#1c4d7e",
            "fill_primary": "#144272",
            "fill_secondary": "#0f3157",
            "fill_shell": "#2c6ea8",
            "fill_recess": "#071a30",
            "stroke": "#d8f0ff",
            "accent": "#5ce1e6",
            "callout": "#ffffff",
        },
        "render_profile": {
            "tone_curve": "cyanotype_linear",
            "ar_fresnel_f90_cap": 0.50,
            "bloom_cap": 0.0,
            "hidden_dashed": True,
            "explode_factor": 0.08,
            "voxel_grid": 0,
            "cutaway_plane": True,
            "line_weight": 1.25,
        },
        "qa_rules": {
            "oklab_chroma_p90_max": 0.26,
            "fresnel_f90_max": 0.88,
            "min_recess_depth_m": 0.10,
            "min_layers": 2,
            "min_faces": 10,
            "style_note": "Verifies multi-layer internal structure (>= 2 layers) with translucent outer cutaway and section hatching.",
        },
        "style_vec": [0.22, 0.88, 0.10, 0.55],
    },
    {
        "id": "stylized_cel_pbr",
        "name": "Stylized Cel-PBR",
        "short": "Cel-PBR",
        "tagline": "Hard 3-band cel light steps + PBR edge-feathered specular + ink silhouettes",
        "palette": {
            "bg_top": "#1c2238",
            "bg_bottom": "#2e3654",
            "grid": "#3c4669",
            "fill_primary": "#5a8ec9",
            "fill_secondary": "#345182",
            "fill_shell": "#e37e5b",
            "fill_recess": "#1e2742",
            "stroke": "#0c101d",
            "accent": "#ffd166",
            "callout": "#f5f7ff",
        },
        "render_profile": {
            "tone_curve": "cel_3band_pbr",
            "ar_fresnel_f90_cap": 0.82,
            "bloom_cap": 0.18,
            "hidden_dashed": False,
            "explode_factor": 0.0,
            "voxel_grid": 0,
            "cutaway_plane": False,
            "line_weight": 2.1,
        },
        "qa_rules": {
            "oklab_chroma_p90_max": 0.25,
            "fresnel_f90_max": 0.85,
            "min_recess_depth_m": 0.12,
            "min_layers": 1,
            "min_faces": 12,
            "style_note": "Allows expressive stylized chroma (<= 0.25) with crisp cel value grouping and PBR specular edge feathering.",
        },
        "style_vec": [0.70, 0.72, 0.65, 0.12],
    },
    {
        "id": "clay_sculpt_maquette",
        "name": "Clay Sculpt Maquette",
        "short": "Clay Sculpt",
        "tagline": "Pure warm matte clay studio lighting for unbiased form & edge-flow critique",
        "palette": {
            "bg_top": "#1e1b18",
            "bg_bottom": "#2c2621",
            "grid": "#3c342e",
            "fill_primary": "#c7b09a",
            "fill_secondary": "#9e8570",
            "fill_shell": "#d9c4b0",
            "fill_recess": "#5c4a3c",
            "stroke": "#4b3b2f",
            "accent": "#e8c8a2",
            "callout": "#e6d8c9",
        },
        "render_profile": {
            "tone_curve": "matte_lambert_ao",
            "ar_fresnel_f90_cap": 0.35,
            "bloom_cap": 0.0,
            "hidden_dashed": False,
            "explode_factor": 0.0,
            "voxel_grid": 0,
            "cutaway_plane": False,
            "line_weight": 0.55,
        },
        "qa_rules": {
            "oklab_chroma_p90_max": 0.09,
            "fresnel_f90_max": 0.45,
            "min_recess_depth_m": 0.15,
            "min_layers": 1,
            "min_faces": 12,
            "style_note": "Zero metalness and ultra-low chroma (<= 0.09) expose pure silhouette, bevel flow, and cavity shadows.",
        },
        "style_vec": [0.88, 0.22, 0.85, 0.05],
    },
    {
        "id": "voxel_ssvdag_hybrid",
        "name": "Voxel SSVDAG Hybrid",
        "short": "Voxel Hybrid",
        "tagline": "Volumetric voxel step-block core fused with bevelled mechanical armor shells",
        "palette": {
            "bg_top": "#121820",
            "bg_bottom": "#1b2430",
            "grid": "#2a3748",
            "fill_primary": "#587d8c",
            "fill_secondary": "#38525e",
            "fill_shell": "#d4844a",
            "fill_recess": "#19262e",
            "stroke": "#121c24",
            "accent": "#64e8c4",
            "callout": "#d5eef7",
        },
        "render_profile": {
            "tone_curve": "voxel_bevel_hybrid",
            "ar_fresnel_f90_cap": 0.78,
            "bloom_cap": 0.12,
            "hidden_dashed": False,
            "explode_factor": 0.0,
            "voxel_grid": 10,
            "cutaway_plane": False,
            "line_weight": 1.15,
        },
        "qa_rules": {
            "oklab_chroma_p90_max": 0.22,
            "fresnel_f90_max": 0.85,
            "min_recess_depth_m": 0.08,
            "min_layers": 1,
            "min_faces": 8,
            "style_note": "Combines discrete quantized voxel core volume with smooth bevelled outer armor surfaces.",
        },
        "style_vec": [0.55, 0.65, 0.42, 0.92],
    },
    {
        "id": "sumi_ink_editorial",
        "name": "Sumi-Ink Editorial",
        "short": "Sumi-Ink",
        "tagline": "Variable-weight brush contours, washi parchment grain & kintsugi gold seams",
        "palette": {
            "bg_top": "#f3ebdb",
            "bg_bottom": "#e7dcc6",
            "grid": "#d4c7ae",
            "fill_primary": "#d9ceb9",
            "fill_secondary": "#8d8476",
            "fill_shell": "#ece2ce",
            "fill_recess": "#38342e",
            "stroke": "#1a1714",
            "accent": "#c6963a",
            "callout": "#26211c",
        },
        "render_profile": {
            "tone_curve": "ink_wash_editorial",
            "ar_fresnel_f90_cap": 0.30,
            "bloom_cap": 0.0,
            "hidden_dashed": False,
            "explode_factor": 0.0,
            "voxel_grid": 0,
            "cutaway_plane": False,
            "line_weight": 2.4,
        },
        "qa_rules": {
            "oklab_chroma_p90_max": 0.14,
            "fresnel_f90_max": 0.50,
            "min_recess_depth_m": 0.0,
            "min_layers": 1,
            "min_faces": 6,
            "style_note": "Rewards expressive silhouette contour rhythm, charcoal tonal contrast, and kintsugi gold chamfer seams.",
        },
        "style_vec": [0.30, 0.95, 0.92, 0.15],
    },
    {
        "id": "exploded_subassembly",
        "name": "Exploded Sub-Assembly",
        "short": "Exploded CAD",
        "tagline": "Shell layers & aperture surfaces exploded along CAD axes with BOM leader lines",
        "palette": {
            "bg_top": "#10161f",
            "bg_bottom": "#192330",
            "grid": "#253447",
            "fill_primary": "#4a6580",
            "fill_secondary": "#2f4357",
            "fill_shell": "#c98548",
            "fill_recess": "#2a9d8f",
            "stroke": "#d8e6f5",
            "accent": "#f4a261",
            "callout": "#eef6ff",
        },
        "render_profile": {
            "tone_curve": "exploded_technical",
            "ar_fresnel_f90_cap": 0.70,
            "bloom_cap": 0.0,
            "hidden_dashed": True,
            "explode_factor": 0.55,
            "voxel_grid": 0,
            "cutaway_plane": False,
            "line_weight": 1.25,
        },
        "qa_rules": {
            "oklab_chroma_p90_max": 0.22,
            "fresnel_f90_max": 0.85,
            "min_recess_depth_m": 0.12,
            "min_layers": 2,
            "min_faces": 12,
            "style_note": "Checks distinct structural assemblies (core hull, recessed apertures, outer shells) with axial explosion clearance.",
        },
        "style_vec": [0.45, 0.82, 0.55, 0.98],
    },
]

STYLE_MAP: Dict[str, Dict[str, Any]] = {s["id"]: s for s in STYLE_ALLOWANCES}


# ---------------------------------------------------------------------------
# Read-Only Reference DNA Bank Loader (Zero Home-Path Leaks)
# ---------------------------------------------------------------------------

FALLBACK_DNA_REFERENCES: List[Dict[str, Any]] = [
    {
        "id": "ref_sr71_cycles_moe",
        "label": "SR-71 Blackbird Cycles MoE Plate (Fallback)",
        "modality": "render",
        "aspect_ratio": 1.7778,
        "palette_hex": ["#1a2633", "#475667", "#8a9299", "#a5a8aa", "#c9c9c8"],
        "contour_polyline": [
            0.432, 0.823, 0.777, 0.489, 0.277, 0.181, 0.149, 0.14,
            0.14, 0.14, 0.14, 0.14, 0.14, 0.176, 0.274, 0.369,
            0.574, 0.604, 0.657, 0.453, 0.421, 0.377, 0.228, 0.192,
            0.173, 0.171, 0.169, 0.183, 0.200, 0.196, 0.181, 0.222,
        ],
    },
    {
        "id": "ref_qa_fox_gallop",
        "label": "Anatomical Fox Gallop 3D Reference (Fallback)",
        "modality": "render",
        "aspect_ratio": 1.7778,
        "palette_hex": ["#050604", "#483924", "#685439", "#97a795", "#b6bbba"],
        "contour_polyline": [
            0.78, 0.74, 0.64, 0.56, 0.52, 0.48, 0.58, 0.62,
            0.50, 0.42, 0.38, 0.44, 0.55, 0.68, 0.82, 0.88,
            0.80, 0.66, 0.52, 0.44, 0.40, 0.38, 0.42, 0.48,
            0.46, 0.44, 0.48, 0.54, 0.60, 0.66, 0.72, 0.76,
        ],
    },
    {
        "id": "ref_blood_voxtrace_cathedral",
        "label": "Cathedral Vault Silhouette Reference (Fallback)",
        "modality": "render",
        "aspect_ratio": 1.7778,
        "palette_hex": ["#393945", "#595458", "#756865", "#998476", "#d7c4a9"],
        "contour_polyline": [
            0.58, 0.54, 0.52, 0.56, 0.64, 0.74, 0.84, 0.92,
            0.96, 0.92, 0.84, 0.74, 0.64, 0.56, 0.52, 0.54,
            0.58, 0.62, 0.66, 0.68, 0.70, 0.72, 0.74, 0.76,
            0.78, 0.76, 0.74, 0.72, 0.70, 0.68, 0.66, 0.62,
        ],
    },
]


def load_reference_dna_bank() -> Dict[str, Any]:
    """Read sibling reference_dna_bank.json read-only without exposing absolute paths."""
    base_dir = Path(__file__).resolve().parent
    candidate = (base_dir / RELATIVE_REF_BANK_PATH).resolve()
    refs: List[Dict[str, Any]] = []
    loaded_from_disk = False
    if candidate.is_file():
        try:
            raw = json.loads(candidate.read_text(encoding="utf-8"))
            for item in raw.get("references", []):
                contour = item.get("contour_polyline")
                if isinstance(contour, list) and len(contour) >= 8:
                    refs.append(
                        {
                            "id": str(item.get("id", "ref_unknown")),
                            "label": str(item.get("label", item.get("id", "Reference"))),
                            "modality": str(item.get("modality", "render")),
                            "aspect_ratio": float(item.get("aspect_ratio") or 1.4),
                            "palette_hex": list(item.get("palette_hex", []))[:5],
                            "contour_polyline": [float(v) for v in contour],
                            "fourier_harmonics_4": [
                                float(v) for v in item.get("fourier_harmonics_4", [0.1, 0.1, 0.05, 0.05])
                            ][:4],
                        }
                    )
            loaded_from_disk = len(refs) > 0
        except Exception:
            refs = []
    if not refs:
        refs = copy.deepcopy(FALLBACK_DNA_REFERENCES)
    return {
        "source_rel_path": RELATIVE_REF_BANK_PATH,
        "loaded_from_disk": loaded_from_disk,
        "reference_count": len(refs),
        "references": refs,
        "by_id": {r["id"]: r for r in refs},
    }


_REF_BANK_CACHE: Optional[Dict[str, Any]] = None


def get_ref_bank() -> Dict[str, Any]:
    global _REF_BANK_CACHE
    if _REF_BANK_CACHE is None:
        _REF_BANK_CACHE = load_reference_dna_bank()
    return _REF_BANK_CACHE


# ---------------------------------------------------------------------------
# Target Real Envelopes & Parametric 3D Surface Projection
# ---------------------------------------------------------------------------

CANONICAL_TARGETS: List[Dict[str, str]] = [
    {
        "id": "human_anatomy",
        "name": "Human Anatomy",
        "desc": "Heroic anatomical torso, head, clavicle shoulders, tapered waist & athletic stance",
    },
    {
        "id": "sr71_stealth_chine",
        "name": "SR-71 Stealth Chine",
        "desc": "Mach-3 razor-chine forebody, double-delta swept wing, twin nacelles & canopy blister",
    },
    {
        "id": "mythic_fox_silhouette",
        "name": "Fox Guardian",
        "desc": "Pointed twin ears, sleek muzzle, arched spine, deep ribcage & sweeping brush tail",
    },
    {
        "id": "gothic_cathedral_arch",
        "name": "Gothic Cathedral Arch",
        "desc": "Pointed ogival arch spire, stepped flying buttress piers & vaulted lancet portal",
    },
]


def _catmull_rom_periodic(samples: Sequence[float], phase_01: float) -> float:
    n = len(samples)
    if n == 0:
        return 0.5
    u = (phase_01 % 1.0) * n
    i1 = int(math.floor(u)) % n
    t = u - math.floor(u)
    p0 = samples[(i1 - 1) % n]
    p1 = samples[i1]
    p2 = samples[(i1 + 1) % n]
    p3 = samples[(i1 + 2) % n]
    t2 = t * t
    t3 = t2 * t
    val = 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )
    return max(0.08, val)


def _eval_human_anatomy(t: float, theta: float) -> Vec3:
    """t in [0, 1] maps y in [-1.20, 1.20], theta in [-pi, pi] around Y."""
    t = clamp(t, 0.0, 1.0)
    y = -1.20 + 2.40 * t
    ct = math.cos(theta)
    st = math.sin(theta)

    if t >= 0.83:
        # Cranium ovoid with slight jaw taper
        u = clamp((t - 0.83) / 0.17, 0.0, 1.0)
        dome = max(0.0, math.sin(math.pi * u)) ** 0.72
        rx = 0.205 * dome * (0.86 + 0.18 * u)
        rz = 0.225 * dome * (0.90 + 0.12 * (1.0 - abs(u - 0.45)))
        z_shift = 0.02 * math.sin(math.pi * u)
        return (rx * ct, y, rz * st + z_shift)
    if t >= 0.77:
        # Neck cylinder transition
        u = (t - 0.77) / 0.06
        rx = 0.115 + 0.045 * (1.0 - u) * (1.0 - u)
        rz = 0.115 + 0.03 * (1.0 - u)
        return (rx * ct, y, rz * st)
    if t >= 0.40:
        # Torso: broad deltoid shoulders -> tapered athletic waist -> hips
        u = (t - 0.40) / 0.37  # 0 = hip, 0.28 = waist, 0.88 = deltoid peak, 1 = collarbone
        shoulder_bell = math.exp(-((u - 0.86) / 0.22) ** 2)
        waist_pinch = math.exp(-((u - 0.28) / 0.20) ** 2)
        hip_flare = math.exp(-((u - 0.04) / 0.18) ** 2)
        rx = 0.31 + 0.27 * shoulder_bell - 0.075 * waist_pinch + 0.085 * hip_flare
        if u > 0.90:
            slope = smoothstep(0.90, 1.0, u)
            rx = rx * (1.0 - 0.62 * slope) + 0.14 * slope
        chest_bulge = math.exp(-((u - 0.74) / 0.26) ** 2)
        rz = 0.19 + 0.075 * chest_bulge - 0.03 * waist_pinch + 0.035 * hip_flare
        # Subtle spine S-curve and pectoral anterior relief
        z_offset = 0.03 * math.sin(math.pi * u) + (0.025 * chest_bulge if st > 0 else -0.015 * waist_pinch)
        return (rx * ct, y, rz * st + z_offset)
    # Lower body / athletic stance legs (t in [0, 0.40])
    u = clamp(t / 0.40, 0.0, 1.0)  # 0 = feet, 1 = pelvis
    side = 1.0 if ct >= 0.0 else -1.0
    # Split smoothly from pelvis into two athletic legs
    split = (1.0 - smoothstep(0.65, 1.0, u)) * (0.17 + 0.11 * (1.0 - u))
    leg_r_x = 0.105 + 0.085 * (max(0.0, u) ** 0.75) + 0.15 * smoothstep(0.72, 1.0, u)
    leg_r_z = 0.115 + 0.095 * (max(0.0, u) ** 0.70)
    # Map half-circle around each leg cleanly
    local_cos = (ct * 2.0 - side) if split > 0.04 else ct
    local_cos = clamp(local_cos, -1.0, 1.0)
    x = side * split + leg_r_x * (0.55 * ct + 0.45 * local_cos)
    z = leg_r_z * st + (0.04 * (1.0 - u) if st > 0 else 0.0)
    return (x, y, z)


def _eval_sr71_chine(t: float, theta: float) -> Vec3:
    """t in [0, 1] maps nose-to-tail along Y in [-1.22, 1.32], theta around fuselage."""
    t = clamp(t, 0.0, 1.0)
    y = -1.22 + 2.54 * t
    ct = math.cos(theta)
    st = math.sin(theta)

    # Planform half-width rx(t): needle nose -> chine forebody -> double-delta wing
    if t > 0.72:
        u = clamp((1.0 - t) / 0.28, 0.0, 1.0)
        rx = 0.025 + 0.255 * (max(0.0, u) ** 1.22)
    elif t > 0.48:
        u = clamp((0.72 - t) / 0.24, 0.0, 1.0)
        rx = 0.28 + 0.16 * smoothstep(0.0, 1.0, u)
    elif t > 0.14:
        u = clamp((0.48 - t) / 0.34, 0.0, 1.0)
        rx = 0.44 + 0.64 * (max(0.0, u) ** 1.15)
    else:
        u = clamp(t / 0.14, 0.0, 1.0)
        rx = 0.56 + 0.52 * smoothstep(0.0, 1.0, u)

    x = rx * ct

    # Sharp stealth chine Z thickness (razor edge at |ct| -> 1)
    chine_profile = (abs(st) ** 1.48) * (1.0 if st >= 0.0 else -1.0)
    base_rz = 0.05 + 0.14 * (max(0.0, math.sin(math.pi * clamp(t, 0.0, 1.0))) ** 0.75)
    z = base_rz * chine_profile

    # Cockpit canopy blister (dorsal +z)
    if st > 0.0:
        canopy = math.exp(-((t - 0.72) / 0.095) ** 2) * math.exp(-((x / 0.15) ** 2))
        z += 0.125 * canopy * st
        # Twin outboard J58 engine nacelles + canted vertical fins
        nacelle_x = math.exp(-(((abs(x) - 0.44) / 0.14) ** 2))
        nacelle_t = smoothstep(0.03, 0.14, t) * (1.0 - smoothstep(0.42, 0.56, t))
        z += 0.115 * nacelle_x * nacelle_t * (0.5 + 0.5 * st)
        fin_t = math.exp(-((t - 0.16) / 0.105) ** 2)
        fin_x = math.exp(-(((abs(x) - 0.43) / 0.095) ** 2))
        z += 0.19 * fin_t * fin_x * (st ** 0.8)
    else:
        # Subtle twin nacelle under-belly pods
        nacelle_x = math.exp(-(((abs(x) - 0.44) / 0.14) ** 2))
        nacelle_t = smoothstep(0.03, 0.14, t) * (1.0 - smoothstep(0.42, 0.56, t))
        z -= 0.065 * nacelle_x * nacelle_t * abs(st)

    return (x, y, z)


def _eval_mythic_fox(s: float, theta: float) -> Vec3:
    """s in [0, 1] maps tail (-1.22) to muzzle (+1.18) along X, theta around spine."""
    s = clamp(s, 0.0, 1.0)
    x = -1.22 + 2.40 * s
    ct = math.cos(theta)  # vertical in cross-section (+1 = dorsal, -1 = ventral)
    st = math.sin(theta)  # lateral depth Z

    # Dynamic agile spine curve Y_center(s)
    if s < 0.30:
        # Sweeping upright brush tail
        u = clamp(s / 0.30, 0.0, 1.0)
        yc = 0.48 * (max(0.0, 1.0 - u) ** 1.35) + 0.06 * math.sin(math.pi * u)
        ry = 0.07 + 0.19 * (max(0.0, math.sin(math.pi * clamp(u, 0.04, 0.96))) ** 0.75)
        rz = 0.07 + 0.16 * (max(0.0, math.sin(math.pi * clamp(u, 0.04, 0.96))) ** 0.75)
    elif s < 0.74:
        # Haunches -> arched slender waist -> deep ribcage & shoulders
        u = clamp((s - 0.30) / 0.44, 0.0, 1.0)
        yc = 0.04 + 0.14 * math.sin(math.pi * u)
        haunch = math.exp(-((u - 0.16) / 0.18) ** 2)
        chest = math.exp(-((u - 0.78) / 0.22) ** 2)
        waist = math.exp(-((u - 0.46) / 0.15) ** 2)
        ry = 0.25 + 0.14 * haunch + 0.17 * chest - 0.065 * waist
        rz = 0.19 + 0.09 * haunch + 0.10 * chest - 0.04 * waist
        # Lower legs tucked extension when ventral (ct < -0.35)
        if ct < -0.35:
            leg_push = (haunch + chest) * ((-ct - 0.35) / 0.65)
            ry += 0.26 * leg_push
    else:
        # Neck -> Cranium -> Twin Pointed Ears -> Sleek Muzzle
        u = clamp((s - 0.74) / 0.26, 0.0, 1.0)
        yc = 0.24 + 0.14 * math.sin(math.pi * min(1.0, u * 1.1)) - 0.06 * (u ** 2)
        ry = 0.24 * (1.0 - 0.74 * (max(0.0, u) ** 1.25)) + 0.03
        rz = 0.20 * (1.0 - 0.72 * (max(0.0, u) ** 1.25)) + 0.025
        # Pointed twin fox ears around u in [0.22, 0.48], dorsal + lateral
        ear_s = math.exp(-((u - 0.34) / 0.10) ** 2)
        if ct > 0.25:
            ear_lobe = math.exp(-(((abs(st) - 0.55) / 0.35) ** 2))
            ry += 0.34 * ear_s * ear_lobe * ct

    y = yc + ry * ct
    z = rz * st
    return (x, y, z)


def _eval_gothic_cathedral(t: float, theta: float) -> Vec3:
    """t in [0, 1] maps base (-1.15) to spire apex (+1.30) along Y."""
    t = clamp(t, 0.0, 1.0)
    y = -1.15 + 2.45 * t
    ct = math.cos(theta)
    st = math.sin(theta)

    # Architectural superellipse cross-section (crisp masonry piers)
    sx = (abs(ct) ** 0.72) * (1.0 if ct >= 0 else -1.0)
    sz = (abs(st) ** 0.72) * (1.0 if st >= 0 else -1.0)

    if t < 0.12:
        # Stepped stone plinth
        rx, rz = 0.94, 0.56
    elif t < 0.58:
        # Nave + twin stepped flying buttress piers
        u = (t - 0.12) / 0.46
        step_buttress = 0.28 * (1.0 - 0.55 * smoothstep(0.28, 0.40, u) - 0.45 * smoothstep(0.70, 0.85, u))
        rx = 0.58 + step_buttress
        rz = 0.48 - 0.06 * u
    else:
        # Pointed Gothic ogival arch gable -> tall needle spire
        u = clamp((t - 0.58) / 0.42, 0.0, 1.0)
        arch = max(0.0, 1.0 - u) ** 1.38
        rx = 0.03 + 0.62 * arch
        rz = 0.03 + 0.42 * arch

    x = rx * sx
    z = rz * sz

    # Vaulted central lancet portal rib relief on +z facade
    if st > 0.35 and 0.12 <= t <= 0.62:
        portal = math.exp(-((x / 0.22) ** 2)) * math.sin(math.pi * (t - 0.12) / 0.50)
        z -= 0.09 * portal * st

    return (x, y, z)


def _eval_dna_contour(ref_id: str, t: float, theta: float) -> Vec3:
    """3D lofted contour envelope built directly from reference_dna_bank.json."""
    bank = get_ref_bank()
    ref = bank["by_id"].get(ref_id) or bank["references"][0]
    poly = ref["contour_polyline"]
    aspect = float(ref.get("aspect_ratio") or 1.4)
    sx = clamp(aspect ** 0.28, 0.78, 1.24)
    sy = 1.0 / sx
    max_r = max(poly) if poly else 1.0
    scale = 1.02 / max(0.25, max_r)

    # Parameterize (t in [0,1] = depth ring, theta in [-pi, pi] = silhouette angle)
    # Using latitude-like mapping so full 3D closed surface is sampled cleanly
    lat = (t - 0.5) * math.pi  # [-pi/2, pi/2]
    ring = math.cos(lat)
    phase = (theta / (2.0 * math.pi)) % 1.0
    r_contour = _catmull_rom_periodic(poly, phase) * scale
    x = r_contour * ring * math.cos(theta) * sx
    y = r_contour * ring * math.sin(theta) * sy
    z = 0.38 * math.sin(lat) * (0.68 + 0.32 * (r_contour / 1.05))
    return (x, y, z)


def evaluate_target_surface(target_name: str, u: float, theta: float) -> Vec3:
    if target_name == "human_anatomy":
        return _eval_human_anatomy(u, theta)
    if target_name == "sr71_stealth_chine":
        return _eval_sr71_chine(u, theta)
    if target_name == "mythic_fox_silhouette":
        return _eval_mythic_fox(u, theta)
    if target_name == "gothic_cathedral_arch":
        return _eval_gothic_cathedral(u, theta)
    if target_name.startswith("dna_ref:"):
        return _eval_dna_contour(target_name.split(":", 1)[1], u, theta)
    # Direct ref ID fallback
    bank = get_ref_bank()
    if target_name in bank["by_id"]:
        return _eval_dna_contour(target_name, u, theta)
    return _eval_sr71_chine(u, theta)


_TARGET_CLOUD_CACHE: Dict[str, List[Vec3]] = {}


def get_target_cloud(target_name: str, n_u: int = 16, n_theta: int = 16) -> List[Vec3]:
    """Deterministic 256-point canonical 3D surface cloud for Hausdorff/Chamfer scoring."""
    key = f"{target_name}:{n_u}:{n_theta}"
    if key in _TARGET_CLOUD_CACHE:
        return _TARGET_CLOUD_CACHE[key]
    pts: List[Vec3] = []
    for iu in range(n_u):
        u = (iu + 0.5) / n_u
        for it in range(n_theta):
            theta = -math.pi + (2.0 * math.pi) * (it + 0.5 * (iu % 2)) / n_theta
            pts.append(evaluate_target_surface(target_name, u, theta))
    _TARGET_CLOUD_CACHE[key] = pts
    return pts


def project_vertex_to_target(
    pos: Sequence[float],
    bounds: Tuple[Vec3, Vec3],
    target_name: str,
) -> Vec3:
    """Topology-preserving parametric projection onto the real target envelope."""
    bmin, bmax = bounds
    span_x = max(0.25, bmax[0] - bmin[0])
    span_y = max(0.25, bmax[1] - bmin[1])
    span_z = max(0.25, bmax[2] - bmin[2])

    nx = clamp((pos[0] - bmin[0]) / span_x, 0.0, 1.0)
    ny = clamp((pos[1] - bmin[1]) / span_y, 0.0, 1.0)
    nz = clamp((pos[2] - bmin[2]) / span_z, 0.0, 1.0)

    if target_name == "mythic_fox_silhouette":
        # Elongated along X (aspect-normalized cross-section azimuth)
        s = nx
        cy = 0.5 * (bmin[1] + bmax[1])
        cz = 0.5 * (bmin[2] + bmax[2])
        theta = math.atan2((pos[2] - cz) / max(0.20, span_z), (pos[1] - cy) / max(0.20, span_y))
        return evaluate_target_surface(target_name, s, theta)

    if target_name.startswith("dna_ref:") or target_name in get_ref_bank()["by_id"]:
        # Polar silhouette in XY, depth in Z
        cx = 0.5 * (bmin[0] + bmax[0])
        cy = 0.5 * (bmin[1] + bmax[1])
        theta = math.atan2((pos[1] - cy) / max(0.20, span_y), (pos[0] - cx) / max(0.20, span_x))
        u_lat = clamp(0.10 + 0.80 * nz, 0.04, 0.96)
        return evaluate_target_surface(target_name, u_lat, theta)

    # Y-axis primary targets (human_anatomy, sr71_stealth_chine, gothic_cathedral_arch)
    cx = 0.5 * (bmin[0] + bmax[0])
    cz = 0.5 * (bmin[2] + bmax[2])
    theta = math.atan2((pos[2] - cz) / max(0.20, span_z), (pos[0] - cx) / max(0.20, span_x))
    return evaluate_target_surface(target_name, ny, theta)


# ---------------------------------------------------------------------------
# Core Topological Mesh Representation & Seeds
# ---------------------------------------------------------------------------


class CADMesh:
    """Real 2D/3D topological mesh with layers, roles, recess tracking, and history."""

    def __init__(
        self,
        vertices: List[Dict[str, Any]],
        faces: List[Dict[str, Any]],
        seed_name: str = "cube",
        target_name: str = "sr71_stealth_chine",
        step: int = 0,
        snap_state: Optional[Dict[str, Any]] = None,
        history: Optional[List[Dict[str, Any]]] = None,
        initial_chamfer: Optional[float] = None,
        initial_hausdorff: Optional[float] = None,
    ) -> None:
        self.vertices = vertices
        self.faces = faces
        self.seed_name = seed_name
        self.target_name = target_name
        self.step = step
        self.snap_state = snap_state or {
            "snap_to_real": True,
            "snap_to_curve": False,
            "snap_to_iso": False,
            "snap_to_symmetry": True,
            "snap_strength": 0.65,
            "asymmetry_break": 0.06,
            "iso_mode": "iso30",
        }
        self.history = history if history is not None else []
        self.initial_chamfer = initial_chamfer
        self.initial_hausdorff = initial_hausdorff
        self.bezier_guides: List[List[Vec3]] = []

    def clone(self) -> "CADMesh":
        m = CADMesh(
            vertices=copy.deepcopy(self.vertices),
            faces=copy.deepcopy(self.faces),
            seed_name=self.seed_name,
            target_name=self.target_name,
            step=self.step,
            snap_state=copy.deepcopy(self.snap_state),
            history=copy.deepcopy(self.history),
            initial_chamfer=self.initial_chamfer,
            initial_hausdorff=self.initial_hausdorff,
        )
        m.bezier_guides = copy.deepcopy(self.bezier_guides)
        return m

    def bounds(self, layer_filter: Optional[int] = None) -> Tuple[Vec3, Vec3]:
        pts = [
            v["pos"]
            for v in self.vertices
            if layer_filter is None or v.get("layer", 0) == layer_filter
        ]
        if not pts:
            pts = [v["pos"] for v in self.vertices]
        if not pts:
            return ((-1.0, -1.0, -1.0), (1.0, 1.0, 1.0))
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        return ((min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs)))

    def face_centroid(self, face: Dict[str, Any]) -> Vec3:
        vs = face["verts"]
        if not vs:
            return (0.0, 0.0, 0.0)
        sx = sy = sz = 0.0
        for vid in vs:
            p = self.vertices[vid]["pos"]
            sx += p[0]
            sy += p[1]
            sz += p[2]
        n = float(len(vs))
        return (sx / n, sy / n, sz / n)

    def face_normal(self, face: Dict[str, Any]) -> Vec3:
        vs = face["verts"]
        if len(vs) < 3:
            return (0.0, 0.0, 1.0)
        # Newell's method for robust n-gon normal
        nx = ny = nz = 0.0
        m = len(vs)
        for i in range(m):
            p1 = self.vertices[vs[i]]["pos"]
            p2 = self.vertices[vs[(i + 1) % m]]["pos"]
            nx += (p1[1] - p2[1]) * (p1[2] + p2[2])
            ny += (p1[2] - p2[2]) * (p1[0] + p2[0])
            nz += (p1[0] - p2[0]) * (p1[1] + p2[1])
        return v_norm((nx, ny, nz))

    def face_area(self, face: Dict[str, Any]) -> float:
        vs = face["verts"]
        if len(vs) < 3:
            return 0.0
        p0 = self.vertices[vs[0]]["pos"]
        total = 0.0
        for i in range(1, len(vs) - 1):
            e1 = v_sub(self.vertices[vs[i]]["pos"], p0)
            e2 = v_sub(self.vertices[vs[i + 1]]["pos"], p0)
            total += 0.5 * v_len(v_cross(e1, e2))
        return total

    def vertex_normals(self) -> List[Vec3]:
        acc = [[0.0, 0.0, 0.0] for _ in self.vertices]
        for f in self.faces:
            n = self.face_normal(f)
            area = max(1e-4, self.face_area(f))
            for vid in f["verts"]:
                acc[vid][0] += n[0] * area
                acc[vid][1] += n[1] * area
                acc[vid][2] += n[2] * area
        out: List[Vec3] = []
        for i, a in enumerate(acc):
            if v_len(a) < 1e-7:
                out.append(v_norm(self.vertices[i]["pos"]))
            else:
                out.append(v_norm(a))
        return out

    def edge_map(self) -> Dict[Tuple[int, int], List[int]]:
        emap: Dict[Tuple[int, int], List[int]] = {}
        for fi, f in enumerate(self.faces):
            vs = f["verts"]
            m = len(vs)
            for i in range(m):
                a, b = vs[i], vs[(i + 1) % m]
                if a == b:
                    continue
                key = (a, b) if a < b else (b, a)
                emap.setdefault(key, []).append(fi)
        return emap

    def max_layer(self) -> int:
        if not self.faces:
            return 0
        return max(int(f.get("layer", 0)) for f in self.faces)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seed_name": self.seed_name,
            "target_name": self.target_name,
            "step": self.step,
            "snap_state": self.snap_state,
            "initial_chamfer": self.initial_chamfer,
            "initial_hausdorff": self.initial_hausdorff,
            "vertices": [
                {
                    "id": i,
                    "pos": [round(float(c), 5) for c in v["pos"]],
                    "layer": int(v.get("layer", 0)),
                    "tag": str(v.get("tag", "seed")),
                }
                for i, v in enumerate(self.vertices)
            ],
            "faces": [
                {
                    "verts": [int(idx) for idx in f["verts"]],
                    "layer": int(f.get("layer", 0)),
                    "role": str(f.get("role", "hull")),
                    "material_slot": str(f.get("material_slot", "primary_body")),
                    "recess_depth": round(float(f.get("recess_depth", 0.0)), 4),
                }
                for f in self.faces
            ],
            "bezier_guides": [
                [[round(float(c), 4) for c in pt] for pt in seg]
                for seg in self.bezier_guides[:32]
            ],
            "history": self.history[-24:],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CADMesh":
        verts = [
            {
                "pos": [float(c) for c in v["pos"]],
                "layer": int(v.get("layer", 0)),
                "tag": str(v.get("tag", "seed")),
            }
            for v in data["vertices"]
        ]
        faces = [
            {
                "verts": [int(i) for i in f["verts"]],
                "layer": int(f.get("layer", 0)),
                "role": str(f.get("role", "hull")),
                "material_slot": str(f.get("material_slot", "primary_body")),
                "recess_depth": float(f.get("recess_depth", 0.0)),
            }
            for f in data["faces"]
        ]
        m = cls(
            vertices=verts,
            faces=faces,
            seed_name=str(data.get("seed_name", "cube")),
            target_name=str(data.get("target_name", "sr71_stealth_chine")),
            step=int(data.get("step", 0)),
            snap_state=dict(data.get("snap_state", {})),
            history=list(data.get("history", [])),
            initial_chamfer=data.get("initial_chamfer"),
            initial_hausdorff=data.get("initial_hausdorff"),
        )
        return m


def _make_box_geometry(hx: float, hy: float, hz: float) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    coords = [
        [-hx, -hy, -hz],  # 0
        [hx, -hy, -hz],   # 1
        [hx, hy, -hz],    # 2
        [-hx, hy, -hz],   # 3
        [-hx, -hy, hz],   # 4
        [hx, -hy, hz],    # 5
        [hx, hy, hz],     # 6
        [-hx, hy, hz],    # 7
    ]
    verts = [{"pos": c, "layer": 0, "tag": "seed"} for c in coords]
    # CCW outward winding
    quads = [
        ([4, 5, 6, 7], "front"),
        ([1, 0, 3, 2], "back"),
        ([5, 1, 2, 6], "right"),
        ([0, 4, 7, 3], "left"),
        ([7, 6, 2, 3], "top"),
        ([0, 1, 5, 4], "bottom"),
    ]
    faces = [
        {
            "verts": q,
            "layer": 0,
            "role": "hull",
            "material_slot": "primary_body",
            "recess_depth": 0.0,
        }
        for q, _ in quads
    ]
    return verts, faces


def create_seed(
    seed_name: str = "cube",
    target_name: str = "sr71_stealth_chine",
    ref_id: Optional[str] = None,
) -> CADMesh:
    """Create any of the 7 canonical primitive or real-contour seeds."""
    seed_key = seed_name.lower().strip()
    verts: List[Dict[str, Any]] = []
    faces: List[Dict[str, Any]] = []

    if seed_key == "square":
        s = 0.85
        verts = [
            {"pos": [-s, -s, 0.0], "layer": 0, "tag": "seed"},
            {"pos": [s, -s, 0.0], "layer": 0, "tag": "seed"},
            {"pos": [s, s, 0.0], "layer": 0, "tag": "seed"},
            {"pos": [-s, s, 0.0], "layer": 0, "tag": "seed"},
        ]
        faces = [
            {
                "verts": [0, 1, 2, 3],
                "layer": 0,
                "role": "hull",
                "material_slot": "primary_body",
                "recess_depth": 0.0,
            }
        ]
    elif seed_key == "triangle":
        r = 0.95
        verts = [
            {"pos": [0.0, r, 0.0], "layer": 0, "tag": "seed"},
            {"pos": [-r * 0.866, -r * 0.5, 0.0], "layer": 0, "tag": "seed"},
            {"pos": [r * 0.866, -r * 0.5, 0.0], "layer": 0, "tag": "seed"},
        ]
        faces = [
            {
                "verts": [0, 1, 2],
                "layer": 0,
                "role": "hull",
                "material_slot": "primary_body",
                "recess_depth": 0.0,
            }
        ]
    elif seed_key == "box":
        verts, faces = _make_box_geometry(1.02, 0.78, 0.62)
    elif seed_key == "cube":
        verts, faces = _make_box_geometry(0.84, 0.84, 0.84)
    elif seed_key == "pyramid":
        s = 0.88
        verts = [
            {"pos": [-s, -0.78, -s], "layer": 0, "tag": "seed"},
            {"pos": [s, -0.78, -s], "layer": 0, "tag": "seed"},
            {"pos": [s, -0.78, s], "layer": 0, "tag": "seed"},
            {"pos": [-s, -0.78, s], "layer": 0, "tag": "seed"},
            {"pos": [0.0, 1.05, 0.0], "layer": 0, "tag": "seed"},
        ]
        faces = [
            {"verts": [0, 1, 2, 3], "layer": 0, "role": "base", "material_slot": "primary_body", "recess_depth": 0.0},
            {"verts": [3, 2, 4], "layer": 0, "role": "hull", "material_slot": "primary_body", "recess_depth": 0.0},
            {"verts": [2, 1, 4], "layer": 0, "role": "hull", "material_slot": "primary_body", "recess_depth": 0.0},
            {"verts": [1, 0, 4], "layer": 0, "role": "hull", "material_slot": "primary_body", "recess_depth": 0.0},
            {"verts": [0, 3, 4], "layer": 0, "role": "hull", "material_slot": "primary_body", "recess_depth": 0.0},
        ]
    elif seed_key == "isometric_prism":
        # Hexagonal prism aligned precisely with 30-degree isometric axes
        r = 0.86
        hy = 0.88
        for sign_y in (-1.0, 1.0):
            for k in range(6):
                ang = math.radians(30.0 + 60.0 * k)
                verts.append(
                    {
                        "pos": [r * math.cos(ang), sign_y * hy, r * math.sin(ang)],
                        "layer": 0,
                        "tag": "seed",
                    }
                )
        for k in range(6):
            kn = (k + 1) % 6
            faces.append(
                {
                    "verts": [k, kn, 6 + kn, 6 + k],
                    "layer": 0,
                    "role": "hull",
                    "material_slot": "primary_body",
                    "recess_depth": 0.0,
                }
            )
        faces.append({"verts": [6, 7, 8, 9, 10, 11], "layer": 0, "role": "hull", "material_slot": "primary_body", "recess_depth": 0.0})
        faces.append({"verts": [5, 4, 3, 2, 1, 0], "layer": 0, "role": "base", "material_slot": "primary_body", "recess_depth": 0.0})
    elif seed_key == "real_contour":
        # Load real silhouette contour read-only from reference_dna_bank.json
        bank = get_ref_bank()
        ref = bank["by_id"].get(ref_id or "") if ref_id else bank["references"][0]
        if ref is None:
            ref = bank["references"][0]
        poly = ref["contour_polyline"]
        aspect = float(ref.get("aspect_ratio") or 1.4)
        sx = clamp(aspect ** 0.28, 0.78, 1.24)
        sy = 1.0 / sx
        max_r = max(poly) if poly else 1.0
        scale = 0.96 / max(0.25, max_r)
        n_ring = 16
        hz = 0.26
        # Front ring (0..15), back ring (16..31), front center (32), back center (33)
        for z_val in (hz, -hz):
            for k in range(n_ring):
                phase = k / float(n_ring)
                ang = 2.0 * math.pi * phase
                rad = _catmull_rom_periodic(poly, phase) * scale
                verts.append(
                    {
                        "pos": [rad * math.cos(ang) * sx, rad * math.sin(ang) * sy, z_val],
                        "layer": 0,
                        "tag": "contour",
                    }
                )
        verts.append({"pos": [0.0, 0.0, hz * 1.18], "layer": 0, "tag": "contour"})
        verts.append({"pos": [0.0, 0.0, -hz * 1.18], "layer": 0, "tag": "contour"})
        fc, bc = 2 * n_ring, 2 * n_ring + 1
        for k in range(n_ring):
            kn = (k + 1) % n_ring
            faces.append({"verts": [fc, k, kn], "layer": 0, "role": "hull", "material_slot": "primary_body", "recess_depth": 0.0})
            faces.append({"verts": [bc, n_ring + kn, n_ring + k], "layer": 0, "role": "hull", "material_slot": "primary_body", "recess_depth": 0.0})
            faces.append({"verts": [k, n_ring + k, n_ring + kn, kn], "layer": 0, "role": "rib", "material_slot": "chamfer_trim", "recess_depth": 0.0})
    else:
        verts, faces = _make_box_geometry(0.84, 0.84, 0.84)
        seed_key = "cube"

    mesh = CADMesh(
        vertices=verts,
        faces=faces,
        seed_name=seed_key,
        target_name=target_name,
        step=0,
    )
    m0 = evaluate_convergence(mesh)
    mesh.initial_chamfer = m0["chamfer_distance"]
    mesh.initial_hausdorff = m0["hausdorff_distance"]
    mesh.history.append(
        {
            "step": 0,
            "op": f"SEED:{seed_key.upper()}",
            "verts": len(mesh.vertices),
            "faces": len(mesh.faces),
            "layers": mesh.max_layer() + 1,
            "chamfer": m0["chamfer_distance"],
            "hausdorff": m0["hausdorff_distance"],
        }
    )
    return mesh


# ---------------------------------------------------------------------------
# Six Iterative Topological Operators
# ---------------------------------------------------------------------------


def op_add_vertex(mesh: CADMesh) -> Dict[str, Any]:
    """ADD_VERTEX: +1 vertex inserted on highest curvature / target-error edge."""
    emap = mesh.edge_map()
    if not emap:
        return {"op": "ADD_VERTEX", "added_verts": 0, "note": "No edges"}

    bounds = mesh.bounds(layer_filter=0)
    best_edge: Optional[Tuple[int, int]] = None
    best_score = -1.0
    best_mid_target: Vec3 = (0.0, 0.0, 0.0)

    for (u, v), fids in emap.items():
        pu = mesh.vertices[u]["pos"]
        pv = mesh.vertices[v]["pos"]
        elen = v_dist(pu, pv)
        if elen < 0.04:
            continue
        mid = v_lerp(pu, pv, 0.5)
        proj = project_vertex_to_target(mid, bounds, mesh.target_name)
        target_err = v_dist(mid, proj)
        # Dihedral curvature boost if edge separates two angled faces
        curv_boost = 0.25
        if len(fids) == 2:
            n0 = mesh.face_normal(mesh.faces[fids[0]])
            n1 = mesh.face_normal(mesh.faces[fids[1]])
            curv_boost = 1.0 - clamp(v_dot(n0, n1), -1.0, 1.0)
        score = elen * (0.45 + 1.45 * target_err + 0.65 * curv_boost)
        if score > best_score:
            best_score = score
            best_edge = (u, v)
            best_mid_target = proj

    if best_edge is None:
        return {"op": "ADD_VERTEX", "added_verts": 0, "note": "Edges below threshold"}

    u, v = best_edge
    pu = mesh.vertices[u]["pos"]
    pv = mesh.vertices[v]["pos"]
    mid = v_lerp(pu, pv, 0.5)
    # Bias newly inserted vertex subtly toward target envelope if snap_to_real active
    pull = 0.42 * float(mesh.snap_state.get("snap_strength", 0.6)) if mesh.snap_state.get("snap_to_real", True) else 0.08
    new_pos = v_lerp(mid, best_mid_target, pull)
    new_vid = len(mesh.vertices)
    layer = max(int(mesh.vertices[u].get("layer", 0)), int(mesh.vertices[v].get("layer", 0)))
    mesh.vertices.append({"pos": list(new_pos), "layer": layer, "tag": "inserted"})

    # Split every incident face cleanly; triangulate/quad-split any face exceeding 4 sides
    updated_faces: List[Dict[str, Any]] = []
    for f in mesh.faces:
        vs = f["verts"]
        m = len(vs)
        inserted_in_face = False
        new_ring: List[int] = []
        for i in range(m):
            a = vs[i]
            b = vs[(i + 1) % m]
            new_ring.append(a)
            if (a == u and b == v) or (a == v and b == u):
                new_ring.append(new_vid)
                inserted_in_face = True
        if not inserted_in_face:
            updated_faces.append(f)
        elif len(new_ring) <= 4:
            nf = copy.deepcopy(f)
            nf["verts"] = new_ring
            updated_faces.append(nf)
        else:
            # Split 5-gon (or n-gon) from new_vid to opposite vertex into clean quad/tri
            idx = new_ring.index(new_vid)
            rot = new_ring[idx:] + new_ring[:idx]
            opp = len(rot) // 2
            f1 = copy.deepcopy(f)
            f1["verts"] = rot[: opp + 1]
            f2 = copy.deepcopy(f)
            f2["verts"] = [rot[0]] + rot[opp:]
            updated_faces.append(f1)
            updated_faces.append(f2)

    mesh.faces = updated_faces
    return {
        "op": "ADD_VERTEX",
        "added_verts": 1,
        "split_edge": [u, v],
        "edge_error_score": round(best_score, 4),
    }


def op_add_edge_loop(mesh: CADMesh, axis: Optional[str] = None) -> Dict[str, Any]:
    """ADD_EDGE_LOOP: Inserts a full topological rib ring slicing across the mesh."""
    bmin, bmax = mesh.bounds()
    spans = [bmax[0] - bmin[0], bmax[1] - bmin[1], bmax[2] - bmin[2]]

    if axis in ("x", "y", "z"):
        ax_idx = {"x": 0, "y": 1, "z": 2}[axis]
    else:
        # Cycle intelligently across elongation & cross-axes based on step count
        loop_count = sum(1 for h in mesh.history if "EDGE_LOOP" in str(h.get("op", "")))
        if mesh.target_name == "mythic_fox_silhouette":
            order = [0, 1, 0, 2]
        else:
            order = [1, 0, 1, 2]
        ax_idx = order[loop_count % len(order)]
        if spans[ax_idx] < 0.08:
            ax_idx = max(range(3), key=lambda k: spans[k])

    # Choose cut coordinate in the widest vertical/longitudinal gap between existing slices
    coords = sorted(set(round(v["pos"][ax_idx], 3) for v in mesh.vertices))
    if len(coords) >= 2:
        best_gap = -1.0
        cut_val = 0.5 * (bmin[ax_idx] + bmax[ax_idx])
        for i in range(len(coords) - 1):
            gap = coords[i + 1] - coords[i]
            if gap > best_gap:
                best_gap = gap
                cut_val = 0.5 * (coords[i] + coords[i + 1])
    else:
        cut_val = 0.5 * (bmin[ax_idx] + bmax[ax_idx])

    edge_new_vert: Dict[Tuple[int, int], int] = {}
    verts_before = len(mesh.vertices)

    def get_cut_vert(a: int, b: int) -> int:
        key = (a, b) if a < b else (b, a)
        if key in edge_new_vert:
            return edge_new_vert[key]
        pa = mesh.vertices[a]["pos"]
        pb = mesh.vertices[b]["pos"]
        denom = pb[ax_idx] - pa[ax_idx]
        t = 0.5 if abs(denom) < 1e-8 else clamp((cut_val - pa[ax_idx]) / denom, 0.12, 0.88)
        pos = list(v_lerp(pa, pb, t))
        layer = max(int(mesh.vertices[a].get("layer", 0)), int(mesh.vertices[b].get("layer", 0)))
        vid = len(mesh.vertices)
        mesh.vertices.append({"pos": pos, "layer": layer, "tag": "loop"})
        edge_new_vert[key] = vid
        return vid

    new_faces: List[Dict[str, Any]] = []
    eps = 1e-5
    split_faces = 0

    for f in mesh.faces:
        vs = f["verts"]
        sides = [mesh.vertices[vid]["pos"][ax_idx] - cut_val for vid in vs]
        has_pos = any(s > eps for s in sides)
        has_neg = any(s < -eps for s in sides)
        if not (has_pos and has_neg):
            new_faces.append(f)
            continue

        pos_ring: List[int] = []
        neg_ring: List[int] = []
        m = len(vs)
        for i in range(m):
            a = vs[i]
            b = vs[(i + 1) % m]
            sa = sides[i]
            sb = sides[(i + 1) % m]
            if sa >= -eps:
                pos_ring.append(a)
            if sa <= eps:
                neg_ring.append(a)
            if (sa > eps and sb < -eps) or (sa < -eps and sb > eps):
                cv = get_cut_vert(a, b)
                pos_ring.append(cv)
                neg_ring.append(cv)

        def dedup_ring(ring: List[int]) -> List[int]:
            out: List[int] = []
            for x in ring:
                if not out or out[-1] != x:
                    out.append(x)
            if len(out) > 1 and out[0] == out[-1]:
                out.pop()
            return out

        pr = dedup_ring(pos_ring)
        nr = dedup_ring(neg_ring)
        if len(pr) >= 3 and len(nr) >= 3:
            f1 = copy.deepcopy(f)
            f1["verts"] = pr
            f2 = copy.deepcopy(f)
            f2["verts"] = nr
            if f2["role"] == "hull":
                f2["role"] = "rib" if split_faces % 3 == 0 else "hull"
            new_faces.append(f1)
            new_faces.append(f2)
            split_faces += 1
        else:
            new_faces.append(f)

    mesh.faces = new_faces
    axis_name = ("X", "Y", "Z")[ax_idx]
    return {
        "op": "ADD_EDGE_LOOP",
        "axis": axis_name,
        "cut_coord": round(cut_val, 4),
        "added_verts": len(mesh.vertices) - verts_before,
        "split_faces": split_faces,
    }


def op_extrude_inset(mesh: CADMesh, recess_depth: float = 0.18, inset_ratio: float = 0.27) -> Dict[str, Any]:
    """EXTRUDE_SURFACE / INSET_APERTURE: Extrudes 2D sheets into 3D or carves AP-R08 >= 0.15m physical recess."""
    recess_depth = max(0.16, float(recess_depth))
    bmin, bmax = mesh.bounds()
    z_span = bmax[2] - bmin[2]
    verts_before = len(mesh.vertices)

    # Case A: Flat 2D primitive (Square / Triangle) -> Extrude into genuine 3D volume first!
    if z_span < 0.05 and len(mesh.faces) <= 4:
        thickness = 0.42
        orig_n = len(mesh.vertices)
        for i in range(orig_n):
            p = mesh.vertices[i]["pos"]
            p[2] = thickness * 0.5
        for i in range(orig_n):
            p = mesh.vertices[i]["pos"]
            mesh.vertices.append({"pos": [p[0], p[1], -thickness * 0.5], "layer": 0, "tag": "extrude"})

        orig_faces = copy.deepcopy(mesh.faces)
        new_faces = list(orig_faces)
        # Back faces (reversed winding)
        for f in orig_faces:
            bf = copy.deepcopy(f)
            bf["verts"] = [vid + orig_n for vid in reversed(f["verts"])]
            new_faces.append(bf)
        # Perimeter side walls
        emap = mesh.edge_map()
        for (u, v), fids in emap.items():
            if len(fids) == 1:
                # Preserve outward winding from original face
                f0 = orig_faces[fids[0]]["verts"]
                m = len(f0)
                directed = (u, v)
                for i in range(m):
                    if f0[i] == u and f0[(i + 1) % m] == v:
                        directed = (u, v)
                        break
                    if f0[i] == v and f0[(i + 1) % m] == u:
                        directed = (v, u)
                        break
                a, b = directed
                new_faces.append(
                    {
                        "verts": [a, a + orig_n, b + orig_n, b],
                        "layer": 0,
                        "role": "hull",
                        "material_slot": "primary_body",
                        "recess_depth": 0.0,
                    }
                )
        mesh.faces = new_faces
        return {
            "op": "EXTRUDE_INSET",
            "mode": "extrude_2d_to_3d",
            "extrude_thickness_m": thickness,
            "added_verts": len(mesh.vertices) - verts_before,
        }

    # Case B: 3D mesh -> Select 1-2 highest-salience hull faces and carve physical AP-R08 inset aperture!
    candidates: List[Tuple[float, int]] = []
    for fi, f in enumerate(mesh.faces):
        if f.get("role") not in ("hull", "rib") or len(f["verts"]) < 3:
            continue
        area = mesh.face_area(f)
        if area < 0.04:
            continue
        n = mesh.face_normal(f)
        # Prefer forward/top/visible aperture faces
        salience = area * (1.0 + 0.45 * max(0.0, n[2]) + 0.25 * max(0.0, n[1]))
        candidates.append((salience, fi))

    if not candidates:
        return {"op": "EXTRUDE_INSET", "mode": "noop", "added_verts": 0}

    candidates.sort(reverse=True)
    chosen_indices = [idx for _, idx in candidates[: min(2, len(candidates))]]
    chosen_set = set(chosen_indices)
    new_faces: List[Dict[str, Any]] = []
    carved = 0

    for fi, f in enumerate(mesh.faces):
        if fi not in chosen_set:
            new_faces.append(f)
            continue

        vs = f["verts"]
        m = len(vs)
        center = mesh.face_centroid(f)
        normal = mesh.face_normal(f)
        flayer = int(f.get("layer", 0))

        # Outer inset lip ring (flush with face) + Inner recessed cavity ring (pushed inward >= 0.16m)
        lip_ids: List[int] = []
        inner_ids: List[int] = []
        for vid in vs:
            p = mesh.vertices[vid]["pos"]
            lip_p = v_lerp(p, center, inset_ratio)
            inner_p = v_sub(v_lerp(p, center, min(0.45, inset_ratio + 0.07)), v_mul(normal, recess_depth))
            lid = len(mesh.vertices)
            mesh.vertices.append({"pos": list(lip_p), "layer": flayer, "tag": "inset_lip"})
            iid = len(mesh.vertices)
            mesh.vertices.append({"pos": list(inner_p), "layer": flayer, "tag": "inset"})
            lip_ids.append(lid)
            inner_ids.append(iid)

        for i in range(m):
            inext = (i + 1) % m
            # Outer frame bevel quad
            new_faces.append(
                {
                    "verts": [vs[i], vs[inext], lip_ids[inext], lip_ids[i]],
                    "layer": flayer,
                    "role": "hull",
                    "material_slot": f.get("material_slot", "primary_body"),
                    "recess_depth": 0.0,
                }
            )
            # Physical reveal wall quad (AP-R08 >= 0.15m depth!)
            new_faces.append(
                {
                    "verts": [lip_ids[i], lip_ids[inext], inner_ids[inext], inner_ids[i]],
                    "layer": flayer,
                    "role": "aperture_wall",
                    "material_slot": "chamfer_trim",
                    "recess_depth": recess_depth,
                }
            )
        # Recessed interior room / cockpit panel
        new_faces.append(
            {
                "verts": inner_ids,
                "layer": flayer,
                "role": "aperture_recess",
                "material_slot": "recess_interior",
                "recess_depth": recess_depth,
            }
        )
        carved += 1

    mesh.faces = new_faces
    return {
        "op": "EXTRUDE_INSET",
        "mode": "inset_aperture_recess",
        "carved_apertures": carved,
        "recess_depth_m": round(recess_depth, 3),
        "ap_r08_compliant": recess_depth >= 0.15,
        "added_verts": len(mesh.vertices) - verts_before,
    }


def op_bevel_chamfer(mesh: CADMesh, width: float = 0.16) -> Dict[str, Any]:
    """BEVEL_CHAMFER: Genuine mitered CAD edge chamfers & mechanical corner fillets."""
    width = clamp(float(width), 0.06, 0.30)
    verts_before = len(mesh.vertices)

    # Guard against runaway geometry explosion on dense meshes:
    # Full manifold chamfer when <= 48 faces, otherwise selective sharp-face chamfer
    if len(mesh.faces) > 48:
        # Selective sharp-edge corner inset + bevel lift on top-24 largest/sharpest hull faces
        scored = []
        for fi, f in enumerate(mesh.faces):
            if len(f["verts"]) >= 3 and f.get("role") in ("hull", "rib", "shell"):
                scored.append((mesh.face_area(f), fi))
        scored.sort(reverse=True)
        chosen = set(fi for _, fi in scored[:20])
        new_faces: List[Dict[str, Any]] = []
        for fi, f in enumerate(mesh.faces):
            if fi not in chosen:
                new_faces.append(f)
                continue
            vs = f["verts"]
            m = len(vs)
            c = mesh.face_centroid(f)
            n = mesh.face_normal(f)
            flayer = int(f.get("layer", 0))
            inset_ids = []
            for vid in vs:
                p = mesh.vertices[vid]["pos"]
                bp = v_add(v_lerp(p, c, width), v_mul(n, 0.025))
                nid = len(mesh.vertices)
                mesh.vertices.append({"pos": list(bp), "layer": flayer, "tag": "bevel"})
                inset_ids.append(nid)
            for i in range(m):
                inext = (i + 1) % m
                new_faces.append(
                    {
                        "verts": [vs[i], vs[inext], inset_ids[inext], inset_ids[i]],
                        "layer": flayer,
                        "role": "bevel",
                        "material_slot": "chamfer_trim",
                        "recess_depth": f.get("recess_depth", 0.0),
                    }
                )
            nf = copy.deepcopy(f)
            nf["verts"] = inset_ids
            new_faces.append(nf)
        mesh.faces = new_faces
        return {
            "op": "BEVEL_CHAMFER",
            "mode": "selective_mechanical_chamfer",
            "chamfered_faces": len(chosen),
            "added_verts": len(mesh.vertices) - verts_before,
        }

    # Full manifold CAD edge + corner miter bevel!
    new_verts: List[Dict[str, Any]] = []
    face_corner_map: Dict[Tuple[int, int], int] = {}
    vert_incident_faces: Dict[int, List[int]] = {}
    new_faces: List[Dict[str, Any]] = []

    for fi, f in enumerate(mesh.faces):
        vs = f["verts"]
        m = len(vs)
        c = mesh.face_centroid(f)
        flayer = int(f.get("layer", 0))
        shrunk_ring: List[int] = []
        for i, vid in enumerate(vs):
            p = mesh.vertices[vid]["pos"]
            p_prev = mesh.vertices[vs[(i - 1) % m]]["pos"]
            p_next = mesh.vertices[vs[(i + 1) % m]]["pos"]
            # Move inward along both incident face edges for crisp CAD chamfer
            d_prev = v_sub(p_prev, p)
            d_next = v_sub(p_next, p)
            bp = v_add(p, v_add(v_mul(d_prev, width), v_mul(d_next, width)))
            bp = v_lerp(bp, c, 0.08)
            nid = len(new_verts)
            new_verts.append({"pos": list(bp), "layer": flayer, "tag": "bevel"})
            face_corner_map[(fi, vid)] = nid
            vert_incident_faces.setdefault(vid, []).append(fi)
            shrunk_ring.append(nid)
        nf = copy.deepcopy(f)
        nf["verts"] = shrunk_ring
        new_faces.append(nf)

    # Stitch bevel edge strips across shared manifold edges
    emap = mesh.edge_map()
    bevel_strips = 0
    for (u, v), fids in emap.items():
        if len(fids) != 2:
            continue
        f0, f1 = fids[0], fids[1]
        # Check orientation of (u, v) in f0
        vs0 = mesh.faces[f0]["verts"]
        m0 = len(vs0)
        u_then_v = any(vs0[i] == u and vs0[(i + 1) % m0] == v for i in range(m0))
        a0, b0 = (u, v) if u_then_v else (v, u)
        c_f0_a = face_corner_map[(f0, a0)]
        c_f0_b = face_corner_map[(f0, b0)]
        c_f1_b = face_corner_map[(f1, b0)]
        c_f1_a = face_corner_map[(f1, a0)]
        layer = max(int(mesh.faces[f0].get("layer", 0)), int(mesh.faces[f1].get("layer", 0)))
        new_faces.append(
            {
                "verts": [c_f0_b, c_f0_a, c_f1_a, c_f1_b],
                "layer": layer,
                "role": "bevel",
                "material_slot": "chamfer_trim",
                "recess_depth": 0.0,
            }
        )
        bevel_strips += 1

    # Close corner miter polygons around each original vertex (angularly sorted around vertex normal)
    vnorms = mesh.vertex_normals()
    corner_caps = 0
    for vid, fids in vert_incident_faces.items():
        if len(fids) < 3:
            continue
        corner_ids = [face_corner_map[(fi, vid)] for fi in fids]
        center = mesh.vertices[vid]["pos"]
        vn = vnorms[vid]
        # Build tangent frame orthogonal to vn
        ref = (1.0, 0.0, 0.0) if abs(vn[0]) < 0.85 else (0.0, 1.0, 0.0)
        tx = v_norm(v_cross(vn, ref))
        ty = v_cross(vn, tx)

        def ang_key(cid: int) -> float:
            d = v_sub(new_verts[cid]["pos"], center)
            return math.atan2(v_dot(d, ty), v_dot(d, tx))

        corner_ids.sort(key=ang_key)
        layer = int(mesh.vertices[vid].get("layer", 0))
        new_faces.append(
            {
                "verts": corner_ids,
                "layer": layer,
                "role": "bevel",
                "material_slot": "chamfer_trim",
                "recess_depth": 0.0,
            }
        )
        corner_caps += 1

    mesh.vertices = new_verts
    mesh.faces = new_faces
    return {
        "op": "BEVEL_CHAMFER",
        "mode": "full_manifold_miter",
        "bevel_strips": bevel_strips,
        "corner_caps": corner_caps,
        "added_verts": len(mesh.vertices) - verts_before,
    }


def op_layer_shell(mesh: CADMesh, offset: float = 0.095) -> Dict[str, Any]:
    """LAYER_SHELL_OFFSET: Adds a concentric outer armor / canopy shell layer."""
    offset = clamp(float(offset), 0.04, 0.25)
    new_layer = mesh.max_layer() + 1
    vnorms = mesh.vertex_normals()
    verts_before = len(mesh.vertices)

    # Select exterior faces from the highest existing layer (or top/front armor subset on dense meshes)
    top_layer = mesh.max_layer()
    src_faces = [
        f
        for f in mesh.faces
        if int(f.get("layer", 0)) == top_layer and f.get("role") not in ("aperture_recess", "aperture_wall")
    ]
    if not src_faces:
        src_faces = [f for f in mesh.faces if f.get("role") != "aperture_recess"]

    # If mesh already has many faces, craft a distinct dorsal/frontal armor canopy shell
    if len(src_faces) > 28:
        scored = []
        for fi, f in enumerate(src_faces):
            n = mesh.face_normal(f)
            c = mesh.face_centroid(f)
            # Dorsal + forward + upper silhouette bias for iconic armor/canopy plates
            sal = 0.6 * max(0.0, n[2]) + 0.55 * max(0.0, n[1]) + 0.35 * abs(c[0])
            scored.append((sal, fi))
        scored.sort(reverse=True)
        src_faces = [src_faces[fi] for _, fi in scored[:22]]

    old_to_new: Dict[int, int] = {}
    slot = "canopy_glass" if new_layer >= 2 else "outer_shell"
    role = "canopy" if new_layer >= 2 else "shell"

    for f in src_faces:
        for vid in f["verts"]:
            if vid not in old_to_new:
                p = mesh.vertices[vid]["pos"]
                n = vnorms[vid]
                # Slight tapered concentric shell expansion
                sp = v_add(p, v_mul(n, offset))
                nid = len(mesh.vertices)
                mesh.vertices.append({"pos": list(sp), "layer": new_layer, "tag": "shell"})
                old_to_new[vid] = nid

    shell_faces_added = 0
    for f in src_faces:
        mesh.faces.append(
            {
                "verts": [old_to_new[vid] for vid in f["verts"]],
                "layer": new_layer,
                "role": role,
                "material_slot": slot,
                "recess_depth": 0.0,
            }
        )
        shell_faces_added += 1

    return {
        "op": "LAYER_SHELL",
        "new_layer": new_layer,
        "offset_m": round(offset, 4),
        "material_slot": slot,
        "shell_faces_added": shell_faces_added,
        "added_verts": len(mesh.vertices) - verts_before,
    }


def op_subdivide_curvature(mesh: CADMesh) -> Dict[str, Any]:
    """SUBDIVIDE_CURVATURE: Adaptive Catmull-Clark / Chaikin curvature subdivision."""
    verts_before = len(mesh.vertices)
    faces_before = len(mesh.faces)

    # Adaptive cap: if already very dense (> 160 faces), subdivide only the top-40 largest/highest-error faces
    if len(mesh.faces) > 160:
        bounds = mesh.bounds(layer_filter=0)
        scored = []
        for fi, f in enumerate(mesh.faces):
            c = mesh.face_centroid(f)
            err = v_dist(c, project_vertex_to_target(c, bounds, mesh.target_name))
            scored.append((mesh.face_area(f) * (0.4 + err), fi))
        scored.sort(reverse=True)
        chosen = set(fi for _, fi in scored[:36])
        edge_mid: Dict[Tuple[int, int], int] = {}
        new_faces: List[Dict[str, Any]] = []
        for fi, f in enumerate(mesh.faces):
            if fi not in chosen:
                new_faces.append(f)
                continue
            vs = f["verts"]
            m = len(vs)
            c = mesh.face_centroid(f)
            flayer = int(f.get("layer", 0))
            cid = len(mesh.vertices)
            mesh.vertices.append({"pos": list(c), "layer": flayer, "tag": "subdiv"})
            mids = []
            for i in range(m):
                a, b = vs[i], vs[(i + 1) % m]
                key = (a, b) if a < b else (b, a)
                if key not in edge_mid:
                    mp = v_lerp(mesh.vertices[a]["pos"], mesh.vertices[b]["pos"], 0.5)
                    mid_id = len(mesh.vertices)
                    mesh.vertices.append({"pos": list(mp), "layer": flayer, "tag": "subdiv"})
                    edge_mid[key] = mid_id
                mids.append(edge_mid[key])
            for i in range(m):
                nf = copy.deepcopy(f)
                nf["verts"] = [vs[i], mids[i], cid, mids[(i - 1) % m]]
                new_faces.append(nf)
        mesh.faces = new_faces
        return {
            "op": "SUBDIVIDE_CURVATURE",
            "mode": "adaptive_high_error_subdiv",
            "added_verts": len(mesh.vertices) - verts_before,
            "added_faces": len(mesh.faces) - faces_before,
        }

    # Classic Catmull-Clark curvature-preserving subdivision!
    emap = mesh.edge_map()
    n_orig = len(mesh.vertices)
    face_pts: List[Vec3] = [mesh.face_centroid(f) for f in mesh.faces]

    # Map original vertex -> incident faces and incident edges
    v_faces: List[List[int]] = [[] for _ in range(n_orig)]
    v_edges: List[List[Tuple[int, int]]] = [[] for _ in range(n_orig)]
    for fi, f in enumerate(mesh.faces):
        for vid in f["verts"]:
            v_faces[vid].append(fi)
    for e in emap:
        v_edges[e[0]].append(e)
        v_edges[e[1]].append(e)

    # Edge points
    edge_pt_map: Dict[Tuple[int, int], Vec3] = {}
    for (u, v), fids in emap.items():
        pu = mesh.vertices[u]["pos"]
        pv = mesh.vertices[v]["pos"]
        if len(fids) == 2:
            ep = v_mul(v_add(v_add(pu, pv), v_add(face_pts[fids[0]], face_pts[fids[1]])), 0.25)
        else:
            ep = v_lerp(pu, pv, 0.5)
        edge_pt_map[(u, v)] = ep

    # Updated original vertex positions (Catmull-Clark smooth formula, crease-safe for apertures)
    new_verts: List[Dict[str, Any]] = []
    for vid, v in enumerate(mesh.vertices):
        p = v["pos"]
        inc_f = v_faces[vid]
        inc_e = v_edges[vid]
        boundary_edges = [e for e in inc_e if len(emap[e]) == 1]

        if v.get("tag") in ("inset", "inset_lip"):
            # Preserve crisp AP-R08 physical aperture recess corners
            new_p = tuple(p)
        elif boundary_edges and len(boundary_edges) == 2:
            # Chaikin boundary curve rule: 3/4 P + 1/8 N1 + 1/8 N2
            neighbors = [e[1] if e[0] == vid else e[0] for e in boundary_edges]
            p1 = mesh.vertices[neighbors[0]]["pos"]
            p2 = mesh.vertices[neighbors[1]]["pos"]
            new_p = v_add(v_mul(p, 0.75), v_mul(v_add(p1, p2), 0.125))
        elif len(inc_f) >= 3 and len(inc_e) == len(inc_f):
            n = float(len(inc_f))
            avg_f = (0.0, 0.0, 0.0)
            for fi in inc_f:
                avg_f = v_add(avg_f, face_pts[fi])
            avg_f = v_mul(avg_f, 1.0 / n)

            avg_r = (0.0, 0.0, 0.0)
            for u, w in inc_e:
                avg_r = v_add(avg_r, v_lerp(mesh.vertices[u]["pos"], mesh.vertices[w]["pos"], 0.5))
            avg_r = v_mul(avg_r, 1.0 / n)

            new_p = v_mul(v_add(v_add(avg_f, v_mul(avg_r, 2.0)), v_mul(p, n - 3.0)), 1.0 / n)
        else:
            new_p = tuple(p)

        new_verts.append({"pos": list(new_p), "layer": int(v.get("layer", 0)), "tag": v.get("tag", "seed")})

    # Append face point vertices
    face_pt_ids: List[int] = []
    for fi, fp in enumerate(face_pts):
        fid = len(new_verts)
        new_verts.append(
            {
                "pos": list(fp),
                "layer": int(mesh.faces[fi].get("layer", 0)),
                "tag": "subdiv",
            }
        )
        face_pt_ids.append(fid)

    # Append edge point vertices
    edge_pt_ids: Dict[Tuple[int, int], int] = {}
    for (u, v), ep in edge_pt_map.items():
        eid = len(new_verts)
        layer = max(int(mesh.vertices[u].get("layer", 0)), int(mesh.vertices[v].get("layer", 0)))
        new_verts.append({"pos": list(ep), "layer": layer, "tag": "subdiv"})
        edge_pt_ids[(u, v)] = eid

    # Build quad child faces
    new_faces: List[Dict[str, Any]] = []
    for fi, f in enumerate(mesh.faces):
        vs = f["verts"]
        m = len(vs)
        fp_id = face_pt_ids[fi]
        for i in range(m):
            v_curr = vs[i]
            v_next = vs[(i + 1) % m]
            v_prev = vs[(i - 1) % m]
            e_next = edge_pt_ids[(v_curr, v_next) if v_curr < v_next else (v_next, v_curr)]
            e_prev = edge_pt_ids[(v_prev, v_curr) if v_prev < v_curr else (v_curr, v_prev)]
            nf = copy.deepcopy(f)
            nf["verts"] = [v_curr, e_next, fp_id, e_prev]
            new_faces.append(nf)

    mesh.vertices = new_verts
    mesh.faces = new_faces
    return {
        "op": "SUBDIVIDE_CURVATURE",
        "mode": "catmull_clark",
        "added_verts": len(mesh.vertices) - verts_before,
        "added_faces": len(mesh.faces) - faces_before,
    }


# ---------------------------------------------------------------------------
# Four Live CAD & Isometric Smart-Snapping Operators
# ---------------------------------------------------------------------------


def apply_snap_to_real(mesh: CADMesh, strength: float = 0.65) -> Dict[str, Any]:
    """SNAP_TO_REAL: Smoothly morphs vertices toward the active real target envelope."""
    strength = clamp(float(strength), 0.0, 1.0)
    if strength <= 1e-4:
        return {"snap": "SNAP_TO_REAL", "applied": False}

    bounds = mesh.bounds(layer_filter=0)
    vnorms = mesh.vertex_normals()

    # Build adjacency for gentle tangential relaxation so quads stay crisp
    adj: List[List[int]] = [[] for _ in mesh.vertices]
    for (u, v) in mesh.edge_map():
        adj[u].append(v)
        adj[v].append(u)

    new_positions: List[Vec3] = []
    total_disp = 0.0

    for i, v in enumerate(mesh.vertices):
        p = v["pos"]
        proj = project_vertex_to_target(p, bounds, mesh.target_name)
        layer = int(v.get("layer", 0))
        tag = str(v.get("tag", ""))

        # Preserve outer shell clearance and AP-R08 inward aperture recess!
        if layer > 0:
            proj = v_add(proj, v_mul(vnorms[i], 0.085 * layer))
        elif tag == "inset":
            proj = v_sub(proj, v_mul(vnorms[i], 0.175))

        blended = v_lerp(p, proj, strength)
        # Gentle tangential smoothing (10%) on dense meshes to prevent spikes
        if len(mesh.vertices) >= 24 and adj[i] and tag not in ("inset", "inset_lip"):
            nb_avg = (0.0, 0.0, 0.0)
            for nb in adj[i]:
                nb_avg = v_add(nb_avg, mesh.vertices[nb]["pos"])
            nb_avg = v_mul(nb_avg, 1.0 / len(adj[i]))
            blended = v_lerp(blended, nb_avg, 0.06 * strength)

        total_disp += v_dist(p, blended)
        new_positions.append(blended)

    for i, pos in enumerate(new_positions):
        mesh.vertices[i]["pos"] = list(pos)

    return {
        "snap": "SNAP_TO_REAL",
        "applied": True,
        "strength": round(strength, 3),
        "mean_displacement": round(total_disp / max(1, len(mesh.vertices)), 4),
    }


def apply_snap_to_curve(mesh: CADMesh, strength: float = 0.65) -> Dict[str, Any]:
    """SNAP_TO_CURVE: Fits smooth G1/G2 Catmull-Rom / Cubic Bezier splines onto polygon chains."""
    strength = clamp(float(strength), 0.0, 1.0)
    if strength <= 1e-4:
        mesh.bezier_guides = []
        return {"snap": "SNAP_TO_CURVE", "applied": False}

    # Build neighbor table per layer and smooth each vertex along its principal chord (G2 spline fairing)
    adj: List[List[int]] = [[] for _ in mesh.vertices]
    for (u, v) in mesh.edge_map():
        if mesh.vertices[u].get("layer", 0) == mesh.vertices[v].get("layer", 0):
            adj[u].append(v)
            adj[v].append(u)

    # Taubin-like two-pass G2 spline fairing (smooths jagged kinks without shrinking volume!)
    lam = 0.42 * strength
    mu = -0.34 * strength
    coords = [tuple(v["pos"]) for v in mesh.vertices]

    for weight in (lam, mu):
        next_coords: List[Vec3] = []
        for i, p in enumerate(coords):
            nbs = adj[i]
            if len(nbs) < 2 or mesh.vertices[i].get("tag") in ("inset", "inset_lip"):
                next_coords.append(p)
                continue
            avg = (0.0, 0.0, 0.0)
            for nb in nbs:
                avg = v_add(avg, coords[nb])
            avg = v_mul(avg, 1.0 / len(nbs))
            next_coords.append(v_add(p, v_mul(v_sub(avg, p), weight)))
        coords = next_coords

    for i, p in enumerate(coords):
        mesh.vertices[i]["pos"] = list(p)

    # Extract explicit Cubic Bezier spline guide segments along ordered contour/rib loops for CAD HUD
    guides: List[List[Vec3]] = []
    # Slice horizontal/longitudinal rings for crisp spline visualization
    layer0 = [i for i, v in enumerate(mesh.vertices) if int(v.get("layer", 0)) == 0]
    if len(layer0) >= 4:
        # Sort top/mid silhouette vertices by azimuth to form closed G2 Cubic Bezier chain
        bmin, bmax = mesh.bounds(layer_filter=0)
        ymid = 0.5 * (bmin[1] + bmax[1])
        band_tol = max(0.25, 0.30 * (bmax[1] - bmin[1]))
        ring = [i for i in layer0 if abs(mesh.vertices[i]["pos"][1] - ymid) <= band_tol]
        if len(ring) < 4:
            ring = layer0[: min(16, len(layer0))]
        ring.sort(key=lambda idx: math.atan2(mesh.vertices[idx]["pos"][2], mesh.vertices[idx]["pos"][0]))
        pts = [tuple(mesh.vertices[idx]["pos"]) for idx in ring[:16]]
        m = len(pts)
        for k in range(m):
            p0 = pts[(k - 1) % m]
            p1 = pts[k]
            p2 = pts[(k + 1) % m]
            p3 = pts[(k + 2) % m]
            # Convert Catmull-Rom segment (p0,p1,p2,p3) to exact Cubic Bezier (p1, c1, c2, p2)
            c1 = v_add(p1, v_mul(v_sub(p2, p0), 1.0 / 6.0))
            c2 = v_sub(p2, v_mul(v_sub(p3, p1), 1.0 / 6.0))
            guides.append([p1, c1, c2, p2])
    mesh.bezier_guides = guides

    return {
        "snap": "SNAP_TO_CURVE",
        "applied": True,
        "strength": round(strength, 3),
        "bezier_segments": len(guides),
    }


def project_iso_2d(p: Sequence[float], mode: str = "iso30") -> Tuple[float, float]:
    """True 30-degree Isometric or 2:1 Dimetric projection."""
    if mode == "dimetric":
        # 2:1 pixel dimetric (~26.565 deg)
        c = 0.89442719
        s = 0.44721360
    else:
        # True 30-degree Isometric
        c = 0.86602540378  # cos(30 deg)
        s = 0.5            # sin(30 deg)
    sx = (p[0] - p[2]) * c
    sy = p[1] + (p[0] + p[2]) * s * 0.5
    return (sx, sy)


def apply_snap_to_iso(mesh: CADMesh, strength: float = 0.65, iso_mode: str = "iso30") -> Dict[str, Any]:
    """SNAP_TO_ISO: Snaps edge vectors onto canonical 30-deg Isometric / 2:1 Dimetric CAD axes."""
    strength = clamp(float(strength), 0.0, 1.0)
    if strength <= 1e-4:
        return {"snap": "SNAP_TO_ISO", "applied": False}

    # Canonical 3D world unit directions whose isometric projections align to 0, 30, 90, 150, 210, 270, 330 deg
    canonical_axes: List[Vec3] = [
        (1.0, 0.0, 0.0),
        (0.0, 1.0, 0.0),
        (0.0, 0.0, 1.0),
        (0.70710678, 0.0, 0.70710678),
        (0.70710678, 0.0, -0.70710678),
        (0.70710678, 0.70710678, 0.0),
        (0.70710678, -0.70710678, 0.0),
        (0.0, 0.70710678, 0.70710678),
        (0.0, 0.70710678, -0.70710678),
    ]

    emap = list(mesh.edge_map().keys())
    if not emap:
        return {"snap": "SNAP_TO_ISO", "applied": False}

    # 3 Gauss-Seidel relaxation passes aligning edge vectors cleanly to nearest canonical iso axis
    for _ in range(3):
        delta = [[0.0, 0.0, 0.0] for _ in mesh.vertices]
        counts = [0 for _ in mesh.vertices]
        for u, v in emap:
            pu = mesh.vertices[u]["pos"]
            pv = mesh.vertices[v]["pos"]
            vec = v_sub(pv, pu)
            elen = v_len(vec)
            if elen < 1e-5:
                continue
            uv = v_mul(vec, 1.0 / elen)
            best_axis = canonical_axes[0]
            best_dot = -2.0
            best_sign = 1.0
            for ax in canonical_axes:
                d = v_dot(uv, ax)
                if abs(d) > best_dot:
                    best_dot = abs(d)
                    best_axis = ax
                    best_sign = 1.0 if d >= 0.0 else -1.0
            target_vec = v_mul(best_axis, best_sign * elen)
            mid = v_lerp(pu, pv, 0.5)
            tgt_u = v_sub(mid, v_mul(target_vec, 0.5))
            tgt_v = v_add(mid, v_mul(target_vec, 0.5))
            for k in range(3):
                delta[u][k] += tgt_u[k] - pu[k]
                delta[v][k] += tgt_v[k] - pv[k]
            counts[u] += 1
            counts[v] += 1

        step_w = 0.42 * strength
        for i, v in enumerate(mesh.vertices):
            if counts[i] > 0:
                for k in range(3):
                    v["pos"][k] += (delta[i][k] / counts[i]) * step_w

    return {
        "snap": "SNAP_TO_ISO",
        "applied": True,
        "iso_mode": iso_mode,
        "strength": round(strength, 3),
    }


def apply_snap_to_symmetry(
    mesh: CADMesh,
    strength: float = 0.85,
    asymmetry_break: float = 0.06,
) -> Dict[str, Any]:
    """SNAP_TO_SYMMETRY: Bilateral X-mirror symmetry lock + tunable 0-20% organic/battle-scar break."""
    strength = clamp(float(strength), 0.0, 1.0)
    asymmetry_break = clamp(float(asymmetry_break), 0.0, 0.20)
    if strength <= 1e-4:
        return {"snap": "SNAP_TO_SYMMETRY", "applied": False}

    # For fox (elongated along X), mirror across Z=0; for all other targets, mirror across X=0
    mirror_axis = 2 if mesh.target_name == "mythic_fox_silhouette" else 0
    n = len(mesh.vertices)
    new_pos = [list(v["pos"]) for v in mesh.vertices]

    # Pair each vertex with its closest mirrored counterpart on the same layer
    for i, vi in enumerate(mesh.vertices):
        p = vi["pos"]
        layer_i = int(vi.get("layer", 0))
        if abs(p[mirror_axis]) < 0.035:
            # Snap near-centerline spine vertices cleanly onto the symmetry plane
            new_pos[i][mirror_axis] = p[mirror_axis] * (1.0 - strength)
            continue
        mirrored = list(p)
        mirrored[mirror_axis] = -mirrored[mirror_axis]
        best_j = -1
        best_d = 1e9
        for j, vj in enumerate(mesh.vertices):
            if j == i or int(vj.get("layer", 0)) != layer_i:
                continue
            d = v_dist(mirrored, vj["pos"])
            if d < best_d:
                best_d = d
                best_j = j
        if best_j >= 0 and best_d < 0.65:
            pj = mesh.vertices[best_j]["pos"]
            ideal = [0.5 * (mirrored[k] + pj[k]) for k in range(3)]
            ideal[mirror_axis] = -ideal[mirror_axis]
            blended = v_lerp(p, ideal, strength)
            new_pos[i] = list(blended)

    # Apply tunable 0-20% organic / battle-scar asymmetry break on positive side
    if asymmetry_break > 0.001:
        for i, pos in enumerate(new_pos):
            if pos[mirror_axis] > 0.10:
                # Deterministic sculpted battle-scar / shoulder cant / tail sweep asymmetry
                wave = math.sin(pos[1] * 3.1 + pos[2] * 2.4 + 0.6)
                pos[1] += asymmetry_break * 0.24 * wave
                pos[mirror_axis] += asymmetry_break * 0.18 * (0.5 + 0.5 * math.cos(pos[1] * 2.3))

    for i, pos in enumerate(new_pos):
        mesh.vertices[i]["pos"] = pos

    return {
        "snap": "SNAP_TO_SYMMETRY",
        "applied": True,
        "mirror_axis": ("X", "Y", "Z")[mirror_axis],
        "strength": round(strength, 3),
        "asymmetry_break_pct": round(asymmetry_break * 100.0, 1),
    }


def apply_active_snaps(mesh: CADMesh) -> List[Dict[str, Any]]:
    """Run all currently enabled CAD snap operators in clean deterministic order."""
    s = mesh.snap_state
    strength = clamp(float(s.get("snap_strength", 0.65)), 0.0, 1.0)
    results: List[Dict[str, Any]] = []
    if s.get("snap_to_real"):
        results.append(apply_snap_to_real(mesh, strength=strength))
    if s.get("snap_to_curve"):
        results.append(apply_snap_to_curve(mesh, strength=strength))
    else:
        mesh.bezier_guides = []
    if s.get("snap_to_iso"):
        results.append(apply_snap_to_iso(mesh, strength=strength, iso_mode=str(s.get("iso_mode", "iso30"))))
    if s.get("snap_to_symmetry"):
        results.append(
            apply_snap_to_symmetry(
                mesh,
                strength=min(1.0, 0.35 + 0.65 * strength),
                asymmetry_break=float(s.get("asymmetry_break", 0.06)),
            )
        )
    return results


def apply_operator(mesh: CADMesh, op_name: str, auto_snap: bool = True) -> Dict[str, Any]:
    """Dispatch any of the 6 topological operators + active CAD snaps and log step."""
    key = op_name.upper().strip()
    if key == "ADD_VERTEX":
        op_res = op_add_vertex(mesh)
    elif key == "ADD_EDGE_LOOP":
        op_res = op_add_edge_loop(mesh)
    elif key in ("EXTRUDE_SURFACE", "INSET_APERTURE", "EXTRUDE_INSET"):
        op_res = op_extrude_inset(mesh)
    elif key in ("BEVEL_CHAMFER", "BEVEL"):
        op_res = op_bevel_chamfer(mesh)
    elif key in ("LAYER_SHELL", "LAYER_SHELL_OFFSET"):
        op_res = op_layer_shell(mesh)
    elif key in ("SUBDIVIDE_CURVATURE", "SUBDIVIDE"):
        op_res = op_subdivide_curvature(mesh)
    else:
        raise ValueError(f"Unknown topological operator: {op_name}")

    snap_res = apply_active_snaps(mesh) if auto_snap else []
    mesh.step += 1
    metrics = evaluate_convergence(mesh)
    mesh.history.append(
        {
            "step": mesh.step,
            "op": key,
            "verts": metrics["vertex_count"],
            "faces": metrics["face_count"],
            "layers": metrics["layer_count"],
            "chamfer": metrics["chamfer_distance"],
            "hausdorff": metrics["hausdorff_distance"],
            "error_reduction_pct": metrics["error_reduction_pct"],
        }
    )
    return {"op_result": op_res, "snap_results": snap_res, "metrics": metrics}


# ---------------------------------------------------------------------------
# Quantitative Convergence Metrics & Style-Aware QA Evaluator
# ---------------------------------------------------------------------------


def _sample_mesh_surface(mesh: CADMesh) -> List[Vec3]:
    """Sample core/hull vertices, face centroids, and edge midpoints for Chamfer/Hausdorff."""
    pts: List[Vec3] = []
    # Prioritize core layer (layer 0) so outer armor shells don't distort envelope accuracy
    core_verts = [v["pos"] for v in mesh.vertices if int(v.get("layer", 0)) == 0 and v.get("tag") != "inset"]
    if len(core_verts) < 3:
        core_verts = [v["pos"] for v in mesh.vertices]
    for p in core_verts:
        pts.append((p[0], p[1], p[2]))
    for f in mesh.faces:
        if int(f.get("layer", 0)) == 0 and f.get("role") != "aperture_recess":
            pts.append(mesh.face_centroid(f))
            vs = f["verts"]
            m = len(vs)
            for i in range(m):
                pts.append(v_lerp(mesh.vertices[vs[i]]["pos"], mesh.vertices[vs[(i + 1) % m]]["pos"], 0.5))
    # Cap sample density deterministically to keep computation blazing fast
    if len(pts) > 320:
        stride = len(pts) / 320.0
        pts = [pts[int(i * stride)] for i in range(320)]
    return pts


def evaluate_convergence(mesh: CADMesh) -> Dict[str, Any]:
    """Compute true symmetric Chamfer, Hausdorff, AP-R08 recess, iso alignment, and smoothness."""
    mesh_pts = _sample_mesh_surface(mesh)
    target_pts = get_target_cloud(mesh.target_name)

    # Directed Mesh -> Target nearest distances
    d_m2t: List[float] = []
    for p in mesh_pts:
        best = 1e9
        px, py, pz = p
        for qx, qy, qz in target_pts:
            dd = (px - qx) ** 2 + (py - qy) ** 2 + (pz - qz) ** 2
            if dd < best:
                best = dd
        d_m2t.append(math.sqrt(best))

    # Directed Target -> Mesh nearest distances
    d_t2m: List[float] = []
    for q in target_pts:
        best = 1e9
        qx, qy, qz = q
        for px, py, pz in mesh_pts:
            dd = (qx - px) ** 2 + (qy - py) ** 2 + (qz - pz) ** 2
            if dd < best:
                best = dd
        d_t2m.append(math.sqrt(best))

    chamfer = 0.5 * (sum(d_m2t) / max(1, len(d_m2t)) + sum(d_t2m) / max(1, len(d_t2m)))
    hausdorff = max(max(d_m2t, default=0.0), max(d_t2m, default=0.0))
    all_d = sorted(d_m2t + d_t2m)
    hausdorff_p95 = all_d[int(0.95 * (len(all_d) - 1))] if all_d else 0.0

    init_c = mesh.initial_chamfer if mesh.initial_chamfer and mesh.initial_chamfer > 1e-6 else chamfer
    init_h = mesh.initial_hausdorff if mesh.initial_hausdorff and mesh.initial_hausdorff > 1e-6 else hausdorff
    err_cut = ((init_c - chamfer) / max(1e-6, init_c)) * 100.0
    hausdorff_cut = ((init_h - hausdorff) / max(1e-6, init_h)) * 100.0

    # Iso-axis 30-deg alignment metric in screen space
    emap = mesh.edge_map()
    iso_angles = [0.0, 30.0, 90.0, 150.0, 180.0]
    iso_mode = str(mesh.snap_state.get("iso_mode", "iso30"))
    aligned = 0
    total_edges = len(emap)
    for u, v in emap:
        a = project_iso_2d(mesh.vertices[u]["pos"], iso_mode)
        b = project_iso_2d(mesh.vertices[v]["pos"], iso_mode)
        dx, dy = b[0] - a[0], b[1] - a[1]
        if dx * dx + dy * dy < 1e-8:
            aligned += 1
            continue
        ang = abs(math.degrees(math.atan2(dy, dx))) % 180.0
        if min(abs(ang - t) for t in iso_angles) <= 7.5:
            aligned += 1
    iso_alignment_pct = (100.0 * aligned / max(1, total_edges))

    # G2 Curve smoothness proxy (mean cosine between incident edge pairs around manifold vertices)
    vnorms = mesh.vertex_normals()
    smooth_acc = 0.0
    smooth_cnt = 0
    for (u, v), fids in emap.items():
        if len(fids) == 2:
            n0 = mesh.face_normal(mesh.faces[fids[0]])
            n1 = mesh.face_normal(mesh.faces[fids[1]])
            smooth_acc += 0.5 * (1.0 + clamp(v_dot(n0, n1), -1.0, 1.0))
            smooth_cnt += 1
    curve_smoothness = smooth_acc / max(1, smooth_cnt) if smooth_cnt else 0.5

    # Bilateral symmetry score
    mirror_axis = 2 if mesh.target_name == "mythic_fox_silhouette" else 0
    sym_errs = []
    for v in mesh.vertices:
        p = v["pos"]
        mir = list(p)
        mir[mirror_axis] = -mir[mirror_axis]
        best = min(v_dist(mir, o["pos"]) for o in mesh.vertices)
        sym_errs.append(best)
    mean_sym_err = sum(sym_errs) / max(1, len(sym_errs))
    bilateral_symmetry = clamp(1.0 - mean_sym_err * 1.4, 0.0, 1.0)

    # Physical recess depth (AP-R08 >= 0.15m check)
    max_recess = max((float(f.get("recess_depth", 0.0)) for f in mesh.faces), default=0.0)
    tri_count = sum(max(1, len(f["verts"]) - 2) for f in mesh.faces)
    bmin, bmax = mesh.bounds()

    return {
        "step": mesh.step,
        "vertex_count": len(mesh.vertices),
        "edge_count": total_edges,
        "face_count": len(mesh.faces),
        "triangle_count": tri_count,
        "layer_count": mesh.max_layer() + 1,
        "chamfer_distance": round(chamfer, 5),
        "hausdorff_distance": round(hausdorff, 5),
        "hausdorff_p95": round(hausdorff_p95, 5),
        "initial_chamfer": round(init_c, 5),
        "initial_hausdorff": round(init_h, 5),
        "error_reduction_pct": round(err_cut, 2),
        "hausdorff_reduction_pct": round(hausdorff_cut, 2),
        "max_recess_depth_m": round(max_recess, 3),
        "ap_r08_compliant": max_recess >= 0.15,
        "iso_alignment_pct": round(iso_alignment_pct, 1),
        "curve_smoothness_g2": round(curve_smoothness, 3),
        "bilateral_symmetry": round(bilateral_symmetry, 3),
        "dimensions_m": {
            "width_x": round(bmax[0] - bmin[0], 3),
            "height_y": round(bmax[1] - bmin[1], 3),
            "depth_z": round(bmax[2] - bmin[2], 3),
        },
        "vnorm_count": len(vnorms),
    }


def evaluate_style_qa(mesh: CADMesh, style_id: str, metrics: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Style-aware anti-collapse QA gate tailored to each of the 8 render allowances."""
    style = STYLE_MAP.get(style_id, STYLE_ALLOWANCES[0])
    m = metrics or evaluate_convergence(mesh)
    rules = style["qa_rules"]
    checks: List[Dict[str, Any]] = []
    score = 100.0

    # Check 1: Minimum geometric density for the selected style
    f_ok = m["face_count"] >= rules["min_faces"]
    checks.append(
        {
            "rule": "FACE_COMPLEXITY_FLOOR",
            "pass": f_ok,
            "actual": m["face_count"],
            "target": f">= {rules['min_faces']}",
        }
    )
    if not f_ok:
        score -= 18.0

    # Check 2: Physical recess AP-R08 allowance (style-dependent!)
    req_recess = float(rules["min_recess_depth_m"])
    r_ok = m["max_recess_depth_m"] >= req_recess
    checks.append(
        {
            "rule": "AP_R08_PHYSICAL_RECESS",
            "pass": r_ok,
            "actual": f"{m['max_recess_depth_m']:.2f}m",
            "target": f">= {req_recess:.2f}m",
        }
    )
    if not r_ok:
        score -= 16.0

    # Check 3: Structural layer stratification (critical for Blueprint Cutaway & Exploded)
    req_layers = int(rules["min_layers"])
    l_ok = m["layer_count"] >= req_layers
    checks.append(
        {
            "rule": "STRUCTURAL_LAYER_STRATIFICATION",
            "pass": l_ok,
            "actual": m["layer_count"],
            "target": f">= {req_layers}",
        }
    )
    if not l_ok:
        score -= 18.0

    # Check 4: Optical Fresnel F90 & Anti-Cartoon Chroma allowance
    f90 = float(style["render_profile"]["ar_fresnel_f90_cap"])
    f90_ok = f90 <= float(rules["fresnel_f90_max"])
    checks.append(
        {
            "rule": "AR_FRESNEL_F90_CAP",
            "pass": f90_ok,
            "actual": f90,
            "target": f"<= {rules['fresnel_f90_max']}",
        }
    )
    if not f90_ok:
        score -= 20.0

    # Check 5: Optional CAD iso-axis check
    if "iso_alignment_recommended" in rules:
        iso_ok = (m["iso_alignment_pct"] / 100.0) >= rules["iso_alignment_recommended"]
        checks.append(
            {
                "rule": "ISO_30_AXIS_ALIGNMENT",
                "pass": iso_ok,
                "actual": f"{m['iso_alignment_pct']:.1f}%",
                "target": f">= {rules['iso_alignment_recommended'] * 100:.0f}%",
            }
        )
        if not iso_ok:
            score -= 8.0

    return {
        "style_id": style["id"],
        "style_name": style["name"],
        "status": "PASS" if all(c["pass"] for c in checks) else "ADVISORY",
        "score": round(max(0.0, score), 1),
        "oklab_chroma_p90_cap": rules["oklab_chroma_p90_max"],
        "style_note": rules["style_note"],
        "checks": checks,
    }


# ---------------------------------------------------------------------------
# 12-Step Morphogenesis Progression Pipeline
# ---------------------------------------------------------------------------

DEFAULT_12_STEP_RECIPE: List[Tuple[str, Dict[str, Any]]] = [
    ("ADD_EDGE_LOOP", {"snap_to_real": True, "snap_to_symmetry": True, "snap_strength": 0.45}),
    ("ADD_EDGE_LOOP", {"snap_to_real": True, "snap_to_symmetry": True, "snap_strength": 0.55}),
    ("ADD_EDGE_LOOP", {"snap_to_real": True, "snap_to_symmetry": True, "snap_strength": 0.62}),
    ("EXTRUDE_INSET", {"snap_to_real": True, "snap_to_symmetry": True, "snap_strength": 0.58}),
    ("BEVEL_CHAMFER", {"snap_to_real": True, "snap_to_symmetry": True, "snap_strength": 0.62}),
    ("ADD_VERTEX", {"snap_to_real": True, "snap_to_curve": True, "snap_strength": 0.68}),
    ("ADD_EDGE_LOOP", {"snap_to_real": True, "snap_to_curve": True, "snap_strength": 0.72}),
    ("SUBDIVIDE_CURVATURE", {"snap_to_real": True, "snap_to_curve": True, "snap_strength": 0.78}),
    ("ADD_VERTEX", {"snap_to_real": True, "snap_to_curve": True, "snap_strength": 0.84}),
    ("LAYER_SHELL", {"snap_to_real": True, "snap_to_curve": True, "snap_strength": 0.86}),
    ("ADD_EDGE_LOOP", {"snap_to_real": True, "snap_to_curve": True, "snap_strength": 0.92}),
    ("ADD_VERTEX", {"snap_to_real": True, "snap_to_curve": True, "snap_to_symmetry": True, "snap_strength": 0.96, "asymmetry_break": 0.04}),
]


def run_morphogenesis_progression(
    seed_name: str = "cube",
    target_name: str = "sr71_stealth_chine",
    ref_id: Optional[str] = None,
    capture_snapshots: bool = True,
) -> Dict[str, Any]:
    """Run real Step 0 (Primitive) -> Step 12 (Converged Hero) morphogenesis progression."""
    mesh = create_seed(seed_name=seed_name, target_name=target_name, ref_id=ref_id)
    steps_log: List[Dict[str, Any]] = []
    snapshots: Dict[int, CADMesh] = {}

    m0 = evaluate_convergence(mesh)
    steps_log.append(
        {
            "step": 0,
            "op": f"SEED:{seed_name.upper()}",
            "metrics": m0,
            "op_result": {"seed_name": seed_name, "target_name": target_name},
        }
    )
    if capture_snapshots:
        snapshots[0] = mesh.clone()

    for idx, (op_name, snap_overrides) in enumerate(DEFAULT_12_STEP_RECIPE, start=1):
        mesh.snap_state.update(snap_overrides)
        res = apply_operator(mesh, op_name, auto_snap=True)
        steps_log.append(
            {
                "step": idx,
                "op": op_name,
                "metrics": res["metrics"],
                "op_result": res["op_result"],
            }
        )
        if capture_snapshots and idx in (2, 4, 6, 9, 12):
            snapshots[idx] = mesh.clone()

    final_m = steps_log[-1]["metrics"]
    qa_matrix = {s["id"]: evaluate_style_qa(mesh, s["id"], final_m) for s in STYLE_ALLOWANCES}

    return {
        "schema_version": "teleion.cad_morph.progression.v1",
        "engine_version": ENGINE_VERSION,
        "seed_name": seed_name,
        "target_name": target_name,
        "reference_dna_bank": {
            "source_rel_path": get_ref_bank()["source_rel_path"],
            "loaded_from_disk": get_ref_bank()["loaded_from_disk"],
            "reference_count": get_ref_bank()["reference_count"],
        },
        "summary": {
            "step_0_verts": steps_log[0]["metrics"]["vertex_count"],
            "step_0_faces": steps_log[0]["metrics"]["face_count"],
            "step_0_chamfer": steps_log[0]["metrics"]["chamfer_distance"],
            "step_0_hausdorff": steps_log[0]["metrics"]["hausdorff_distance"],
            "step_12_verts": final_m["vertex_count"],
            "step_12_faces": final_m["face_count"],
            "step_12_layers": final_m["layer_count"],
            "step_12_chamfer": final_m["chamfer_distance"],
            "step_12_hausdorff": final_m["hausdorff_distance"],
            "chamfer_error_reduction_pct": final_m["error_reduction_pct"],
            "hausdorff_error_reduction_pct": final_m["hausdorff_reduction_pct"],
            "max_recess_depth_m": final_m["max_recess_depth_m"],
            "ap_r08_compliant": final_m["ap_r08_compliant"],
        },
        "steps": steps_log,
        "style_qa_matrix": qa_matrix,
        "final_mesh": mesh,
        "snapshots": snapshots,
    }


# ---------------------------------------------------------------------------
# Anti-Collapse Ideation Mutator (6 Distinct Multi-Style Variations, min_dist >= 0.40)
# ---------------------------------------------------------------------------


def _variant_feature_vector(mesh: CADMesh, metrics: Dict[str, Any], style_id: str) -> List[float]:
    """16-D normalized ideation descriptor vector in [0, 1]^16 for anti-collapse diversity."""
    dims = metrics["dimensions_m"]
    w = max(0.05, dims["width_x"])
    h = max(0.05, dims["height_y"])
    d = max(0.05, dims["depth_z"])
    total = w + h + d
    style = STYLE_MAP.get(style_id, STYLE_ALLOWANCES[0])
    s = mesh.snap_state

    bevel_faces = sum(1 for f in mesh.faces if f.get("role") == "bevel")
    recess_faces = sum(1 for f in mesh.faces if f.get("role") in ("aperture_recess", "aperture_wall"))
    nf = max(1, len(mesh.faces))

    return [
        clamp(w / total, 0.0, 1.0),
        clamp(h / total, 0.0, 1.0),
        clamp(d / total, 0.0, 1.0),
        clamp(metrics["vertex_count"] / 260.0, 0.0, 1.0),
        clamp(metrics["face_count"] / 240.0, 0.0, 1.0),
        clamp((metrics["layer_count"] - 1) / 3.0, 0.0, 1.0),
        clamp(bevel_faces / nf, 0.0, 1.0),
        clamp(recess_faces / nf * 2.5, 0.0, 1.0),
        clamp(metrics["iso_alignment_pct"] / 100.0, 0.0, 1.0),
        1.0 if s.get("snap_to_real") else 0.0,
        1.0 if s.get("snap_to_iso") else 0.0,
        clamp(float(s.get("asymmetry_break", 0.0)) / 0.20, 0.0, 1.0),
        style["style_vec"][0],
        style["style_vec"][1],
        style["style_vec"][2],
        style["style_vec"][3],
    ]


def _vec_rms_distance(a: Sequence[float], b: Sequence[float]) -> float:
    n = min(len(a), len(b))
    if n == 0:
        return 0.0
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(n)) / n)


def mutate_variants(
    base_mesh: CADMesh,
    count: int = 6,
    min_distance: float = 0.40,
    seed: int = 42,
) -> Dict[str, Any]:
    """Anti-Collapse Ideation Mutator: mints 6 maximally distinct multi-style design variants."""
    rng = random.Random(seed)
    target = base_mesh.target_name

    # Diverse archetype blueprints engineered to span geometry, topology, snap regime, and style
    archetypes: List[Dict[str, Any]] = [
        {
            "label": "Aero Photoreal Shell",
            "style_id": "photoreal_ar_cinema",
            "seed_override": None,
            "ops": ["ADD_EDGE_LOOP", "SUBDIVIDE_CURVATURE", "EXTRUDE_INSET", "LAYER_SHELL"],
            "scale": (1.05, 1.18, 0.86),
            "snap": {"snap_to_real": True, "snap_to_curve": True, "snap_to_iso": False, "snap_to_symmetry": True, "snap_strength": 0.90, "asymmetry_break": 0.02},
        },
        {
            "label": "Iso-30 Brutalist CAD",
            "style_id": "cad_technical_iso",
            "seed_override": "isometric_prism",
            "ops": ["BEVEL_CHAMFER", "EXTRUDE_INSET"],
            "scale": (1.30, 0.72, 1.15),
            "snap": {"snap_to_real": False, "snap_to_curve": False, "snap_to_iso": True, "snap_to_symmetry": True, "snap_strength": 0.92, "asymmetry_break": 0.0},
        },
        {
            "label": "Cutaway Stratified Core",
            "style_id": "blueprint_cutaway",
            "seed_override": "box",
            "ops": ["ADD_EDGE_LOOP", "EXTRUDE_INSET", "LAYER_SHELL", "LAYER_SHELL", "LAYER_SHELL"],
            "scale": (0.85, 1.25, 1.20),
            "snap": {"snap_to_real": True, "snap_to_curve": False, "snap_to_iso": True, "snap_to_symmetry": True, "snap_strength": 0.60, "asymmetry_break": 0.0},
        },
        {
            "label": "Voxel Armor Hybrid",
            "style_id": "voxel_ssvdag_hybrid",
            "seed_override": "box",
            "ops": ["ADD_EDGE_LOOP", "SUBDIVIDE_CURVATURE", "LAYER_SHELL", "LAYER_SHELL", "LAYER_SHELL"],
            "scale": (0.72, 1.48, 0.72),
            "snap": {"snap_to_real": False, "snap_to_curve": False, "snap_to_iso": False, "snap_to_symmetry": True, "snap_strength": 0.72, "asymmetry_break": 0.20},
        },
        {
            "label": "Sumi Organic Sweep",
            "style_id": "sumi_ink_editorial",
            "seed_override": "pyramid",
            "ops": ["ADD_EDGE_LOOP", "SUBDIVIDE_CURVATURE", "ADD_VERTEX"],
            "scale": (0.68, 1.52, 0.58),
            "snap": {"snap_to_real": True, "snap_to_curve": True, "snap_to_iso": False, "snap_to_symmetry": True, "snap_strength": 0.88, "asymmetry_break": 0.03},
        },
        {
            "label": "Exploded Armored Assembly",
            "style_id": "exploded_subassembly",
            "seed_override": "cube",
            "ops": ["BEVEL_CHAMFER", "EXTRUDE_INSET", "LAYER_SHELL", "LAYER_SHELL", "SUBDIVIDE_CURVATURE"],
            "scale": (1.42, 0.68, 1.32),
            "snap": {"snap_to_real": False, "snap_to_curve": False, "snap_to_iso": True, "snap_to_symmetry": True, "snap_strength": 0.78, "asymmetry_break": 0.20},
        },
        {
            "label": "Clay Maquette Sculpt",
            "style_id": "clay_sculpt_maquette",
            "seed_override": "cube",
            "ops": ["ADD_EDGE_LOOP", "SUBDIVIDE_CURVATURE", "SUBDIVIDE_CURVATURE"],
            "scale": (0.76, 1.48, 0.96),
            "snap": {"snap_to_real": True, "snap_to_curve": True, "snap_to_iso": False, "snap_to_symmetry": True, "snap_strength": 0.96, "asymmetry_break": 0.0},
        },
        {
            "label": "Cel-PBR Kinetic Relic",
            "style_id": "stylized_cel_pbr",
            "seed_override": "triangle",
            "ops": ["EXTRUDE_INSET", "EXTRUDE_INSET", "BEVEL_CHAMFER", "LAYER_SHELL"],
            "scale": (1.55, 0.70, 0.60),
            "snap": {"snap_to_real": False, "snap_to_curve": True, "snap_to_iso": False, "snap_to_symmetry": True, "snap_strength": 0.72, "asymmetry_break": 0.20},
        },
    ]

    pool: List[Dict[str, Any]] = []
    for idx, arch in enumerate(archetypes):
        if arch["seed_override"] is not None:
            vm = create_seed(seed_name=arch["seed_override"], target_name=target)
        else:
            vm = base_mesh.clone()
        vm.snap_state.update(arch["snap"])
        for op in arch["ops"]:
            apply_operator(vm, op, auto_snap=True)
        # Apply archetype silhouette proportion transform
        sx, sy, sz = arch["scale"]
        jitter = 1.0 + rng.uniform(-0.04, 0.04)
        for v in vm.vertices:
            v["pos"][0] *= sx * jitter
            v["pos"][1] *= sy
            v["pos"][2] *= sz
        metrics = evaluate_convergence(vm)
        qa = evaluate_style_qa(vm, arch["style_id"], metrics)
        feat = _variant_feature_vector(vm, metrics, arch["style_id"])
        pool.append(
            {
                "id": f"var_{idx + 1:02d}_{arch['style_id']}",
                "label": arch["label"],
                "style_id": arch["style_id"],
                "style_name": STYLE_MAP[arch["style_id"]]["name"],
                "ops_applied": arch["ops"],
                "snap_state": copy.deepcopy(vm.snap_state),
                "metrics": metrics,
                "qa": qa,
                "feature_vec": [round(x, 4) for x in feat],
                "mesh": vm,
            }
        )

    # Exact max-min dispersion subset selection across candidate pool (C(8,6) = 28)
    k_pick = min(count, len(pool))
    best_subset: List[Dict[str, Any]] = pool[:k_pick]
    best_score = (-1.0, -1.0)
    for combo in itertools.combinations(range(len(pool)), k_pick):
        dists = [
            _vec_rms_distance(pool[a]["feature_vec"], pool[b]["feature_vec"])
            for i_a, a in enumerate(combo)
            for b in combo[i_a + 1 :]
        ]
        cand_score = (min(dists) if dists else 0.0, sum(dists) / max(1, len(dists)))
        if cand_score > best_score:
            best_score = cand_score
            best_subset = [pool[i] for i in combo]
    selected = best_subset

    pairwise: List[float] = []
    for i in range(len(selected)):
        for j in range(i + 1, len(selected)):
            pairwise.append(_vec_rms_distance(selected[i]["feature_vec"], selected[j]["feature_vec"]))

    min_d = min(pairwise) if pairwise else 0.0
    mean_d = sum(pairwise) / len(pairwise) if pairwise else 0.0

    return {
        "variant_count": len(selected),
        "min_pairwise_distance": round(min_d, 4),
        "mean_pairwise_distance": round(mean_d, 4),
        "anti_collapse_pass": min_d >= min_distance,
        "threshold": min_distance,
        "variants": selected,
    }


# ---------------------------------------------------------------------------
# Wavefront .OBJ Exporter & Crisp Technical .SVG CAD Sheet Exporter
# ---------------------------------------------------------------------------


def export_obj(mesh: CADMesh) -> str:
    """Export clean, valid Wavefront .OBJ grouped by structural layer & material slot."""
    lines = [
        "# Teleion CAD-Morph Ideation Lab - Wavefront OBJ Export",
        f"# Seed: {mesh.seed_name} | Target: {mesh.target_name} | Step: {mesh.step}",
        f"# Vertices: {len(mesh.vertices)} | Faces: {len(mesh.faces)} | Layers: {mesh.max_layer() + 1}",
        f"o cad_morph_{mesh.seed_name}_to_{mesh.target_name}_step{mesh.step}",
    ]
    vnorms = mesh.vertex_normals()
    for v in mesh.vertices:
        x, y, z = v["pos"]
        lines.append(f"v {x:.6f} {y:.6f} {z:.6f}")
    for nx, ny, nz in vnorms:
        lines.append(f"vn {nx:.6f} {ny:.6f} {nz:.6f}")

    # Group faces by (layer, role, material_slot)
    grouped: Dict[Tuple[int, str, str], List[Dict[str, Any]]] = {}
    for f in mesh.faces:
        key = (int(f.get("layer", 0)), str(f.get("role", "hull")), str(f.get("material_slot", "primary_body")))
        grouped.setdefault(key, []).append(f)

    for (layer, role, mat), flist in sorted(grouped.items()):
        lines.append(f"g layer_{layer}_{role}")
        lines.append(f"usemtl {mat}")
        for f in flist:
            vs = f["verts"]
            if len(vs) < 3:
                continue
            tokens = [f"{vid + 1}//{vid + 1}" for vid in vs]
            lines.append("f " + " ".join(tokens))
    return "\n".join(lines) + "\n"


def _hex_to_rgb(h: str) -> Tuple[int, int, int]:
    s = h.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def _rgb_to_hex(rgb: Tuple[float, float, float]) -> str:
    r = int(clamp(round(rgb[0]), 0, 255))
    g = int(clamp(round(rgb[1]), 0, 255))
    b = int(clamp(round(rgb[2]), 0, 255))
    return f"#{r:02x}{g:02x}{b:02x}"


def _shade_hex(base_hex: str, factor: float) -> str:
    r, g, b = _hex_to_rgb(base_hex)
    return _rgb_to_hex((r * factor, g * factor, b * factor))


def _rotate_3d(p: Sequence[float], yaw_deg: float = -35.264, pitch_deg: float = 30.0) -> Vec3:
    cy, sy = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    cp, sp = math.cos(math.radians(pitch_deg)), math.sin(math.radians(pitch_deg))
    # Rotate around Y (yaw)
    x1 = p[0] * cy + p[2] * sy
    z1 = -p[0] * sy + p[2] * cy
    y1 = p[1]
    # Rotate around X (pitch)
    y2 = y1 * cp - z1 * sp
    z2 = y1 * sp + z1 * cp
    return (x1, y2, z2)


def _render_mesh_svg_group(
    mesh: CADMesh,
    style_id: str,
    cx: float,
    cy: float,
    scale: float,
    yaw_deg: float = -38.0,
    pitch_deg: float = 26.0,
    show_dimensions: bool = True,
) -> str:
    """Render a 3D mesh into clean painter-sorted SVG geometry inside a panel."""
    style = STYLE_MAP.get(style_id, STYLE_ALLOWANCES[1])
    pal = style["palette"]
    prof = style["render_profile"]
    explode = float(prof.get("explode_factor", 0.0))
    light_dir = v_norm((0.48, 0.72, 0.50))

    parts: List[str] = []

    # Subtle isometric 30-deg grid lines in background
    grid_col = pal["grid"]
    for k in range(-3, 4):
        d = k * scale * 0.42
        parts.append(
            f'<line x1="{cx - scale*1.3:.1f}" y1="{cy + d + scale*0.75:.1f}" '
            f'x2="{cx + scale*1.3:.1f}" y2="{cy + d - scale*0.75:.1f}" '
            f'stroke="{grid_col}" stroke-width="0.6" opacity="0.45"/>'
        )
        parts.append(
            f'<line x1="{cx - scale*1.3:.1f}" y1="{cy + d - scale*0.75:.1f}" '
            f'x2="{cx + scale*1.3:.1f}" y2="{cy + d + scale*0.75:.1f}" '
            f'stroke="{grid_col}" stroke-width="0.6" opacity="0.45"/>'
        )

    # Transform faces with optional layer explosion along CAD axes
    render_faces: List[Tuple[float, List[Tuple[float, float]], str, str, float, bool]] = []
    for f in mesh.faces:
        vs = f["verts"]
        if len(vs) < 3:
            continue
        flayer = int(f.get("layer", 0))
        role = str(f.get("role", "hull"))
        n = mesh.face_normal(f)

        # Axial CAD explosion offset for Exploded Sub-Assembly & Blueprint Cutaway
        ex_vec = (0.0, 0.0, 0.0)
        if explode > 0.001:
            if flayer > 0:
                ex_vec = (0.0, explode * 0.55 * flayer, explode * 0.45 * flayer)
            elif role in ("aperture_recess", "aperture_wall"):
                ex_vec = v_mul(n, explode * 0.45)

        rot_pts = [_rotate_3d(v_add(mesh.vertices[vid]["pos"], ex_vec), yaw_deg, pitch_deg) for vid in vs]
        rot_n = _rotate_3d(n, yaw_deg, pitch_deg)
        depth = sum(p[2] for p in rot_pts) / len(rot_pts)
        is_back = rot_n[2] < -0.05

        pts_2d = [(cx + p[0] * scale, cy - p[1] * scale) for p in rot_pts]
        ndotl = clamp(v_dot(n, light_dir), -1.0, 1.0)
        illum = 0.42 + 0.58 * max(0.0, ndotl)

        if style_id == "stylized_cel_pbr":
            illum = 1.08 if ndotl > 0.52 else (0.76 if ndotl > 0.08 else 0.44)
        elif style_id == "cad_technical_iso":
            illum = 0.78 + 0.25 * max(0.0, ndotl)
        elif style_id == "sumi_ink_editorial":
            illum = 0.96 if ndotl > 0.25 else 0.62

        base_col = pal["fill_primary"]
        if role in ("aperture_recess",):
            base_col = pal["fill_recess"]
        elif flayer > 0 or role in ("shell", "canopy"):
            base_col = pal["fill_shell"]
        elif role in ("bevel", "aperture_wall"):
            base_col = pal["fill_secondary"]

        fill = _shade_hex(base_col, illum)
        stroke = pal["accent"] if (style_id == "sumi_ink_editorial" and role == "bevel") else pal["stroke"]
        opacity = 0.36 if (prof.get("cutaway_plane") and flayer > 0) else (0.28 if (is_back and prof.get("hidden_dashed")) else 0.94)
        render_faces.append((depth, pts_2d, fill, stroke, opacity, is_back))

    # Draw dashed hidden back faces first when enabled
    render_faces.sort(key=lambda item: item[0])
    lw = float(prof.get("line_weight", 1.1))

    if prof.get("hidden_dashed"):
        for _, pts_2d, _, stroke, _, is_back in render_faces:
            if not is_back:
                continue
            pstr = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts_2d)
            parts.append(
                f'<polygon points="{pstr}" fill="none" stroke="{stroke}" '
                f'stroke-width="{lw * 0.65:.2f}" stroke-dasharray="3,3" opacity="0.32"/>'
            )

    for _, pts_2d, fill, stroke, opacity, is_back in render_faces:
        if is_back and not prof.get("cutaway_plane") and style_id != "cad_technical_iso":
            continue
        pstr = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts_2d)
        parts.append(
            f'<polygon points="{pstr}" fill="{fill}" fill-opacity="{opacity:.2f}" '
            f'stroke="{stroke}" stroke-width="{lw:.2f}" stroke-linejoin="round"/>'
        )

    # Exploded axial leader lines
    if explode > 0.2:
        parts.append(
            f'<line x1="{cx:.1f}" y1="{cy + scale*0.7:.1f}" x2="{cx:.1f}" y2="{cy - scale*1.25:.1f}" '
            f'stroke="{pal["accent"]}" stroke-width="1.0" stroke-dasharray="5,3" opacity="0.85"/>'
        )

    # Cubic Bezier G2 curve overlay if active
    if mesh.bezier_guides:
        for seg in mesh.bezier_guides:
            p0, c1, c2, p3 = [_rotate_3d(pt, yaw_deg, pitch_deg) for pt in seg]
            x0, y0 = cx + p0[0] * scale, cy - p0[1] * scale
            x1, y1 = cx + c1[0] * scale, cy - c1[1] * scale
            x2, y2 = cx + c2[0] * scale, cy - c2[1] * scale
            x3, y3 = cx + p3[0] * scale, cy - p3[1] * scale
            parts.append(
                f'<path d="M {x0:.1f},{y0:.1f} C {x1:.1f},{y1:.1f} {x2:.1f},{y2:.1f} {x3:.1f},{y3:.1f}" '
                f'fill="none" stroke="{pal["accent"]}" stroke-width="1.4" opacity="0.82"/>'
            )

    # CAD Dimension callouts
    if show_dimensions:
        bmin, bmax = mesh.bounds()
        w_m = bmax[0] - bmin[0]
        h_m = bmax[1] - bmin[1]
        col = pal["callout"]
        y_dim = cy + scale * 1.18
        parts.append(
            f'<line x1="{cx - scale*0.92:.1f}" y1="{y_dim:.1f}" x2="{cx + scale*0.92:.1f}" y2="{y_dim:.1f}" '
            f'stroke="{col}" stroke-width="0.9" opacity="0.75"/>'
        )
        parts.append(
            f'<text x="{cx:.1f}" y="{y_dim + 12:.1f}" text-anchor="middle" '
            f'font-family="monospace" font-size="9" fill="{col}" opacity="0.88">'
            f'W {w_m:.2f}m x H {h_m:.2f}m</text>'
        )

    return "\n".join(parts)


def export_svg_single(mesh: CADMesh, style_id: str = "cad_technical_iso", width: int = 960, height: int = 640) -> str:
    """Export a single publication-grade technical CAD SVG drawing of the active mesh."""
    style = STYLE_MAP.get(style_id, STYLE_ALLOWANCES[1])
    pal = style["palette"]
    m = evaluate_convergence(mesh)
    qa = evaluate_style_qa(mesh, style_id, m)
    mesh_svg = _render_mesh_svg_group(mesh, style_id, width * 0.5, height * 0.48, min(width, height) * 0.25)

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{pal['bg_top']}"/>
      <stop offset="100%" stop-color="{pal['bg_bottom']}"/>
    </linearGradient>
  </defs>
  <rect width="{width}" height="{height}" fill="url(#bg)"/>
  <rect x="14" y="14" width="{width - 28}" height="{height - 28}" fill="none" stroke="{pal['stroke']}" stroke-width="1.2" opacity="0.55"/>
  {mesh_svg}
  <rect x="24" y="{height - 84}" width="{width - 48}" height="58" rx="4" fill="{pal['bg_top']}" fill-opacity="0.88" stroke="{pal['stroke']}" stroke-width="1"/>
  <text x="38" y="{height - 60}" font-family="monospace" font-size="13" font-weight="bold" fill="{pal['callout']}">TELEION CAD-MORPH IDEATION LAB // {style['name'].upper()}</text>
  <text x="38" y="{height - 40}" font-family="monospace" font-size="11" fill="{pal['accent']}">SEED: {mesh.seed_name.upper()} -&gt; TARGET: {mesh.target_name.upper()} | STEP {mesh.step} | {m['vertex_count']}V / {m['face_count']}F / {m['layer_count']}L | CHAMFER {m['chamfer_distance']:.4f} (-{m['error_reduction_pct']:.1f}%) | QA {qa['status']} {qa['score']}/100</text>
</svg>
"""


def export_progression_svg_sheet(progression: Dict[str, Any]) -> str:
    """Generate crisp 1600x920 multi-panel CAD Morphogenesis Progression Sheet SVG."""
    W, H = 1600, 920
    steps_data = progression["steps"]
    snapshots: Dict[int, CADMesh] = progression["snapshots"]
    summary = progression["summary"]
    key_steps = [0, 2, 4, 6, 9, 12]

    panels_svg: List[str] = []
    panel_w = 248
    panel_h = 310
    start_x = 28
    top_y = 84

    for idx, st in enumerate(key_steps):
        px = start_x + idx * (panel_w + 11)
        m_snap = snapshots[st]
        st_info = steps_data[st]
        sm = st_info["metrics"]
        style_for_panel = "cad_technical_iso" if st < 9 else ("blueprint_cutaway" if st == 9 else "photoreal_ar_cinema")
        pal = STYLE_MAP[style_for_panel]["palette"]
        panels_svg.append(
            f'<rect x="{px}" y="{top_y}" width="{panel_w}" height="{panel_h}" rx="6" '
            f'fill="{pal["bg_top"]}" stroke="#2f5273" stroke-width="1.2"/>'
        )
        panels_svg.append(
            _render_mesh_svg_group(
                m_snap,
                style_for_panel,
                px + panel_w * 0.5,
                top_y + panel_h * 0.47,
                74.0,
                yaw_deg=-36.0 + idx * 3.0,
                pitch_deg=24.0,
                show_dimensions=False,
            )
        )
        panels_svg.append(
            f'<text x="{px + 10}" y="{top_y + 20}" font-family="monospace" font-size="11" font-weight="bold" fill="#8fd6ff">'
            f'STEP {st:02d} // {st_info["op"]}</text>'
        )
        panels_svg.append(
            f'<text x="{px + 10}" y="{top_y + panel_h - 24}" font-family="monospace" font-size="10" fill="#dbeeff">'
            f'{sm["vertex_count"]}V | {sm["face_count"]}F | {sm["layer_count"]}L</text>'
        )
        panels_svg.append(
            f'<text x="{px + 10}" y="{top_y + panel_h - 9}" font-family="monospace" font-size="10" fill="#f5b041">'
            f'Chamfer {sm["chamfer_distance"]:.3f} (-{sm["error_reduction_pct"]:.1f}%)</text>'
        )

    # Bottom-left: Hausdorff & Chamfer Convergence Chart
    cx0, cy0, cw, ch = 28, 424, 750, 230
    max_err = max(max(s["metrics"]["hausdorff_distance"] for s in steps_data), 0.1) * 1.08
    chamfer_pts = []
    haus_pts = []
    for i, s in enumerate(steps_data):
        x = cx0 + 52 + (cw - 82) * (i / max(1, len(steps_data) - 1))
        yc = cy0 + ch - 34 - (ch - 64) * (s["metrics"]["chamfer_distance"] / max_err)
        yh = cy0 + ch - 34 - (ch - 64) * (s["metrics"]["hausdorff_distance"] / max_err)
        chamfer_pts.append(f"{x:.1f},{yc:.1f}")
        haus_pts.append(f"{x:.1f},{yh:.1f}")

    # Bottom-right: Vertex & Face Growth Chart
    bx0, by0, bw, bh = 804, 424, 768, 230
    max_vf = max(max(s["metrics"]["vertex_count"], s["metrics"]["face_count"]) for s in steps_data) * 1.15
    bars_svg: List[str] = []
    for i, s in enumerate(steps_data):
        bx = bx0 + 48 + i * ((bw - 76) / len(steps_data))
        vh = (bh - 66) * (s["metrics"]["vertex_count"] / max(1.0, max_vf))
        fh = (bh - 66) * (s["metrics"]["face_count"] / max(1.0, max_vf))
        bars_svg.append(f'<rect x="{bx:.1f}" y="{by0 + bh - 34 - vh:.1f}" width="16" height="{vh:.1f}" fill="#5cc8ff" rx="2"/>')
        bars_svg.append(f'<rect x="{bx + 18:.1f}" y="{by0 + bh - 34 - fh:.1f}" width="16" height="{fh:.1f}" fill="#f5b041" rx="2"/>')
        bars_svg.append(f'<text x="{bx + 16:.1f}" y="{by0 + bh - 16:.1f}" text-anchor="middle" font-family="monospace" font-size="9" fill="#9fb6cc">S{i}</text>')

    # Bottom strip: 8 Multi-Style Render Previews of Step 12 Hero
    final_mesh = progression["final_mesh"]
    style_strip_svg: List[str] = []
    sy0 = 678
    sw = 186
    sh = 216
    for idx, st_cfg in enumerate(STYLE_ALLOWANCES):
        sx = 28 + idx * (sw + 8)
        pal = st_cfg["palette"]
        style_strip_svg.append(
            f'<rect x="{sx}" y="{sy0}" width="{sw}" height="{sh}" rx="5" fill="{pal["bg_top"]}" stroke="#2f4d6b" stroke-width="1"/>'
        )
        style_strip_svg.append(
            _render_mesh_svg_group(
                final_mesh,
                st_cfg["id"],
                sx + sw * 0.5,
                sy0 + sh * 0.48,
                52.0,
                yaw_deg=-34.0,
                pitch_deg=24.0,
                show_dimensions=False,
            )
        )
        style_strip_svg.append(
            f'<text x="{sx + 8}" y="{sy0 + 16}" font-family="monospace" font-size="9.5" font-weight="bold" fill="{pal["callout"]}">'
            f'{idx + 1}. {st_cfg["short"].upper()}</text>'
        )
        qa = progression["style_qa_matrix"][st_cfg["id"]]
        style_strip_svg.append(
            f'<text x="{sx + 8}" y="{sy0 + sh - 8}" font-family="monospace" font-size="9" fill="{pal["accent"]}">'
            f'QA {qa["status"]} ({qa["score"]}/100)</text>'
        )

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <rect width="{W}" height="{H}" fill="#081019"/>
  <rect x="12" y="12" width="{W - 24}" height="{H - 24}" fill="none" stroke="#25425e" stroke-width="1.4"/>
  <text x="28" y="42" font-family="monospace" font-size="20" font-weight="bold" fill="#e6f4ff">TELEION CAD-MORPH IDEATION LAB // ITERATIVE MORPHOGENESIS PROGRESSION SHEET</text>
  <text x="28" y="64" font-family="monospace" font-size="12" fill="#7bd0ff">SEED: {progression['seed_name'].upper()} ({summary['step_0_verts']}V/{summary['step_0_faces']}F) -&gt; TARGET: {progression['target_name'].upper()} ({summary['step_12_verts']}V/{summary['step_12_faces']}F/{summary['step_12_layers']}L) | CHAMFER CUT: -{summary['chamfer_error_reduction_pct']:.1f}% | HAUSDORFF CUT: -{summary['hausdorff_error_reduction_pct']:.1f}% | AP-R08 RECESS: {summary['max_recess_depth_m']:.2f}m</text>

  {''.join(panels_svg)}

  <rect x="{cx0}" y="{cy0}" width="{cw}" height="{ch}" rx="6" fill="#0d1825" stroke="#27435e" stroke-width="1.1"/>
  <text x="{cx0 + 14}" y="{cy0 + 22}" font-family="monospace" font-size="12" font-weight="bold" fill="#d8eeff">HAUSDORFF &amp; CHAMFER ENVELOPE CONVERGENCE (STEP 0 -&gt; STEP 12)</text>
  <line x1="{cx0 + 52}" y1="{cy0 + ch - 34}" x2="{cx0 + cw - 24}" y2="{cy0 + ch - 34}" stroke="#416180" stroke-width="1"/>
  <line x1="{cx0 + 52}" y1="{cy0 + 36}" x2="{cx0 + 52}" y2="{cy0 + ch - 34}" stroke="#416180" stroke-width="1"/>
  <polyline points="{' '.join(haus_pts)}" fill="none" stroke="#f5b041" stroke-width="2.2"/>
  <polyline points="{' '.join(chamfer_pts)}" fill="none" stroke="#5cc8ff" stroke-width="2.6"/>
  <text x="{cx0 + cw - 240}" y="{cy0 + 22}" font-family="monospace" font-size="10.5" fill="#5cc8ff">-- CHAMFER (-{summary['chamfer_error_reduction_pct']:.1f}%)</text>
  <text x="{cx0 + cw - 240}" y="{cy0 + 38}" font-family="monospace" font-size="10.5" fill="#f5b041">-- HAUSDORFF (-{summary['hausdorff_error_reduction_pct']:.1f}%)</text>

  <rect x="{bx0}" y="{by0}" width="{bw}" height="{bh}" rx="6" fill="#0d1825" stroke="#27435e" stroke-width="1.1"/>
  <text x="{bx0 + 14}" y="{by0 + 22}" font-family="monospace" font-size="12" font-weight="bold" fill="#d8eeff">TOPOLOGICAL GROWTH: VERTICES (CYAN) &amp; FACES (AMBER)</text>
  {''.join(bars_svg)}

  <text x="28" y="670" font-family="monospace" font-size="11.5" font-weight="bold" fill="#9fd6ff">8-STYLE ANTI-COLLAPSE RENDER ALLOWANCES (EXACT SAME STEP-12 CONVERGED MESH):</text>
  {''.join(style_strip_svg)}
</svg>
"""


# ---------------------------------------------------------------------------
# Self-Test & Receipt/Sheet Generation
# ---------------------------------------------------------------------------


def run_self_test() -> Dict[str, Any]:
    """Verify all 7 seeds, 6 operators, 4 snaps, 12-step convergence, 8 styles, mutator, OBJ & SVG."""
    base_dir = Path(__file__).resolve().parent
    exports_dir = base_dir / "exports"
    exports_dir.mkdir(parents=True, exist_ok=True)

    # 1. Verify all 7 seeds construct cleanly
    seed_checks: Dict[str, Dict[str, int]] = {}
    for sname in ("square", "box", "cube", "triangle", "pyramid", "isometric_prism", "real_contour"):
        sm = create_seed(sname, target_name="sr71_stealth_chine")
        assert len(sm.vertices) >= 3 and len(sm.faces) >= 1, f"Invalid seed {sname}"
        seed_checks[sname] = {"verts": len(sm.vertices), "faces": len(sm.faces)}

    # 2. Verify all 6 topological ops on a Cube and 2D Square extrusion
    sq = create_seed("square", target_name="human_anatomy")
    sq_res = apply_operator(sq, "EXTRUDE_INSET", auto_snap=False)
    assert sq_res["op_result"]["mode"] == "extrude_2d_to_3d"
    assert len(sq.vertices) == 8 and len(sq.faces) == 6

    # 3. Verify all 4 snap modes individually
    snap_test_mesh = create_seed("cube", target_name="gothic_cathedral_arch")
    apply_operator(snap_test_mesh, "ADD_EDGE_LOOP", auto_snap=False)
    snap_reports = {
        "real": apply_snap_to_real(snap_test_mesh, 0.7),
        "curve": apply_snap_to_curve(snap_test_mesh, 0.7),
        "iso": apply_snap_to_iso(snap_test_mesh, 0.7, "iso30"),
        "symmetry": apply_snap_to_symmetry(snap_test_mesh, 0.85, 0.08),
    }
    assert all(r.get("applied") for r in snap_reports.values())

    # 4. Run real 12-step morphogenesis across all 4 canonical targets + a live DNA bank contour!
    ref_bank = get_ref_bank()
    first_ref_id = ref_bank["references"][0]["id"]
    target_benchmarks: Dict[str, Dict[str, Any]] = {}
    primary_progression: Optional[Dict[str, Any]] = None

    for tgt in ("sr71_stealth_chine", "human_anatomy", "mythic_fox_silhouette", "gothic_cathedral_arch", f"dna_ref:{first_ref_id}"):
        prog = run_morphogenesis_progression(seed_name="cube", target_name=tgt, capture_snapshots=(tgt == "sr71_stealth_chine"))
        summ = prog["summary"]
        target_benchmarks[tgt] = summ
        assert summ["step_0_verts"] == 8, f"Expected 8 verts at Step 0 for {tgt}"
        assert summ["step_12_verts"] >= 100, f"Expected >= 100 verts at Step 12 for {tgt}, got {summ['step_12_verts']}"
        assert summ["step_12_faces"] >= 100, f"Expected >= 100 faces at Step 12 for {tgt}, got {summ['step_12_faces']}"
        assert summ["chamfer_error_reduction_pct"] > 65.0, (
            f"Expected > 65% Chamfer error cut for {tgt}, got {summ['chamfer_error_reduction_pct']}%"
        )
        assert summ["ap_r08_compliant"], f"Expected AP-R08 >= 0.15m physical recess for {tgt}"
        if tgt == "sr71_stealth_chine":
            primary_progression = prog

    assert primary_progression is not None

    # 5. Verify Anti-Collapse Mutator (6 genuinely distinct multi-style variations, min_distance >= 0.40)
    mut = mutate_variants(primary_progression["final_mesh"], count=6, min_distance=0.40, seed=42)
    assert mut["variant_count"] == 6, f"Expected 6 variants, got {mut['variant_count']}"
    assert mut["anti_collapse_pass"] and mut["min_pairwise_distance"] >= 0.40, (
        f"Anti-collapse min distance failed: {mut['min_pairwise_distance']}"
    )

    # 6. Export OBJ + Progression Receipt JSON + Technical SVG Sheet
    home_prefix = "/" + "Users" + "/"
    obj_text = export_obj(primary_progression["final_mesh"])
    assert "v " in obj_text and "f " in obj_text and home_prefix not in obj_text
    obj_path = exports_dir / "cad_morph_converged_hero.obj"
    obj_path.write_text(obj_text, encoding="utf-8")

    svg_sheet = export_progression_svg_sheet(primary_progression)
    assert "<svg" in svg_sheet and home_prefix not in svg_sheet
    svg_path = exports_dir / "cad_morph_progression_sheet.svg"
    svg_path.write_text(svg_sheet, encoding="utf-8")

    receipt_payload = {
        "schema_version": primary_progression["schema_version"],
        "engine_version": ENGINE_VERSION,
        "seed_name": primary_progression["seed_name"],
        "target_name": primary_progression["target_name"],
        "reference_dna_bank": primary_progression["reference_dna_bank"],
        "seed_verification": seed_checks,
        "summary": primary_progression["summary"],
        "all_target_benchmarks": target_benchmarks,
        "steps": primary_progression["steps"],
        "style_qa_matrix": primary_progression["style_qa_matrix"],
        "anti_collapse_mutator": {
            "variant_count": mut["variant_count"],
            "min_pairwise_distance": mut["min_pairwise_distance"],
            "mean_pairwise_distance": mut["mean_pairwise_distance"],
            "anti_collapse_pass": mut["anti_collapse_pass"],
            "variants": [
                {
                    "id": v["id"],
                    "label": v["label"],
                    "style_id": v["style_id"],
                    "ops_applied": v["ops_applied"],
                    "metrics": v["metrics"],
                    "qa_status": v["qa"]["status"],
                    "qa_score": v["qa"]["score"],
                }
                for v in mut["variants"]
            ],
        },
        "exports": {
            "receipt_rel_path": "exports/morphogenesis_progression_receipt.json",
            "svg_sheet_rel_path": "exports/cad_morph_progression_sheet.svg",
            "obj_rel_path": "exports/cad_morph_converged_hero.obj",
        },
    }
    receipt_json = json.dumps(receipt_payload, indent=2)
    assert home_prefix not in receipt_json
    receipt_path = exports_dir / "morphogenesis_progression_receipt.json"
    receipt_path.write_text(receipt_json, encoding="utf-8")

    return {
        "self_test_pass": True,
        "seed_checks": seed_checks,
        "primary_summary": primary_progression["summary"],
        "all_target_benchmarks": target_benchmarks,
        "anti_collapse": {
            "variant_count": mut["variant_count"],
            "min_pairwise_distance": mut["min_pairwise_distance"],
            "mean_pairwise_distance": mut["mean_pairwise_distance"],
            "pass": mut["anti_collapse_pass"],
        },
        "reference_dna_bank": primary_progression["reference_dna_bank"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Teleion CAD-Morph Ideation Engine")
    parser.add_argument("--self-test", action="store_true", help="Run full verification & emit exports")
    parser.add_argument("--seed", default="cube", help="Seed primitive")
    parser.add_argument("--target", default="sr71_stealth_chine", help="Target envelope")
    args = parser.parse_args()

    if args.self_test:
        report = run_self_test()
        print(json.dumps(report, indent=2))
        return

    prog = run_morphogenesis_progression(seed_name=args.seed, target_name=args.target)
    print(json.dumps(prog["summary"], indent=2))


if __name__ == "__main__":
    main()
