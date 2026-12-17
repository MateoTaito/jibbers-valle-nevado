#!/usr/bin/env python3
"""Check the serialized Prado map, including terrain, lift anchors and ski run-outs."""
from __future__ import annotations

import base64
import gzip
import io
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from PIL import Image
from scipy.ndimage import map_coordinates
from scipy.spatial.transform import Rotation
from shapely.geometry import LineString, Point


def decode_blob(b64: str) -> bytes:
    b = base64.b64decode(b64)
    if b[:2] == b"\x1f\x8b":
        return gzip.decompress(b)
    return b


def xyz(data, prefix="position"):
    return np.array([data[f"{prefix}-{axis}"] for axis in "xyz"])


def check_park(rails, spawns, surface):
    from snowpark import RAILS, direction

    park = json.loads(Path(__file__).with_name("prado14.json").read_text())["sector"]["snowpark"]
    assert len(rails) == len(RAILS) and {o["id"] for o in rails} == set(RAILS)
    start, = [sp for sp in spawns.values() if sp["name"] == "Snowpark"]
    assert np.allclose(xyz(start)[::2], park["spawn_xz"], atol=0.01)
    aim = np.subtract(park["aim_xz"], park["spawn_xz"])
    assert direction(start["rotation-y"]) @ aim > 0.999 * np.linalg.norm(aim)
    paths = []
    for obj in rails:
        name = obj["id"]
        axis, length, entry, end, _, color = RAILS[name]
        if color:
            assert obj["parameters"]["color"] == "blue"
        scale = xyz(obj, "scale")
        assert np.allclose(scale, scale[0]) and scale[0] > 0
        pitch, yaw, roll = xyz(obj, "rotation")
        frame = Rotation.from_euler("YXZ", [yaw, pitch, roll], degrees=True)
        ends = np.array([[0.,entry,0.], [0.,end,0.]])
        ends[:, 0 if axis == "x" else 2] = [-length/2, length/2]
        a, b = xyz(obj) + frame.apply(ends*scale)
        assert a[1] > b[1] and frame.apply([0,1,0])[1] > 0.85
        gaps = []
        for x, y, z in (a, b):
            snow, powder = surface(x, z)
            assert powder < 0.01 and 0.2 < y-snow < 1, f"{name} rail end: {y-snow:.2f} m"
            gaps.append(y-snow)
        print(f"  {name}: entrada/salida {gaps[0]:.2f}/{gaps[1]:.2f} m")
        if name == "c_rail_wide":
            middle = xyz(obj) + frame.apply([0, entry, -6.45]*scale)
            snow, powder = surface(*middle[::2])
            assert powder < 0.01 and 0.25 < middle[1]-snow < 1
            paths.append(LineString([a[::2], middle[::2], b[::2]]))
        else:
            paths.append(LineString([a[::2], b[::2]]))
    assert len(park["jumps"]) == 5
    for i, jump in enumerate(park["jumps"], 1):
        u = direction(jump["yaw"])
        axis = jump["lip_xz"] + np.arange(-10, 31)[:, None]*u
        landing = LineString(axis[10:])
        clearance = min(landing.distance(path) for path in paths)
        assert clearance > 4, f"Jump {i} lands near a rail ({clearance:.2f} m)"
        for side in (-2, 0, 2):
            h, powder = np.array([surface(*q) for q in axis + side*u[::-1]*[1,-1]]).T
            assert powder.max() < 0.01, f"Jump {i} enters deep snow"
            rise = h[10]-min(h[:10])
            assert 0.7 < rise < 1.6 and np.all(np.diff(h[11:]) < 0), f"Jump {i} profile"
        print(f"  Salto {i}: recepción despejada, riel más próximo a {clearance:.1f} m")


def check_placements(ch, heights, alpha, spawns, revised=False, station_exits=False, park=False):
    origin = xyz(ch)
    size = xyz(ch, "size")

    def surface(x, z):
        u, v = (x-origin[0])/size[0], (z-origin[2])/size[2]
        assert 0 <= u <= 1 and 0 <= v <= 1, f"Out of bounds: {x}, {z}"
        # R16 vertices include both borders. Snow texels are centred half a cell in.
        h = map_coordinates(heights, [[v*(len(heights)-1)], [u*(len(heights)-1)]], order=1)[0]
        a = map_coordinates(alpha, [[v*len(alpha)-0.5], [u*len(alpha)-0.5]], order=1, mode="nearest")[0]
        return h + a, a

    def anchor(p, label, station=None):
        h, powder = surface(p[0], p[2])
        assert powder < 0.01, f"{label} in powder"
        gap = p[1]-h
        if revised and station == "gondola":
            assert 0.47 < gap < 0.53, f"{label} clearance {gap:.2f} m"
        else:
            assert 0.02 < gap < 0.35, f"{label} clearance {gap:.2f} m"

    assert ch["objects-count"] == len(ch["objects"])
    lines = []
    terminals = {}
    rails = []
    for key, obj in ch["objects"].items():
        if "lift" not in obj:
            rails.append(obj)
            continue
        lift = obj["lift"]
        assert np.allclose(xyz(obj, "rotation"), 0) and np.allclose(xyz(obj, "scale"), 1)
        base = xyz(obj)
        top = base + xyz(lift, "end-position")
        assert top[1] > base[1]
        anchor(base, f"{key} base", obj["id"])
        anchor(top, f"{key} top", obj["id"])
        if revised and obj["id"] == "gondola":
            direction = (top-base)[::2]
            direction /= np.linalg.norm(direction)
            side = np.array([-direction[1], direction[0]])
            # Check the whole 28 x 40 m footprint, not only the station pivot.
            for tag, station in (("base", base), ("top", top)):
                gaps = []
                for x in range(-14, 15):
                    for z in range(-20, 21):
                        p = station[::2] + x*side + z*direction
                        h, powder = surface(*p)
                        assert powder < 0.01, f"gondola {tag} in powder"
                        gaps.append(station[1]-h)
                assert min(gaps) > 0.46 and max(gaps) < 0.54, f"gondola {tag} not level"
                print(f"  gondola {tag}: plataforma 28×40 m, despeje mínimo {min(gaps):.2f} m")
        count = lift["masts-count"]
        # A missing block makes Map Tools read an entire array of zero vectors.
        assert "masts" in lift and len(lift["masts"]) == 3 * count, f"{key}: bad lift.masts block"
        posts = [base + xyz(lift["masts"], f"value-{i}") for i in range(count)]
        for i, p in enumerate(posts):
            anchor(p, f"{key} mast {i}")
        path = np.array([base, *posts, top])
        spans = np.linalg.norm(np.diff(path[:, [0, 2]], axis=0), axis=1)
        lines.append(LineString(path[:, [0, 2]]))
        if station_exits:
            terminals[key] = (base, top, obj)
            if obj["id"] == "tbar":
                assert count > 0 and obj["parameters"]["extension"] > 0
                assert all(isinstance(obj["parameters"][k], float) for k in ("spacing", "extension"))
                assert 0 < obj["parameters"]["spacing"] < spans.sum()
        if obj["id"] == "ropetow":
            assert count == 0
            # No intermediate supports: check both strands with the SDK's sag equation.
            dip = obj["parameters"]["slack"] * (np.linalg.norm(top-base)/50)**2
            side = np.array([top[2]-base[2], base[0]-top[0]]) / spans[0]
            gaps = []
            for t in np.linspace(0, 1, math.ceil(2*spans[0])+1):
                x, y, z = base + t*(top-base)
                for sign in (-1, 1):
                    h, powder = surface(*([x, z] + sign*0.69*side))
                    gap = y + 1.007 - 4*dip*t*(1-t) - h
                    if revised:
                        assert powder < 0.01, f"{key} rope lane in powder"
                    assert (1.10 if revised else 0.55) < gap < 1.6, f"{key} rope clearance {gap:.2f} m"
                    gaps.append(gap)
            print(f"  {key} cable-nieve: {min(gaps):.2f}–{max(gaps):.2f} m")
        else:
            assert np.all((spans >= 20) & (spans <= 55.1)), f"{key} invalid mast spacing: {spans}"
        print(f"  {key} {obj['id']}: {count} torres, tramo máximo {spans.max():.1f} m")

    if park:
        assert len(lines) == 6 and len(spawns) == 7
        assert {s["name"] for s in spawns.values()} == {
            "Prado top", "Vaivén top", "Candonga top", "Bajo Cero top", "Carrusel top", "Baby top", "Snowpark"}
        assert sorted(o["id"] for _, _, o in terminals.values()) == [
            "chairlift", "chairlift", "gondola", "ropetow", "tbar", "tbar"]
        check_park(rails, spawns, surface)
    else:
        assert not rails and len(lines) == len(spawns) > 0
    positions = []
    for key, sp in spawns.items():
        name = sp["name"]
        x, y, z = xyz(sp)
        yaw = math.radians(sp["rotation-y"])
        forward = np.array([math.sin(yaw), math.cos(yaw)])
        side = np.array([forward[1], -forward[0]])
        point = Point(x, z)
        assert all(point.distance(other) > 15 for other in positions), f"{name} overlaps another spawn"
        positions.append(point)
        launch = LineString([(x, z), [x, z] + 25*forward])
        clearance = min(line.distance(launch) for line in lines)
        ground = surface(x, z)[0]
        if station_exits and name != "Snowpark":
            base, top, obj = terminals[key]
            direction = (top-base)[::2]
            direction /= np.linalg.norm(direction)
            delta = [x, z] - top[::2]
            lateral = abs(delta @ np.array([direction[1], -direction[0]]))
            assert 5 <= np.linalg.norm(delta) <= 14 and lateral >= 5, f"{name} not beside terminal"
            if name == "Telecuerda top" or (park and name == "Carrusel top"):
                assert obj["id"] == "tbar" and obj["lift"]["masts-count"] == 4
            if park and name == "Candonga top":
                gondola, = [t for _, t, o in terminals.values() if o["id"] == "gondola"]
                assert obj["id"] == "tbar" and 0 < gondola[1]-top[1] < 4
                assert 15 < np.linalg.norm(top[::2]-gondola[::2]) < 40
            if name == "Vaivén top":
                assert -133 < base[0] < -129 and obj["id"] == "chairlift"
                assert surface(base[0]+15, base[2])[1] > 0.5, "Vaivén too far from east edge"
        if station_exits:
            assert clearance >= 4.5, f"{name} crosses lift: {clearance:.1f} m"
            # MapSpawnPoint.cs draws the two ski bottoms at local y=-0.95.
            pitch = math.radians(sp["rotation-x"])
            assert abs(math.remainder(sp["rotation-z"], 360)) < 0.01
            gaps = []
            for dx in (-0.185, -0.035, 0.035, 0.185):
                for dz in np.linspace(-0.8, 1.0, 10):
                    along = dz*math.cos(pitch) - 0.95*math.sin(pitch)
                    h, a = surface(*([x, z] + along*forward + dx*side))
                    assert a < 0.01
                    gaps.append(y - 0.95*math.cos(pitch) - dz*math.sin(pitch) - h)
            assert -0.02 < min(gaps) < 0.02 and max(gaps) < 0.04, f"{name}: ski clearance {min(gaps)}..{max(gaps)}"
            print(f"  {name}: esquís {min(gaps)*100:.1f}–{max(gaps)*100:.1f} cm")
        else:
            assert clearance >= 18, f"{name} run-out too close to lift: {clearance:.1f} m"
            assert 1.08 <= y-ground <= 1.5, f"{name} height = {y-ground:.2f} m"
        for metre in range(26):
            p = [x, z] + metre*forward
            for offset in (-2, 0, 2):
                h, powder = surface(*(p + offset*side))
                assert powder <= 0.01, f"{name} powder at {metre} m"
                if offset == 0 and metre:
                    gliding = station_exits and np.linalg.norm(xyz(sp, "velocity")) > 0
                    assert h < ground + (0.02 if gliding else 0), f"{name} faces uphill"
        drop = ground - surface(*launch.coords[-1])[0]
        assert drop > 1, f"{name} flat run-out"
        print(f"  {name}: altura +{y-ground:.2f} m, separación {clearance:.1f} m, bajada {drop:.1f} m en 25 m")


def check_spawn_velocities(spawns, sector_cfg):
    speeds = sector_cfg["exit_speeds_mps"]
    def base_name(name):
        return name[:-4] if name.endswith(" top") else name
    assert {base_name(s["name"]) for s in spawns.values()} == set(speeds), \
        "Faltan velocidades por salida"
    for sp in spawns.values():
        name = base_name(sp["name"])
        speed = float(speeds[name])
        assert speed > 0.5, f"{name}: velocidad inicial nula"
        pitch = math.radians(sp["rotation-x"])
        yaw = math.radians(sp["rotation-y"])
        forward = np.array([math.sin(yaw)*math.cos(pitch), -math.sin(pitch),
                            math.cos(yaw)*math.cos(pitch)])
        vel = xyz(sp, "velocity")
        mag = float(np.linalg.norm(vel))
        assert abs(mag-speed) < 0.02, f"{name}: módulo {mag:.3f} != {speed:.3f} m/s"
        assert float(vel @ forward / mag) > 0.999, f"{name}: velocidad no sigue la dirección"
        assert vel[1] <= 0.02, f"{name}: velocidad inicial apunta hacia arriba ({vel[1]:.3f})"
        assert sp["velocity-x"] != 0 or sp["velocity-z"] != 0, f"{name}: dirección horizontal nula"
        print(f"  {name}: {speed:.2f} m/s ({speed*3.6:.1f} km/h), rumbo {math.degrees(yaw):.1f}°, "
              f"pendiente {math.degrees(pitch):.1f}°")


def _decode_building_mesh(name, mesh):
    n = mesh["vertex-count"]
    assert n > 0, name
    verts = np.frombuffer(decode_blob(mesh["vertices"]), dtype="<f4").reshape(-1, 3).astype(float)
    norms = np.frombuffer(decode_blob(mesh["normals"]), dtype="<f4").reshape(-1, 3).astype(float)
    uvs = np.frombuffer(decode_blob(mesh["uvs"]), dtype="<f4").reshape(-1, 2)
    assert len(verts) == n == len(norms) == len(uvs), f"{name}: arrays inconsistentes"
    assert np.all(np.isfinite(verts)) and np.allclose(np.linalg.norm(norms, axis=1), 1, atol=1e-4)
    tris = []
    assert mesh["submesh-count"] == 1
    raw = np.frombuffer(decode_blob(mesh["triangles-0"]), dtype="<i4").reshape(-1, 3)
    assert len(raw) >= 8 and raw.min() >= 0 and raw.max() < n
    a, b, c = (verts[raw[:, i]] for i in range(3))
    cross = np.cross(b - a, c - a)
    area = np.linalg.norm(cross, axis=1)
    assert np.min(area) > 1e-6, f"{name}: triángulo degenerado"
    signed = np.einsum("ij,ij->i", cross, norms[raw[:, 0]])
    assert np.min(signed / area) > 0.99, f"{name}: normales no coinciden con las caras"
    tris = raw
    return verts, norms, tris


def check_buildings(ch, heights, alpha, mesh_library, sector, surface, spawns, native_lines):
    """Validate the plain rust-metal CustomMapObjects and their placement."""
    from buildings import building_footprint

    zones = sector["building_zones"]
    style = sector["building_style"]
    expected = [b for z in zones for b in z["buildings"]]
    assert len(expected) == 9, "Se esperaban nueve edificios"
    assert ch["custom-objects-count"] == len(ch["custom-objects"]) == len(expected)
    assert set(mesh_library) == {style["mesh_box"], style["mesh_roof"]}, "Mallas de edificios inesperadas"
    box = _decode_building_mesh(style["mesh_box"], mesh_library[style["mesh_box"]])
    roof = _decode_building_mesh(style["mesh_roof"], mesh_library[style["mesh_roof"]])
    v, _, _ = box
    assert np.allclose(v.min(0), [-.5, -.5, -.5]) and np.allclose(v.max(0), [.5, .5, .5])
    v, _, _ = roof
    assert np.allclose(v.min(0), [-.5, 0, -.5]) and np.allclose(v.max(0), [.5, 1, .5])
    assert len(mesh_library) == 2

    color = style["base_color"]
    overhang = float(style["roof_overhang_m"])
    objects = list(ch["custom-objects"].values())
    assert len(objects) == len(expected)
    used = set()
    footprints = []
    centers = [(float(b["center_xz"][0]), float(b["center_xz"][1])) for b in expected]
    for b in expected:
        x, z = map(float, b["center_xz"])
        yaw = float(b.get("yaw", 0.0))
        width, depth = map(float, b["size_m"])
        wall, roof_h = float(b["wall_m"]), float(b["roof_m"])
        ridge = b.get("ridge", "x")
        # Find the custom object at the configured centre (order is not part
        # of the map contract and may differ after a Unity re-export).
        cand = [(i, o) for i, o in enumerate(objects)
                if abs(o["position-x"] - x) < 0.01 and abs(o["position-z"] - z) < 0.01]
        assert len(cand) == 1, f"{b['name']}: objeto ausente o duplicado"
        idx, obj = cand[0]
        assert idx not in used
        used.add(idx)
        assert obj["surface-type"] == 0 and not obj["timed-visibility"]
        assert np.allclose(xyz(obj, "scale"), 1)
        assert abs(math.remainder(obj["rotation-y"] - yaw, 360)) < 0.02
        assert np.allclose(xyz(obj, "rotation")[[0, 2]], 0, atol=1e-3)
        assert obj["parts-count"] == 2 and len(obj["parts"]) == 2
        assert obj["colliders-count"] == 1 and len(obj["colliders"]) == 1
        base_y = obj["position-y"]
        # Locate wall and roof parts by mesh name.
        parts = {p["mesh"]: p for p in obj["parts"].values()}
        assert set(parts) == {style["mesh_box"], style["mesh_roof"]}
        wall_p = parts[style["mesh_box"]]
        roof_p = parts[style["mesh_roof"]]
        expected_wall_pos = [x, base_y + wall / 2, z]
        expected_roof_pos = [x, base_y + wall - 0.02, z]
        assert np.allclose(xyz(wall_p, "local-position"), expected_wall_pos, atol=0.005)
        assert np.allclose(xyz(roof_p, "local-position"), expected_roof_pos, atol=0.005)
        assert np.allclose(xyz(wall_p, "local-scale"), [width, wall, depth], atol=0.005)
        if ridge == "x":
            roof_rot = yaw + 90
            roof_scale = [depth + 2*overhang, roof_h, width + 2*overhang]
        else:
            roof_rot = yaw
            roof_scale = [width + 2*overhang, roof_h, depth + 2*overhang]
        assert np.allclose(xyz(roof_p, "local-scale"), roof_scale, atol=0.005)
        assert abs(math.remainder(roof_p["local-rotation-y"] - roof_rot, 360)) < 0.02
        assert np.allclose(xyz(wall_p, "local-rotation")[[0, 2]], 0, atol=1e-3)
        for part in (wall_p, roof_p):
            assert part["materials-count"] == 1 and len(part["materials"]) == 1
            m = part["materials"]["value-0"]
            for key in ("base-tex", "metallic-tex", "roughness-tex", "normal-tex", "emission-tex"):
                assert not m.get(key), f"{b['name']}: textura inesperada {key}"
            assert m["render-mode"] == 0 and m["cull-mode"] == 2 and m["lit"]
            assert np.allclose([m["base-color-r"], m["base-color-g"], m["base-color-b"], m["base-color-a"]],
                               color, atol=1e-4)
            assert m["base-color-r"] > m["base-color-g"] > m["base-color-b"]
            assert abs(m["metallic"] - style["metallic"]) < 1e-4
            assert abs(m["smoothness"] - style["smoothness"]) < 1e-4
        col = obj["colliders"]["value-0"]
        assert col["shape"] == 0 and col["surface-type"] == 0
        assert np.allclose(xyz(col, "local-position"), [x, base_y + wall / 2, z], atol=0.005)
        assert abs(math.remainder(col["local-rotation-y"] - yaw, 360)) < 0.02
        assert np.allclose(xyz(col, "local-scale"), 1, atol=1e-5)
        assert np.allclose(xyz(col, "size"), [width, wall, depth], atol=0.005)
        # Foundation below the visual snow at the full footprint and enough
        # wall remaining above the uphill snow to read as a building.
        poly = building_footprint(x, z, yaw, width, depth)
        # Check the eaves' overhang does not touch any native lift geometry.
        for line in native_lines:
            assert poly.distance(line) > 10, f"{b['name']} demasiado cerca de un andarivel"
        for sp in spawns.values():
            sx, sz = sp["position-x"], sp["position-z"]
            yaw_s = math.radians(sp["rotation-y"])
            fwd = np.array([math.sin(yaw_s), math.cos(yaw_s)])
            launch = LineString([(sx, sz), (sx, sz) + 25*fwd])
            assert poly.distance(Point(sx, sz)) > 8, f"{b['name']} junto a {sp['name']}"
            assert poly.distance(launch) > 6, f"{b['name']} bloquea la salida {sp['name']}"
        # Sample the snow on the perimeter and interior.
        boundary = LineString(poly.exterior.coords).segmentize(0.8)
        bx, bz = shapely.get_coordinates(boundary).T
        xmin, zmin, xmax, zmax = poly.bounds
        xs, zs = np.meshgrid(np.linspace(xmin, xmax, 9), np.linspace(zmin, zmax, 7))
        pts = np.column_stack([np.r_[bx, xs.ravel()], np.r_[bz, zs.ravel()]])
        hs = np.array([surface(px, pz)[0] for px, pz in pts])
        assert hs.min() - base_y > 0.08, f"{b['name']}: base por encima de la nieve"
        margin = base_y + wall - hs.max()
        assert margin > 0.65, f"{b['name']}: demasiado enterrado ({margin:.2f} m)"
        footprints.append(poly)
        print(f"  {b['name']}: {width:g}×{depth:g} m, pared {wall:g} m + techo {roof_h:g} m, "
              f"nieve {hs.min():.2f}..{hs.max():.2f} m, muro libre {margin:.1f} m")
    for i, a in enumerate(footprints):
        for b in footprints[i+1:]:
            assert a.distance(b) > 1.0, "Edificios superpuestos"
    return objects


def main(path: Path):
    d = json.loads(path.read_text())
    required = ["id", "name", "version", "mod-version", "author", "chunks", "spawnpoints"]
    for k in required:
        assert k in d, f"missing {k}"
    print("map:", d["id"], "|", d["name"], "| v", d["version"], "| author", d["author"])
    n_chunks = d.get("chunks-count", len(d["chunks"]))
    print("chunks:", n_chunks, "spawnpoints:", d.get("spawnpoints-count"))
    assert n_chunks == len(d["chunks"]) == 1
    assert d["spawnpoints-count"] == len(d["spawnpoints"])
    for ck, ch in d["chunks"].items():
        res = ch["heightmap-resolution"]
        raw = decode_blob(ch["terrain-data"])
        print(f"chunk {ck}: pos=({ch['position-x']:.1f},{ch['position-y']:.1f},{ch['position-z']:.1f}) "
              f"size=({ch['size-x']:.0f},{ch['size-y']:.0f},{ch['size-z']:.0f}) res={res} terrain_raw={len(raw)}")
        assert len(raw) == res * res * 2, f"heightmap bytes {len(raw)} != {res*res*2}"
        arr = np.frombuffer(raw, dtype="<u2").reshape(res, res)
        print(f"  height normalized min/max: {arr.min()/65535:.4f} .. {arr.max()/65535:.4f}, "
              f"elevation {ch['position-y'] + arr.min()/65535*ch['size-y']:.1f} .. "
              f"{ch['position-y'] + arr.max()/65535*ch['size-y']:.1f} m")
        for mk in ("snow-mask", "snow-mask-2"):
            tex = ch[mk]
            png = decode_blob(tex["data"])
            im = Image.open(io.BytesIO(png)).convert("RGBA")
            a = np.asarray(im)
            print(f"  {mk}: {im.size} fmt={tex['format']} enc={tex['encoding']} "
                  f"R={a[...,0].min()}..{a[...,0].max()} A={a[...,3].min()}..{a[...,3].max()} "
                  f"Amean={a[...,3].mean()/255:.3f} png={len(png)/1e6:.2f}MB")
            assert im.size == (tex["width"], tex["height"])
            if mk == "snow-mask":
                alpha = a[..., 3].astype(float) / 255
                assert alpha.min() == 0 and alpha.max() == 1 and np.unique(alpha).size > 100
        print(f"  snow-mask-4channel={ch['snow-mask-4channel']} objects={ch['objects-count']} "
              f"custom={ch['custom-objects-count']} trees={ch['tree-prototypes-count']} repeats={ch['repeats']}")
        assert ch["snow-mask-4channel"]
        heights = ch["position-y"] + arr.astype(float) * (ch["size-y"]/65535)
        decorated = d["id"] in ("valle-nevado-prado-14", "valle-nevado-prado-15", "valle-nevado-prado-16")
        park = decorated
        station_exits = park or d["id"] == "valle-nevado-prado-13"
        check_placements(ch, heights, alpha, d["spawnpoints"],
                         station_exits or d["id"] == "valle-nevado-prado-12", station_exits, park)
        if d["id"] in ("valle-nevado-prado-15", "valle-nevado-prado-16"):
            sector_cfg = json.loads(Path(__file__).with_name("prado15.json").read_text())["sector"]
            if d["id"] == "valle-nevado-prado-16":
                sector_cfg.update(json.loads(Path(__file__).with_name("prado16.json").read_text())["sector"])
            assert d["mesh-library"] and not d["texture-library"]
            origin = xyz(ch)
            size = xyz(ch, "size")
            def surface(x, z):
                u, v = (x-origin[0])/size[0], (z-origin[2])/size[2]
                assert 0 <= u <= 1 and 0 <= v <= 1
                h = map_coordinates(heights, [[v*(len(heights)-1)], [u*(len(heights)-1)]], order=1)[0]
                a = map_coordinates(alpha, [[v*len(alpha)-0.5], [u*len(alpha)-0.5]],
                                    order=1, mode="nearest")[0]
                return h + a, a
            native_lines = []
            for obj in ch["objects"].values():
                if "lift" not in obj:
                    continue
                base = xyz(obj)
                lift = obj["lift"]
                posts = [base + xyz(lift["masts"], f"value-{i}") for i in range(lift["masts-count"])]
                native_lines.append(LineString([q[[0, 2]] for q in [base, *posts, base + xyz(lift, "end-position")]]))
            print("  Edificios de óxido:")
            check_buildings(ch, heights, alpha, d["mesh-library"], sector_cfg,
                            surface, d["spawnpoints"], native_lines)
        elif d["id"] not in ("valle-nevado-prado-12", "valle-nevado-prado-13"):
            assert ch["custom-objects-count"] == 0 and not d["mesh-library"]
        if d["id"] == "valle-nevado-prado-16":
            print("  Velocidades de salida:")
            check_spawn_velocities(d["spawnpoints"], json.loads(
                Path(__file__).with_name("prado16.json").read_text())["sector"])
    print("OK")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("output/valle-nevado-prado.jbrmap"))
