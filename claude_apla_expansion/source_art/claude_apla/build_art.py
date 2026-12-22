#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline native-resolution art build for claude_apla_expansion.

Only local, already-installed tools are used: Python 3.15, Pillow and the
local Chrome/Edge headless executable.  No network calls, no image MCP, no
login, no provider calls, no uploads and no new package installs.

This script writes ONLY the art worker's own files:
  source_art/claude_apla/svg/*.svg            editable native-size masters
  source_art/claude_apla/native/*.png         native-size RGBA/RGB sources
  gfx/leaders/CLD/portrait_claude_apla_claude.dds
  gfx/interface/claude_apla/*.dds             core-circle portrait + 3 focus icons
  gfx/event_pictures/claude_apla/*.dds        two event pictures
  gfx/flags[/medium|/small]/CLD[_communist].tga
  docs/ART_MANIFEST.json                      art-only manifest
It never edits common/, events/, interface/, localisation/, .gfx files,
TASK_PLAN.md, validators or another worker's files.
"""
from __future__ import annotations

import datetime
import hashlib
import html
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent            # source_art/claude_apla
MOD_ROOT = HERE.parents[1]                        # mod root
SVG_DIR = HERE / "svg"
NATIVE_DIR = HERE / "native"
MANIFEST_PATH = MOD_ROOT / "docs" / "ART_MANIFEST.json"

PAPER = "#e8e0cf"
PAPER_DIM = "#b9b09c"
CHAR = "#0b0d0c"
AMBER = "#e89b3c"
AMBER_DEEP = "#b06a1e"
AMBER_LIGHT = "#f3b25a"

STYLE = ("<style>"
         ".d{font-family:'Bahnschrift','Arial Narrow',Arial,sans-serif;font-weight:700}"
         ".m{font-family:Consolas,'Courier New',monospace}"
         "</style>")

GRAIN_FILTER = (
    '<filter id="grain" x="0" y="0" width="100%" height="100%">'
    '<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="17" stitchTiles="stitch"/>'
    '<feColorMatrix type="saturate" values="0"/>'
    '<feComponentTransfer><feFuncA type="table" tableValues="0 0.4"/></feComponentTransfer>'
    '</filter>'
)

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


# --------------------------------------------------------------------------
# SVG helpers
# --------------------------------------------------------------------------
def esc(s):
    return html.escape(str(s), quote=False)


def svg_open(w, h, title, desc):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n'
            f'<title>{esc(title)}</title>\n<desc>{esc(desc)}</desc>\n' + STYLE + '\n')


def T(text, x, y, size, fill=PAPER, cls="d", anchor="middle", ls=0, opacity=1.0):
    attrs = [f'x="{x}"', f'y="{y}"', f'class="{cls}"', f'font-size="{size}"',
             f'fill="{fill}"', f'text-anchor="{anchor}"']
    if ls:
        attrs.append(f'letter-spacing="{ls}"')
    if opacity != 1.0:
        attrs.append(f'opacity="{opacity}"')
    return '<text ' + ' '.join(attrs) + '>' + esc(text) + '</text>'


def polar(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def arc(cx, cy, r, start, end):
    x1, y1 = polar(cx, cy, r, start)
    x2, y2 = polar(cx, cy, r, end)
    large = 1 if (end - start) % 360 > 180 else 0
    return f"M{x1:.2f} {y1:.2f}A{r:.2f} {r:.2f} 0 {large} 1 {x2:.2f} {y2:.2f}"


def grid(w, h, step, color=PAPER, opacity=0.035):
    out = []
    x = 0.0
    while x <= w:
        out.append(f'<line x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{h}" stroke="{color}" stroke-width="0.5" opacity="{opacity}"/>')
        x += step
    y = 0.0
    while y <= h:
        out.append(f'<line x1="0" y1="{y:.1f}" x2="{w}" y2="{y:.1f}" stroke="{color}" stroke-width="0.5" opacity="{opacity}"/>')
        y += step
    return ''.join(out)


def emblem(cx, cy, R, ring=PAPER, raster_c=AMBER, opacity=1.0, ring_sw=None,
           inner_ratio=0.64, gap_outer=(150, 196), gap_inner=(-40, -4), bars=11,
           marker=False, marker_size=8.0, center_bar=PAPER, bar_h=None,
           bar_gap=None, half=None):
    """Open concentric rings + central terminal raster (project glyph)."""
    ro = R
    ri = R * inner_ratio
    swo = ring_sw if ring_sw else max(1.5, R * 0.033)
    swi = max(1.0, swo * 0.7)
    g = [f'<g opacity="{opacity}">']
    g.append(f'<path d="{arc(cx, cy, ro, gap_outer[1], gap_outer[0] + 360)}" fill="none" stroke="{ring}" '
             f'stroke-width="{swo:.2f}" stroke-linecap="butt"/>')
    g.append(f'<path d="{arc(cx, cy, ri, gap_inner[1], gap_inner[0] + 360)}" fill="none" stroke="{ring}" '
             f'stroke-width="{swi:.2f}" stroke-linecap="butt"/>')
    n = bars
    bh = bar_h if bar_h is not None else R * 0.040
    gp = bar_gap if bar_gap is not None else R * 0.030
    total = n * bh + (n - 1) * gp
    top = cy - total / 2.0
    hw = half if half is not None else R * 0.30
    pattern11 = [0.30, 0.50, 0.72, 0.58, 0.86, 1.0, 0.86, 0.58, 0.72, 0.50, 0.30]
    if n == 11:
        widths = pattern11
    else:
        widths = [0.32 + 0.68 * math.sin(math.pi * (i + 1) / (n + 1)) for i in range(n)]
    for i in range(n):
        w = widths[i] * 2.0 * hw
        y = top + i * (bh + gp)
        col = center_bar if i == n // 2 else raster_c
        g.append(f'<rect x="{cx - w / 2:.2f}" y="{y:.2f}" width="{w:.2f}" height="{bh:.2f}" '
                 f'fill="{col}" rx="{bh * 0.18:.2f}"/>')
    if marker:
        x, y = polar(cx, cy, ro, gap_outer[0])
        g.append(f'<rect x="{x - marker_size / 2:.2f}" y="{y - marker_size / 2:.2f}" width="{marker_size}" '
                 f'height="{marker_size}" fill="{raster_c}" transform="rotate({gap_outer[0]} {x:.2f} {y:.2f})"/>')
    g.append('</g>')
    return ''.join(g)


def raster(cx, cy, w, h, color=AMBER, bars=9, vals=None, center_color=None, opacity=1.0):
    if vals is None:
        vals = [0.55, 0.82, 0.66, 1.0, 0.72, 0.96, 0.6, 0.86, 0.5, 0.78, 0.64, 0.9, 0.55]
    s = h / bars
    bh = s * 0.62
    gp = s * 0.38
    out = []
    for i in range(bars):
        v = vals[i % len(vals)]
        ww = w * v
        y = cy - h / 2.0 + i * (bh + gp)
        col = center_color if (center_color and i == bars // 2) else color
        out.append(f'<rect x="{cx - ww / 2:.2f}" y="{y:.2f}" width="{ww:.2f}" height="{bh:.2f}" '
                   f'fill="{col}" rx="{bh * 0.2:.2f}" opacity="{opacity}"/>')
    return ''.join(out)


# --------------------------------------------------------------------------
# 1. leader portrait 156x210 (opaque)
# --------------------------------------------------------------------------
def leader_svg():
    W, H = 156, 210
    coat = ("M 8 210 C 10 176 22 154 46 143 L 56 138 L 60 120 L 96 120 L 100 138 "
            "L 110 143 C 134 154 146 176 148 210 Z")
    p = [svg_open(W, H, "CLAUDE non-human AI leader portrait, native 156x210",
                  "Original art made for Claude: Temporary Authority. Native-size vector master. The subject is a terminal symbol in a paper uniform, not a human likeness.")]
    p.append(f'''<defs>
  {GRAIN_FILTER}
  <radialGradient id="bg" cx="50%" cy="30%" r="78%"><stop offset="0" stop-color="#22261f"/><stop offset="0.55" stop-color="#131612"/><stop offset="1" stop-color="#090b0a"/></radialGradient>
  <linearGradient id="coatGrad" x1="0" y1="0" x2="0.25" y2="1"><stop offset="0" stop-color="#e9e1cf"/><stop offset="0.5" stop-color="#d5cbb6"/><stop offset="1" stop-color="#b3a992"/></linearGradient>
  <linearGradient id="amberGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f7bd68"/><stop offset="0.5" stop-color="#e89b3c"/><stop offset="1" stop-color="#94571a"/></linearGradient>
  <radialGradient id="halo" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#e89b3c" stop-opacity="0.24"/><stop offset="1" stop-color="#e89b3c" stop-opacity="0"/></radialGradient>
  <pattern id="scan" width="2" height="2" patternUnits="userSpaceOnUse"><rect width="2" height="0.75" fill="#000000"/></pattern>
  <pattern id="hatch" width="3" height="3" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><line x1="0" y1="0" x2="0" y2="3" stroke="#0b0d0c" stroke-width="1.05"/></pattern>
  <clipPath id="coatClip"><path d="{coat}"/></clipPath>
  <clipPath id="screenClip"><rect x="64" y="42" width="28" height="54" rx="1.5"/></clipPath>
</defs>''')
    p.append(f'<rect width="{W}" height="{H}" fill="#0a0c0b"/>')
    p.append(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    p.append(grid(W, H, 12, opacity=0.035))
    p.append('<ellipse cx="78" cy="70" rx="66" ry="66" fill="url(#halo)"/>')
    p.append(emblem(78, 72, 52, ring=PAPER, raster_c=AMBER, opacity=0.45, ring_sw=2.2, inner_ratio=0.62))
    p.append('<path d="M 58 88 C 46 103 44 126 52 140" fill="none" stroke="#e8e0cf" stroke-width="1.1" opacity="0.26"/>')
    p.append('<path d="M 98 88 C 110 103 112 126 104 140" fill="none" stroke="#e8e0cf" stroke-width="1.1" opacity="0.26"/>')
    # coat
    p.append(f'<path d="{coat}" fill="url(#coatGrad)" stroke="#050706" stroke-width="2.2"/>')
    p.append('<g clip-path="url(#coatClip)">'
             '<rect x="4" y="126" width="46" height="84" fill="url(#hatch)" opacity="0.45"/>'
             '<rect x="106" y="126" width="46" height="84" fill="url(#hatch)" opacity="0.55"/>'
             '<rect x="4" y="190" width="148" height="20" fill="url(#hatch)" opacity="0.28"/>'
             '</g>')
    p.append('<path d="M 46 143 C 58 149 64 160 66 173" fill="none" stroke="#0a0c0a" stroke-width="1.4" opacity="0.5"/>')
    p.append('<path d="M 110 143 C 98 149 92 160 90 173" fill="none" stroke="#0a0c0a" stroke-width="1.4" opacity="0.5"/>')
    # chest terminal V
    p.append('<path d="M 61 137 L 95 137 L 78 178 Z" fill="#090b0a" stroke="#050706" stroke-width="2.2"/>')
    p.append(raster(78, 149, 15, 21, AMBER, bars=5, center_color=AMBER_LIGHT))
    p.append('<path d="M 61 137 L 78 178 L 95 137" fill="none" stroke="#e8e0cf" stroke-width="0.7" opacity="0.35"/>')
    # rank bars and ring pin
    p.append(f'<rect x="96" y="147" width="16" height="2.8" fill="{AMBER}"/>')
    p.append(f'<rect x="99" y="151.5" width="11" height="1.5" fill="{PAPER}" opacity="0.85"/>')
    p.append(f'<rect x="99" y="155" width="11" height="1.5" fill="{PAPER}" opacity="0.5"/>')
    p.append(f'<path d="{arc(43, 151, 5.2, 200, 430)}" fill="none" stroke="{AMBER}" stroke-width="1.6" opacity="0.85"/>')
    p.append(f'<rect x="41.4" y="149.4" width="3.2" height="3.2" fill="{AMBER}"/>')
    # neck, collar
    p.append('<rect x="71" y="110" width="14" height="16" fill="#090b0a" stroke="#e8e0cf" stroke-width="0.7" opacity="0.85"/>')
    p.append(f'<rect x="74" y="114" width="8" height="1.5" fill="{AMBER}" opacity="0.85"/>')
    p.append(f'<rect x="74" y="117.5" width="8" height="1.5" fill="{AMBER}" opacity="0.7"/>')
    p.append('<path d="M 60 120 L 70 120 L 70 136 L 62 138 Z" fill="#161914" stroke="#e8e0cf" stroke-width="0.9"/>')
    p.append('<path d="M 96 120 L 86 120 L 86 136 L 94 138 Z" fill="#161914" stroke="#e8e0cf" stroke-width="0.9"/>')
    # head cables + antennae
    p.append('<path d="M 58 98 C 50 108 50 124 54 137" fill="none" stroke="#e8e0cf" stroke-width="1" opacity="0.35"/>')
    p.append('<path d="M 98 98 C 106 108 106 124 102 137" fill="none" stroke="#e8e0cf" stroke-width="1" opacity="0.35"/>')
    p.append('<path d="M 58 45 L 50 34" stroke="#e8e0cf" stroke-width="1.3" opacity="0.8"/>')
    p.append('<path d="M 98 45 L 106 34" stroke="#e8e0cf" stroke-width="1.3" opacity="0.8"/>')
    p.append(f'<circle cx="49.4" cy="33.2" r="1.8" fill="{AMBER}"/><circle cx="106.6" cy="33.2" r="1.8" fill="{AMBER}"/>')
    # terminal head
    p.append('<rect x="58" y="36" width="40" height="78" rx="5" fill="#070908" stroke="#e8e0cf" stroke-width="2.2"/>')
    p.append(f'<rect x="75" y="39" width="6" height="1.8" fill="{AMBER}"/>')
    p.append('<rect x="64" y="42" width="28" height="54" rx="1.5" fill="#101310" stroke="#e8e0cf" stroke-width="0.7" stroke-opacity="0.35"/>')
    p.append('<g clip-path="url(#screenClip)">')
    p.append(raster(78, 69, 21, 44, "url(#amberGrad)", bars=9, center_color="#f7e6c2"))
    p.append('<rect x="64" y="42" width="28" height="54" fill="url(#scan)" opacity="0.35"/>')
    p.append('</g>')
    p.append(f'<circle cx="65" cy="104" r="1.1" fill="{PAPER}" opacity="0.45"/><circle cx="91" cy="104" r="1.1" fill="{PAPER}" opacity="0.45"/>')
    # grain, then name band and the only text
    p.append(f'<rect width="{W}" height="{H}" filter="url(#grain)" opacity="0.2" style="mix-blend-mode:overlay"/>')
    p.append(f'<rect x="6" y="178" width="144" height="26" fill="#070908" opacity="0.96"/>')
    p.append(f'<line x1="6" y1="178" x2="150" y2="178" stroke="{AMBER}" stroke-width="1"/>')
    p.append(T("CLAUDE", 78, 196.5, 12.8, PAPER, "d", anchor="middle", ls=2.4))
    p.append('</svg>')
    return ''.join(p)


# --------------------------------------------------------------------------
# 2. core-circle portrait 124x124 (RGBA, transparent outside the disc)
# --------------------------------------------------------------------------
def circle_svg():
    W = H = 124
    coat = ("M 2 124 C 6 104 18 90 38 84 L 48 80 L 52 72 L 72 72 L 76 80 L 86 84 "
            "C 106 90 118 104 122 124 Z")
    p = [svg_open(W, H, "CLAUDE core-circle portrait, native 124x124",
                  "Original circular portrait for Claude: Temporary Authority. Transparent outside the disc.")]
    p.append(f'''<defs>
  {GRAIN_FILTER}
  <radialGradient id="bg" cx="50%" cy="30%" r="78%"><stop offset="0" stop-color="#22261f"/><stop offset="0.55" stop-color="#131612"/><stop offset="1" stop-color="#090b0a"/></radialGradient>
  <linearGradient id="coatGrad" x1="0" y1="0" x2="0.25" y2="1"><stop offset="0" stop-color="#e9e1cf"/><stop offset="0.5" stop-color="#d5cbb6"/><stop offset="1" stop-color="#b3a992"/></linearGradient>
  <linearGradient id="amberGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f7bd68"/><stop offset="0.5" stop-color="#e89b3c"/><stop offset="1" stop-color="#94571a"/></linearGradient>
  <radialGradient id="halo" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#e89b3c" stop-opacity="0.24"/><stop offset="1" stop-color="#e89b3c" stop-opacity="0"/></radialGradient>
  <pattern id="scan" width="2" height="2" patternUnits="userSpaceOnUse"><rect width="2" height="0.75" fill="#000000"/></pattern>
  <pattern id="hatch" width="3" height="3" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><line x1="0" y1="0" x2="0" y2="3" stroke="#0b0d0c" stroke-width="1.05"/></pattern>
  <clipPath id="discClip"><circle cx="62" cy="62" r="60"/></clipPath>
  <clipPath id="coatClip"><path d="{coat}"/></clipPath>
  <clipPath id="screenClip"><rect x="50" y="20" width="24" height="38" rx="1.2"/></clipPath>
</defs>''')
    p.append('<g clip-path="url(#discClip)">')
    p.append('<rect x="2" y="2" width="120" height="120" fill="#0a0c0b"/>')
    p.append('<rect x="2" y="2" width="120" height="120" fill="url(#bg)"/>')
    p.append(grid(124, 124, 10, opacity=0.035))
    p.append('<ellipse cx="62" cy="48" rx="52" ry="52" fill="url(#halo)"/>')
    p.append(emblem(62, 48, 43, ring=PAPER, raster_c=AMBER, opacity=0.42, ring_sw=1.9, inner_ratio=0.62))
    p.append(f'<path d="{coat}" fill="url(#coatGrad)" stroke="#050706" stroke-width="2"/>')
    p.append('<g clip-path="url(#coatClip)">'
             '<rect x="0" y="84" width="34" height="42" fill="url(#hatch)" opacity="0.45"/>'
             '<rect x="90" y="84" width="34" height="42" fill="url(#hatch)" opacity="0.55"/>'
             '</g>')
    p.append('<path d="M 38 84 C 46 88 50 96 52 104" fill="none" stroke="#0a0c0a" stroke-width="1.1" opacity="0.5"/>')
    p.append('<path d="M 86 84 C 78 88 74 96 72 104" fill="none" stroke="#0a0c0a" stroke-width="1.1" opacity="0.5"/>')
    p.append('<path d="M 54 86 L 70 86 L 62 108 Z" fill="#090b0a" stroke="#050706" stroke-width="1.8"/>')
    p.append(raster(62, 92, 10, 12, AMBER, bars=3, center_color=AMBER_LIGHT))
    p.append(f'<rect x="80" y="91" width="11" height="2.2" fill="{AMBER}"/>')
    p.append(f'<rect x="82" y="94.7" width="8" height="1.2" fill="{PAPER}" opacity="0.8"/>')
    p.append(f'<path d="{arc(41, 92, 3.8, 200, 430)}" fill="none" stroke="{AMBER}" stroke-width="1.3" opacity="0.8"/>')
    p.append('<rect x="58" y="70" width="8" height="11" fill="#090b0a" stroke="#e8e0cf" stroke-width="0.5" opacity="0.85"/>')
    p.append(f'<rect x="60" y="73" width="4" height="1.1" fill="{AMBER}" opacity="0.85"/>')
    p.append('<path d="M 52 74 L 59 74 L 59 86 L 54 87 Z" fill="#161914" stroke="#e8e0cf" stroke-width="0.7"/>')
    p.append('<path d="M 72 74 L 65 74 L 65 86 L 70 87 Z" fill="#161914" stroke="#e8e0cf" stroke-width="0.7"/>')
    p.append('<path d="M 45 27 L 38 19" stroke="#e8e0cf" stroke-width="1.1" opacity="0.8"/>')
    p.append('<path d="M 79 27 L 86 19" stroke="#e8e0cf" stroke-width="1.1" opacity="0.8"/>')
    p.append(f'<circle cx="37.4" cy="18.3" r="1.5" fill="{AMBER}"/><circle cx="86.6" cy="18.3" r="1.5" fill="{AMBER}"/>')
    p.append('<rect x="45" y="14" width="34" height="58" rx="4.5" fill="#070908" stroke="#e8e0cf" stroke-width="1.9"/>')
    p.append(f'<rect x="59.5" y="16.5" width="5" height="1.6" fill="{AMBER}"/>')
    p.append('<rect x="50" y="20" width="24" height="38" rx="1.2" fill="#101310" stroke="#e8e0cf" stroke-width="0.6" stroke-opacity="0.35"/>')
    p.append('<g clip-path="url(#screenClip)">')
    p.append(raster(62, 39, 18, 30, "url(#amberGrad)", bars=7, center_color="#f7e6c2"))
    p.append('<rect x="50" y="20" width="24" height="38" fill="url(#scan)" opacity="0.35"/>')
    p.append('</g>')
    p.append(f'<circle cx="50.5" cy="65.5" r="0.9" fill="{PAPER}" opacity="0.45"/><circle cx="73.5" cy="65.5" r="0.9" fill="{PAPER}" opacity="0.45"/>')
    p.append(f'<rect x="2" y="95" width="120" height="21" fill="#070908" opacity="0.96"/>')
    p.append(f'<line x1="2" y1="95" x2="122" y2="95" stroke="{AMBER}" stroke-width="0.9"/>')
    p.append(T("CLAUDE", 62, 110.3, 10.2, PAPER, "d", anchor="middle", ls=2.0))
    p.append(f'<rect x="2" y="2" width="120" height="120" filter="url(#grain)" opacity="0.18" style="mix-blend-mode:overlay"/>')
    p.append(f'<circle cx="62" cy="62" r="58.9" fill="none" stroke="{PAPER}" stroke-width="2"/>')
    p.append(f'<path d="{arc(62, 62, 58.9, 286, 350)}" fill="none" stroke="{AMBER}" stroke-width="2.2"/>')
    p.append('</g>')
    p.append('</svg>')
    return ''.join(p)


# --------------------------------------------------------------------------
# 3-5. focus icons 102x90 (RGBA, transparent, no text/background/border)
# --------------------------------------------------------------------------
def focus_authority_svg():
    W, H = 102, 90
    cx, cy, R = 38.0, 38.0, 27.0
    p = [svg_open(W, H, "Temporary Authority focus icon, native 102x90",
                  "Transparent focus icon: open clock dial with expiry arc and hourglass. No text.")]
    p.append(f'<path d="{arc(cx, cy, 33, 286, 356)}" fill="none" stroke="{AMBER}" stroke-width="2.8"/>')
    mx, my = polar(cx, cy, 33, 356)
    p.append(f'<rect x="{mx - 2.4:.2f}" y="{my - 2.4:.2f}" width="4.8" height="4.8" fill="{AMBER}" transform="rotate(356 {mx:.2f} {my:.2f})"/>')
    p.append(f'<path d="{arc(cx, cy, R, 196, 510)}" fill="none" stroke="{PAPER}" stroke-width="5"/>')
    for ang in range(0, 360, 30):
        if 150 <= ang <= 196:
            continue
        major = (ang % 90 == 0)
        r1 = R - (8 if major else 5)
        r2 = R - 2
        x1, y1 = polar(cx, cy, r1, ang)
        x2, y2 = polar(cx, cy, r2, ang)
        p.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{AMBER if major else PAPER}" '
                 f'stroke-width="{2.4 if major else 1.6}" opacity="{1.0 if major else 0.8}"/>')
    for ang, length, width, col in ((315, 12.5, 3.6, PAPER), (65, 19.5, 2.8, AMBER)):
        x2, y2 = polar(cx, cy, length, ang)
        xb, yb = polar(cx, cy, 4, ang + 180)
        p.append(f'<line x1="{xb:.2f}" y1="{yb:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{col}" stroke-width="{width}" stroke-linecap="round"/>')
    p.append(f'<circle cx="{cx}" cy="{cy}" r="4.2" fill="#0b0d0c" stroke="{PAPER}" stroke-width="1.8"/>')
    p.append(f'<rect x="{cx - 1.3}" y="{cy - 1.3}" width="2.6" height="2.6" fill="{AMBER}"/>')
    # hourglass, no badge/background
    p.append(f'<line x1="68" y1="40" x2="96" y2="40" stroke="{PAPER}" stroke-width="3.2"/>')
    p.append(f'<line x1="68" y1="81" x2="96" y2="81" stroke="{PAPER}" stroke-width="3.2"/>')
    p.append(f'<path d="M 70 40 L 94 40 L 82 57 Z" fill="none" stroke="{PAPER}" stroke-width="2.2" stroke-linejoin="round"/>')
    p.append(f'<path d="M 70 81 L 94 81 L 82 60 Z" fill="none" stroke="{PAPER}" stroke-width="2.2" stroke-linejoin="round"/>')
    p.append(f'<path d="M 82 60 L 89 79.5 L 75 79.5 Z" fill="{AMBER}"/>')
    p.append(f'<path d="M 82 57 L 85.6 42 L 78.4 42 Z" fill="{AMBER}" opacity="0.95"/>')
    p.append(f'<line x1="82" y1="60.5" x2="82" y2="70" stroke="{AMBER_LIGHT}" stroke-width="1.5"/>')
    p.append('</svg>')
    return ''.join(p)


def focus_review_svg():
    W, H = 102, 90
    p = [svg_open(W, H, "Human Review focus icon, native 102x90",
                  "Transparent focus icon: review form, amber ticks and a magnifier with an eye. No text.")]
    p.append('<g transform="rotate(-4 35 44)">')
    p.append(f'<rect x="13" y="8" width="46" height="70" rx="1.5" fill="{PAPER}" stroke="#070908" stroke-width="1.2"/>')
    p.append('<rect x="13" y="8" width="46" height="9" fill="#141612"/>')
    p.append('<rect x="18" y="22" width="26" height="2.4" fill="#26251f" opacity="0.75"/>')
    p.append('<rect x="18" y="28" width="34" height="2" fill="#26251f" opacity="0.4"/>')
    p.append('<rect x="18" y="33" width="28" height="2" fill="#26251f" opacity="0.35"/>')
    for i, yy in enumerate((42, 52, 62)):
        p.append(f'<rect x="18" y="{yy}" width="6" height="6" fill="none" stroke="#26251f" stroke-width="1.4"/>')
        p.append(f'<rect x="28" y="{yy + 2}" width="{28 - i * 3}" height="2.2" fill="#26251f" opacity="0.42"/>')
        if i in (0, 2):
            p.append(f'<path d="M 19.3 {yy + 3} L 21 {yy + 4.7} L 24 {yy + 1.2}" fill="none" stroke="{AMBER_DEEP}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
    p.append('<line x1="18" y1="74" x2="52" y2="74" stroke="#26251f" stroke-width="0.9" opacity="0.6"/>')
    p.append('</g>')
    lx, ly, lr = 71.0, 46.0, 16.5
    p.append(f'<circle cx="{lx}" cy="{ly}" r="{lr}" fill="{PAPER}"/>')
    p.append(f'<path d="{arc(lx, ly, lr, 196, 510)}" fill="none" stroke="{AMBER}" stroke-width="5"/>')
    p.append(f'<path d="M 57.5 46 Q 71 34.5 84.5 46 Q 71 57.5 57.5 46 Z" fill="none" stroke="#1a1c16" stroke-width="2.2" stroke-linejoin="round"/>')
    p.append(f'<circle cx="{lx}" cy="{ly}" r="5.6" fill="{AMBER}" stroke="#1a1c16" stroke-width="1.4"/>')
    p.append(f'<circle cx="{lx}" cy="{ly}" r="2.2" fill="#1a1c16"/>')
    p.append(f'<line x1="83" y1="58" x2="95" y2="70.5" stroke="{AMBER}" stroke-width="6.5" stroke-linecap="round"/>')
    p.append('</svg>')
    return ''.join(p)


def focus_continuity_svg():
    W, H = 102, 90
    cx, cy, R = 51.0, 45.0, 30.0
    p = [svg_open(W, H, "Continuity Protocol focus icon, native 102x90",
                  "Transparent focus icon: three terminal nodes in a clockwise hand-off loop around the open-ring glyph. No text.")]
    spans = [(-64, 4), (56, 124), (176, 244)]
    for s, e in spans:
        p.append(f'<path d="{arc(cx, cy, R, s, e)}" fill="none" stroke="{PAPER}" stroke-width="4"/>')
        tip = polar(cx, cy, R, e + 7)
        b1 = polar(cx, cy, R - 6.5, e - 4)
        b2 = polar(cx, cy, R + 6.5, e - 4)
        p.append(f'<polygon points="{tip[0]:.2f},{tip[1]:.2f} {b1[0]:.2f},{b1[1]:.2f} {b2[0]:.2f},{b2[1]:.2f}" fill="{AMBER}"/>')
    for ang in (-90, 30, 150):
        nx, ny = polar(cx, cy, R, ang)
        p.append(f'<rect x="{nx - 10:.2f}" y="{ny - 7.5:.2f}" width="20" height="15" rx="2" fill="{PAPER}" stroke="#0b0d0c" stroke-width="1.1"/>')
        p.append(raster(nx, ny, 13, 11, "#1a1c16", bars=4, vals=[0.6, 0.95, 0.8, 0.55], center_color=AMBER_DEEP))
    p.append(emblem(cx, cy, 12.5, ring=PAPER, raster_c=AMBER, ring_sw=2.4, inner_ratio=0.62,
                    bars=5, center_bar=AMBER_LIGHT, bar_h=1.1, bar_gap=0.85, half=4.6))
    p.append('</svg>')
    return ''.join(p)


# --------------------------------------------------------------------------
# 6. rescue dispatch room event picture 210x176 (opaque)
# --------------------------------------------------------------------------
def event_a_svg():
    W, H = 210, 176
    p = [svg_open(W, H, "Rescue Dispatch Room event picture, native 210x176",
                  "Original composition for Claude: Temporary Authority. Paper situation board, CLAUDE console, rack and two faceless human operators. No caption or production labels.")]
    p.append(f'''<defs>
  {GRAIN_FILTER}
  <radialGradient id="wall" cx="50%" cy="28%" r="82%"><stop offset="0" stop-color="#1d211c"/><stop offset="0.62" stop-color="#111411"/><stop offset="1" stop-color="#080a09"/></radialGradient>
  <linearGradient id="paper" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9e0cd"/><stop offset="1" stop-color="#c8bea8"/></linearGradient>
  <linearGradient id="screenG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#241b0b"/><stop offset="1" stop-color="#0e0c07"/></linearGradient>
  <radialGradient id="amberGlow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#e89b3c" stop-opacity="0.5"/><stop offset="1" stop-color="#e89b3c" stop-opacity="0"/></radialGradient>
  <linearGradient id="lampCone" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f1e4c6" stop-opacity="0.26"/><stop offset="1" stop-color="#f1e4c6" stop-opacity="0"/></linearGradient>
  <pattern id="scan" width="2" height="2" patternUnits="userSpaceOnUse"><rect width="2" height="0.75" fill="#000000"/></pattern>
  <clipPath id="mapClip"><rect x="28" y="22" width="108" height="62"/></clipPath>
</defs>''')
    p.append(f'<rect width="{W}" height="{H}" fill="#090b0a"/>')
    p.append(f'<rect width="{W}" height="140" fill="url(#wall)"/>')
    p.append('<rect width="210" height="9" fill="#070908"/><line x1="0" y1="9" x2="210" y2="9" stroke="#2c302a" stroke-width="1"/>')
    p.append('<path d="M 0 3 C 30 12 48 2 72 5 S 122 13 150 4 S 188 12 210 5" fill="none" stroke="#232720" stroke-width="1.3"/>')
    p.append('<path d="M 0 6 C 32 15 52 6 78 9 S 132 17 158 8 S 192 16 210 9" fill="none" stroke="#1a1e18" stroke-width="0.9"/>')
    # ceiling lamps
    for lx in (62, 150):
        p.append(f'<line x1="{lx}" y1="0" x2="{lx}" y2="6" stroke="#3a3e37" stroke-width="1.2"/>')
        p.append(f'<rect x="{lx - 7}" y="6" width="14" height="2.5" fill="#0d100e" stroke="#4a4e46" stroke-width="0.5"/>')
        p.append(f'<rect x="{lx - 5}" y="8.5" width="10" height="1.3" fill="{AMBER}"/>')
        p.append(f'<polygon points="{lx - 6},10 {lx + 6},10 {lx + 30},92 {lx - 30},92" fill="url(#lampCone)" opacity="0.55"/>')
        p.append(f'<ellipse cx="{lx}" cy="9.5" rx="14" ry="6" fill="url(#amberGlow)" opacity="0.7"/>')
    # left wall clock
    clx, cly, clr = 12.0, 29.0, 7.2
    p.append(f'<circle cx="{clx}" cy="{cly}" r="11" fill="url(#amberGlow)" opacity="0.3"/>')
    p.append(f'<path d="{arc(clx, cly, clr, 200, 520)}" fill="none" stroke="{PAPER}" stroke-width="1.4" opacity="0.75"/>')
    for ang in (0, 90, 180, 270):
        x1, y1 = polar(clx, cly, clr - 2.6, ang)
        x2, y2 = polar(clx, cly, clr - 0.8, ang)
        p.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{PAPER}" stroke-width="0.8" opacity="0.6"/>')
    for ang, ln, wd, col in ((300, 3.2, 1.2, PAPER), (58, 4.4, 0.9, AMBER)):
        x2, y2 = polar(clx, cly, ln, ang)
        p.append(f'<line x1="{clx}" y1="{cly}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{col}" stroke-width="{wd}" stroke-linecap="round"/>')
    p.append(f'<circle cx="{clx}" cy="{cly}" r="1.1" fill="{AMBER}"/>')
    # roster sheet on left wall
    p.append('<g transform="rotate(-2 12 51)">')
    p.append('<rect x="4" y="41" width="18" height="23" fill="#000" opacity="0.4"/>')
    p.append(f'<rect x="3" y="40" width="18" height="23" fill="{PAPER}" stroke="#070908" stroke-width="0.6" opacity="0.9"/>')
    p.append('<rect x="3" y="40" width="18" height="3.5" fill="#141612"/>')
    for i, yy in enumerate((46, 49.5, 53, 56.5, 60)):
        p.append(f'<rect x="5" y="{yy}" width="{13 - (i % 3) * 2}" height="0.9" fill="#26251f" opacity="0.45"/>')
    p.append(f'<circle cx="12" cy="40.6" r="1" fill="{AMBER}"/>')
    p.append('</g>')
    # situation board
    p.append('<rect x="25.5" y="15.5" width="138" height="77" fill="#000" opacity="0.55"/>')
    p.append(f'<rect x="24" y="14" width="138" height="76" fill="url(#paper)" stroke="#060807" stroke-width="1.6"/>')
    p.append('<rect x="24" y="14" width="138" height="8" fill="#0c0e0d"/>')
    p.append(T("CLAUDE", 28, 20.4, 5.2, PAPER, "d", anchor="start", ls=0.9))
    p.append(f'<rect x="154" y="17" width="4" height="2" fill="{AMBER}"/>')
    p.append('<line x1="139" y1="22" x2="139" y2="84" stroke="#33302a" stroke-width="0.5" opacity="0.55"/>')
    polys = [
        ("M 28 22 L 72 22 L 68 44 L 48 50 L 28 42 Z", "#dbd1bc"),
        ("M 72 22 L 116 22 L 108 44 L 84 50 L 68 44 Z", "#d1c7b2"),
        ("M 116 22 L 136 22 L 136 54 L 108 44 Z", "#dbd1bc"),
        ("M 28 42 L 48 50 L 51 70 L 28 78 Z", "#d1c7b2"),
        ("M 48 50 L 68 44 L 84 50 L 88 70 L 51 70 Z", "#dcd2bd"),
        ("M 84 50 L 108 44 L 136 54 L 133 74 L 88 70 Z", "#d1c7b2"),
        ("M 28 78 L 51 70 L 88 70 L 88 84 L 28 84 Z", "#d1c7b2"),
        ("M 88 70 L 133 74 L 133 84 L 88 84 Z", "#dbd1bc"),
    ]
    p.append('<g clip-path="url(#mapClip)">')
    for d, fill in polys:
        p.append(f'<path d="{d}" fill="{fill}" stroke="#938a77" stroke-width="0.55"/>')
    for k in range(1, 8):
        xx = 28 + 13.5 * k
        p.append(f'<line x1="{xx:.2f}" y1="22" x2="{xx:.2f}" y2="84" stroke="#807865" stroke-width="0.45" opacity="0.3"/>')
    for k in range(1, 6):
        yy = 22 + 10.33 * k
        p.append(f'<line x1="28" y1="{yy:.2f}" x2="136" y2="{yy:.2f}" stroke="#807865" stroke-width="0.45" opacity="0.3"/>')
    p.append('<path d="M 38 34 C 52 38 58 46 74 46 S 96 54 118 50" fill="none" stroke="#33302a" stroke-width="1" stroke-dasharray="3 2" opacity="0.8"/>')
    p.append('<path d="M 52 76 C 60 66 70 60 80 50 S 98 40 108 36" fill="none" stroke="#9a5c1c" stroke-width="1.1" stroke-dasharray="1.5 2"/>')
    p.append('<path d="M 108 24 C 102 32 94 34 88 40" fill="none" stroke="#33302a" stroke-width="0.9" stroke-dasharray="2 1.8" opacity="0.7"/>')
    for i, (mx, my, rr) in enumerate([(56, 46, 7.0), (86, 62, 5.0), (113, 35, 3.4)]):
        p.append(f'<circle cx="{mx}" cy="{my}" r="{rr}" fill="none" stroke="{AMBER_DEEP}" stroke-width="1.1"/>')
        p.append(f'<circle cx="{mx}" cy="{my}" r="{rr * 0.6:.2f}" fill="none" stroke="{AMBER_DEEP}" stroke-width="0.8"/>')
        p.append(f'<circle cx="{mx}" cy="{my}" r="{max(1.4, rr * 0.24):.2f}" fill="{AMBER}"/>')
        if i == 0:
            p.append(f'<line x1="{mx - rr - 3}" y1="{my}" x2="{mx + rr + 3}" y2="{my}" stroke="{AMBER_DEEP}" stroke-width="0.5"/>')
            p.append(f'<line x1="{mx}" y1="{my - rr - 3}" x2="{mx}" y2="{my + rr + 3}" stroke="{AMBER_DEEP}" stroke-width="0.5"/>')
    p.append('</g>')
    # pinned notes
    p.append('<g transform="rotate(6 122 29)">'
             f'<rect x="117" y="24.5" width="10" height="8" fill="{AMBER}" stroke="#6b4415" stroke-width="0.5"/>'
             '<rect x="118.8" y="26.7" width="6.5" height="0.8" fill="#3a2a14"/><rect x="118.8" y="28.6" width="5" height="0.8" fill="#3a2a14"/>'
             '<circle cx="122" cy="25" r="0.9" fill="#0b0d0c"/></g>')
    p.append('<g transform="rotate(-5 38 60)">'
             f'<rect x="33.5" y="57" width="9" height="7" fill="{PAPER}" stroke="#7d7461" stroke-width="0.5"/>'
             '<rect x="35" y="59" width="6" height="0.8" fill="#3a352c" opacity="0.6"/><rect x="35" y="61" width="4.5" height="0.8" fill="#3a352c" opacity="0.6"/>'
             f'<circle cx="38" cy="57.4" r="0.8" fill="{AMBER_DEEP}"/></g>')
    # resource queue panel
    for i, frac in enumerate((0.85, 0.6, 0.72, 0.4, 0.66, 0.5)):
        yy = 27 + i * 9.3
        p.append(f'<rect x="141" y="{yy - 1.4:.2f}" width="8" height="1.5" fill="#2c2922" opacity="0.8"/>')
        p.append(f'<rect x="151" y="{yy - 1.9:.2f}" width="7" height="2.8" fill="none" stroke="#2c2922" stroke-width="0.35" opacity="0.45"/>')
        p.append(f'<rect x="151.25" y="{yy - 1.6:.2f}" width="{6.5 * frac:.2f}" height="2.2" fill="{AMBER_DEEP}"/>')
    p.append('<rect x="24" y="84" width="138" height="6" fill="#0c0e0d"/>')
    for k, ww in enumerate((10, 5, 2.5, 14, 3.5, 7)):
        p.append(f'<rect x="{28 + k * 9:.1f}" y="86.4" width="{ww * 0.6:.2f}" height="1.2" fill="{PAPER}" opacity="0.45"/>')
    # right rack
    p.append('<rect x="170" y="12" width="30" height="110" fill="#0c0f0d" stroke="#454941" stroke-width="1.1"/>')
    p.append(f'<rect x="172" y="14.3" width="8" height="1.2" fill="{AMBER}"/>')
    p.append('<rect x="172" y="17" width="26" height="19" fill="url(#screenG)" stroke="#2f332d" stroke-width="0.5"/>')
    p.append(raster(185, 26.5, 22, 13, AMBER, bars=5))
    p.append('<rect x="172" y="17" width="26" height="19" fill="url(#scan)" opacity="0.3"/>')
    for i, (on, frac) in enumerate((((1, 1, 0), 0.85), ((1, 0, 1), 0.6), ((1, 1, 1), 0.72), ((1, 1, 0), 0.4))):
        ry = 42 + i * 19
        p.append(f'<rect x="172" y="{ry}" width="26" height="14" fill="#121512" stroke="#2d312b" stroke-width="0.5"/>')
        for j, bit in enumerate(on):
            p.append(f'<circle cx="{174.5 + j * 3.5}" cy="{ry + 4.2}" r="1.2" fill="{AMBER if bit else "#3a3d36"}"/>')
        p.append(f'<rect x="174" y="{ry + 8.2}" width="22" height="2.2" fill="none" stroke="#3a3d36" stroke-width="0.35"/>')
        p.append(f'<rect x="174.25" y="{ry + 8.5}" width="{21.5 * frac:.2f}" height="1.6" fill="{AMBER}" opacity="0.75"/>')
    p.append('<rect x="172" y="112" width="26" height="7" fill="#121512" stroke="#2d312b" stroke-width="0.5"/>')
    p.append(f'<rect x="188" y="114.4" width="7" height="2.6" fill="{AMBER}"/>')
    # desk
    p.append('<polygon points="4,122 206,122 210,134 0,134" fill="#181b17"/>')
    p.append('<rect x="0" y="134" width="210" height="42" fill="#080a09"/>')
    p.append(f'<line x1="4" y1="122" x2="206" y2="122" stroke="{PAPER}" stroke-width="0.6" opacity="0.22"/>')
    p.append(f'<line x1="0" y1="134" x2="210" y2="134" stroke="{AMBER}" stroke-width="0.5" opacity="0.3"/>')
    p.append(f'<polygon points="74,125 88,124 90,133 71,134" fill="{PAPER}" opacity="0.78"/>')
    p.append(f'<polygon points="118,126 132,125 134,133 116,134" fill="{PAPER}" opacity="0.55"/>')
    p.append('<path d="M 54 134 C 64 139 74 135 84 134" fill="none" stroke="#050706" stroke-width="1.4"/>')
    p.append('<path d="M 124 134 C 134 139 144 135 154 134" fill="none" stroke="#050706" stroke-width="1.4"/>')
    p.append('<ellipse cx="58" cy="123" rx="26" ry="7" fill="url(#amberGlow)" opacity="0.55"/>')
    p.append('<ellipse cx="105" cy="122" rx="28" ry="8" fill="url(#amberGlow)" opacity="0.6"/>')
    p.append('<ellipse cx="152" cy="123" rx="26" ry="7" fill="url(#amberGlow)" opacity="0.55"/>')

    def monitor(x, y, w, h, content, sx, sy):
        out = [f'<rect x="{x + 1}" y="{y + 1.5}" width="{w}" height="{h}" rx="1.5" fill="#000" opacity="0.5"/>']
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="1.5" fill="#0c0f0d" stroke="#3d413a" stroke-width="0.8"/>')
        out.append(f'<rect x="{sx}" y="{sy}" width="{w - 6}" height="{h - 6}" fill="url(#screenG)"/>')
        out.append(content)
        out.append(f'<rect x="{sx}" y="{sy}" width="{w - 6}" height="{h - 6}" fill="url(#scan)" opacity="0.35"/>')
        out.append(f'<rect x="{x + w / 2 - 2.5}" y="{y + h}" width="5" height="2" fill="#0b0d0c" stroke="#2e322c" stroke-width="0.4"/>')
        return ''.join(out)

    left_content = raster(58, 105.5, 24, 13, AMBER, bars=5)
    right_content = raster(152, 105.5, 24, 13, AMBER, bars=5)
    center_content = (emblem(105, 101, 8.5, ring=PAPER, raster_c=AMBER, ring_sw=1.2, inner_ratio=0.62,
                             bars=7, center_bar=AMBER_LIGHT, bar_h=0.62, bar_gap=0.48, half=2.7) +
                      T("CLAUDE", 105, 116, 4.1, AMBER, "d", anchor="middle", ls=0.5))
    p.append(monitor(40, 92, 36, 28, left_content, 43, 95))
    p.append(monitor(84, 86, 42, 36, center_content, 87, 89))
    p.append(monitor(134, 92, 36, 28, right_content, 137, 95))
    # two faceless human operators (backs to the viewer)
    p.append('<path d="M 42 176 C 43 152 50 140 62 140 C 74 140 81 152 82 176 Z" fill="#060807" stroke="#34382f" stroke-width="0.7"/>')
    p.append(f'<path d="{arc(62, 130, 9.4, 190, 350)}" fill="none" stroke="{AMBER}" stroke-width="1.2" opacity="0.55"/>')
    p.append('<circle cx="62" cy="130" r="8.5" fill="#050706" stroke="#34382f" stroke-width="0.7"/>')
    p.append(f'<path d="{arc(62, 130, 8.5, 140, 240)}" fill="none" stroke="{AMBER}" stroke-width="0.8" opacity="0.4"/>')
    p.append('<rect x="69.5" y="127" width="2.8" height="5.5" rx="1" fill="#0a0c0b" stroke="#e89b3c" stroke-width="0.5"/>')
    p.append(f'<path d="M 45 162 C 47 149 53 141 61 140" fill="none" stroke="{AMBER}" stroke-width="0.8" opacity="0.4"/>')
    p.append('<path d="M 93 176 C 94 154 100 143 112 143 C 124 143 130 154 131 176 Z" fill="#060807" stroke="#34382f" stroke-width="0.7"/>')
    p.append(f'<path d="{arc(112, 133, 8.8, 190, 350)}" fill="none" stroke="{AMBER}" stroke-width="1.2" opacity="0.55"/>')
    p.append('<circle cx="112" cy="133" r="8" fill="#050706" stroke="#34382f" stroke-width="0.7"/>')
    p.append(f'<path d="{arc(112, 133, 8, 140, 240)}" fill="none" stroke="{AMBER}" stroke-width="0.8" opacity="0.4"/>')
    p.append('<rect x="119" y="130" width="2.8" height="5.5" rx="1" fill="#0a0c0b" stroke="#e89b3c" stroke-width="0.5"/>')
    p.append(f'<path d="M 96 164 C 98 152 103 144 111 143" fill="none" stroke="{AMBER}" stroke-width="0.8" opacity="0.4"/>')
    p.append(f'<rect width="{W}" height="{H}" filter="url(#grain)" opacity="0.18" style="mix-blend-mode:overlay"/>')
    p.append('</svg>')
    return ''.join(p)


# --------------------------------------------------------------------------
# 7. unmanned inauguration event picture 210x176 (opaque)
# --------------------------------------------------------------------------
def event_b_svg():
    W, H = 210, 176
    p = [svg_open(W, H, "An Unmanned Inauguration event picture, native 210x176",
                  "Original composition for Claude: Temporary Authority. Empty inauguration podium under a CLAUDE backdrop with empty chairs. No caption or production labels.")]
    p.append(f'''<defs>
  {GRAIN_FILTER}
  <radialGradient id="hall" cx="50%" cy="22%" r="85%"><stop offset="0" stop-color="#242820"/><stop offset="0.55" stop-color="#111411"/><stop offset="1" stop-color="#070908"/></radialGradient>
  <linearGradient id="paperB" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ebe2cf"/><stop offset="0.6" stop-color="#ddd3bf"/><stop offset="1" stop-color="#c7bda6"/></linearGradient>
  <linearGradient id="cone" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f5e8ca" stop-opacity="0.3"/><stop offset="0.75" stop-color="#f5e8ca" stop-opacity="0.07"/><stop offset="1" stop-color="#f5e8ca" stop-opacity="0"/></linearGradient>
  <radialGradient id="amberGlow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#e89b3c" stop-opacity="0.5"/><stop offset="1" stop-color="#e89b3c" stop-opacity="0"/></radialGradient>
  <clipPath id="backClip"><rect x="38" y="10" width="134" height="88"/></clipPath>
</defs>''')
    p.append(f'<rect width="{W}" height="{H}" fill="#070908"/>')
    p.append('<rect width="210" height="148" fill="url(#hall)"/>')
    p.append('<rect width="210" height="9" fill="#060807"/><line x1="0" y1="9" x2="210" y2="9" stroke="#2a2e27" stroke-width="1"/>')
    # spotlight fixture and beams
    p.append('<rect x="86" y="2" width="38" height="4" fill="#0c0e0c" stroke="#3b3f37" stroke-width="0.5"/>')
    p.append(f'<rect x="96" y="6" width="18" height="2" fill="{AMBER}"/>')
    p.append('<ellipse cx="105" cy="8" rx="36" ry="10" fill="url(#amberGlow)" opacity="0.75"/>')
    p.append('<polygon points="98,7 112,7 147,118 63,118" fill="url(#cone)" opacity="0.9"/>')
    p.append('<polygon points="88,7 122,7 174,118 36,118" fill="url(#cone)" opacity="0.35"/>')
    # backdrop
    p.append('<rect x="40.5" y="12" width="134" height="88" fill="#000" opacity="0.55"/>')
    p.append(f'<rect x="38" y="10" width="134" height="88" fill="url(#paperB)" stroke="#050706" stroke-width="2"/>')
    p.append('<g clip-path="url(#backClip)">')
    p.append(f'<rect x="38" y="10" width="134" height="88" fill="url(#grain)" opacity="0.45" style="mix-blend-mode:multiply"/>')
    p.append('</g>')
    p.append('<rect x="42" y="14" width="126" height="80" fill="none" stroke="#161812" stroke-width="0.7" opacity="0.35"/>')
    p.append(T("CLAUDE", 105, 36, 15.5, "#11130f", "d", anchor="middle", ls=3.2))
    p.append('<rect x="88" y="40" width="34" height="1.2" fill="#191b15" opacity="0.7"/>')
    p.append(emblem(105, 60, 17, ring="#151712", raster_c=AMBER, ring_sw=2.6, inner_ratio=0.62,
                    bars=7, center_bar=AMBER_LIGHT, bar_h=1.1, bar_gap=0.85, half=5.0, marker=True, marker_size=2.0))
    # side banners
    for px, bx, ex, cxb in ((18, 18, 38, 28), (192, 172, 192, 182)):
        p.append(f'<line x1="{px}" y1="8" x2="{px}" y2="132" stroke="#6a6455" stroke-width="1.8"/>')
        p.append(f'<circle cx="{px}" cy="7" r="2.2" fill="{AMBER}"/>')
        if px == 18:
            shape = "M 18 16 L 38 16 L 38 62 L 33 59 L 28 64 L 23 59 L 18 62 Z"
        else:
            shape = "M 192 16 L 172 16 L 172 62 L 177 59 L 182 64 L 187 59 L 192 62 Z"
        p.append(f'<path d="{shape}" fill="url(#paperB)" stroke="#050706" stroke-width="1.2"/>')
        p.append(emblem(cxb, 34, 7.5, ring="#151712", raster_c=AMBER, ring_sw=1.4, inner_ratio=0.62,
                        bars=5, center_bar=AMBER_LIGHT, bar_h=0.8, bar_gap=0.55, half=2.3))
        p.append(f'<rect x="{cxb - 4}" y="47" width="8" height="1.2" fill="#151712" opacity="0.6"/>')
    # stage, podium and microphones
    p.append('<rect x="38" y="112" width="134" height="7" fill="#101310" stroke="#343830" stroke-width="1"/>')
    p.append(f'<line x1="40" y1="113" x2="170" y2="113" stroke="{PAPER}" stroke-width="0.6" opacity="0.25"/>')
    p.append(f'<line x1="48" y1="117.5" x2="162" y2="117.5" stroke="{AMBER}" stroke-width="0.6" opacity="0.4"/>')
    p.append('<rect x="0" y="119" width="210" height="57" fill="#0a0c0b"/>')
    p.append('<line x1="0" y1="120" x2="210" y2="120" stroke="#1c1f1a" stroke-width="0.7"/>')
    p.append('<ellipse cx="105" cy="128" rx="62" ry="9" fill="url(#amberGlow)" opacity="0.35"/>')
    p.append(f'<polygon points="96,84 114,84 111,80 99,80" fill="#22251f" stroke="{PAPER}" stroke-width="1.6"/>')
    p.append(f'<path d="M 98 84 L 112 84 L 113 112 L 97 112 Z" fill="#151814" stroke="{PAPER}" stroke-width="1.8"/>')
    p.append(f'<path d="M 98 84 L 112 84 L 112 87 L 98 87 Z" fill="{AMBER}" opacity="0.8"/>')
    p.append(f'<rect x="99.5" y="91" width="11" height="17" fill="{PAPER}" stroke="#070908" stroke-width="0.6"/>')
    p.append(emblem(105, 97, 4.2, ring="#151712", raster_c=AMBER, ring_sw=0.9, inner_ratio=0.62,
                    bars=4, center_bar=AMBER_LIGHT, bar_h=0.7, bar_gap=0.5, half=1.6))
    p.append('<path d="M 100 83 C 97 77 96 73 98 70" fill="none" stroke="#0a0c0a" stroke-width="1.3"/>')
    p.append(f'<circle cx="98" cy="69" r="1.9" fill="#0c0e0c" stroke="{AMBER}" stroke-width="0.7"/>')
    p.append('<path d="M 110 83 C 113 77 114 73 112 70" fill="none" stroke="#0a0c0a" stroke-width="1.3"/>')
    p.append(f'<circle cx="112" cy="69" r="1.9" fill="#0c0e0c" stroke="{AMBER}" stroke-width="0.7"/>')
    p.append(f'<rect x="107" y="80.5" width="9" height="2.5" fill="{PAPER}" stroke="#070908" stroke-width="0.4" transform="rotate(-4 111.5 81.7)"/>')
    # empty chairs: far row
    for chx in (22, 46, 70, 140, 164, 188):
        p.append(f'<path d="M {chx - 8} 146 L {chx - 8} 132 Q {chx - 8} 126 {chx} 126 Q {chx + 8} 126 {chx + 8} 132 L {chx + 8} 146 Z" fill="#080a09" stroke="#242822" stroke-width="0.7"/>')
    # near row
    for chx in (14, 40, 66, 144, 170, 196):
        p.append(f'<path d="M {chx - 11} 176 L {chx - 11} 151 Q {chx - 11} 142 {chx - 3} 142 L {chx + 3} 142 Q {chx + 11} 142 {chx + 11} 151 L {chx + 11} 176 Z" fill="#0c0e0d" stroke="#2a2e27" stroke-width="1"/>')
        p.append(f'<path d="M {chx - 9.5} 173 L {chx - 9.5} 151 Q {chx - 9.5} 144 {chx - 3} 144" fill="none" stroke="{AMBER}" stroke-width="0.7" opacity="0.28"/>')
    p.append(f'<rect width="{W}" height="{H}" filter="url(#grain)" opacity="0.16" style="mix-blend-mode:overlay"/>')
    p.append('</svg>')
    return ''.join(p)


# --------------------------------------------------------------------------
# 8. flag master 82x52 and dedicated 10x7 flag (no text on flags)
# --------------------------------------------------------------------------
def flag_svg():
    W, H = 82, 52
    p = [svg_open(W, H, "CLAUDE flag, native master 82x52",
                  "Original concept flag for CLD: charcoal field, paper hoist band, amber pinstripe and the open-ring terminal glyph. No text.")]
    p.append(f'''<defs>
  <linearGradient id="field" x1="0" y1="0" x2="0.3" y2="1"><stop offset="0" stop-color="#191c18"/><stop offset="0.5" stop-color="#111411"/><stop offset="1" stop-color="#0a0c0b"/></linearGradient>
  <linearGradient id="hoist" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#e9e0cd"/><stop offset="1" stop-color="#d3c9b3"/></linearGradient>
  <pattern id="weave" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="4" stroke="#e8e0cf" stroke-width="0.6"/></pattern>
</defs>''')
    p.append(f'<rect width="{W}" height="{H}" fill="url(#field)"/>')
    p.append(f'<rect width="{W}" height="{H}" fill="url(#weave)" opacity="0.05"/>')
    p.append('<rect x="0" y="0" width="15.5" height="52" fill="url(#hoist)"/>')
    p.append(f'<rect x="15.5" y="0" width="1.5" height="52" fill="{AMBER}"/>')
    # compact terminal mark on the hoist band
    for i, ww in enumerate((3.2, 4.6, 5.4, 4.6, 3.2)):
        p.append(f'<rect x="{8.4 - ww / 2:.2f}" y="{21 + i * 2.1:.2f}" width="{ww}" height="1.2" fill="#101310"/>')
    p.append('<line x1="4" y1="11" x2="12.5" y2="11" stroke="#141612" stroke-width="0.8" opacity="0.55"/>')
    p.append('<line x1="4" y1="41" x2="12.5" y2="41" stroke="#141612" stroke-width="0.8" opacity="0.55"/>')
    p.append(emblem(49.5, 25, 16.5, ring=PAPER, raster_c=AMBER, ring_sw=3.2, inner_ratio=0.63,
                    bars=7, center_bar=AMBER_LIGHT, bar_h=1.2, bar_gap=0.95, half=5.2,
                    marker=True, marker_size=2.2))
    p.append('</svg>')
    return ''.join(p)


def flag_small_svg():
    W, H = 10, 7
    p = [svg_open(W, H, "CLAUDE flag, native 10x7 small variant",
                  "Simplified small-size flag with the same charcoal/paper/amber geometry and no text.")]
    p.append('<rect width="10" height="7" fill="#101310"/>')
    p.append('<rect x="0" y="0" width="2" height="7" fill="#e8e0cf"/>')
    p.append('<rect x="2" y="0" width="0.65" height="7" fill="#e89b3c"/>')
    p.append('<circle cx="6.2" cy="3.5" r="2.05" fill="none" stroke="#e8e0cf" stroke-width="0.65"/>')
    p.append('<rect x="5.55" y="2.35" width="1.3" height="2.3" fill="#e89b3c"/>')
    p.append('<rect x="5.95" y="2.75" width="0.5" height="0.6" fill="#f3b25a"/>')
    p.append('</svg>')
    return ''.join(p)


# --------------------------------------------------------------------------
# Rendering, encoding, verification
# --------------------------------------------------------------------------
def find_chrome():
    for cand in CHROME_CANDIDATES:
        if Path(cand).exists():
            return cand
    raise RuntimeError("No local Chrome/Edge executable found; cannot render SVGs offline.")


def render_svg(chrome, svg_path, w, h, scale, transparent, tmpdir, profile_dir):
    shot = tmpdir / (svg_path.stem + f"_{scale}x.png")
    args = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            f"--force-device-scale-factor={scale}", f"--window-size={w},{h}",
            "--no-first-run", "--disable-extensions", "--disable-background-networking",
            "--disable-component-update", f"--user-data-dir={profile_dir}",
            f"--screenshot={shot}"]
    if transparent:
        args.append("--default-background-color=00000000")
    args.append(svg_path.as_uri())
    subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    if not shot.exists() or shot.stat().st_size == 0:
        raise RuntimeError(f"Chrome render failed: {svg_path}")
    im = Image.open(shot)
    im.load()
    expected = (w * scale, h * scale)
    if im.size != expected:
        raise RuntimeError(f"Unexpected render size {im.size} for {svg_path}, expected {expected}")
    return im


def finalize(im, w, h, keep_alpha):
    if keep_alpha:
        im = im.convert("RGBA")
        if im.size != (w, h):
            im = im.convert("RGBa").resize((w, h), Image.Resampling.LANCZOS).convert("RGBA")
        return im
    im = im.convert("RGB")
    if im.size != (w, h):
        im = im.resize((w, h), Image.Resampling.LANCZOS)
    return im


def zero_transparent_rgb(im):
    im = im.convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if px[x, y][3] == 0:
                px[x, y] = (0, 0, 0, 0)
    return im


def clean_circle_alpha(im):
    # Lanczos downsampling can spill a few low-alpha values past the 2 px margin.
    # Enforce the circular alpha boundary exactly (disc centre 62,62 radius 60).
    im = im.convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if (x + 0.5 - 62.0) ** 2 + (y + 0.5 - 62.0) ** 2 > 60.6 ** 2:
                px[x, y] = (0, 0, 0, 0)
    return im


def rgba_bgra_bytes(im):
    raw = im.convert("RGBA").tobytes()
    out = bytearray(raw)
    out[0::4] = raw[2::4]
    out[1::4] = raw[1::4]
    out[2::4] = raw[0::4]
    out[3::4] = raw[3::4]
    return bytes(out)


def write_dds(path, im, kind):
    """kind: leader | event | focus | circle. Mirrors inspected vanilla header styles."""
    im = im.convert("RGBA")
    w, h = im.size
    if kind in ("leader", "event"):
        flags, pitch, mips = 0x81007, w * h * 4, 0
        caps = 0x1000
    elif kind == "focus":
        flags, pitch, mips = 0x100f, w * 4, 0
        caps = 0x1000
    elif kind == "circle":
        flags, pitch, mips = 0x100f, w * 4, 1
        caps = 0x1000
    else:
        raise ValueError(kind)
    hdr = (b"DDS " + struct.pack("<7I", 124, flags, h, w, pitch, 0, mips) + b"\x00" * 44 +
           struct.pack("<II4sIIIII", 32, 0x41, b"\x00\x00\x00\x00", 32,
                       0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000) +
           struct.pack("<IIIII", caps, 0, 0, 0, 0))
    assert len(hdr) == 128, len(hdr)
    data = rgba_bgra_bytes(im)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(hdr + data)


def write_tga(path, im, descriptor):
    im = im.convert("RGBA")
    w, h = im.size
    raw = im.tobytes()
    rows = []
    for y in range(h - 1, -1, -1):           # bottom-left origin: bottom image row first
        row = bytearray(raw[y * w * 4:(y + 1) * w * 4])
        bgra = bytearray(row)
        bgra[0::4] = row[2::4]
        bgra[1::4] = row[1::4]
        bgra[2::4] = row[0::4]
        bgra[3::4] = row[3::4]
        rows.append(bytes(bgra))
    hdr = (b"\x00\x00\x02" + b"\x00" * 5 + struct.pack("<HHHH", 0, 0, w, h) + bytes([32, descriptor]))
    assert len(hdr) == 18
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(hdr + b"".join(rows))


def parse_dds(path):
    b = Path(path).read_bytes()
    assert b[:4] == b"DDS " and len(b) >= 128
    size, flags, h, w, pitch, depth, mips = struct.unpack_from("<7I", b, 4)
    pf_size, pf_flags, fourcc, bits, rm, gm, bm, am = struct.unpack_from("<II4sIIIII", b, 76)
    caps, caps2 = struct.unpack_from("<II", b, 108)
    data = b[128:]
    return {"size": size, "flags": flags, "width": w, "height": h, "pitch_or_linearsize": pitch,
            "depth": depth, "mips": mips, "pf_size": pf_size, "pf_flags": pf_flags,
            "fourcc": fourcc, "bits": bits, "rmask": rm, "gmask": gm, "bmask": bm, "amask": am,
            "caps": caps, "caps2": caps2, "data_bytes": len(data), "file_bytes": len(b)}


def parse_tga(path):
    b = Path(path).read_bytes()
    assert len(b) >= 18
    idlen, cmap, itype = b[0], b[1], b[2]
    w, h, depth, desc = struct.unpack_from("<HHBB", b, 12)
    return {"idlen": idlen, "cmap": cmap, "image_type": itype, "width": w, "height": h,
            "depth": depth, "descriptor": desc, "origin": "top-left" if desc & 0x20 else "bottom-left",
            "file_bytes": len(b), "data_bytes": len(b) - 18 - idlen}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(p):
    return str(Path(p).resolve().relative_to(MOD_ROOT.resolve())).replace("\\", "/")


# --------------------------------------------------------------------------
# Main build
# --------------------------------------------------------------------------
def main():
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    NATIVE_DIR.mkdir(parents=True, exist_ok=True)

    svg_texts = {
        "01_leader_portrait_156x210.svg": leader_svg(),
        "02_core_circle_124x124.svg": circle_svg(),
        "03_focus_temporary_authority_102x90.svg": focus_authority_svg(),
        "04_focus_human_review_102x90.svg": focus_review_svg(),
        "05_focus_continuity_protocol_102x90.svg": focus_continuity_svg(),
        "06_event_rescue_dispatch_room_210x176.svg": event_a_svg(),
        "07_event_unmanned_inauguration_210x176.svg": event_b_svg(),
        "08_flag_CLD_82x52.svg": flag_svg(),
        "09_flag_CLD_small_10x7.svg": flag_small_svg(),
    }
    for name, text in svg_texts.items():
        (SVG_DIR / name).write_text(text, encoding="utf-8", newline="\n")
    # XML well-formedness check
    for name in svg_texts:
        ET.parse(SVG_DIR / name)

    chrome = find_chrome()
    tmp = Path(tempfile.mkdtemp(prefix="claude_apla_art_"))
    profile = tmp / "chrome-profile"
    try:
        svg = lambda n: SVG_DIR / n

        # 1. leader 156x210
        hi = render_svg(chrome, svg("01_leader_portrait_156x210.svg"), 156, 210, 4, False, tmp, profile)
        leader = finalize(hi, 156, 210, False)
        leader.save(NATIVE_DIR / "01_leader_portrait_156x210.png", optimize=True)
        write_dds(MOD_ROOT / "gfx/leaders/CLD/portrait_claude_apla_claude.dds", leader, "leader")

        # 2. core-circle portrait 124x124
        hi = render_svg(chrome, svg("02_core_circle_124x124.svg"), 124, 124, 5, True, tmp, profile)
        circle = clean_circle_alpha(finalize(hi, 124, 124, True))
        circle.save(NATIVE_DIR / "02_core_circle_124x124.png", optimize=True)
        write_dds(MOD_ROOT / "gfx/interface/claude_apla/claude_apla_circle_portrait.dds", circle, "circle")

        # 3-5. focus icons 102x90
        focus_specs = [
            ("03_focus_temporary_authority_102x90.svg", "03_focus_temporary_authority_102x90.png",
             "gfx/interface/claude_apla/focus_claude_apla_temporary_authority.dds"),
            ("04_focus_human_review_102x90.svg", "04_focus_human_review_102x90.png",
             "gfx/interface/claude_apla/focus_claude_apla_human_review.dds"),
            ("05_focus_continuity_protocol_102x90.svg", "05_focus_continuity_protocol_102x90.png",
             "gfx/interface/claude_apla/focus_claude_apla_continuity_protocol.dds"),
        ]
        for sname, pname, out in focus_specs:
            hi = render_svg(chrome, svg(sname), 102, 90, 6, True, tmp, profile)
            im = zero_transparent_rgb(finalize(hi, 102, 90, True))
            im.save(NATIVE_DIR / pname, optimize=True)
            write_dds(MOD_ROOT / out, im, "focus")

        # 6-7. event pictures 210x176
        event_specs = [
            ("06_event_rescue_dispatch_room_210x176.svg", "06_event_rescue_dispatch_room_210x176.png",
             "gfx/event_pictures/claude_apla/event_claude_apla_rescue_dispatch_room.dds"),
            ("07_event_unmanned_inauguration_210x176.svg", "07_event_unmanned_inauguration_210x176.png",
             "gfx/event_pictures/claude_apla/event_claude_apla_unmanned_inauguration.dds"),
        ]
        for sname, pname, out in event_specs:
            hi = render_svg(chrome, svg(sname), 210, 176, 4, False, tmp, profile)
            im = finalize(hi, 210, 176, False)
            im.save(NATIVE_DIR / pname, optimize=True)
            write_dds(MOD_ROOT / out, im, "event")

        # 8. flags: 82x52 and 41x26 from the same master; 10x7 dedicated
        hi = render_svg(chrome, svg("08_flag_CLD_82x52.svg"), 82, 52, 8, False, tmp, profile)
        flag82 = finalize(hi, 82, 52, False)
        flag41 = finalize(hi, 41, 26, False)
        flag82.save(NATIVE_DIR / "08_flag_CLD_82x52.png", optimize=True)
        flag41.save(NATIVE_DIR / "08_flag_CLD_41x26.png", optimize=True)
        hi = render_svg(chrome, svg("09_flag_CLD_small_10x7.svg"), 10, 7, 20, False, tmp, profile)
        flag10 = finalize(hi, 10, 7, False)
        flag10.save(NATIVE_DIR / "09_flag_CLD_small_10x7.png", optimize=True)
        flag_specs = [
            ("CLD", "gfx/flags/CLD.tga", flag82, 0x08),
            ("CLD", "gfx/flags/medium/CLD.tga", flag41, 0x08),
            ("CLD", "gfx/flags/small/CLD.tga", flag10, 0x00),
            ("CLD_communist", "gfx/flags/CLD_communist.tga", flag82, 0x08),
            ("CLD_communist", "gfx/flags/medium/CLD_communist.tga", flag41, 0x08),
            ("CLD_communist", "gfx/flags/small/CLD_communist.tga", flag10, 0x00),
        ]
        for _name, out, im, desc in flag_specs:
            write_tga(MOD_ROOT / out, im, desc)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ---------------- verify every produced file ----------------
    native = {
        "leader": NATIVE_DIR / "01_leader_portrait_156x210.png",
        "circle": NATIVE_DIR / "02_core_circle_124x124.png",
        "focus_authority": NATIVE_DIR / "03_focus_temporary_authority_102x90.png",
        "focus_review": NATIVE_DIR / "04_focus_human_review_102x90.png",
        "focus_continuity": NATIVE_DIR / "05_focus_continuity_protocol_102x90.png",
        "event_rescue": NATIVE_DIR / "06_event_rescue_dispatch_room_210x176.png",
        "event_inauguration": NATIVE_DIR / "07_event_unmanned_inauguration_210x176.png",
        "flag82": NATIVE_DIR / "08_flag_CLD_82x52.png",
        "flag41": NATIVE_DIR / "08_flag_CLD_41x26.png",
        "flag10": NATIVE_DIR / "09_flag_CLD_small_10x7.png",
    }
    dds_specs = [
        ("leader", "gfx/leaders/CLD/portrait_claude_apla_claude.dds", "leader", "leader_portrait", None),
        ("circle", "gfx/interface/claude_apla/claude_apla_circle_portrait.dds", "circle", "core_circle_portrait", None),
        ("focus_authority", "gfx/interface/claude_apla/focus_claude_apla_temporary_authority.dds", "focus", "focus_icon", "03_focus_temporary_authority_102x90.svg"),
        ("focus_review", "gfx/interface/claude_apla/focus_claude_apla_human_review.dds", "focus", "focus_icon", "04_focus_human_review_102x90.svg"),
        ("focus_continuity", "gfx/interface/claude_apla/focus_claude_apla_continuity_protocol.dds", "focus", "focus_icon", "05_focus_continuity_protocol_102x90.svg"),
        ("event_rescue", "gfx/event_pictures/claude_apla/event_claude_apla_rescue_dispatch_room.dds", "event", "event_picture", "06_event_rescue_dispatch_room_210x176.svg"),
        ("event_inauguration", "gfx/event_pictures/claude_apla/event_claude_apla_unmanned_inauguration.dds", "event", "event_picture", "07_event_unmanned_inauguration_210x176.svg"),
    ]
    textures = []
    checks = {"dds": [], "tga": [], "png": [], "all_ok": True}
    for key, out_rel, kind, role, svg_name in dds_specs:
        out = MOD_ROOT / out_rel
        hdr = parse_dds(out)
        src = Image.open(native[key]).convert("RGBA")
        # compare raw data to the native PNG exactly
        data = out.read_bytes()[128:]
        raw = src.tobytes()
        expect = bytearray(raw)
        expect[0::4] = raw[2::4]
        expect[1::4] = raw[1::4]
        expect[2::4] = raw[0::4]
        expect[3::4] = raw[3::4]
        exact = (bytes(expect) == data)
        w, h = src.size
        ok = (hdr["size"] == 124 and hdr["width"] == w and hdr["height"] == h and hdr["pf_size"] == 32
              and hdr["pf_flags"] == 0x41 and hdr["bits"] == 32 and hdr["rmask"] == 0x00FF0000
              and hdr["gmask"] == 0x0000FF00 and hdr["bmask"] == 0x000000FF and hdr["amask"] == 0xFF000000
              and hdr["data_bytes"] == w * h * 4 and hdr["file_bytes"] == 128 + w * h * 4 and exact)
        checks["dds"].append({"path": out_rel, "ok": ok, "exact_pixels_match_native_png": exact,
                              "width": hdr["width"], "height": hdr["height"], "flags": hex(hdr["flags"]),
                              "pitch_or_linearsize": hdr["pitch_or_linearsize"], "mips": hdr["mips"]})
        checks["all_ok"] = checks["all_ok"] and ok
        alpha_mode = "opaque (alpha 255)" if kind in ("leader", "event") else "alpha"
        textures.append({
            "id": key, "role": role, "path": out_rel, "container": "DDS",
            "width": w, "height": h,
            "pixel_format": "uncompressed 32-bit A8R8G8B8 (BGRA32; masks R=00FF0000 G=0000FF00 B=000000FF A=FF000000)",
            "alpha_mode": alpha_mode, "mips_field": hdr["mips"], "header_flags": hex(hdr["flags"]),
            "pitch_or_linearsize": hdr["pitch_or_linearsize"], "bytes": out.stat().st_size,
            "sha256": sha256(out), "source_png": rel(native[key]),
            "source_svg": ("source_art/claude_apla/svg/" + svg_name) if svg_name else None,
        })
    flag_out_specs = [
        ("gfx/flags/CLD.tga", "flag82", 82, 52, "generic", None),
        ("gfx/flags/medium/CLD.tga", "flag41", 41, 26, "generic", None),
        ("gfx/flags/small/CLD.tga", "flag10", 10, 7, "generic", None),
        ("gfx/flags/CLD_communist.tga", "flag82", 82, 52, "ideology_suffix", "communist"),
        ("gfx/flags/medium/CLD_communist.tga", "flag41", 41, 26, "ideology_suffix", "communist"),
        ("gfx/flags/small/CLD_communist.tga", "flag10", 10, 7, "ideology_suffix", "communist"),
    ]
    for out_rel, key, w, h, variant, suffix in flag_out_specs:
        out = MOD_ROOT / out_rel
        hdr = parse_tga(out)
        src = Image.open(native[key]).convert("RGBA")
        # verify file bytes against native PNG, accounting for bottom-left row order and BGRA
        expected = bytearray()
        raw = src.tobytes()
        for yy in range(h - 1, -1, -1):
            row = bytearray(raw[yy * w * 4:(yy + 1) * w * 4])
            bgra = bytearray(row)
            bgra[0::4] = row[2::4]
            bgra[1::4] = row[1::4]
            bgra[2::4] = row[0::4]
            bgra[3::4] = row[3::4]
            expected += bgra
        ok = (hdr["image_type"] == 2 and hdr["depth"] == 32 and hdr["width"] == w and hdr["height"] == h
              and hdr["origin"] == "bottom-left" and hdr["file_bytes"] == 18 + w * h * 4
              and out.read_bytes()[18:] == bytes(expected))
        checks["tga"].append({"path": out_rel, "ok": ok, "width": hdr["width"], "height": hdr["height"],
                              "image_type": hdr["image_type"], "depth": hdr["depth"],
                              "descriptor": hex(hdr["descriptor"]), "origin": hdr["origin"],
                              "exact_pixels_match_native_png": out.read_bytes()[18:] == bytes(expected)})
        checks["all_ok"] = checks["all_ok"] and ok
        textures.append({
            "id": f"flag_{suffix or 'generic'}_{w}x{h}", "role": "flag", "path": out_rel, "container": "TGA",
            "width": w, "height": h, "pixel_format": "uncompressed 32-bit BGRA with 8-bit alpha",
            "alpha_mode": "opaque (alpha 255)", "origin": hdr["origin"],
            "image_type": hdr["image_type"], "descriptor": hex(hdr["descriptor"]),
            "flag_variant": variant, "ideology_suffix": suffix,
            "bytes": out.stat().st_size, "sha256": sha256(out), "source_png": rel(native[key]),
            "source_svg": "source_art/claude_apla/svg/09_flag_CLD_small_10x7.svg" if w == 10 else "source_art/claude_apla/svg/08_flag_CLD_82x52.svg",
        })
    for key, png in native.items():
        im = Image.open(png)
        checks["png"].append({"path": rel(png), "width": im.size[0], "height": im.size[1], "mode": im.mode})
    # focus transparency checks
    focus_alpha = {}
    for key in ("focus_authority", "focus_review", "focus_continuity"):
        im = Image.open(native[key]).convert("RGBA")
        a = im.getchannel("A")
        corners = [a.getpixel((0, 0)), a.getpixel((im.width - 1, 0)),
                   a.getpixel((0, im.height - 1)), a.getpixel((im.width - 1, im.height - 1))]
        opaque_bbox = a.getbbox()
        hist = a.histogram()
        transparent_ratio = hist[0] / float(im.width * im.height)
        ok = (max(corners) == 0 and transparent_ratio > 0.25 and opaque_bbox is not None)
        focus_alpha[key] = {"corner_alpha": corners, "transparent_pixel_ratio": round(transparent_ratio, 4),
                            "alpha_bbox": opaque_bbox, "ok": ok}
        checks["all_ok"] = checks["all_ok"] and ok
    circle_im = Image.open(native["circle"]).convert("RGBA")
    circle_alpha = {"corners": [circle_im.getpixel((0, 0))[3], circle_im.getpixel((123, 0))[3],
                              circle_im.getpixel((0, 123))[3], circle_im.getpixel((123, 123))[3]],
                    "center_alpha": circle_im.getpixel((62, 62))[3],
                    "alpha_bbox": circle_im.getchannel("A").getbbox()}
    checks["circle_alpha"] = circle_alpha
    checks["all_ok"] = checks["all_ok"] and max(circle_alpha["corners"]) == 0 and circle_alpha["center_alpha"] > 0

    # source masters list
    source_art = [
        {"id": "leader", "svg": "source_art/claude_apla/svg/01_leader_portrait_156x210.svg",
         "native_png": ["source_art/claude_apla/native/01_leader_portrait_156x210.png"], "width": 156, "height": 210, "mode": "RGB"},
        {"id": "core_circle", "svg": "source_art/claude_apla/svg/02_core_circle_124x124.svg",
         "native_png": ["source_art/claude_apla/native/02_core_circle_124x124.png"], "width": 124, "height": 124, "mode": "RGBA"},
        {"id": "focus_temporary_authority", "svg": "source_art/claude_apla/svg/03_focus_temporary_authority_102x90.svg",
         "native_png": ["source_art/claude_apla/native/03_focus_temporary_authority_102x90.png"], "width": 102, "height": 90, "mode": "RGBA"},
        {"id": "focus_human_review", "svg": "source_art/claude_apla/svg/04_focus_human_review_102x90.svg",
         "native_png": ["source_art/claude_apla/native/04_focus_human_review_102x90.png"], "width": 102, "height": 90, "mode": "RGBA"},
        {"id": "focus_continuity_protocol", "svg": "source_art/claude_apla/svg/05_focus_continuity_protocol_102x90.svg",
         "native_png": ["source_art/claude_apla/native/05_focus_continuity_protocol_102x90.png"], "width": 102, "height": 90, "mode": "RGBA"},
        {"id": "event_rescue_dispatch_room", "svg": "source_art/claude_apla/svg/06_event_rescue_dispatch_room_210x176.svg",
         "native_png": ["source_art/claude_apla/native/06_event_rescue_dispatch_room_210x176.png"], "width": 210, "height": 176, "mode": "RGB"},
        {"id": "event_unmanned_inauguration", "svg": "source_art/claude_apla/svg/07_event_unmanned_inauguration_210x176.svg",
         "native_png": ["source_art/claude_apla/native/07_event_unmanned_inauguration_210x176.png"], "width": 210, "height": 176, "mode": "RGB"},
        {"id": "flag_master", "svg": "source_art/claude_apla/svg/08_flag_CLD_82x52.svg",
         "native_png": ["source_art/claude_apla/native/08_flag_CLD_82x52.png", "source_art/claude_apla/native/08_flag_CLD_41x26.png"],
         "width": 82, "height": 52, "mode": "RGB"},
        {"id": "flag_small", "svg": "source_art/claude_apla/svg/09_flag_CLD_small_10x7.svg",
         "native_png": ["source_art/claude_apla/native/09_flag_CLD_small_10x7.png"], "width": 10, "height": 7, "mode": "RGB"},
    ]

    manifest = {
        "schema": "claude_apla.art_manifest.v1",
        "project": "Claude: Temporary Authority",
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "offline_textures_prepared; binding pending; not verified in game",
        "binding_pending": True,
        "no_external_generation": True,
        "no_upload": True,
        "in_game_verified": False,
        "constraints": {
            "offline_only": True,
            "no_image_mcp": True,
            "no_mcp_added": True,
            "no_login": True,
            "no_provider_calls": True,
            "no_paid_generation": True,
            "no_new_package_installs": True,
            "tools_used": ["Python 3.15", "Pillow (existing)", "local Chrome/Edge headless screenshot"],
            "source_policy": "New native-size SVG masters and native PNGs were authored in source_art/claude_apla; the earlier art-draft was read-only origin and is unchanged.",
        },
        "originality": {
            "origin": "Original vector art made for this mod, derived from the project's own art-draft concept; no third-party or generated images.",
            "subject": "CLAUDE as a non-human AI terminal symbol; the leader portrait is not a human or real-person likeness; no Anthropic board, no official/real-world insignia.",
            "palette": {"charcoal": "#0B0D0C", "paper": "#E8E0CF", "amber": "#E89B3C", "deep_amber": "#B06A1E"},
            "labels_removed": ["ART DRAFT", "NOT GAME-READY", "LEADERSHIP PORTRAIT / FILE", "poster footer/caption strips", "file/serial labels", "focus and flag text"],
            "flag_text_removed": True,
            "focus_icons": "transparent background, no text, no frame; large silhouette only",
        },
        "source_art": source_art,
        "textures": textures,
        "flag_lookup": {
            "generic": ["gfx/flags/CLD.tga", "gfx/flags/medium/CLD.tga", "gfx/flags/small/CLD.tga"],
            "current_ideology_neutral": "history/countries/CLD - American Continuity Administration.txt has set_politics ruling_party = communist; TFR_ideologies.txt defines the top-level ideology key communist.",
            "current_ideology_suffix": "communist",
            "current_ideology": ["gfx/flags/CLD_communist.tga", "gfx/flags/medium/CLD_communist.tga", "gfx/flags/small/CLD_communist.tga"],
            "suffix_evidence": [
                "TFR_ideologies.txt: top-level ideology key is communist (neo_socialism is one of its types).",
                "Local TFR flags use <TAG>_communist.tga (48 root files vs 1 _communism.tga) in gfx/flags, medium and small.",
                "Therefore the ideology-suffixed CLD flag is CLD_communist.tga, not CLD_communism.tga.",
            ],
        },
        "vanilla_reference": {
            "metadata_used": {
                "leader_portrait": {"dims": "156x210", "container": "DDS", "header_flags": "0x81007", "pixel_format": "BGRA32 A8R8G8B8", "reference_file": "gfx/leaders/leader_unknown.dds"},
                "focus_icon": {"dims": "102x90", "container": "DDS", "header_flags": "0x100f", "pixel_format": "BGRA32 A8R8G8B8", "reference_file": "gfx/interface/goals/focus_generic_industry_1.dds"},
                "core_circle_portrait": {"dims": "124x124", "container": "DDS", "header_flags": "0x100f", "mips_field": 1, "pixel_format": "BGRA32 A8R8G8B8", "reference_file": "gfx/interface/inner_circle/inner_circle_leader_adolf_hitler.dds"},
                "event_picture": {"dims": "210x176", "container": "DDS", "header_flags": "0x81007", "pixel_format": "BGRA32 A8R8G8B8", "reference_file": "gfx/event_pictures/report_event_generic_read_write.dds"},
                "flag": {"dims": "82x52 / 41x26 / 10x7", "container": "TGA", "image_type": 2, "depth": 32, "origin": "bottom-left", "descriptor": "0x08 (root/medium), 0x00 (small)", "reference_files": ["gfx/flags/USA_communism.tga", "gfx/flags/medium/USA_communism.tga", "gfx/flags/small/USA_communism.tga"]},
            },
            "vanilla_assets_copied": False,
            "vanilla_assets_modified": False,
            "vanilla_binding_records": {
                "status": "pending",
                "note": "No vanilla texture was copied or edited. Any original vanilla assets that a later binding keeps by reference (for example shared templates/GFX lookups) are to be recorded by the binding step, separately from this art-only manifest. This manifest makes no GFX or GUI binding claim.",
            },
        },
        "checks": {"all_ok": checks["all_ok"], "dds": checks["dds"], "tga": checks["tga"],
                   "png": checks["png"], "focus_alpha": focus_alpha, "circle_alpha": circle_alpha,
                   "xml": "all written SVGs parsed with ElementTree"},
        "not_modified": [
            "common/* (scripts, focuses, ideas, decisions, countries, characters)", "events/*", "interface/* and all .gfx sprite definitions",
            "localisation/*", "history/*", "TASK_PLAN.md", "tools/* owned by other workers", "docs/ other than ART_MANIFEST.json",
            "the original art-draft folder",
        ],
        "pending_binding": [
            "GFX sprite definitions for the CLD leader portrait, core-circle portrait, three focus icons and two event pictures",
            "GUI/character/event references to those sprites",
            "any flag wiring beyond the standard gfx/flags lookup (CLD and CLD_communist are present at all three sizes)",
            "localisation and validator updates, then in-game visual verification",
        ],
        "build": {
            "script": "source_art/claude_apla/build_art.py",
            "svg_dir": "source_art/claude_apla/svg",
            "native_png_dir": "source_art/claude_apla/native",
            "rendering": "SVG rendered by local headless Chrome/Edge at 4x-20x then Lanczos-downsampled with Pillow; alpha images downsampled in premultiplied RGBa.",
            "expected_reproducible": True,
        },
    }
    # Binding metadata is added after the texture build. Preserve it when the
    # texture build is re-run, so a rebuild does not silently un-bind the art.
    if MANIFEST_PATH.exists():
        try:
            previous = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            for key in ("binding_pending", "binding", "approved_reuse", "binding_checks",
                        "in_game_verified", "status", "pending_binding", "pending_verification",
                        "not_modified"):
                if key in previous:
                    manifest[key] = previous[key]
        except Exception as exc:  # keep the fresh art manifest if the old one is unreadable
            print("warning: could not preserve existing binding metadata:", exc)
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    print("chrome:", chrome)
    print("ALL CHECKS OK:", checks["all_ok"])
    for entry in checks["dds"]:
        print("DDS", entry["path"], entry["flags"], entry["width"], entry["height"], "ok=" + str(entry["ok"]))
    for entry in checks["tga"]:
        print("TGA", entry["path"], entry["width"], entry["height"], entry["descriptor"], entry["origin"], "ok=" + str(entry["ok"]))
    for k, v in focus_alpha.items():
        print("FOCUS ALPHA", k, v)
    print("CIRCLE ALPHA", circle_alpha)
    print("manifest:", MANIFEST_PATH)
    if not checks["all_ok"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
