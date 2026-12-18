"""Prado piste signs and painted bamboo, in metres on the final snow surface."""
from __future__ import annotations

import base64
import gzip
import io
import math
import unicodedata

import numpy as np
import shapely
from PIL import Image, ImageDraw, ImageFont
from rasterio.features import shapes
from rasterio.transform import Affine
from scipy.ndimage import map_coordinates
from shapely.geometry import LineString, Point, Polygon, shape

from buildings import _pack_mesh, _part, unit_box_arrays
from buildings_v2 import _material_dict, _pack_texture
from sector import gondola_pad, vector
from snowpark import rail_frame


def sign_name(run):
    ascii_name = unicodedata.normalize("NFKD", run).encode("ascii", "ignore").decode()
    return "Trail_" + ascii_name.replace(" ", "_")


def sign_image(name, grade):
    """High contrast name plate; the badge repeats the symbol from 3MAPA."""
    color = grade["color"]
    metal = "#273744"
    im = Image.new("RGB", (1024, 256), metal)
    pen = ImageDraw.Draw(im)
    pen.rounded_rectangle((7, 7, 1016, 248), 25, color, "white", 7)
    pen.rounded_rectangle((37, 39, 213, 216), 15, "white")
    if grade["symbol"] == "circle":
        pen.ellipse((68, 71, 182, 185), color)
    elif grade["symbol"] == "square":
        pen.rectangle((72, 75, 178, 181), color)
    elif grade["symbol"] == "triangle":
        pen.polygon([(125, 60), (57, 183), (193, 183)], color)
    elif grade["symbol"] == "diamond":
        pen.polygon([(125, 51), (60, 127), (125, 204), (190, 127)], color)
    else:
        raise ValueError(grade)
    label = name.upper()
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 136)
    font = font.font_variant(size=min(136, int(136 * 715 / font.getlength(label))))
    x0, y0, x1, y1 = pen.textbbox((0, 0), label, font)
    pen.text((604 - (x0+x1)/2, 128 - (y0+y1)/2), label, "white", font)
    for y in (36, 219):
        pen.ellipse((980, y-6, 992, y+6), "#d5e2e9", metal)
    return im


def sign_mesh():
    """One metal post and a double-sided board; the skier approaches from -Z."""
    verts, norms, uv, tri = unit_box_arrays()
    post = verts * [0.15, 3.94, 0.13] + [0, 0.47, 0]
    board = verts * [3.6, 0.90, 0.16] + [0, 2.18, 0]
    # Seen from -Z in Unity, +X is right. Reverse U on the opposite face.
    uv[:] = 0.002
    for side in (-1, 1):
        face = norms[:, 2] == side
        uv[face] = verts[face, :2] * [-side, 1] + 0.5
    return (np.vstack((board, post)).astype("<f4"), np.tile(norms, (2, 1)),
            np.vstack((uv, np.full_like(uv, 0.002))), np.r_[tri, tri+len(verts)])


def bamboo_image(color):
    im = Image.new("RGB", (64, 256), color)
    pen = ImageDraw.Draw(im, "RGBA")
    # Fine longitudinal fibres, darker nodes and a reflective band below the tip.
    for x in range(0, 64, 3):
        pen.line((x, 0, x, 255), (255, 255, 255, (x * 7) % 32))
    for y in (38, 83, 132, 188, 235):
        pen.rectangle((0, y, 63, y+2), (12, 25, 17, 84))
        pen.line((0, y+3, 63, y+3), (255, 255, 255, 88))
    pen.rectangle((0, 12, 63, 22), "#f6f9fc")
    return im


def bamboo_mesh(positions, height, diameter):
    """Batch neighbouring stalks in local coordinates for distance culling."""
    sides = 8
    radius = diameter / 2
    angle = np.arange(sides+1) * (2*math.pi/sides)
    ring = np.column_stack((np.cos(angle), np.zeros_like(angle), np.sin(angle)))
    bottom = radius * ring - [0, 0.42, 0]
    top = radius * 0.80 * ring + [0, height, 0]
    v = np.vstack((bottom[:-1], top[:-1], top[1:], bottom[1:], top[:-1], [0, height, 0]))
    n = ring[:-1] + ring[1:]
    n[:, 1] = 2 * math.cos(math.pi/sides) * 0.20 * radius / (height+0.42)
    n /= np.linalg.norm(n, axis=1)[:, None]
    normals = np.vstack((np.tile(n, (4, 1)), np.tile([0, 1, 0], (sides+1, 1))))
    uv = np.tile([0.5, 0.99], (len(v), 1))
    uv[:4*sides] = np.repeat([[0, 0], [0, 1], [1, 1], [1, 0]], sides, axis=0)
    i = np.arange(sides)
    tris = np.column_stack((i, i+sides, i+2*sides, i, i+2*sides, i+3*sides,
                            np.full(sides, 5*sides), 4*sides+(i+1) % sides, 4*sides+i))
    vertices = (positions[:, None, :] + v).reshape(-1, 3)
    indices = np.arange(len(positions))[:, None] * len(v) + tris.ravel()
    return (vertices.astype("<f4"), np.tile(normals, (len(positions), 1)).astype("<f4"),
            np.tile(uv, (len(positions), 1)).astype("<f4"), indices.astype("<i4"))


def visual(mesh, texture, position, yaw=0):
    material = _material_dict({"texture": texture, "smoothness": 0.18}, "")
    part = _part(mesh, position, (0, yaw, 0), (1, 1, 1), material)
    return {
        "surface-type": 0, "disable-distance-culling": False, "timed-visibility": False,
        **vector("position", *position), **vector("rotation", 0, yaw, 0), **vector("scale", 1, 1, 1),
        "parts-count": 1, "parts": {"value-0": part},
        "colliders-count": 0, "colliders": {}, "lod-groups-count": 0, "lod-groups": {},
        "lights-count": 0, "lights": {},
    }


def clear_zones(sector, lifts, spawns, buildings):
    """Keep openings for the lift lanes, launches, park lines and buildings."""
    zones = [Polygon(b["footprint_xz"]).buffer(2) for b in buildings]
    for jump in sector.get("side_jumps", []):
        p, f = np.array(jump["xz"]), np.array(jump["forward"])
        zones.append(LineString([p-11*f,p+17*f]).buffer(4))
    for lift in lifts:
        if lift.kind in ("tbar", "ropetow"):
            zones.append(lift.line.buffer(4))
        zones.extend(p.buffer(3) for p in lift.masts)
        for p in lift.stations:
            zones.append(gondola_pad(lift, p, sector["gondola_pad_m"]).buffer(1)
                         if lift.kind == "gondola" else p.buffer(9))
    for sp in spawns:
        p = np.array([sp["position-x"], sp["position-z"]])
        yaw = math.radians(sp["rotation-y"])
        zones.append(LineString([p, p + 26*np.array([math.sin(yaw), math.cos(yaw)])]).buffer(5))
    park = sector["snowpark"]
    for rail in park["rails"]:
        frame, _, ends, _ = rail_frame(rail)
        path = list(rail["xz"] + ends[:, ::2])
        if rail["id"] == "c_rail_wide":
            path.insert(1, rail["xz"] + frame.apply([0, 1.65, -6.45])[::2]*rail["scale"])
        zones.append(LineString(path).buffer(5))
    for jump in park["jumps"]:
        a = math.radians(jump["yaw"])
        p = np.array(jump["lip_xz"])
        fwd = np.array([math.sin(a), math.cos(a)])
        zones.append(LineString([p-10*fwd, p+21*fwd]).buffer(7))
    return shapely.union_all(zones)


def entrance(line, width, blocked, pistes, surface, start):
    """Prefer the first open shoulder, angled in to face the approach."""
    for distance in range(start, min(151, int(line.length)-3), 2):
        centre = np.array(line.interpolate(distance).coords[0])
        forward = np.array(line.interpolate(distance+5).coords[0]) - line.interpolate(distance-5).coords[0]
        forward /= np.linalg.norm(forward)
        candidates = []
        for side in (1, -1):
            pos = centre + side * (width/2 + 1) * forward[::-1] * [1, -1]
            p = Point(pos)
            if blocked.distance(p) < 2 or any(l.distance(p) < w/2-0.5 for l, w in pistes):
                continue
            yaw = math.atan2(*forward) + math.radians(24)*side
            # A powder bank can rise over a metre across a 3.6 m board.
            # Prefer the flatter shoulder and lift the plate clear of the bank.
            across = np.array([math.cos(yaw), -math.sin(yaw)])
            snow = surface(*pos)
            rise = max(surface(*(pos+d*across)) for d in (-1.8, 1.8)) - snow
            lift = max(0, rise-0.5)
            if lift <= 1.15:
                candidates.append((lift, [float(pos[0]), snow+lift, float(pos[1])], math.degrees(yaw)))
        if candidates:
            _, position, yaw = min(candidates, key=lambda c: c[0])
            return position, yaw
    raise ValueError(f"No clear sign position at {line.coords[0]}")


def contour_points(terrain, alpha, spacing, surface):
    """Trace both banks of the actual groomed snow, including all inner rings.

    At a confluence there is no boundary across the run: using an offset of
    each OSM centreline there would put rows of poles through the intersection.
    """
    transform = Affine(terrain.dx, 0, terrain.xmin, 0, terrain.dz, terrain.zmin)
    for geom, value in shapes((alpha < 0.14).astype("uint8"), transform=transform):
        if not value:
            continue
        poly = shape(geom).simplify(1.25)
        for ring in [poly.exterior, *poly.interiors]:
            if ring.length < 4*spacing:
                continue
            # Resample in 3D so steep runs have the same spacing along the snow.
            xz = shapely.get_coordinates(ring.segmentize(2))
            y = np.array([surface(*p) for p in xz])
            xyz = np.column_stack((xz[:, 0], y, xz[:, 1]))
            if terrain.dx > 1.25:
                # At coarser sampling a raster staircase can add >10% to
                # arc length. Measure straight 3D gaps along the actual bank.
                previous = xyz[0]
                yield previous
                for a, b in zip(xyz, xyz[1:]):
                    if np.linalg.norm(b-previous) < spacing:
                        continue
                    v, u = b-a, a-previous
                    k = u @ v
                    f = (np.sqrt(max(0, k*k+(spacing**2-u@u)*(v@v)))-k)/(v@v)
                    previous = a+v*f
                    previous[1] = surface(*previous[::2])
                    yield previous
                continue
            length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xyz, axis=0), axis=1))]
            distances = np.linspace(0, length[-1], round(length[-1]/spacing), endpoint=False)
            yield from np.column_stack([np.interp(distances, length, v) for v in xyz.T])


def make_markings(sector, terrain, snow, pistes, records, lifts, spawns, buildings):
    cfg = sector["piste_markings"]
    prefix = sector["building_style"]["texture_prefix"]
    alpha = snow[..., 3].astype(float) / 255

    def surface(x, z):
        u, v = (x-terrain.xmin)/terrain.dx, (z-terrain.zmin)/terrain.dz
        return terrain.height(x, z) + float(map_coordinates(alpha, [[v-0.5], [u-0.5]], order=1)[0])

    blocked = clear_zones(sector, lifts, spawns, buildings)
    meshes = {prefix+"PisteSign": _pack_mesh("PisteSign", sign_mesh())}
    objects, entries, textures = [], [], {}
    for grade, spec in cfg["grades"].items():
        textures[prefix+"Paint_"+grade] = _pack_texture(bamboo_image(spec["color"]))
        for name in spec["runs"]:
            textures[prefix+sign_name(name)] = _pack_texture(sign_image(name, spec))
    for (line, width), record in zip(pistes, records):
        name, grade = record["name"], record["difficulty"]
        spec = cfg["grades"][grade]
        if name not in spec["runs"]:
            raise ValueError(f"Check {name} against {cfg['reference']}")
        start = cfg["entry_offset_m"].get(str(record["id"]), 9)
        position, yaw = entrance(line, width, blocked, pistes, surface, start)
        objects.append(visual(prefix+"PisteSign", prefix+sign_name(name), position, yaw))
        entries.append({"id": record["id"], "name": name, "grade": grade, "color": spec["color"],
                        "position": position, "yaw": yaw, "left": [], "right": []})
        blocked = blocked.union(Point(position[0], position[2]).buffer(4))

    # Associate each contour sample with the nearest piste shoulder. Don't
    # extend markings around terminal bulbs, unrelated lift lanes or end caps.
    lines = np.array([l for l, w in pistes])
    radii = np.array([w/2 for l, w in pistes])
    groups = {}
    poles = {}
    shapely.prepare(blocked)

    def add_pole(i, side, along, xyz):
        x, _, z = xyz
        cell = math.floor(x/6), math.floor(z/6)
        for a in range(cell[0]-1, cell[0]+2):
            for b in range(cell[1]-1, cell[1]+2):
                if any((x-u)**2+(z-v)**2 < 6**2 for u, v in poles.get((a, b), ())):
                    return
        poles.setdefault(cell, []).append((x, z))
        entries[i][side].append((along, [round(x, 3), round(z, 3)]))
        groups.setdefault((i, int(along//120)), []).append([x, surface(x, z), z])

    for xyz in contour_points(terrain, alpha, cfg["spacing_m"], surface):
        x, _, z = xyz
        p = Point(x, z)
        if blocked.contains(p):
            continue
        dist = shapely.distance(lines, p) - radii
        for i in np.argsort(dist):
            line = lines[i]
            if "summits" in sector and dist[i] < -.98:
                continue
            along = line.project(p)
            if not 1 < along < line.length-1:
                continue
            # The lower half of Cuando opens onto a wide beginner area. A
            # nearby bank can face a different run across a powder island.
            if dist[i] > (95 if records[i]["name"] == "Cuando" else 42):
                continue
            centre = np.array(line.interpolate(along).coords[0])
            xs, zs = np.linspace([x, z], centre, 12)[1:].T
            depth = map_coordinates(alpha, [(zs-terrain.zmin)/terrain.dz-0.5,
                                            (xs-terrain.xmin)/terrain.dx-0.5], order=1)
            if depth.max() > 0.24:
                continue
            tangent = np.array(line.interpolate(along+1).coords[0]) - line.interpolate(along-1).coords[0]
            side = "left" if tangent[0]*(z-centre[1]) > tangent[1]*(x-centre[0]) else "right"
            add_pole(i, side, along, xyz)
            break

    # Tap I and II share a groomed expanse. Mark their inward shoulders
    # alongside the park, leaving the jumps, rails and merged run-out open.
    for i, (line, width) in enumerate(pistes):
        side = cfg["shared_park_edges"].get(str(records[i]["id"]))
        if not side:
            continue
        edge = line.offset_curve((1 if side == "left" else -1) * (width/2+0.7))
        for p in edge.interpolate(np.arange(5, edge.length, cfg["spacing_m"])):
            along = line.project(p)
            if any(abs(s-along) < 7 for s, _ in entries[i][side]):
                continue
            centre = np.array(line.interpolate(along).coords[0])
            offset = np.array(p.coords[0]) - centre
            for extra in (0, 2, 4):
                q = Point(centre + offset * (1 + extra/(width/2+0.7)))
                if blocked.contains(q) or any(l != line and l.distance(q) < w/2 for l, w in pistes):
                    continue
                add_pole(i, side, along, [q.x, 0, q.y])
                break

    for (i, segment), points in sorted(groups.items()):
        entry = entries[i]
        key = prefix + f"Bamboo_{entry['id']}_{segment:02d}"
        centre = np.mean(points, axis=0)
        mesh = bamboo_mesh(points-centre, cfg["pole_height_m"], cfg["pole_diameter_m"])
        meshes[key] = _pack_mesh(key, mesh)
        objects.append(visual(key, prefix+"Paint_"+entry["grade"], centre))
    for entry in entries:
        for side in ("left", "right"):
            entry[side] = [p for _, p in sorted(entry[side])]
            if not entry[side]:
                raise ValueError(f"Missing {side} markers on {entry['id']}")
    return objects, meshes, textures, {**cfg, "entries": entries, "pole_count": sum(map(len, poles.values())),
                                      "pole_batches": len(groups)}


def marking_preview(path, terrain, snow, markings, textures):
    """Map the individual stakes and show the actual in-map sign faces."""
    left, top, scale = -835, 750, 1.55
    width, height = 1890, 1890
    full = len(markings["entries"]) > 15
    if full:
        left, top, scale = -1150, 4500, .74
        width, height = 2280, 3760
    x = (left-terrain.xmin)/terrain.dx
    z = (top-terrain.zmin)/terrain.dz
    alpha = Image.fromarray(snow[..., 3]).crop((x, z-height/scale/terrain.dz,
                                               x+width/scale/terrain.dx, z))
    alpha = alpha.transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((width, height))
    ink = "#19354d"
    img = Image.new("RGB", (width+640, height), "#edf4f9")
    img.paste("#cadde9", (0, 0, width, height), alpha)
    pen = ImageDraw.Draw(img)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 42)
    small = title.font_variant(size=24)

    def px(a, b):
        return (a-left)*scale, (top-b)*scale

    for entry in markings["entries"]:
        for side in ("left", "right"):
            for p in entry[side]:
                pen.circle(px(*p), 3.5, entry["color"])
    for entry in markings["entries"]:
        cx, cy = px(*entry["position"][::2])
        pen.rounded_rectangle((cx-13, cy-9, cx+13, cy+9), 3, entry["color"], "white", 3)
    pen.rectangle((width, 0, img.width, height), ink)
    pen.text((width+42, 42), "VALLE NEVADO   /   "+markings.get("version","2.0") if full else "PRADO   /   PISTAS", "white", title)
    pen.text((width+42, 113), f"{len(markings['entries'])} accesos  ·  {markings['pole_count']} balizas",
             "#bcdaed", small)
    for i, tex in enumerate(t for k, t in textures.items() if "_Trail_" in k):
        face = Image.open(io.BytesIO(gzip.decompress(base64.b64decode(tex["data"]))))
        w, h = (324, 81) if full else (520, 130)
        img.paste(face.resize((w, h), Image.Resampling.LANCZOS), (width+60, 177+(h+10)*i))
    pen.line((56, height-62, 56+100*scale, height-62), ink, 6)
    pen.text((56, height-107), "100 m", ink, small)
    img.save(path, optimize=True)
