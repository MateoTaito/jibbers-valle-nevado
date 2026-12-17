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
        park = d["id"] == "valle-nevado-prado-14"
        station_exits = park or d["id"] == "valle-nevado-prado-13"
        check_placements(ch, heights, alpha, d["spawnpoints"],
                         station_exits or d["id"] == "valle-nevado-prado-12", station_exits, park)
    print("OK")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("output/valle-nevado-prado.jbrmap"))
