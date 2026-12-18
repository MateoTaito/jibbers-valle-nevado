"""Simple rust-metal buildings for the Prado map.

Every building is a plain rectangular hall with a gable roof. The generator
writes native CustomMapObject data (render parts, convex-safe box colliders and
a shared oxide-brown trims material), so no detailed assets or prefabs are
required. Footprints are kept off the groomed runs, lift pads and spawn paths.
"""
from __future__ import annotations

import base64
import gzip
import math

import numpy as np
import shapely
from scipy.ndimage import map_coordinates
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box

from sector import gondola_pad, vector


def gz_b64(data: bytes) -> str:
    return base64.b64encode(gzip.compress(data, compresslevel=9, mtime=0)).decode("ascii")


def building_footprint(x: float, z: float, yaw: float, width: float, depth: float) -> Polygon:
    """World XZ rectangle for a Unity Y rotation in degrees (positive yaw turns +Z toward +X)."""
    rect = box(-width / 2, -depth / 2, width / 2, depth / 2)
    return affinity.translate(affinity.rotate(rect, -yaw, origin=(0, 0)), x, z)


def _face(vertices, order, normal, uvs=None):
    """Append one flat-shaded face with winding whose cross product is the outward normal."""
    p = np.asarray([vertices[i] for i in order], dtype=np.float64)
    n = np.asarray(normal, dtype=np.float64)
    n /= np.linalg.norm(n)
    c = np.cross(p[1] - p[0], p[2] - p[0])
    reversed_face = float(c @ n) < 0
    if reversed_face:
        order = list(reversed(order))
        p = p[::-1]
    out_v = [p[0], p[1], p[2]]
    if len(order) == 4:
        out_v.append(p[3])
    if uvs is None:
        out_uv = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=np.float64)[:len(out_v)]
    else:
        out_uv = np.asarray(uvs, dtype=np.float64)
        if reversed_face:
            out_uv = out_uv[::-1]
    return out_v, n, out_uv


def _mesh_from_faces(faces):
    verts, norms, uvs, tris = [], [], [], []
    for face_verts, normal, face_uvs in faces:
        start = len(verts)
        for p, uv in zip(face_verts, face_uvs):
            verts.append(p)
            norms.append(normal)
            uvs.append(uv)
        count = len(face_verts)
        if count == 3:
            tris.extend([start, start + 1, start + 2])
        elif count == 4:
            tris.extend([start, start + 1, start + 2, start, start + 2, start + 3])
        else:
            raise ValueError("Only triangles and quads are supported")
    return (np.asarray(verts, dtype="<f4"), np.asarray(norms, dtype="<f4"),
            np.asarray(uvs, dtype="<f4"), np.asarray(tris, dtype="<i4"))


def _pack_mesh(name, arrays):
    verts, norms, uvs, tris = arrays
    return {
        "vertex-count": int(len(verts)),
        "vertices": gz_b64(verts.tobytes()),
        "normals": gz_b64(norms.tobytes()),
        "tangents": None,
        "colors": None,
        "uvs": gz_b64(uvs.tobytes()),
        "uv2s": None,
        "uv3s": None,
        "uv4s": None,
        "submesh-count": 1,
        "triangles-0": gz_b64(tris.tobytes()),
    }


def unit_box_arrays():
    faces = []
    # +Z, -Z, +X, -X, +Y, -Y; each face lists the four corners, outward normal.
    faces.append(_face(
        [(-.5, -.5, .5), (.5, -.5, .5), (.5, .5, .5), (-.5, .5, .5)],
        [0, 1, 2, 3], (0, 0, 1)))
    faces.append(_face(
        [(.5, -.5, -.5), (-.5, -.5, -.5), (-.5, .5, -.5), (.5, .5, -.5)],
        [0, 1, 2, 3], (0, 0, -1)))
    faces.append(_face(
        [(.5, -.5, -.5), (.5, -.5, .5), (.5, .5, .5), (.5, .5, -.5)],
        [0, 1, 2, 3], (1, 0, 0)))
    faces.append(_face(
        [(-.5, -.5, .5), (-.5, -.5, -.5), (-.5, .5, -.5), (-.5, .5, .5)],
        [0, 1, 2, 3], (-1, 0, 0)))
    faces.append(_face(
        [(-.5, .5, .5), (.5, .5, .5), (.5, .5, -.5), (-.5, .5, -.5)],
        [0, 1, 2, 3], (0, 1, 0)))
    faces.append(_face(
        [(-.5, -.5, -.5), (.5, -.5, -.5), (.5, -.5, .5), (-.5, -.5, .5)],
        [0, 1, 2, 3], (0, -1, 0)))
    return _mesh_from_faces(faces)


def unit_gable_arrays():
    """Closed triangular-prism roof: X spans the slopes, Z is the ridge, Y=0..1."""
    corners = [(-.5, 0, -.5), (.5, 0, -.5), (.5, 0, .5), (-.5, 0, .5),
               (0, 1, -.5), (0, 1, .5)]
    faces = []
    # Slopes and eaves; ridge runs along Z. The roof rises 1 unit over half a
    # unit of X, so the outward normals follow the 2:1 pitch.
    faces.append(_face(corners, [0, 3, 5, 4], (-2, 1, 0)))
    faces.append(_face(corners, [1, 2, 5, 4], (2, 1, 0)))
    # Gable ends.
    faces.append(_face(corners, [0, 1, 4], (0, 0, -1)))
    faces.append(_face(corners, [3, 2, 5], (0, 0, 1)))
    # Underside so the eaves overhang has a visible metal soffit.
    faces.append(_face(corners, [0, 1, 2, 3], (0, -1, 0)))
    return _mesh_from_faces(faces)


def _material(style):
    color = [float(c) for c in style["base_color"]]
    if len(color) != 4:
        raise ValueError("building_style.base_color must have RGBA")
    return {
        "base-tex": "",
        "metallic-tex": "",
        "roughness-tex": "",
        "normal-tex": "",
        "emission-tex": "",
        "render-mode": 0,
        "alpha-cutoff": 0.5,
        "tiling-x": 1.0,
        "tiling-y": 1.0,
        "offset-x": 0.0,
        "offset-y": 0.0,
        "cull-mode": 2,
        "base-color-r": color[0],
        "base-color-g": color[1],
        "base-color-b": color[2],
        "base-color-a": color[3],
        "emission-color-r": 0.0,
        "emission-color-g": 0.0,
        "emission-color-b": 0.0,
        "metallic": float(style["metallic"]),
        "smoothness": float(style["smoothness"]),
        "lit": True,
    }


def _surface_samples(terrain, powder, footprint):
    # Perimeter at sub-cell spacing and a regular interior grid ensure the
    # foundation is below the snow surface everywhere, not only at the centre.
    boundary = LineString(footprint.exterior.coords).segmentize(0.7)
    bx, bz = shapely.get_coordinates(boundary).T
    xmin, zmin, xmax, zmax = footprint.bounds
    xs = np.arange(xmin, xmax + 0.4, 0.8)
    zs = np.arange(zmin, zmax + 0.4, 0.8)
    xx, zz = np.meshgrid(xs, zs)
    inside = shapely.contains_xy(footprint, xx, zz)
    px = np.concatenate([bx, xx[inside]])
    pz = np.concatenate([bz, zz[inside]])
    hs = map_coordinates(terrain.h,
                         [(pz - terrain.zmin) / terrain.dz, (px - terrain.xmin) / terrain.dx],
                         order=1, mode="nearest")
    a = map_coordinates(powder,
                        [(pz - terrain.zmin) / terrain.dz, (px - terrain.xmin) / terrain.dx],
                        order=1, mode="nearest")
    return hs, a


def _part(mesh_key, position, rotation, scale, material):
    return {
        "mesh": mesh_key,
        **vector("local-position", *position),
        **vector("local-rotation", *rotation),
        **vector("local-scale", *scale),
        "materials-count": 1,
        "materials": {"value-0": dict(material)},
        "lod-group-index": -1,
        "lod-index": 0,
        "shadow-casting-mode": 1,
    }


def make_buildings(terrain, powder, sector, pistes, lifts, starts=None):
    """Return (custom_object_dicts, mesh_library, records, style) for a sector."""
    zones = sector.get("building_zones", [])
    if not zones:
        return [], {}, [], None
    style = sector["building_style"]
    material = _material(style)
    overhang = float(style.get("roof_overhang_m", 0.6))
    foundation = float(style.get("foundation_m", 0.4))
    box_name, roof_name = style["mesh_box"], style["mesh_roof"]
    library = {
        box_name: _pack_mesh(box_name, unit_box_arrays()),
        roof_name: _pack_mesh(roof_name, unit_gable_arrays()),
    }

    objects, records = [], []
    footprints = []
    for zone in zones:
        for spec in zone["buildings"]:
            x, z = map(float, spec["center_xz"])
            yaw = float(spec.get("yaw", 0.0))
            width, depth = map(float, spec["size_m"])
            wall = float(spec["wall_m"])
            roof = float(spec["roof_m"])
            ridge = spec.get("ridge", "x")
            if ridge not in ("x", "z"):
                raise ValueError(f"Invalid roof ridge for {spec['name']}: {ridge}")
            if min(width, depth, wall, roof) <= 0:
                raise ValueError(f"Invalid building dimensions: {spec['name']}")
            footprint = building_footprint(x, z, yaw, width, depth)
            if not terrain.bounds.contains(footprint.buffer(overhang + 1)):
                raise ValueError(f"Building outside terrain: {spec['name']}")
            for other in footprints:
                if footprint.distance(other) < 1.5:
                    raise ValueError(f"Building footprints too close: {spec['name']}")
            footprints.append(footprint)
            hs, al = _surface_samples(terrain, powder, footprint)
            surface_min = float((hs + al).min())
            surface_max = float((hs + al).max())
            base_y = surface_min - foundation
            if base_y + wall < surface_max + 0.8:
                raise ValueError(f"Building {spec['name']} is too low on the slope")
            roof_y = base_y + wall - 0.02
            top_y = base_y + wall + roof
            objects.append({
                "surface-type": 0,
                "disable-distance-culling": False,
                "timed-visibility": False,
                **vector("position", x, base_y, z),
                **vector("rotation", 0.0, yaw, 0.0),
                **vector("scale", 1.0, 1.0, 1.0),
                "parts-count": 2,
                "parts": {
                    "value-0": _part(box_name, (x, base_y + wall / 2, z), (0.0, yaw, 0.0),
                                     (width, wall, depth), material),
                    "value-1": _part(roof_name, (x, roof_y, z),
                                     (0.0, yaw + (90.0 if ridge == "x" else 0.0), 0.0),
                                     ((depth + 2 * overhang, roof, width + 2 * overhang)
                                      if ridge == "x" else
                                      (width + 2 * overhang, roof, depth + 2 * overhang)),
                                     material),
                },
                "colliders-count": 1,
                "colliders": {
                    "value-0": {
                        "shape": 0,
                        "surface-type": 0,
                        **vector("local-position", x, base_y + wall / 2, z),
                        **vector("local-rotation", 0.0, yaw, 0.0),
                        **vector("local-scale", 1.0, 1.0, 1.0),
                        "center-x": 0.0, "center-y": 0.0, "center-z": 0.0,
                        **vector("size", width, wall, depth),
                        "radius": 0.0, "height": 0.0, "direction": 0, "mesh-ref": "",
                    },
                },
                "lod-groups-count": 0, "lod-groups": {},
                "lights-count": 0, "lights": {},
            })
            coords = np.asarray(footprint.exterior.coords)
            records.append({
                "zone": zone["name"], "name": spec["name"], "kind": "gable_hall",
                "center_xz": [x, z], "base_y": base_y, "top_y": top_y,
                "yaw_deg": yaw, "size_m": [width, depth],
                "wall_height_m": wall, "roof_height_m": roof, "ridge": ridge,
                "overhang_m": overhang, "footprint_xz": coords.round(3).tolist(),
                "snow_surface_y": [surface_min, surface_max],
            })
    _validate_clearances(footprints, records, sector, pistes, lifts, starts or {})
    return objects, library, records, {
        "material": material,
        "overhang_m": overhang,
        "foundation_m": foundation,
        "mesh_box": box_name, "mesh_roof": roof_name,
    }


def _validate_clearances(footprints, records, sector, pistes, lifts, starts):
    """Reject a building footprint that collides with a groomed piste or lift."""
    for footprint, rec in zip(footprints, records):
        for line, width in [*pistes, *sector.get("extra_benches", [])]:
            if line.distance(footprint) < width / 2 + 2.5:
                raise ValueError(f"Building {rec['name']} is too close to a piste")
        for spec in sector.get("station_exits", {}).values():
            route = LineString(spec["path_xz"])
            if route.distance(footprint) < spec["width_m"] / 2 + 2.5:
                raise ValueError(f"Building {rec['name']} blocks a station exit")
        if "prado_link_xz" in sector:
            route = LineString(sector["prado_link_xz"])
            if route.distance(footprint) < 6.5 + 2.5:
                raise ValueError(f"Building {rec['name']} blocks the Prado link")
        for lift in lifts:
            if lift.line.distance(footprint) < 12.0:
                raise ValueError(f"Building {rec['name']} is under or beside {lift.name}")
            for i, station in enumerate(lift.stations):
                if lift.kind == "gondola" and "gondola_pad_m" in sector:
                    zone = gondola_pad(lift, station, sector["gondola_pad_m"])
                    if zone.distance(footprint) < 2.0:
                        raise ValueError(f"Building {rec['name']} invades the gondola pad")
                else:
                    if station.distance(footprint) < (14 if lift.kind == "chairlift" else 9):
                        raise ValueError(f"Building {rec['name']} invades {lift.name} terminal")
        for name, (line, _) in starts.items():
            # A small margin from every spawn point and its first 30 m.
            launch = LineString([line.interpolate(0), line.interpolate(min(30, line.length))])
            if Point(line.coords[0][0], line.coords[0][1]).distance(footprint) < 8:
                raise ValueError(f"Building {rec['name']} is next to spawn {name}")
            if launch.distance(footprint) < 6 + 1.5:
                raise ValueError(f"Building {rec['name']} blocks spawn {name}")
        if "snowpark" in sector:
            park = sector["snowpark"]
            if Polygon(park["grade_area_xz"]).distance(footprint) < 2.0:
                raise ValueError(f"Building {rec['name']} invades the snowpark")
            park_launch = LineString([park["spawn_xz"], park["aim_xz"]]).buffer(8)
            if park_launch.distance(footprint) < 1.5:
                raise ValueError(f"Building {rec['name']} blocks the snowpark entrance")


def add_buildings_to_preview(draw, px, buildings):
    """Small outlines on the overview; the full 3D shape is in the map."""
    if not buildings:
        return
    for rec in buildings:
        pts = [px(x, z) for x, z in rec["footprint_xz"]]
        draw.line(pts, "#6e2e16", width=2)
        x, y = px(*rec["center_xz"])
        # A tiny warm dot marks each simple rust-metal volume.
        draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill="#9d4a22", outline="#4e2111")
