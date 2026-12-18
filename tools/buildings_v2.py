"""Detailed, textured landmark buildings for the Prado map (generator v2).

Approximate compositions based on the reference screenshots in ``resources``:
a sloped-roof hotel tower with a low gabled wing and a timber chalet, the Bajo
Cero lodge with its terrace and chimneys, and the plaza terminal with its
gabled bay, LED screen, service hall and A-frame annex.  Everything is emitted
as lightweight native ``CustomMapObject`` values with shared procedural meshes
and baked facade textures.  Shapes are intentionally approximate, not copies.
"""
from __future__ import annotations

import io
import math
import random

import numpy as np
from PIL import Image, ImageDraw
from shapely import affinity
from shapely.geometry import box
from shapely.ops import unary_union

from buildings import (
    _face,
    _mesh_from_faces,
    _pack_mesh,
    _surface_samples,
    _validate_clearances,
    gz_b64,
    unit_box_arrays,
    unit_gable_arrays,
)
from sector import vector


# ---------------------------------------------------------------------------
# Shared unit meshes
# ---------------------------------------------------------------------------

WEDGE_LOW = 0.74  # low end of the sloped tower, as a fraction of its high end


def unit_roof_arrays():
    """Open-ended, thin gable roof.  Ridge along Z; slopes span X; Y=0..1.

    Unlike a closed prism it leaves the triangular gable ends open so the
    timber gable wall underneath remains visible below the overhang.
    """
    t = 0.045
    top = [(-.5, 0, -.5), (-.5, 0, .5), (0, 1, .5), (0, 1, -.5),
           (.5, 0, -.5), (.5, 0, .5)]
    bot = [(x, y - t, z) for x, y, z in top]
    faces = []
    # Slopes: top (up/out) and underside (down/in).
    faces.append(_face(top, [0, 1, 2, 3], (-2, 1, 0)))
    faces.append(_face(top, [3, 2, 5, 4], (2, 1, 0)))
    faces.append(_face(bot, [0, 1, 2, 3], (2, -1, 0)))
    faces.append(_face(bot, [3, 2, 5, 4], (-2, -1, 0)))
    # Eave edges.
    faces.append(_face(top + bot, [0, 1, 7, 6], (-1, 0, 0)))
    faces.append(_face(top + bot, [4, 5, 11, 10], (1, 0, 0)))
    # Thin fascia strips at both open ends.
    faces.append(_face(top + bot, [1, 2, 8, 7], (0, 0, 1)))
    faces.append(_face(top + bot, [2, 5, 11, 8], (0, 0, 1)))
    faces.append(_face(top + bot, [0, 3, 9, 6], (0, 0, -1)))
    faces.append(_face(top + bot, [3, 4, 10, 9], (0, 0, -1)))
    return _mesh_from_faces(faces)


def unit_wedge_arrays(level_windows=False):
    """Sloped-top tower: vertical walls, full-height +X end, high=1 at +X."""
    lo = WEDGE_LOW
    corners = [
        (-.5, 0, -.5), (.5, 0, -.5), (.5, 0, .5), (-.5, 0, .5),
        (-.5, lo, -.5), (.5, 1, -.5), (.5, 1, .5), (-.5, lo, .5),
    ]
    faces = []
    # Clip the top storeys at the sloping roof instead of shearing every floor.
    v = lo if level_windows else 1
    faces.append(_face(corners, [3, 2, 6, 7], (0, 0, 1), [(0, 0), (1, 0), (1, 1), (0, v)]))
    faces.append(_face(corners, [1, 0, 4, 5], (0, 0, -1), [(0, 0), (1, 0), (1, v), (0, 1)]))
    faces.append(_face(corners, [2, 1, 5, 6], (1, 0, 0)))
    faces.append(_face(corners, [0, 3, 7, 4], (-1, 0, 0), [(0, 0), (1, 0), (1, v), (0, v)]))
    faces.append(_face(corners, [7, 6, 5, 4], (-(1 - lo), 1, 0)))
    faces.append(_face(corners, [0, 1, 2, 3], (0, -1, 0)))
    return _mesh_from_faces(faces)


# ---------------------------------------------------------------------------
# Procedural facade textures (baked as sRGB PNG in texture-library)
# ---------------------------------------------------------------------------

S = 2  # supersampling factor for the hand-drawn textures


def _c(rgb, delta=0):
    return tuple(max(0, min(255, int(round(v + delta)))) for v in rgb)


FRAME = (47, 30, 22)
GLASS = (25, 36, 49)
GLASS_SKY = (65, 92, 118)
GLASS_HI = (112, 148, 176)
WARM = (198, 143, 80)
WARM_HI = (238, 190, 112)
WARM_LO = (132, 80, 40)
WOOD_DARK = (66, 35, 23)
WOOD = (104, 53, 31)
WOOD_RED = (98, 47, 29)
WOOD_WARM = (122, 63, 37)
SNOW = (232, 239, 246)


def _rgb_lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _planks(draw, rng, x0, y0, x1, y1, base, horizontal=True, step=11, contrast=7):
    """Clapboard / board-and-batten siding, coordinates in final pixels."""
    x0, y0, x1, y1 = (int(round(v * S)) for v in (x0, y0, x1, y1))
    step = max(2, int(round(step * S)))
    dark = _c(base, -20)
    lit = _c(base, 13)
    if horizontal:
        y = y0
        while y < y1:
            h = min(step, y1 - y)
            col = _c(base, rng.randint(-contrast, contrast))
            draw.rectangle((x0, y, x1, y + h), fill=col)
            draw.line((x0, y, x1, y), fill=dark, width=max(1, S // 2))
            draw.line((x0, y + 1, x1, y + 1), fill=lit, width=1)
            for _ in range(max(1, (x1 - x0) // (28 * S))):
                gx = rng.randrange(x0, max(x0 + 1, x1))
                gw = rng.randint(6 * S, 26 * S)
                draw.line((gx, y + h // 2, min(x1, gx + gw), y + h // 2),
                          fill=_c(col, -9 if rng.random() < 0.5 else 7), width=1)
            y += step
    else:
        x = x0
        while x < x1:
            w = min(step, x1 - x)
            col = _c(base, rng.randint(-contrast, contrast))
            draw.rectangle((x, y0, x + w, y1), fill=col)
            draw.line((x, y0, x, y1), fill=dark, width=max(1, S // 2))
            draw.line((x + 1, y0, x + 1, y1), fill=lit, width=1)
            x += step


def _window(draw, rng, x0, y0, x1, y1, lit_chance=0.14, frame=FRAME,
            frame_px=2.5, mullions=1, transom=False, reflection=True):
    """Framed window with sky reflection or warm interior, coords in final px."""
    X0, Y0, X1, Y1 = (int(round(v * S)) for v in (x0, y0, x1, y1))
    f = max(2, int(round(frame_px * S)))
    draw.rectangle((X0, Y0, X1, Y1), fill=frame)
    ix0, iy0, ix1, iy1 = X0 + f, Y0 + f, X1 - f, Y1 - f
    if ix1 <= ix0 or iy1 <= iy0:
        return
    h = iy1 - iy0
    if rng.random() < lit_chance:
        draw.rectangle((ix0, iy0, ix1, iy1), fill=WARM)
        draw.rectangle((ix0, iy0, ix1, iy0 + int(h * 0.42)), fill=WARM_HI)
        draw.rectangle((ix0, iy0 + int(h * 0.72), ix1, iy1), fill=WARM_LO)
        # A couple of interior silhouettes (lamps/furniture).
        for _ in range(rng.randint(1, 2)):
            bw = rng.randint(max(2, (ix1 - ix0) // 9), max(3, (ix1 - ix0) // 4))
            bh = rng.randint(max(2, h // 7), max(3, h // 3))
            bx = rng.randint(ix0 + 1, max(ix0 + 1, ix1 - bw))
            by = iy1 - bh
            draw.rectangle((bx, by, bx + bw, iy1), fill=_c(WARM_LO, -22))
    else:
        draw.rectangle((ix0, iy0, ix1, iy1), fill=GLASS)
        draw.rectangle((ix0, iy0, ix1, iy0 + int(h * 0.38)), fill=GLASS_SKY)
        if reflection:
            sw = max(2, (ix1 - ix0) // 6)
            draw.polygon(((ix0 + sw, iy1), (ix0 + sw * 3, iy0),
                          (ix0 + sw * 4, iy0), (ix0 + sw * 2, iy1)), fill=GLASS_HI)
    # Mullions and optional transom.
    for k in range(1, mullions + 1):
        xx = ix0 + (ix1 - ix0) * k // (mullions + 1)
        draw.line((xx, iy0, xx, iy1), fill=frame, width=max(1, f - 1))
    if transom:
        ty = iy0 + (iy1 - iy0) // 3
        draw.line((ix0, ty, ix1, ty), fill=frame, width=max(1, f - 1))
    # Inner highlight.
    draw.line((ix0, iy0, ix1, iy0), fill=_c(frame, 45), width=1)


def _balcony(draw, x0, x1, y, color=(58, 34, 23)):
    """A narrow balcony slab + vertical rail drawn under a window."""
    X0, X1, Y = int(x0 * S), int(x1 * S), int(y * S)
    h = max(2, int(2.4 * S))
    draw.rectangle((X0 - S, Y, X1 + S, Y + h), fill=color)
    draw.line((X0 - S, Y, X1 + S, Y), fill=_c(color, 42), width=S)
    for x in range(X0 - S, X1 + S + 1, max(3 * S, (X1 - X0) // 7)):
        draw.line((x, Y - h, x, Y), fill=color, width=max(1, S // 2))
    draw.line((X0 - S, Y - h, X1 + S, Y - h), fill=_c(color, 28), width=S)


def _finish(img, w, h):
    return img.resize((w, h), Image.Resampling.LANCZOS)


def _new(w, h, bg):
    img = Image.new("RGB", (w * S, h * S), bg)
    return img, ImageDraw.Draw(img)


def tex_hotel_tower():
    w, h = 512, 512
    rng = random.Random("HotelTower")
    img, d = _new(w, h, WOOD_RED)
    # Vertical dark metal/wood cladding with floor bands.
    d.rectangle((0, 0, w * S, h * S), fill=WOOD_RED)
    for x in range(0, w * S, 16 * S):
        d.line((x, 0, x, h * S), fill=(82, 38, 25), width=S)
    rows, cols = 8, 8
    cw, ch = w / cols, h / rows
    for r in range(rows):
        y0 = r * ch
        d.rectangle((0, y0 * S, w * S, (y0 + 3) * S), fill=(77, 34, 23))
        d.rectangle((0, (y0 + 3) * S, w * S, (y0 + 5) * S), fill=(119, 59, 37))
        for c in range(cols):
            x0 = c * cw
            # Slightly varied cladding tones and pilasters.
            d.rectangle(((x0 + 1) * S, (y0 + 5) * S, (x0 + cw - 1) * S, (y0 + ch - 1) * S),
                        fill=_c(WOOD_RED, rng.randint(-6, 6)))
            nx0, nx1 = x0 + cw * 0.18, x0 + cw * 0.82
            ny0, ny1 = y0 + ch * 0.16, y0 + ch * 0.80
            _window(d, rng, nx0, ny0, nx1, ny1, lit_chance=0.17, mullions=0,
                    frame_px=2.2)
            if rng.random() < 0.55:
                _balcony(d, nx0 - 2, nx1 + 2, ny1 + 1.4)
            # Small side window/marker in some bays.
            if c in (0, cols - 1) and r % 2 == 0:
                _window(d, rng, x0 + 2, ny0 + ch * 0.12, x0 + 6, ny0 + ch * 0.42,
                        lit_chance=0.10, frame_px=1.4)
            d.line(((x0 + cw) * S, y0 * S, (x0 + cw) * S, (y0 + ch) * S),
                   fill=(72, 33, 23), width=S)
    # Top cornice.
    d.rectangle((0, 0, w * S, 10 * S), fill=(61, 29, 20))
    return _finish(img, w, h)


def tex_hotel_wing():
    w, h = 512, 256
    rng = random.Random("HotelWing")
    img, d = _new(w, h, WOOD_WARM)
    _planks(d, rng, 0, 0, w, h, WOOD_WARM, horizontal=True, step=9, contrast=6)
    rows, cols = 4, 7
    cw, ch = w / cols, h / rows
    d.rectangle((0, 0, w * S, 9 * S), fill=WOOD_DARK)
    d.rectangle((0, (h - 7) * S, w * S, h * S), fill=(74, 40, 27))
    for r in range(rows):
        y0 = r * ch
        for c in range(cols):
            x0 = c * cw
            nx0, nx1 = x0 + cw * 0.18, x0 + cw * 0.82
            ny0, ny1 = y0 + ch * 0.17, y0 + ch * 0.76
            _window(d, rng, nx0, ny0, nx1, ny1, lit_chance=0.15, frame_px=2.0,
                    mullions=1, transom=True)
            if r in (0, 1, 2):
                _balcony(d, nx0 - 1.5, nx1 + 1.5, ny1 + 1.2)
            if c == 0:
                d.rectangle((x0 * S, y0 * S, (x0 + 3) * S, (y0 + ch) * S), fill=(74, 38, 25))
    return _finish(img, w, h)


def tex_chalet():
    w, h = 512, 256
    rng = random.Random("Chalet")
    img, d = _new(w, h, WOOD)
    _planks(d, rng, 0, 0, w, h, WOOD, horizontal=True, step=12, contrast=7)
    rows, cols = 3, 4
    cw, ch = w / cols, h / rows
    for c in range(cols):
        x = c * cw
        d.rectangle((x * S, 0, (x + 5) * S, h * S), fill=WOOD_DARK)
    d.rectangle((0, 0, w * S, 10 * S), fill=WOOD_DARK)
    for r in range(rows):
        y0 = r * ch
        for c in range(cols):
            x0 = c * cw
            nx0, nx1 = x0 + cw * 0.16, x0 + cw * 0.84
            ny0, ny1 = y0 + ch * 0.18, y0 + ch * 0.80
            _window(d, rng, nx0, ny0, nx1, ny1, lit_chance=0.22, frame_px=3.0,
                    mullions=1, transom=(r != 2))
            if r in (0, 1):
                _balcony(d, nx0 - 2, nx1 + 2, ny1 + 1.6, color=(48, 29, 20))
    d.rectangle((0, (h - 8) * S, w * S, h * S), fill=(54, 30, 20))
    return _finish(img, w, h)


def tex_gable_wood():
    w, h = 256, 256
    rng = random.Random("GableWood")
    img, d = _new(w, h, WOOD_WARM)
    _planks(d, rng, 0, 0, w, h, WOOD_WARM, horizontal=True, step=11, contrast=8)
    for x in range(0, w, 48):
        d.line((x * S, 0, x * S, h * S), fill=WOOD_DARK, width=2 * S)
        d.line(((x + 1) * S, 0, (x + 1) * S, h * S), fill=_c(WOOD_WARM, 18), width=1)
    return _finish(img, w, h)


def tex_bajo_lodge():
    w, h = 512, 256
    rng = random.Random("BajoLodge")
    img, d = _new(w, h, WOOD_WARM)
    _planks(d, rng, 0, 0, w, h, WOOD_WARM, horizontal=True, step=11, contrast=7)
    d.rectangle((0, 0, w * S, 8 * S), fill=WOOD_DARK)
    # Upper small windows and heavy timber posts.
    cols = 5
    cw = w / cols
    for c in range(cols):
        x0 = c * cw
        _window(d, rng, x0 + cw * 0.30, 32, x0 + cw * 0.70, 62, lit_chance=0.25,
                frame_px=2.0, mullions=1)
        d.rectangle((x0 * S, 0, (x0 + 5) * S, h * S), fill=(74, 39, 25))
    # Ground-level glazing and covered restaurant front.
    _planks(d, rng, 0, 78, w, 222, (92, 47, 28), horizontal=True, step=10, contrast=5)
    d.rectangle((0, 74 * S, w * S, 80 * S), fill=WOOD_DARK)
    bays = 6
    bw = w / bays
    for b in range(bays):
        x0 = b * bw
        nx0, nx1 = x0 + 10, x0 + bw - 10
        _window(d, rng, nx0, 92, nx1, 212, lit_chance=0.55, frame_px=3.2,
                mullions=2, transom=True)
        if b:
            d.rectangle(((x0 - 4) * S, 74 * S, (x0 + 4) * S, 228 * S), fill=(66, 35, 23))
    # Low dark base.
    d.rectangle((0, 222 * S, w * S, h * S), fill=(56, 31, 21))
    d.line((0, 222 * S, w * S, 222 * S), fill=(118, 76, 48), width=S)
    return _finish(img, w, h)


def tex_bajo_annex():
    w, h = 512, 256
    rng = random.Random("BajoAnnex")
    img, d = _new(w, h, (105, 55, 32))
    _planks(d, rng, 0, 0, w, h, (105, 55, 32), horizontal=True, step=11, contrast=7)
    rows, cols = 2, 4
    cw, ch = w / cols, h / rows
    d.rectangle((0, 0, w * S, 8 * S), fill=(65, 34, 23))
    for r in range(rows):
        y0 = r * ch
        for c in range(cols):
            x0 = c * cw
            nx0, nx1 = x0 + cw * 0.20, x0 + cw * 0.80
            if r == 1 and c == 1:
                # Service door.
                d.rectangle((nx0 * S, (y0 + 16) * S, nx1 * S, (y0 + ch - 8) * S),
                            fill=(52, 31, 22))
                d.rectangle(((nx0 + 5) * S, (y0 + 22) * S, (nx1 - 5) * S,
                             (y0 + ch - 10) * S), fill=(124, 68, 38))
                d.rectangle(((nx0 + 8) * S, (y0 + 26) * S, (nx1 - 8) * S,
                             (y0 + 62) * S), fill=GLASS)
            else:
                _window(d, rng, nx0, y0 + ch * 0.20, nx1, y0 + ch * 0.74,
                        lit_chance=0.18, frame_px=2.4, mullions=1, transom=True)
    d.rectangle((0, (h - 7) * S, w * S, h * S), fill=(60, 32, 22))
    return _finish(img, w, h)


def tex_bajo_hut():
    w, h = 256, 256
    rng = random.Random("BajoHut")
    img, d = _new(w, h, (112, 59, 34))
    _planks(d, rng, 0, 0, w, h, (112, 59, 34), horizontal=True, step=11, contrast=7)
    d.rectangle((0, 0, w * S, 9 * S), fill=(64, 34, 22))
    _window(d, rng, 22, 62, 108, 152, lit_chance=0.25, frame_px=3.0,
            mullions=1, transom=True)
    # Warm wooden kiosk door.
    d.rectangle((142 * S, 62 * S, 228 * S, 218 * S), fill=(54, 32, 22))
    d.rectangle((150 * S, 70 * S, 220 * S, 218 * S), fill=(132, 73, 40))
    d.rectangle((164 * S, 86 * S, 206 * S, 142 * S), fill=GLASS)
    d.line((185 * S, 70 * S, 185 * S, 218 * S), fill=(78, 42, 26), width=2 * S)
    d.rectangle((0, 218 * S, w * S, h * S), fill=(58, 32, 22))
    return _finish(img, w, h)


def tex_bajo_bay():
    w, h = 256, 256
    rng = random.Random("BajoBay")
    img, d = _new(w, h, (116, 62, 36))
    _planks(d, rng, 0, 0, w, h, (116, 62, 36), horizontal=True, step=10, contrast=6)
    d.rectangle((0, 0, w * S, 8 * S), fill=(65, 34, 23))
    cols = 3
    cw = w / cols
    for c in range(cols):
        x0 = c * cw
        _window(d, rng, x0 + 12, 42, x0 + cw - 12, 146, lit_chance=0.35,
                frame_px=2.6, mullions=1, transom=True)
        _window(d, rng, x0 + 12, 160, x0 + cw - 12, 224, lit_chance=0.65,
                frame_px=2.4, mullions=2)
    d.rectangle((0, 232 * S, w * S, h * S), fill=(58, 32, 22))
    return _finish(img, w, h)


def tex_hotel_podium():
    w, h = 512, 256
    rng = random.Random("HotelPodium")
    img, d = _new(w, h, (66, 38, 26))
    _planks(d, rng, 0, 0, w, h, (76, 42, 28), horizontal=True, step=11, contrast=5)
    d.rectangle((0, 0, w * S, 10 * S), fill=(50, 28, 20))
    cols = 7
    cw = w / cols
    for c in range(cols):
        x0 = c * cw
        _window(d, rng, x0 + 9, 44, x0 + cw - 9, 214, lit_chance=0.45,
                frame_px=3.0, mullions=2, transom=True)
        if c:
            d.rectangle(((x0 - 4) * S, 30 * S, (x0 + 4) * S, 228 * S), fill=(52, 29, 20))
    d.rectangle((0, 224 * S, w * S, h * S), fill=(47, 28, 20))
    d.line((0, 120 * S, w * S, 120 * S), fill=(50, 28, 20), width=3 * S)
    return _finish(img, w, h)


def tex_hotel_stair():
    w, h = 256, 512
    rng = random.Random("HotelStair")
    img, d = _new(w, h, (88, 40, 26))
    _planks(d, rng, 0, 0, w, h, (88, 40, 26), horizontal=False, step=14, contrast=5)
    d.rectangle((0, 0, 10 * S, h * S), fill=(64, 30, 21))
    d.rectangle((w * S - 10 * S, 0, w * S, h * S), fill=(64, 30, 21))
    d.rectangle((w * 0.34 * S, 18 * S, w * 0.66 * S, (h - 24) * S), fill=(57, 29, 21))
    n = 9
    for i in range(n):
        y0 = 26 + i * (h - 60) / n
        _window(d, rng, w * 0.40, y0, w * 0.60, y0 + (h - 60) / n * 0.58,
                lit_chance=0.22, frame_px=2.0, mullions=0)
    return _finish(img, w, h)


def tex_plaza_base():
    w, h = 512, 256
    rng = random.Random("PlazaBase")
    wall = (191, 188, 179)
    img, d = _new(w, h, wall)
    # Warm off-white ground-floor wall with subtle weathering.
    for _ in range(45):
        x, y = rng.randrange(w), rng.randrange(h)
        rw, rh = rng.randrange(4, 22), rng.randrange(3, 14)
        d.rectangle((x * S, y * S, min(w, x + rw) * S, min(h, y + rh) * S),
                    fill=_c(wall, rng.choice((-8, -4, 5, 9))))
    for y in (30, 70, 228):
        d.line((0, y * S, w * S, y * S), fill=(158, 155, 147), width=S)
    cols = 6
    cw = w / cols
    for c in range(cols):
        x0 = c * cw
        px0, px1 = x0 + 6, x0 + cw - 6
        # Shopfront glazing and door in a dark frame.
        d.rectangle((px0 * S, 86 * S, px1 * S, 234 * S), fill=FRAME)
        inner0, inner1 = px0 + 4, px1 - 4
        _window(d, rng, inner0, 92, inner1, 230, lit_chance=0.42,
                frame_px=2.4, mullions=1, transom=True)
        # Dark door/entry between panes on some bays.
        if c in (0, 2, 4):
            mx = (inner0 + inner1) / 2
            d.rectangle(((mx - 10) * S, 150 * S, (mx + 10) * S, 230 * S),
                        fill=(39, 34, 30))
            d.rectangle(((mx - 7) * S, 158 * S, (mx + 7) * S, 222 * S),
                        fill=(70, 93, 112))
        # Blue sign band above the shopfront.
        d.rectangle(((px0 + 4) * S, 56 * S, (px1 - 4) * S, 78 * S), fill=(20, 76, 142))
        for k in range(3):
            bx = px0 + 12 + k * 18
            if bx + 10 < px1:
                d.rectangle((bx * S, 64 * S, (bx + 10) * S, 70 * S), fill=(230, 236, 242))
        # Small blue logo/square.
        d.rectangle(((px1 - 18) * S, 62 * S, (px1 - 8) * S, 72 * S), fill=(238, 193, 77))
    d.rectangle((0, 236 * S, w * S, h * S), fill=(118, 114, 106))
    d.line((0, 236 * S, w * S, 236 * S), fill=(144, 140, 132), width=2 * S)
    return _finish(img, w, h)


def tex_plaza_main():
    w, h = 512, 256
    rng = random.Random("PlazaMain")
    brown = (99, 55, 36)
    img, d = _new(w, h, brown)
    _planks(d, rng, 0, 0, w, h, brown, horizontal=True, step=10, contrast=7)
    d.rectangle((0, 0, w * S, 10 * S), fill=(65, 36, 25))
    d.rectangle((0, (h - 12) * S, w * S, h * S), fill=(70, 39, 27))
    for x in range(0, w, 72):
        d.rectangle((x * S, 0, (x + 4) * S, h * S), fill=(76, 42, 28))
    # Subtle vent slots like the upper terminal wall.
    for x in (46, 132, 386, 456):
        for k in range(3):
            d.rectangle(((x + k * 8) * S, 176 * S, (x + k * 8 + 5) * S, 199 * S),
                        fill=(48, 29, 21))
    return _finish(img, w, h)


def tex_plaza_bay():
    w, h = 256, 256
    rng = random.Random("PlazaBay")
    brown = (104, 65, 45)
    img, d = _new(w, h, brown)
    _planks(d, rng, 0, 0, w, h, brown, horizontal=True, step=10, contrast=6)
    d.rectangle((0, 0, w * S, 10 * S), fill=(66, 40, 29))
    # Upper transom row and three big second-floor windows.
    cols = 3
    cw = w / cols
    for c in range(cols):
        x0 = c * cw
        _window(d, rng, x0 + 10, 25, x0 + cw - 10, 47, lit_chance=0.25,
                frame_px=2.0, mullions=1)
        _window(d, rng, x0 + 10, 60, x0 + cw - 10, 214, lit_chance=0.28,
                frame_px=3.2, mullions=1)
    d.rectangle((0, 222 * S, w * S, 236 * S), fill=(70, 42, 29))
    d.rectangle((0, 236 * S, w * S, h * S), fill=(88, 52, 35))
    return _finish(img, w, h)


def tex_plaza_bay_base():
    w, h = 256, 256
    rng = random.Random("PlazaBayBase")
    wall = (214, 213, 207)
    img, d = _new(w, h, wall)
    d.rectangle((0, 0, w * S, 14 * S), fill=(150, 146, 138))
    # Central double glass door flanked by glazed panels.
    for x0, x1 in ((22, 68), (80, 176), (188, 234)):
        _window(d, rng, x0, 54, x1, 232, lit_chance=0.20, frame_px=3.0,
                mullions=1, transom=True)
    d.line((128 * S, 54 * S, 128 * S, 232 * S), fill=FRAME, width=3 * S)
    # Small dark header signs over the entry.
    d.rectangle((84 * S, 24 * S, 172 * S, 45 * S), fill=(54, 46, 38))
    for k in range(3):
        d.rectangle(((92 + k * 26) * S, 32 * S, (110 + k * 26) * S, 37 * S),
                    fill=(207, 189, 153))
    d.rectangle((0, 236 * S, w * S, h * S), fill=(122, 118, 111))
    return _finish(img, w, h)


def tex_plaza_gallery():
    w, h = 512, 256
    rng = random.Random("PlazaGallery")
    brown = (102, 57, 37)
    white = (205, 202, 193)
    img, d = _new(w, h, brown)
    split = 166
    _planks(d, rng, 0, 0, w, split, brown, horizontal=True, step=10, contrast=6)
    _planks(d, rng, 0, split, w, h, white, horizontal=True, step=14, contrast=4)
    d.rectangle((0, 0, w * S, 10 * S), fill=(64, 35, 24))
    d.rectangle((0, split * S, w * S, (split + 8) * S), fill=(68, 39, 27))
    # Row of tiny square windows on the upper timber band.
    for c in range(12):
        x = 16 + c * 40
        _window(d, rng, x, 72, x + 16, 94, lit_chance=0.10, frame_px=1.8, mullions=0)
    # Larger window/door near the right end.
    _window(d, rng, 432, 92, 484, 140, lit_chance=0.2, frame_px=2.4, mullions=1)
    # Lower white wall with small square service windows.
    for c in range(15):
        x = 16 + c * 32
        _window(d, rng, x, split + 42, x + 12, split + 64, lit_chance=0.10,
                frame_px=1.8, mullions=0)
    # A door and a blue plaque near the base.
    d.rectangle((364 * S, (split + 34) * S, 390 * S, (h - 6) * S), fill=(98, 56, 36))
    d.rectangle((296 * S, 204 * S, 334 * S, 222 * S), fill=(23, 86, 156))
    d.rectangle((0, (h - 8) * S, w * S, h * S), fill=(136, 133, 125))
    return _finish(img, w, h)


def tex_plaza_white():
    w, h = 512, 256
    rng = random.Random("PlazaWhite")
    wall = (216, 215, 208)
    img, d = _new(w, h, wall)
    for _ in range(40):
        x, y = rng.randrange(w), rng.randrange(h)
        rw, rh = rng.randrange(3, 16), rng.randrange(2, 10)
        d.rectangle((x * S, y * S, min(w, x + rw) * S, min(h, y + rh) * S),
                    fill=_c(wall, rng.choice((-7, -3, 4, 7))))
    d.rectangle((0, 0, w * S, 8 * S), fill=(150, 146, 138))
    for c in range(5):
        x0 = 22 + c * 96
        _window(d, rng, x0, 70, x0 + 68, 212, lit_chance=0.15, frame_px=2.8,
                mullions=1, transom=True)
    d.rectangle((0, 220 * S, w * S, h * S), fill=(126, 121, 113))
    return _finish(img, w, h)


def tex_plaza_annex():
    w, h = 512, 256
    rng = random.Random("PlazaAnnex")
    brown = (109, 63, 40)
    img, d = _new(w, h, brown)
    _planks(d, rng, 0, 0, w, h, brown, horizontal=True, step=11, contrast=7)
    d.rectangle((0, 0, w * S, 10 * S), fill=(65, 37, 25))
    cols = 4
    cw = w / cols
    for c in range(cols):
        x0 = c * cw
        _window(d, rng, x0 + 13, 32, x0 + cw - 13, 88, lit_chance=0.18,
                frame_px=2.0, mullions=1, transom=True)
        _window(d, rng, x0 + 13, 110, x0 + cw - 13, 214, lit_chance=0.30,
                frame_px=2.8, mullions=1)
        if c:
            d.rectangle(((x0 - 4) * S, 20 * S, (x0 + 4) * S, 228 * S), fill=(71, 40, 27))
    d.rectangle((0, 228 * S, w * S, h * S), fill=(69, 39, 26))
    return _finish(img, w, h)


def tex_window_glass():
    w, h = 256, 256
    img, d = _new(w, h, GLASS)
    d.rectangle((0, 0, w * S, h * S), fill=FRAME)
    for i, x0 in enumerate((12, 132)):
        for j, y0 in enumerate((12, 132)):
            _window(d, random.Random(f"glass{i}{j}"), x0, y0, x0 + 112, y0 + 112,
                    lit_chance=0.0, frame_px=3.0, mullions=1)
    d.line((128 * S, 0, 128 * S, h * S), fill=FRAME, width=12 * S)
    d.line((0, 128 * S, w * S, 128 * S), fill=FRAME, width=12 * S)
    return _finish(img, w, h)


def tex_screen_led():
    w, h = 512, 256
    rng = random.Random("ScreenLed")
    img, d = _new(w, h, (10, 17, 30))
    colours = [(25, 186, 218), (236, 68, 104), (247, 165, 48), (74, 203, 122),
               (75, 112, 224), (231, 91, 196), (242, 224, 96), (38, 142, 224)]
    # Three loose video panels with bright blocks.
    for panel in range(3):
        px0 = 22 + panel * 160
        px1 = px0 + 146
        d.rectangle((px0 * S, 26 * S, px1 * S, 230 * S), fill=(19, 30, 52))
        for _ in range(12):
            bx = rng.randint(px0 + 4, px1 - 28)
            by = rng.randint(32, 204)
            bw = rng.randint(14, 54)
            bh = rng.randint(10, 40)
            col = rng.choice(colours)
            d.rectangle((bx * S, by * S, min(px1 - 2, bx + bw) * S,
                         min(226, by + bh) * S), fill=col)
        # Bright vertical figure / highlight.
        fx = rng.randint(px0 + 30, px1 - 40)
        d.rectangle((fx * S, 92 * S, (fx + 20) * S, 190 * S), fill=_c(rng.choice(colours), 45))
        d.ellipse(((fx + 4) * S, 70 * S, (fx + 16) * S, 88 * S), fill=(245, 222, 185))
        d.rectangle((px0 * S, 24 * S, px1 * S, 29 * S), fill=(60, 87, 114))
    # Dark video-wall seams and border.
    for x in (14, 172, 332, 492):
        d.line((x * S, 14 * S, x * S, 242 * S), fill=(8, 12, 20), width=4 * S)
    d.rectangle((0, 0, w * S, 14 * S), fill=(9, 12, 18))
    d.rectangle((0, 242 * S, w * S, h * S), fill=(9, 12, 18))
    return _finish(img, w, h)


def tex_sign_blue():
    w, h = 256, 64
    rng = random.Random("SignBlue")
    img, d = _new(w, h, (18, 80, 150))
    d.rectangle((0, 0, w * S, h * S), fill=(18, 80, 150))
    d.rectangle((0, 0, w * S, 8 * S), fill=(31, 109, 190))
    d.rectangle((0, (h - 7) * S, w * S, h * S), fill=(13, 60, 116))
    # Abstract white lettering blocks.
    x = 20
    for width in (26, 8, 22, 30, 10, 24):
        d.rectangle((x * S, 20 * S, (x + width) * S, 44 * S), fill=(232, 239, 245))
        x += width + 8
    d.ellipse((214 * S, 16 * S, 244 * S, 46 * S), fill=(245, 190, 69))
    return _finish(img, w, h)


def tex_banner_blue():
    w, h = 512, 96
    rng = random.Random("BannerBlue")
    img, d = _new(w, h, (18, 102, 186))
    for x in range(0, w, 8):
        t = x / w
        col = (18 + int(18 * math.sin(t * 12)), 102 + int(28 * math.sin(t * 9 + 1)),
               186 + int(25 * math.cos(t * 8)))
        d.rectangle((x * S, 0, (x + 8) * S, h * S), fill=col)
    # White wave band and abstract logo blocks, like the Bajo Cero wrap.
    d.polygon(((0, 70 * S), (w * S, 58 * S), (w * S, 80 * S), (0, 88 * S)),
              fill=(225, 239, 249))
    for i in range(9):
        x = 26 + i * 54 + rng.randint(-6, 6)
        d.rectangle((x * S, 22 * S, (x + 28) * S, 44 * S), fill=(240, 246, 250))
        if i % 3 == 1:
            d.rectangle((x * S, 22 * S, (x + 12) * S, 44 * S), fill=(245, 190, 69))
    d.rectangle((0, 0, w * S, 6 * S), fill=(14, 78, 146))
    d.rectangle((0, (h - 6) * S, w * S, h * S), fill=(13, 75, 140))
    return _finish(img, w, h)


def tex_roof_snow():
    w, h = 256, 256
    rng = random.Random("RoofSnow")
    img, d = _new(w, h, SNOW)
    for _ in range(160):
        x, y = rng.randrange(w), rng.randrange(h)
        rw, rh = rng.randrange(8, 46), rng.randrange(3, 16)
        delta = rng.choice((-14, -8, -4, 5, 9))
        d.ellipse((x * S, y * S, min(w, x + rw) * S, min(h, y + rh) * S),
                  fill=_c(SNOW, delta))
    for _ in range(24):
        x = rng.randrange(w)
        d.line((x * S, 0, (x + rng.randint(-25, 25)) * S, h * S),
               fill=_c(SNOW, -10), width=S)
    return _finish(img, w, h)


def tex_roof_dark():
    w, h = 256, 256
    rng = random.Random("RoofDark")
    base = (55, 57, 61)
    img, d = _new(w, h, base)
    for y in range(0, h, 18):
        d.rectangle((0, y * S, w * S, (y + 1) * S), fill=(35, 37, 41))
        d.line((0, (y + 1) * S, w * S, (y + 1) * S), fill=(75, 78, 83), width=1)
    for x in range(12, w, 36):
        d.line((x * S, 0, x * S, h * S), fill=(43, 45, 49), width=S)
    for _ in range(40):
        x, y = rng.randrange(w), rng.randrange(h)
        d.rectangle((x * S, y * S, min(w, x + rng.randrange(3, 10)) * S,
                     min(h, y + rng.randrange(2, 6)) * S),
                    fill=rng.choice(((48, 50, 54), (64, 66, 70))))
    return _finish(img, w, h)


TEXTURE_BUILDERS = {
    "FacadeHotelTower": tex_hotel_tower,
    "FacadeHotelWing": tex_hotel_wing,
    "FacadeHotelPodium": tex_hotel_podium,
    "FacadeHotelStair": tex_hotel_stair,
    "FacadeChalet": tex_chalet,
    "FacadeGableWood": tex_gable_wood,
    "FacadeBajoLodge": tex_bajo_lodge,
    "FacadeBajoAnnex": tex_bajo_annex,
    "FacadeBajoHut": tex_bajo_hut,
    "FacadeBajoBay": tex_bajo_bay,
    "FacadePlazaBase": tex_plaza_base,
    "FacadePlazaMain": tex_plaza_main,
    "FacadePlazaBay": tex_plaza_bay,
    "FacadePlazaBayBase": tex_plaza_bay_base,
    "FacadePlazaGallery": tex_plaza_gallery,
    "FacadePlazaWhite": tex_plaza_white,
    "FacadePlazaAnnex": tex_plaza_annex,
    "ScreenLed": tex_screen_led,
    "SignBlue": tex_sign_blue,
    "BannerBlue": tex_banner_blue,
    "RoofSnow": tex_roof_snow,
    "RoofDark": tex_roof_dark,
    "WindowGlass": tex_window_glass,
}


def _pack_texture(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return {
        "format": 4,
        "width": img.width,
        "height": img.height,
        "encoding": "png",
        "linear": False,
        "mipmaps": True,
        "compression": 0,
        "data": gz_b64(buf.getvalue()),
    }


# ---------------------------------------------------------------------------
# Materials (CustomMapObjectMaterialData-compatible dicts)
# ---------------------------------------------------------------------------

def _material_dict(spec, prefix):
    color = spec.get("base_color", [1.0, 1.0, 1.0, 1.0])
    emission = spec.get("emission_color", [0.0, 0.0, 0.0, 1.0])

    def ref(key):
        name = spec.get(key)
        return prefix + name if name else ""

    base = ref("texture")
    emis = base if spec.get("emission_from_base") else ref("emission_texture")
    return {
        "base-tex": base,
        "metallic-tex": ref("metallic_texture"),
        "roughness-tex": ref("roughness_texture"),
        "normal-tex": ref("normal_texture"),
        "emission-tex": emis,
        "render-mode": 0,
        "alpha-cutoff": 0.5,
        "tiling-x": float(spec.get("tiling_x", 1.0)),
        "tiling-y": float(spec.get("tiling_y", 1.0)),
        "offset-x": float(spec.get("offset_x", 0.0)),
        "offset-y": float(spec.get("offset_y", 0.0)),
        "cull-mode": 2,
        "base-color-r": float(color[0]),
        "base-color-g": float(color[1]),
        "base-color-b": float(color[2]),
        "base-color-a": float(color[3]),
        "emission-color-r": float(emission[0]),
        "emission-color-g": float(emission[1]),
        "emission-color-b": float(emission[2]),
        "metallic": float(spec.get("metallic", 0.0)),
        "smoothness": float(spec.get("smoothness", 0.3)),
        "lit": True,
    }


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

MESH_BUILDERS = {
    "box": unit_box_arrays,
    "roof": unit_roof_arrays,
    "gable": unit_gable_arrays,
    "wedge": unit_wedge_arrays,
}


class _Draft:
    def __init__(self, terrain, powder, spec, style, materials):
        self.terrain = terrain
        self.powder = powder
        self.spec = spec
        self.style = style
        self.materials = materials
        self.kind = spec["type"]
        self.name = spec["name"]
        self.x, self.z = map(float, spec["center_xz"])
        self.yaw = float(spec.get("yaw", 0.0))
        self.W, self.D = map(float, spec["size_m"])
        self.factor = spec.get("scale", 1)
        self.wall = float(spec["wall_m"])
        self.roof_h = float(spec["roof_m"])
        self.front_z = int(spec.get("front_z", 1))
        self.overhang = float(style.get("overhang_m", 0.9))
        self.parts = []
        self.colliders = []
        self.lib = set()
        self.texture_keys = set()
        self.used_materials = set()
        self.base_y = 0.0
        self.footprint = None

    # --- coordinate helpers -------------------------------------------------
    def _world(self, lx, ly, lz):
        lx, ly, lz = lx*self.factor, ly*self.factor, lz*self.factor
        a = math.radians(self.yaw)
        c, s = math.cos(a), math.sin(a)
        return (self.x + lx * c + lz * s,
                self.base_y + ly,
                self.z - lx * s + lz * c)

    def _local_polygon(self, rect):
        """World XZ polygon of a rectangle (cx, cz, sx, sz) in building frame."""
        cx, cz, sx, sz = (v*self.factor for v in rect)
        poly = box(cx - sx / 2, cz - sz / 2, cx + sx / 2, cz + sz / 2)
        poly = affinity.rotate(poly, -self.yaw, origin=(0, 0))
        return affinity.translate(poly, self.x, self.z)

    def _polygon_snow_max(self, poly):
        hs, al = _surface_samples(self.terrain, self.powder, poly)
        return float((hs + al).max())

    def _world_footprint(self, rects):
        return unary_union([self._local_polygon(r) for r in rects])

    # --- parts --------------------------------------------------------------
    def _add_part(self, kind, position, rotation, scale, material):
        mesh_key = self.style[{
            "box": "mesh_box", "roof": "mesh_roof",
            "gable": "mesh_gable", "wedge": "mesh_wedge",
        }[kind]]
        self.lib.add(kind)
        mat = self.materials[material]
        for k in ("base-tex", "metallic-tex", "roughness-tex", "normal-tex", "emission-tex"):
            if mat.get(k):
                self.texture_keys.add(mat[k])
        self.used_materials.add(material)
        self.parts.append({
            "mesh": mesh_key,
            **vector("local-position", *position),
            **vector("local-rotation", *rotation),
            **vector("local-scale", *(v*self.factor for v in scale)),
            "materials-count": 1,
            "materials": {"value-0": dict(mat)},
            "lod-group-index": -1,
            "lod-index": 0,
            "shadow-casting-mode": 1,
        })

    def box(self, material, lx, ly, lz, sx, sy, sz, yaw_extra=0.0, rx=0.0, rz=0.0):
        pos = self._world(lx, ly, lz)
        self._add_part("box", pos, (rx, self.yaw + yaw_extra, rz), (sx, sy, sz), material)

    def gable_roof(self, material_roof, material_snow, lx, eave_y, lz, span, ridge_len,
                   ridge_h, ridge_axis, overhang=None, snow=True, snow_inset=0.94):
        if overhang is None:
            overhang = self.overhang
        rot_y = self.yaw + (90.0 if ridge_axis == "x" else 0.0)
        size = (span + 2 * overhang, ridge_h, ridge_len + 2 * overhang)
        pos = self._world(lx, eave_y, lz)
        self._add_part("roof", pos, (0.0, rot_y, 0.0), size, material_roof)
        if snow and self.spec.get("roof_snow", True):
            s = snow_inset
            snow_size = (size[0] * s, ridge_h * s, size[2] * s)
            snow_y = eave_y + ridge_h * (1.0 - s) + 0.065
            self._add_part("roof", self._world(lx, snow_y, lz),
                           (0.0, rot_y, 0.0), snow_size, material_snow)

    def gable_wall(self, material, lx, eave_y, lz, span, ridge_len, ridge_h, ridge_axis):
        rot_y = self.yaw + (90.0 if ridge_axis == "x" else 0.0)
        size = (span * 0.992, ridge_h * 0.965, ridge_len * 0.995)
        self._add_part("gable", self._world(lx, eave_y - 0.02, lz),
                       (0.0, rot_y, 0.0), size, material)

    def sloped_tower(self, material, lx, lz, width, depth, total_height,
                     roof_dark="roof_dark", roof_snow="roof_snow",
                     slope_overhang=0.9, depth_overhang=0.8):
        """Wedge tower with a mono-pitch snow roof and exposed high end."""
        self._add_part("wedge", self._world(lx, 0.0, lz),
                       (0.0, self.yaw, 0.0), (width, total_height, depth), material)
        dy = (1.0 - WEDGE_LOW) * total_height
        angle = math.degrees(math.atan2(dy, width))
        slope_len = math.hypot(width, dy)
        nx, ny = -dy / slope_len, width / slope_len
        mid_y = (1.0 + WEDGE_LOW) * 0.5 * total_height
        # Main dark roof slab following the wedge top plane.
        dark_t = 0.26
        dark_len = slope_len + 2 * slope_overhang
        dark_dep = depth + 2 * depth_overhang
        self._add_part("box", self._world(lx + nx * dark_t / 2,
                                          mid_y + ny * dark_t / 2, lz),
                       (0.0, self.yaw, angle), (dark_len, dark_t, dark_dep), roof_dark)
        # Snow blanket inset from the eaves so a dark roof border remains.
        snow_t = 0.22
        snow_len = slope_len + slope_overhang * 0.9
        snow_dep = depth + depth_overhang * 0.9
        off = dark_t + snow_t / 2 - 0.01
        self._add_part("box", self._world(lx + nx * off, mid_y + ny * off, lz),
                       (0.0, self.yaw, angle), (snow_len, snow_t, snow_dep), roof_snow)
        return mid_y, nx, ny, angle

    def collider(self, lx, lz, sx, sz, height):
        pos = self._world(lx, height / 2, lz)
        self.colliders.append({
            "shape": 0, "surface-type": 0,
            **vector("local-position", *pos),
            **vector("local-rotation", 0.0, self.yaw, 0.0),
            **vector("local-scale", 1.0, 1.0, 1.0),
            "center-x": 0.0, "center-y": 0.0, "center-z": 0.0,
            **vector("size", sx*self.factor, height*self.factor, sz*self.factor),
            "radius": 0.0, "height": 0.0, "direction": 0, "mesh-ref": "",
        })

    def deck(self, cx, width, depth, rail_h=0.98):
        """Grounded timber terrace on the front side, with railing."""
        fz = self.front_z
        wall_face = fz * self.D / 2
        cz = wall_face + fz * depth / 2
        rect = (cx, cz, width, depth)
        poly = self._local_polygon(rect)
        top = (self._polygon_snow_max(poly) - self.base_y)/self.factor + 0.22
        top = max(top, 0.42)
        # Solid base/deck volume down to the foundation, wood-floored on top.
        self.box("deck_wood", cx, top / 2, cz, width, top, depth)
        # Front handrail and side rails.
        outer_z = wall_face + fz * depth
        self.box("trim_dark", cx, top + rail_h / 2, outer_z - fz * 0.06,
                 width - 0.15, rail_h, 0.12)
        side_z = wall_face + fz * depth / 2
        for sx in (-1, 1):
            self.box("trim_dark", cx + sx * (width / 2 - 0.08),
                     top + rail_h / 2, side_z, 0.12, rail_h, depth - 0.10)
        # Front posts.
        n = max(3, int(round(width / 4.5)) + 1)
        for i in range(n):
            px = cx - width / 2 + 0.18 + i * (width - 0.36) / (n - 1)
            self.box("trim_dark", px, top + rail_h / 2, outer_z - fz * 0.06,
                     0.14, rail_h, 0.14)
        return top, outer_z

    # --- metadata -----------------------------------------------------------
    def record(self, zone, surface_min, surface_max):
        coords = np.asarray(self.footprint.exterior.coords)
        wall_top = self.wall + self.roof_h
        if self.kind == "hotel_tower":
            wall_top = self.wall + self.roof_h
        return {
            "zone": zone, "name": self.name, "kind": self.kind,
            "center_xz": [self.x, self.z], "base_y": self.base_y,
            "top_y": self.base_y + wall_top*self.factor,
            "yaw_deg": self.yaw, "size_m": [self.W*self.factor, self.D*self.factor],
            "wall_height_m": self.wall*self.factor, "roof_height_m": self.roof_h*self.factor,
            "footprint_xz": coords.round(3).tolist(),
            "snow_surface_y": [surface_min, surface_max],
            "parts": len(self.parts), "colliders": len(self.colliders),
            "materials_used": sorted(self.used_materials),
            "textures_used": sorted(self.texture_keys),
        }


# ---------------------------------------------------------------------------
# Layout: which rectangles stick out of the main wall box (for foundation)
# ---------------------------------------------------------------------------

def _extras_for(kind, spec, d):
    W, D = d.W, d.D
    fz = d.front_z
    if kind == "bajocero_lodge":
        deck_w, deck_d = 24.0, 3.9
        deck_cx = 0.5
        bay_cx, bay_cz, bay_w, bay_d = -2.0, fz * (D / 2) + fz * 0.8, 5.2, 2.2
        # Slight overlap into the wall keeps the union a single polygon.
        deck_cz = fz * (D / 2 + deck_d / 2 - 0.10)
        return [(deck_cx, deck_cz, deck_w, deck_d),
                (bay_cx, bay_cz, bay_w, bay_d)]
    if kind == "bajocero_hut":
        return [(0.0, fz * (D / 2 + 0.65 - 0.10), 5.6, 1.3)]
    if kind == "hotel_chalet":
        return [(0.0, D / 2 + 0.80 - 0.10, 15.4, 1.6)]
    if kind == "plaza_main":
        return [(-0.6, D / 2 + 1.10, 7.5, 3.0)]
    if kind == "plaza_annex":
        return [(0.0, D / 2 + 0.80 - 0.10, 14.4, 1.6)]
    return []


# ---------------------------------------------------------------------------
# Building compositions
# ---------------------------------------------------------------------------

def _build_bajocero_lodge(d):
    W, D, wall, roof_h = d.W, d.D, d.wall, d.roof_h
    fz = d.front_z
    main_w = 21.2
    wing_w = W - main_w
    wing_cx = -W / 2 + wing_w / 2
    main_cx = W / 2 - main_w / 2
    wing_h = min(4.0, wall - 2.0)
    wing_d = 11.4
    wing_cz = 0.45

    # Main timber lodge and its wide gabled roof.
    d.box("facade_bajo_lodge", main_cx, wall / 2, 0.0, main_w, wall, D)
    d.gable_roof("roof_dark", "roof_snow", main_cx, wall - 0.02, 0.0,
                 span=D, ridge_len=main_w, ridge_h=roof_h, ridge_axis="x",
                 overhang=1.20)
    d.gable_wall("facade_gable_wood", main_cx, wall - 0.02, 0.0,
                 span=D, ridge_len=main_w, ridge_h=roof_h, ridge_axis="x")
    # Lower left wing.
    d.box("facade_bajo_annex", wing_cx, wing_h / 2, wing_cz, wing_w, wing_h, wing_d)
    d.gable_roof("roof_dark", "roof_snow", wing_cx, wing_h - 0.02, wing_cz,
                 span=wing_d, ridge_len=wing_w, ridge_h=1.9, ridge_axis="x",
                 overhang=0.95)
    d.gable_wall("facade_gable_wood", wing_cx, wing_h - 0.02, wing_cz,
                 span=wing_d, ridge_len=wing_w, ridge_h=1.9, ridge_axis="x")

    # Glazed projecting bay under the main eave.
    bay_cx = -2.0
    bay_w, bay_d = 5.2, 2.2
    bay_cz = fz * (D / 2) + fz * 0.8
    bay_h = min(4.1, wall - 1.4)
    d.box("facade_bajo_bay", bay_cx, bay_h / 2, bay_cz, bay_w, bay_h, bay_d)
    d.gable_roof("roof_dark", "roof_snow", bay_cx, bay_h - 0.02, bay_cz,
                 span=bay_w, ridge_len=bay_d, ridge_h=1.35, ridge_axis="z",
                 overhang=0.45)
    d.gable_wall("facade_gable_wood", bay_cx, bay_h - 0.02, bay_cz,
                 span=bay_w, ridge_len=bay_d, ridge_h=1.35, ridge_axis="z")

    # South-facing terrace with rail, blue wrap banners and orange kiosk.
    deck_cx, deck_w, deck_d = 0.5, 24.0, 3.9
    top, outer_z = d.deck(deck_cx, deck_w, deck_d)
    banner_z = outer_z + fz * 0.14
    for bx in (-7.9, -1.9, 4.1, 10.1):
        d.box("banner_blue", bx, top + 0.48, banner_z, 4.2, 0.62, 0.07)
    # Small orange kiosk on the terrace, like the orange panel in the reference.
    kiosk_x, kiosk_w, kiosk_h, kiosk_d = 10.2, 3.0, 2.25, 2.0
    kiosk_z = outer_z - fz * 1.05
    d.box("orange_panel", kiosk_x, top + kiosk_h / 2, kiosk_z,
          kiosk_w, kiosk_h, kiosk_d)
    d.box("roof_snow", kiosk_x, top + kiosk_h + 0.10, kiosk_z,
          kiosk_w + 0.35, 0.20, kiosk_d + 0.35)
    d.box("trim_dark", kiosk_x, top + kiosk_h - 0.05, kiosk_z,
          kiosk_w + 0.12, 0.16, kiosk_d + 0.12)

    # Chimneys / flues through the snow roof.
    eave = wall - 0.02
    ch_x, ch_z = main_cx + 3.4, 0.35
    ch_bottom = eave + roof_h * 0.42
    ch_h = 2.15
    d.box("trim_dark", ch_x, ch_bottom + ch_h / 2, ch_z, 0.78, ch_h, 0.78)
    d.box("trim_dark", ch_x, ch_bottom + ch_h + 0.09, ch_z, 1.08, 0.18, 1.08)
    vent_x, vent_z = main_cx - 4.6, -1.2
    v_bottom = eave + roof_h * 0.30
    d.box("trim_dark", vent_x, v_bottom + 0.55, vent_z, 0.34, 1.10, 0.34)
    d.box("trim_dark", vent_x, v_bottom + 1.12, vent_z, 0.52, 0.12, 0.52)

    d.collider(main_cx, 0.0, main_w, D, wall)
    d.collider(wing_cx, wing_cz, wing_w, wing_d, wing_h)
    d.collider(bay_cx, bay_cz, bay_w, bay_d, bay_h)
    if d.spec.get("terrace_contact"):
        d.collider(deck_cx, outer_z - fz * deck_d / 2, deck_w, deck_d, top)


def _build_bajocero_annex(d):
    W, D, wall, roof_h = d.W, d.D, d.wall, d.roof_h
    d.box("facade_bajo_annex", 0.0, wall / 2, 0.0, W, wall, D)
    d.gable_roof("roof_dark", "roof_snow", 0.0, wall - 0.02, 0.0,
                 span=D, ridge_len=W, ridge_h=roof_h, ridge_axis="x",
                 overhang=0.95)
    d.gable_wall("facade_gable_wood", 0.0, wall - 0.02, 0.0,
                 span=D, ridge_len=W, ridge_h=roof_h, ridge_axis="x")
    # Small roof vent.
    eave = wall - 0.02
    d.box("trim_dark", 2.2, eave + roof_h * 0.50 + 0.55, 0.3, 0.42, 1.10, 0.42)
    d.box("trim_dark", 2.2, eave + roof_h * 0.50 + 1.14, 0.3, 0.62, 0.12, 0.62)
    d.collider(0.0, 0.0, W, D, wall)


def _build_bajocero_hut(d):
    W, D, wall, roof_h = d.W, d.D, d.wall, d.roof_h
    fz = d.front_z
    d.box("facade_bajo_hut", 0.0, wall / 2, 0.0, W, wall, D)
    d.gable_roof("roof_dark", "roof_snow", 0.0, wall - 0.02, 0.0,
                 span=D, ridge_len=W, ridge_h=roof_h, ridge_axis="x",
                 overhang=0.85)
    d.gable_wall("facade_gable_wood", 0.0, wall - 0.02, 0.0,
                 span=D, ridge_len=W, ridge_h=roof_h, ridge_axis="x")
    # Tiny front porch canopy with snow and two posts.
    porch_z = fz * (D / 2 + 0.65)
    canopy_y = min(wall - 0.65, 2.95)
    d.box("roof_dark", 0.0, canopy_y, porch_z, 5.8, 0.20, 1.35)
    d.box("roof_snow", 0.0, canopy_y + 0.16, porch_z, 5.5, 0.12, 1.10)
    for sx in (-1, 1):
        d.box("trim_dark", sx * 2.55, canopy_y / 2, fz * (D / 2 + 1.18),
              0.15, canopy_y, 0.15)
    d.collider(0.0, 0.0, W, D, wall)


def _build_hotel_wing(d):
    W, D, wall, roof_h = d.W, d.D, d.wall, d.roof_h
    d.box("facade_hotel_wing", 0.0, wall / 2, 0.0, W, wall, D)
    d.gable_roof("roof_dark", "roof_snow", 0.0, wall - 0.02, 0.0,
                 span=D, ridge_len=W, ridge_h=roof_h, ridge_axis="x",
                 overhang=1.18)
    d.gable_wall("facade_gable_wood", 0.0, wall - 0.02, 0.0,
                 span=D, ridge_len=W, ridge_h=roof_h, ridge_axis="x")
    # Two long timber ledges marking the balcony floors on the front.
    for frac in (0.27, 0.52, 0.77):
        d.box("trim_dark", 0.0, wall * frac, D / 2 + 0.10, W - 0.6, 0.18, 0.24)
    d.collider(0.0, 0.0, W, D, wall)


def _build_hotel_tower(d):
    W, D, wall, roof_h = d.W, d.D, d.wall, d.roof_h
    total = wall + roof_h
    podium_h = d.spec.get("podium_m", 4.5)
    tower_w, tower_d = W - 2.5, D - 1.8
    tower_cx, tower_cz = 0.6, 0.30

    # Podium / lobby base with snow-covered terrace roof.
    d.box("facade_hotel_podium", 0.0, podium_h / 2, 0.0, W, podium_h, D)
    d.box("roof_dark", 0.0, podium_h + 0.10, 0.0, W + 0.35, 0.20, D + 0.35)
    d.box("roof_snow", 0.0, podium_h + 0.30, 0.0, W + 0.10, 0.20, D + 0.10)

    # Iconic sloped-top slab.
    mid_y, nx, ny, angle = d.sloped_tower(
        "facade_hotel_tower", tower_cx, tower_cz, tower_w, tower_d, total,
        slope_overhang=0.95, depth_overhang=0.85)

    # Narrow high-end face: tall stairwell strip with small blue windows.
    high_face_x = tower_cx + tower_w / 2 + 0.09
    d.box("facade_hotel_stair", high_face_x, total * 0.56, tower_cz + 0.4,
          0.18, total * 0.78, 5.2)

    # Rooftop antennas, crossbars and a small equipment room at the high end.
    high_roof_x = tower_cx + tower_w * 0.40
    base_y = total * (WEDGE_LOW + (1 - WEDGE_LOW) * 0.90)
    for dx, dz, mh in ((-1.2, 0.9, 4.2), (0.4, -1.5, 3.4), (1.6, 2.4, 3.0)):
        d.box("trim_dark", high_roof_x + dx, base_y + mh / 2, tower_cz + dz,
              0.16, mh, 0.16)
        d.box("trim_dark", high_roof_x + dx, base_y + mh - 0.5,
              tower_cz + dz, 1.0, 0.10, 0.10)
    d.box("trim_dark", tower_cx + tower_w * 0.36, total * 0.97 + 0.65,
          tower_cz - 3.0, 2.1, 1.4, 1.7)
    d.box("roof_snow", tower_cx + tower_w * 0.36, total * 0.97 + 1.42,
          tower_cz - 3.0, 2.3, 0.14, 1.9)

    d.collider(0.0, 0.0, W, D, podium_h)
    d.collider(tower_cx, tower_cz, tower_w, tower_d, total)


def _build_hotel_chalet(d):
    W, D, wall, roof_h = d.W, d.D, d.wall, d.roof_h
    fz = d.front_z
    d.box("facade_chalet", 0.0, wall / 2, 0.0, W, wall, D)
    d.gable_roof("roof_dark", "roof_snow", 0.0, wall - 0.02, 0.0,
                 span=W, ridge_len=D, ridge_h=roof_h, ridge_axis="z",
                 overhang=1.25)
    d.gable_wall("facade_gable_wood", 0.0, wall - 0.02, 0.0,
                 span=W, ridge_len=D, ridge_h=roof_h, ridge_axis="z")
    # Big front gable window under the overhang.
    gz = fz * (D / 2 + 0.11)
    wy = wall + roof_h * 0.30
    d.box("trim_dark", 0.0, wy, gz, 4.8, 2.6, 0.16)
    d.box("window_glass", 0.0, wy, gz + fz * 0.10, 4.0, 1.95, 0.10)
    # Front balcony and rail.
    bz = fz * (D / 2 + 0.80)
    bal_y = d.spec.get("balcony_m", 3.95)
    d.box("trim_dark", 0.0, bal_y, bz, 15.4, 0.24, 1.6)
    d.box("roof_snow", 0.0, bal_y + 0.15, bz, 15.2, 0.08, 1.45)
    rail_y = bal_y + 0.62
    d.box("trim_dark", 0.0, rail_y, bz + fz * 0.74, 15.0, 0.92, 0.10)
    for sx in (-1, 1):
        d.box("trim_dark", sx * 7.45, rail_y, bz, 0.10, 0.92, 1.45)
    for px in (-7.4, -3.7, 0.0, 3.7, 7.4):
        d.box("trim_dark", px, rail_y, bz + fz * 0.74, 0.13, 0.92, 0.13)
    # Chimney at the ridge.
    ridge = wall - 0.02 + roof_h
    d.box("trim_dark", 0.0, ridge - 0.8, 1.4, 0.85, 2.1, 0.85)
    d.box("trim_dark", 0.0, ridge + 0.32, 1.4, 1.12, 0.16, 1.12)
    d.collider(0.0, 0.0, W, D, wall)


def _build_plaza_main(d):
    W, D, wall, roof_h = d.W, d.D, d.wall, d.roof_h
    base_h = d.spec.get("shop_floor_m", 3.3)
    # Viewed from the front (+Z), +X is the viewer's left: tall block with LED
    # on the left, central gable bay, lower gallery wing on the right.
    tall_w = 20.5
    low_w = W - tall_w
    tall_cx = W / 2 - tall_w / 2
    low_cx = -W / 2 + low_w / 2
    low_eave = wall - 0.7

    # White ground floor with shopfronts.
    d.box("facade_plaza_base", 0.0, base_h / 2, 0.0, W, base_h, D)
    # Taller left timber block and lower right gallery wing.
    d.box("facade_plaza_main", tall_cx, base_h + (wall - base_h) / 2, 0.0,
          tall_w, wall - base_h, D)
    d.box("facade_plaza_gallery", low_cx, base_h + (low_eave - base_h) / 2, 0.0,
          low_w, low_eave - base_h, D)
    d.gable_roof("roof_dark", "roof_snow", tall_cx, wall - 0.02, 0.0,
                 span=D, ridge_len=tall_w, ridge_h=roof_h, ridge_axis="x",
                 overhang=1.15)
    d.gable_wall("facade_gable_wood", tall_cx, wall - 0.02, 0.0,
                 span=D, ridge_len=tall_w, ridge_h=roof_h, ridge_axis="x")
    d.gable_roof("roof_dark", "roof_snow", low_cx, low_eave - 0.02, 0.0,
                 span=D, ridge_len=low_w, ridge_h=1.6, ridge_axis="x",
                 overhang=1.05)
    d.gable_wall("facade_gable_wood", low_cx, low_eave - 0.02, 0.0,
                 span=D, ridge_len=low_w, ridge_h=1.6, ridge_axis="x")

    # Central projecting gable bay facing the plaza.
    bay_cx, bay_w, bay_d = -0.6, 7.5, 3.0
    bay_cz = D / 2 + bay_d / 2 - 0.4
    bay_roof_h = 3.0
    d.box("facade_plaza_bay_base", bay_cx, base_h / 2, bay_cz, bay_w, base_h, bay_d)
    d.box("facade_plaza_bay", bay_cx, base_h + (wall - base_h) / 2, bay_cz,
          bay_w, wall - base_h, bay_d)
    d.gable_roof("roof_dark", "roof_snow", bay_cx, wall - 0.02, bay_cz,
                 span=bay_w, ridge_len=bay_d, ridge_h=bay_roof_h, ridge_axis="z",
                 overhang=0.70)
    d.gable_wall("facade_gable_wood", bay_cx, wall - 0.02, bay_cz,
                 span=bay_w, ridge_len=bay_d, ridge_h=bay_roof_h, ridge_axis="z")

    if "screen_led" in d.materials:
        sx, sy = 10.2, 5.65
        d.box("trim_dark", sx, sy, D / 2 + 0.10, 8.4, 3.65, 0.18)
        d.box("screen_led", sx, sy, D / 2 + 0.22, 7.9, 3.25, 0.10)
    # Blue sign over the right-hand gallery shopfronts.
    d.box("sign_blue", -9.8, base_h - 0.44, D / 2 + 0.08, 5.2, 0.50, 0.12)

    d.collider(0.0, 0.0, W, D, wall)
    d.collider(bay_cx, bay_cz, bay_w, bay_d, wall)


def _build_plaza_gallery(d):
    W, D, wall, roof_h = d.W, d.D, d.wall, d.roof_h
    fz = d.front_z
    d.box("facade_plaza_gallery", 0.0, wall / 2, 0.0, W, wall, D)
    d.gable_roof("roof_dark", "roof_snow", 0.0, wall - 0.02, 0.0,
                 span=W, ridge_len=D, ridge_h=roof_h, ridge_axis="z",
                 overhang=0.95)
    d.gable_wall("facade_gable_wood", 0.0, wall - 0.02, 0.0,
                 span=W, ridge_len=D, ridge_h=roof_h, ridge_axis="z")
    # Big dark snowcat/service portal on the front gable end.
    fz_wall = fz * (D / 2)
    raise_m = d.spec.get("portal_raise_m", 0)
    ox, oy = -0.4, 2.15 + raise_m
    d.box("trim_dark", ox, oy + 0.15, fz_wall + fz * 0.10, 9.2, 5.25, 0.28)
    d.box("opening_dark", ox, oy, fz_wall + fz * 0.26, 8.1, 4.25, 0.14)
    # Orange container/panel beside the portal and small blue sign.
    d.box("orange_panel", 5.75, 2.25 + raise_m/2, fz_wall + fz * 0.15, 2.35, 4.35 + raise_m, 0.18)
    d.box("sign_blue", 5.75, 4.78 + raise_m, fz_wall + fz * 0.18, 3.25, 0.52, 0.12)
    # Roof vents.
    eave = wall - 0.02
    for vz in (-6.5, 6.0):
        d.box("trim_dark", 0.0, eave + roof_h * 0.58 + 0.45, vz, 0.7, 0.9, 0.7)
        d.box("roof_snow", 0.0, eave + roof_h * 0.58 + 0.93, vz, 0.95, 0.14, 0.95)
    d.collider(0.0, 0.0, W, D, wall)


def _build_plaza_annex(d):
    W, D, wall, roof_h = d.W, d.D, d.wall, d.roof_h
    fz = d.front_z
    base_h = 2.0
    d.box("facade_plaza_white", 0.0, base_h / 2, 0.0, W, base_h, D)
    d.box("facade_plaza_annex", 0.0, base_h + (wall - base_h) / 2, 0.0,
          W, wall - base_h, D)
    d.gable_roof("roof_dark", "roof_snow", 0.0, wall - 0.02, 0.0,
                 span=W, ridge_len=D, ridge_h=roof_h, ridge_axis="z",
                 overhang=1.20)
    d.gable_wall("facade_gable_wood", 0.0, wall - 0.02, 0.0,
                 span=W, ridge_len=D, ridge_h=roof_h, ridge_axis="z")
    # Front gable window.
    gz = fz * (D / 2 + 0.11)
    gy = wall + roof_h * 0.28
    d.box("trim_dark", 0.0, gy, gz, 4.4, 2.15, 0.16)
    d.box("window_glass", 0.0, gy, gz + fz * 0.10, 3.7, 1.65, 0.10)
    # Front balcony wrap.
    bz = fz * (D / 2 + 0.80)
    bal_y = base_h + 0.08
    d.box("trim_dark", 0.0, bal_y, bz, 14.4, 0.24, 1.6)
    d.box("roof_snow", 0.0, bal_y + 0.15, bz, 14.2, 0.08, 1.45)
    rail_y = bal_y + 0.62
    d.box("trim_dark", 0.0, rail_y, bz + fz * 0.74, 14.0, 0.92, 0.10)
    for sx_ in (-1, 1):
        d.box("trim_dark", sx_ * 6.95, rail_y, bz, 0.10, 0.92, 1.45)
    for px in (-6.9, -3.45, 0.0, 3.45, 6.9):
        d.box("trim_dark", px, rail_y, bz + fz * 0.74, 0.13, 0.92, 0.13)
    d.collider(0.0, 0.0, W, D, wall)


BUILDERS = {
    "bajocero_lodge": _build_bajocero_lodge,
    "bajocero_annex": _build_bajocero_annex,
    "bajocero_hut": _build_bajocero_hut,
    "hotel_wing": _build_hotel_wing,
    "hotel_tower": _build_hotel_tower,
    "hotel_chalet": _build_hotel_chalet,
    "plaza_main": _build_plaza_main,
    "plaza_gallery": _build_plaza_gallery,
    "plaza_annex": _build_plaza_annex,
}


def _build_one(terrain, powder, spec, style, materials):
    kind = spec["type"]
    if kind not in BUILDERS:
        raise ValueError(f"Unknown detailed building type: {kind}")
    d = _Draft(terrain, powder, spec, style, materials)
    extras = _extras_for(kind, spec, d)
    wall_rect = (0.0, 0.0, d.W, d.D)
    d.footprint = d._world_footprint([wall_rect] + extras)
    if d.footprint.geom_type != "Polygon":
        raise ValueError(f"{spec['name']}: footprint is {d.footprint.geom_type} ({extras})")
    if not terrain.bounds.contains(d.footprint.buffer(4.0)):
        raise ValueError(f"Building outside terrain: {spec['name']}")
    hs, al = _surface_samples(terrain, powder, d.footprint)
    surface_min = float((hs + al).min())
    surface_max = float((hs + al).max())
    foundation = float(style.get("foundation_m", 0.4))
    d.base_y = surface_min - foundation
    # The top of every building (wall + roof) must clear the uphill snow.
    if d.base_y + (d.wall + d.roof_h)*d.factor < surface_max + 0.65:
        raise ValueError(f"Building {spec['name']} is too low on the slope")

    BUILDERS[kind](d)

    obj = {
        "surface-type": 0,
        "disable-distance-culling": False,
        "timed-visibility": False,
        **vector("position", d.x, d.base_y, d.z),
        **vector("rotation", 0.0, d.yaw, 0.0),
        **vector("scale", 1.0, 1.0, 1.0),
        "parts-count": len(d.parts),
        "parts": {f"value-{i}": p for i, p in enumerate(d.parts)},
        "colliders-count": len(d.colliders),
        "colliders": {f"value-{i}": c for i, c in enumerate(d.colliders)},
        "lod-groups-count": 0, "lod-groups": {},
        "lights-count": 0, "lights": {},
    }
    record = d.record(spec["zone"], surface_min, surface_max)
    return obj, record, d.footprint, d.lib, d.texture_keys, d.used_materials


def make_detailed_buildings(terrain, powder, sector, pistes, lifts, starts=None):
    style = sector["building_style"]
    if style.get("generator") != 2:
        raise ValueError("Expected the detailed building style")
    zones = sector.get("building_zones", [])
    if not zones:
        return [], {}, {}, [], None
    prefix = style["texture_prefix"]
    mats = {name: _material_dict(spec, prefix) for name, spec in style["materials"].items()}
    mesh_names = {"box": style["mesh_box"], "roof": style["mesh_roof"],
                  "gable": style["mesh_gable"], "wedge": style["mesh_wedge"]}
    mesh_arrays = {mesh_names[kind]: MESH_BUILDERS[kind]()
                   for kind in MESH_BUILDERS}
    if style.get("level_windows"):
        mesh_arrays[mesh_names["wedge"]] = unit_wedge_arrays(level_windows=True)
        # The two end faces of the shared box are wound in reverse. Map V
        # by vertex height so the shop doors stay below the upper windows.
        verts, normals, uv, _ = mesh_arrays[mesh_names["box"]]
        walls = normals[:, 1] == 0
        uv[walls, 1] = verts[walls, 1] + 0.5
    objects, records, footprints = [], [], []
    used_materials = set()
    used_textures = set()
    used_meshes = set()
    for zone in zones:
        for raw in zone["buildings"]:
            spec = dict(raw)
            spec["zone"] = zone["name"]
            obj, record, footprint, lib, tkeys, mkeys = _build_one(
                terrain, powder, spec, style, mats)
            for other in footprints:
                if footprint.distance(other) < 1.5:
                    raise ValueError(f"Building footprints too close: {spec['name']}")
            footprints.append(footprint)
            objects.append(obj)
            records.append(record)
            used_textures.update(tkeys)
            used_materials.update(mkeys)
            used_meshes.update(lib)

    # Preserve the published library order across Python hash seeds.
    packed_meshes = {mesh_names[k]: _pack_mesh(mesh_names[k], mesh_arrays[mesh_names[k]])
                     for k in ("box", "gable", "roof", "wedge") if k in used_meshes}
    assert used_materials == set(mats), f"Unused materials: {set(mats) - used_materials}"
    expected_textures = set()
    for spec in style["materials"].values():
        for key in ("texture", "emission_texture"):
            if spec.get(key):
                expected_textures.add(prefix + spec[key])
    if not used_textures <= expected_textures:
        raise ValueError(f"Unknown texture keys: {used_textures - expected_textures}")
    if used_textures != expected_textures:
        # A configured texture that no part references is a content bug.
        raise ValueError(f"Unused or missing facade textures: {expected_textures - used_textures}")
    texture_library = {}
    for key in sorted(used_textures):
        base_name = key[len(prefix):]
        if base_name not in TEXTURE_BUILDERS:
            raise ValueError(f"No texture builder for {base_name}")
        texture_library[key] = _pack_texture(TEXTURE_BUILDERS[base_name]())

    _validate_clearances(footprints, records, sector, pistes, lifts, starts or {})
    info_style = {
        "generator": 2,
        "mesh_box": style["mesh_box"],
        "mesh_roof": style["mesh_roof"],
        "mesh_gable": style["mesh_gable"],
        "mesh_wedge": style["mesh_wedge"],
        "materials": {name: mats[name] for name in sorted(used_materials)},
        "texture_keys": sorted(used_textures),
        "overhang_m": float(style.get("overhang_m", 0.9)),
        "foundation_m": float(style.get("foundation_m", 0.4)),
        "note": "Composiciones aproximadas a partir de las fotografías de referencia",
    }
    return objects, packed_meshes, texture_library, records, info_style
