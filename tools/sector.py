"""Geometry of the Prado sector. Horizontal coordinates are local metres (east, north)."""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
import shapely
from rasterio import Affine
from rasterio.features import rasterize
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d, map_coordinates
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon, box


@dataclass
class Lift:
    name: str
    osm_id: int
    aerialway: str
    kind: str
    line: LineString
    masts: list[Point]
    survey: LineString

    @property
    def stations(self):
        return Point(self.line.coords[0]), Point(self.line.coords[-1])


class Terrain:
    """Unity grid: [0, 0] is the southwest vertex, not a texel centre."""

    def __init__(self, heights, extent):
        self.h = heights
        self.xmin, xmax, self.zmin, zmax = extent
        self.bounds = box(self.xmin, self.zmin, xmax, zmax)
        self.dx = (xmax - self.xmin) / (heights.shape[1] - 1)
        self.dz = (zmax - self.zmin) / (heights.shape[0] - 1)

    def height(self, x, z):
        fx, fz = (x - self.xmin) / self.dx, (z - self.zmin) / self.dz
        if not (0 <= fx <= self.h.shape[1] - 1 and 0 <= fz <= self.h.shape[0] - 1):
            raise ValueError(f"Outside terrain: {x}, {z}")
        i, j = min(int(fx), self.h.shape[1] - 2), min(int(fz), self.h.shape[0] - 2)
        u, v = fx - i, fz - j
        a, b = self.h[j:j+2, i:i+2]
        return float((1-v) * ((1-u)*a[0] + u*a[1]) + v * ((1-u)*b[0] + u*b[1]))

    def patch(self, geometry, radius):
        """Grid slice and world coordinates around a point or short line."""
        left, bottom, right, top = geometry.bounds
        i = max(0, math.floor((left - radius - self.xmin) / self.dx))
        j = max(0, math.floor((bottom - radius - self.zmin) / self.dz))
        end_i = min(self.h.shape[1], math.ceil((right + radius - self.xmin) / self.dx) + 1)
        end_j = min(self.h.shape[0], math.ceil((top + radius - self.zmin) / self.dz) + 1)
        z, x = np.ogrid[j:end_j, i:end_i]
        return np.s_[j:end_j, i:end_i], self.xmin + x*self.dx, self.zmin + z*self.dz


def select_routes(ways, project, sector, terrain):
    """Only the vetted OSM segments; labels and junctions follow 3MAPA, not its projection."""
    def points(way):
        return [project(p["lon"], p["lat"]) for p in way["geometry"]]

    pistes, records, starts = [], [], {}
    for spec in sector["pistes"]:
        way = ways[spec["id"]]
        tags = way["tags"]
        pts = points(way)
        for i, point in spec.get("replace", {}).items():
            pts[int(i)] = point
        line = LineString(spec.get("path_xz", pts[spec.get("start", 0):]))
        width = spec["width_m"]
        if tags.get("piste:type") != "downhill" or not terrain.bounds.contains(line.buffer(width/2)):
            raise ValueError(f"Check sector/OSM data for {spec['name']}: {way['id']}")
        pistes.append((line, width))
        records.append({
            "id": spec.get("segment_id", way["id"]), "name": spec["name"], "osm_name": tags.get("name", ""),
            "difficulty": spec.get("difficulty", tags.get("piste:difficulty")),
            "type": tags["piste:type"], "width_m": width, "length_m": round(line.length, 1),
        })
        if "osm_ids" in spec:
            records[-1]["osm_ids"] = spec["osm_ids"]
        for name, anchor in spec.get("spawns", {}).items():
            starts[name] = (line, line.project(Point(anchor)))

    aerialways = {w["tags"]["name"]: w for w in ways.values()
                  if w.get("tags", {}).get("aerialway") and w["tags"].get("name")}
    types = {"chair_lift": "chairlift", "gondola": "gondola", "platter": "tbar", "rope_tow": "ropetow"}
    lifts = []
    for name in sector["include_lifts"]:
        edit = sector.get("lift_edits", {}).get(name, {})
        if edit.get("manual"):
            line = LineString([edit["base_xz"], edit["top_xz"]])
            lifts.append(Lift(name, None, "t-bar", "tbar", line, [], line))
            continue
        w = aerialways[edit.get("source", name)]
        aerialway = w["tags"]["aerialway"]
        kind = "tbar" if aerialway == "t-bar" else types[aerialway]
        pts = points(w)
        if terrain.height(*pts[0]) > terrain.height(*pts[-1]):
            pts.reverse()
        # Keep the original surveyed endpoints as control points for the DTM,
        # even when the entrance in the skiable map moves to the piste edge.
        survey = LineString(pts)
        kind = edit.get("kind", kind)
        if "base_xz" in edit or "top_xz" in edit:
            pts = [edit.get("base_xz", pts[0]), edit.get("top_xz", pts[-1])]
        # Rope tows have no mast template in Map Tools. Their cable goes straight across.
        line = LineString([pts[0], pts[-1]] if kind == "ropetow" else pts)
        if not terrain.bounds.contains(line.buffer(sector["station_clear_radius_m"])):
            raise ValueError(f"{name} is not entirely in the current sector")
        lifts.append(Lift(name, w["id"], aerialway, kind, line, [], survey))

    if "station_exits" in sector:
        starts = {name: (LineString(exit["path_xz"]), 0.0)
                  for name, exit in sector["station_exits"].items()}
        if set(starts) != {lift.name for lift in lifts}:
            raise ValueError("Each lift needs a single station exit")

    for lift in lifts:
        if lift.kind == "ropetow":
            continue
        spacing = sector["mast_spacing_m"]
        if lift.kind == "tbar":
            spacing = min(spacing, 32)
        if lift.name in sector.get("summits", {}):
            if lift.kind == "tbar":
                spacing = 24 if lift.name == "Arrastre Andes" else 22
            elif lift.name == "Andes Express":
                spacing = 30
        spans = math.ceil(lift.line.length / spacing)
        step = lift.line.length / spans
        crossings = [line for line, _ in pistes] + [other.line for other in lifts if other != lift]
        if "station_exits" in sector:
            crossings.extend(line for line, _ in starts.values())
        for i in range(1, spans):
            # Shift towers near crossings off the ski line, keeping spans near uniform.
            d = i * step
            if lift.kind == "tbar" or lift.name == "Andes Express":
                lift.masts.append(lift.line.interpolate(d))
                continue
            previous = lift.line.project(lift.masts[-1]) if lift.masts else 0
            best, location = -math.inf, d
            for offset in range(-12, 13):
                if not 24 <= d + offset - previous <= 55:
                    continue
                p = lift.line.interpolate(d + offset)
                separation = min(line.distance(p) for line in crossings)
                score = min(14, separation) - 0.12 * abs(offset)
                if score > best:
                    location, best = d + offset, score
            lift.masts.append(lift.line.interpolate(location))
    return pistes, records, lifts, starts


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2*t)


def ease_crossfall(terrain, line, width):
    """Bench a traverse across a steep side hill without flattening its descent."""
    region, x, z = terrain.patch(line, width/2 + 6)
    nearest = line.interpolate(line.project(shapely.points(x, z)))
    cx, cz = shapely.get_x(nearest), shapely.get_y(nearest)
    centre_h = map_coordinates(terrain.h, [(cz-terrain.zmin)/terrain.dz, (cx-terrain.xmin)/terrain.dx], order=1)
    h = terrain.h[region]
    weight = 1 - smoothstep((np.hypot(x-cx, z-cz) - 4) / (width/2 - 4))
    correction = weight * np.clip(0.85 * (centre_h - h), -1.8, 1.8)
    h += gaussian_filter(correction, sigma=(1.7/terrain.dz, 1.7/terrain.dx))


def bench_pistes(terrain, routes, strength):
    """Grade across the path, not along it. Blend intersecting cuts in one pass."""
    heights = terrain.h
    total = np.zeros_like(heights)
    weights = np.zeros_like(heights)
    cover = np.zeros_like(heights)
    for line, width in routes:
        # Fit a gently curving centreline and sample the original longitudinal
        # profile. The tangent projection avoids one-metre steps along the run.
        s = np.linspace(0, line.length, math.ceil(line.length)+1)
        centre = shapely.get_coordinates(line.interpolate(s))
        centre = gaussian_filter1d(centre, min(6, width/4), axis=0, mode="nearest")
        tangent = np.gradient(centre, axis=0)
        tangent /= np.linalg.norm(tangent, axis=1)[:, None]
        profile = map_coordinates(heights, [(centre[:, 1]-terrain.zmin)/terrain.dz,
                                          (centre[:, 0]-terrain.xmin)/terrain.dx], order=1)
        profile = gaussian_filter1d(profile, 2.5, mode="nearest")
        grade = np.gradient(profile) / np.linalg.norm(np.gradient(centre, axis=0), axis=1)

        radius = width/2 + min(width*0.7, 15)
        region, x, z = terrain.patch(line, radius+2)
        points = np.stack(np.broadcast_arrays(x, z), axis=-1)
        dist, idx = cKDTree(centre).query(points, distance_upper_bound=radius)
        valid = np.isfinite(dist)
        j = idx[valid]
        along = np.sum((points[valid] - centre[j])*tangent[j], axis=1)
        target = profile[j] + np.clip(along, -5, 5)*grade[j]
        # Carry the bench through the shoulders and feather into the hill.
        # Prefer the closest centre at crossings; never add two cuts together.
        d = dist[valid]
        edge = 1 - smoothstep((d - 0.39*width)/(radius - 0.39*width))
        w = edge * np.exp(-(d/(0.36*width))**2)
        total[region][valid] += (target - heights[region][valid])*w
        weights[region][valid] += w
        cover[region][valid] = np.maximum(cover[region][valid], edge)
    correction = total / np.maximum(weights, 1e-6) * cover
    heights += strength * gaussian_filter(correction, sigma=(1.8/terrain.dz, 1.8/terrain.dx))


def blend_terminals(terrain, pistes, lifts, sector, powder):
    """Keep the station pads from spilling sideways across the adjacent runs."""
    from shapely.ops import substring

    bank = powder * (sector["off_piste_raise_m"] + sector["piste_cut_m"])
    terrain.h -= bank
    for lift in lifts:
        if lift.kind == "tbar":
            bench_pistes(terrain, [(lift.line, 6)], 0.92)
        if lift.name not in ("Vaivén", "Bajo Cero"):
            continue
        station = lift.stations[1]
        nearby = [(substring(line, 0, 75), width) for line, width in pistes
                  if Point(line.coords[0]).distance(station) < 32]
        pad = (gondola_pad(lift, station, sector["gondola_pad_m"])
               if lift.kind == "gondola" else station.buffer(11))
        region, x, z = terrain.patch(pad, 100)
        dist = shapely.distance(pad, shapely.points(x, z))
        before = terrain.h[region].copy()
        bench_pistes(terrain, nearby, 0.98)
        w = smoothstep((dist-1.6)/5) * (1 - smoothstep((dist-40)/18))
        terrain.h[region] = before + w*(terrain.h[region] - before)
    terrain.h += bank


def level_exits(terrain, exits):
    """A ski-length tangent plane at each exit, easing into the descent."""
    for exit in exits.values():
        if exit.get("glide_mps"):
            continue  # Already on the gondola's level platform.
        line = LineString(exit["path_xz"])
        a = line.interpolate(0)
        ahead = line.interpolate(20)
        direction = np.array([ahead.x-a.x, ahead.y-a.y])
        direction /= np.linalg.norm(direction)
        start = terrain.height(a.x, a.y)
        drop = start - terrain.height(a.x+4*direction[0], a.y+4*direction[1])
        grade = np.clip(drop/4, 0.025, 0.28)
        region, x, z = terrain.patch(a, 5.5)
        along = (x-a.x)*direction[0] + (z-a.y)*direction[1]
        side = (x-a.x)*direction[1] - (z-a.y)*direction[0]
        weight = 1 - smoothstep((np.hypot(along, 1.3*side) - 2.2)/3.3)
        h = terrain.h[region]
        h += weight * (start - grade*along - h)


def grade_rope(terrain, lift, sector, lifts):
    """Low ropes run about 1 m above a narrow, straight, cross-level tow lane."""
    a, b = lift.stations
    ha, hb = terrain.height(a.x, a.y), terrain.height(b.x, b.y)
    half_width = sector.get("rope_flat_half_width_m", 2.4)
    blend = 9 if "rope_flat_half_width_m" in sector else 5.6
    region, x, z = terrain.patch(lift.line, half_width + blend)
    t = ((x-a.x)*(b.x-a.x) + (z-a.y)*(b.y-a.y)) / lift.line.length**2
    u = np.clip(t, 0, 1)
    dist = np.hypot(x - a.x - u*(b.x-a.x), z - a.y - u*(b.y-a.y))
    weight = 1 - smoothstep((dist - half_width) / blend)
    h = terrain.h[region]
    target = ha + t*(hb-ha)
    if "rope_flat_half_width_m" in sector:
        # The wheel feet extend just 12 cm below the pivot. Cut the lane
        # under both strands rather than suspending the stations in midair.
        target -= 0.31 * smoothstep(np.minimum(u, 1-u) * lift.line.length / 9)
        outside = np.abs(t-u) * lift.line.length
        target -= 0.45 * (t-u)*(hb-ha) * (1 - smoothstep((outside-1)/4))
        # Carrusel and Telecuerda are only 7.4 m apart. Feather the
        # embankment between them without tilting either tow lane.
        for other in lifts:
            if other != lift and other.kind in ("ropetow", "tbar") and lift.line.distance(other.line) < half_width + blend:
                separation = shapely.distance(other.line, shapely.points(x, z))
                weight *= smoothstep((separation - 2.5)/4)
    h += weight * (target - h)


def gondola_pad(lift, station, dimensions):
    a, b = lift.stations
    direction = np.array([b.x - a.x, b.y - a.y])
    direction /= np.linalg.norm(direction)
    along = direction * dimensions[1] / 2
    across = np.array([direction[1], -direction[0]]) * dimensions[0] / 2
    centre = np.array([station.x, station.y])
    return Polygon([centre + i*along + j*across for i, j in ((1,1), (1,-1), (-1,-1), (-1,1))])


def shape_snow(terrain, sector, pistes, lifts):
    """One continuous field drives both the R16 relief and the powder texture."""
    cut = sector.get("piste_cut_m", 0)
    base_levels = {lift.name: terrain.height(*lift.line.coords[0])-cut for lift in lifts}
    exits = [(LineString(spec["path_xz"]), spec["width_m"])
             for spec in sector.get("station_exits", {}).values()]
    if "prado_link_xz" in sector:
        exits.append((LineString(sector["prado_link_xz"]), 13))
    if "crossfall_reduction" in sector:
        if "summits" in sector:
            from valle import downhill
            downhill(terrain, pistes)
        bench_pistes(terrain, pistes + exits, sector["crossfall_reduction"])
    else:
        for spec, (line, width) in zip(sector["pistes"], pistes):
            if spec.get("ease_crossfall"):
                ease_crossfall(terrain, line, width)
    if "c_1218" in sector:
        bench_pistes(terrain, sector["extra_benches"], .93)
    clearings = [line.buffer(width/2) for line, width in pistes]
    for coords in sector.get("groomed_areas_xz", {}).values():
        clearings.append(Polygon(coords))
    exclusions = [Polygon(coords) for coords in sector.get("powder_areas_xz", {}).values()]
    if not all(g.is_valid and terrain.bounds.contains(g) for g in clearings + exclusions):
        raise ValueError("Invalid piste polygon or polygon outside the sector")
    if exclusions:
        clearings = [shapely.union_all(clearings).difference(shapely.union_all(exclusions))]
    clearings.extend(line.buffer(width/2) for line, width in exits)
    if "snowpark" in sector:
        from snowpark import grade_park
        park_runs = [run for spec, run in zip(sector["pistes"], pistes)
                     if spec["id"] in (294739796, 696789835)]
        clearings.append(grade_park(terrain, sector["snowpark"], park_runs))
    if "c_1218" in sector:
        clearings.extend(sector["extra_snow"])
        clearings = [shapely.union_all(clearings).difference(shapely.union_all(sector["red"]))]
        # Red marks meet the Ballicas summit: keep the ski launch strip clear.
        clearings.extend(line.buffer(4.5) for line, _ in exits)
    # Keep the tow lane and terminals usable even next to a powder exclusion.
    for lift in lifts:
        narrow_tow = lift.kind == "tbar" and "tbar_lane_half_width_m" in sector
        if lift.kind in ("ropetow", "tbar"):
            width = sector["tbar_lane_half_width_m"] if narrow_tow else 5
            clearings.append(lift.line.buffer(width))
        for i, station in enumerate(lift.stations):
            if lift.kind == "gondola" and "gondola_pad_m" in sector:
                clearings.append(gondola_pad(lift, station, sector["gondola_pad_m"]).buffer(5))
            else:
                radius = 8 if narrow_tow and i == 1 else sector["station_clear_radius_m"]
                if i == 0:
                    radius = sector.get("lift_edits", {}).get(lift.name, {}).get("base_clear_radius_m", radius)
                clearings.append(station.buffer(radius))

    # Align the centres of rasterized pixels to the DEM vertices. Union before
    # feathering so overlapping pistes cannot form ridges or double cuts.
    dx, dz = terrain.dx, terrain.dz
    transform = Affine(dx, 0, terrain.xmin - dx/2, 0, dz, terrain.zmin - dz/2)
    core = rasterize(clearings, out_shape=terrain.h.shape, transform=transform, dtype="uint8")
    distance = distance_transform_edt(core == 0, sampling=(dz, dx)).astype(np.float32)
    powder = smoothstep((distance - min(dx, dz)/2) / sector["piste_transition_m"])
    powder = gaussian_filter(powder, sigma=(1.1/dz, 1.1/dx))
    terrain.h += (sector["off_piste_raise_m"] + cut) * powder - cut

    # Level the footprints, not whole hillsides. Aerial lines do not get a
    # spurious groomed piste underneath them. Only their foundations shed powder.
    for lift in lifts:
        if lift.kind == "ropetow":
            continue
        for i, station in enumerate(lift.stations):
            if lift.kind == "gondola" and "gondola_pad_m" in sector:
                pad = gondola_pad(lift, station, sector["gondola_pad_m"])
                # The lower terminal sits across a steep hillside. Spread the
                # approach over the run-in, keeping the powder banks intact.
                blend = sector["gondola_blend_m"][i]
                region, x, z = terrain.patch(pad, blend+2)
                dist = shapely.distance(pad, shapely.points(x, z))
                h = terrain.h[region]
                level = terrain.height(station.x, station.y)
                bank = (sector["off_piste_raise_m"] + cut) * powder[region]
                h += (1 - smoothstep((dist-2)/blend)) * (level + bank - h)
                continue
            radius = 6 if lift.kind == "tbar" and i == 1 else 11
            if lift.kind == "tbar" and lift.name in ("Telecuerda", "Carrusel"):
                radius = 4.8
            region, x, z = terrain.patch(station, radius * 2.5)
            dist = np.hypot(x - station.x, z - station.y)
            weight = 1 - smoothstep((dist - radius) / (1.5 * radius))
            h = terrain.h[region]
            level = terrain.height(station.x, station.y)
            # The DEM puts the loading area on a small lip above the Tap I run-out.
            if lift.name == "Candonga" and i == 0:
                if exits:
                    level = base_levels[lift.name]
                level -= 0.9
            if (lift.name == "Candonga" and i == 1 and "tbar_lane_half_width_m" in sector
                    and "top_xz" not in sector.get("lift_edits", {}).get(lift.name, {})):
                level -= 1.1
            h += weight * (level - h)
            if lift.name == "Candonga" and i == 0 and "tbar_lane_half_width_m" in sector:
                # Tap I and II merge in a shallow hollow just uphill of the
                # loading pad. Carry a 4% run-out into it, feathered at the sides.
                region, x, z = terrain.patch(station, 55)
                h = terrain.h[region]
                along = z - station.y
                blend = smoothstep((along-2)/9) * (1 - smoothstep((along-35)/20))
                blend = blend * (1 - smoothstep((abs(x-station.x+9)-9)/15))
                h += blend * np.maximum(0, level + 0.04*(along-9) - h)
        # Do not turn every support into a speed bump on the tow track.
        if lift.kind == "tbar" and "tbar_lane_half_width_m" in sector:
            continue
        for mast in lift.masts:
            region, x, z = terrain.patch(mast, 6)
            dist = np.hypot(x - mast.x, z - mast.y)
            powder[region] *= smoothstep((dist - 2.5) / 3.5)
            h = terrain.h[region]
            h += (1 - smoothstep((dist - 1.4) / 3.6)) * (terrain.height(mast.x, mast.y) - h)
    if exits:
        blend_terminals(terrain, pistes, lifts, sector, powder)
    for lift in lifts:
        if lift.kind == "ropetow":
            grade_rope(terrain, lift, sector, lifts)
    if exits:
        level_exits(terrain, sector["station_exits"])
    return powder


def vector(prefix, x, y, z):
    return {f"{prefix}-{key}": float(v) for key, v in zip("xyz", (x, y, z))}


def make_lift(terrain, sector, lift):
    params = {
        "chairlift": {"speed": 4.0, "slack": 0.35, "spacing": 15.0},
        "gondola": {"speed": 5.0, "slack": 0.35, "spacing": 30.0},
        "tbar": {"speed": 3.0, "slack": 0.2, "extension": 5.0, "spacing": 12.0},
        "ropetow": {"speed": 3.0, "slack": 0.01},
    }
    a, b = lift.stations
    clearance = sector.get("lift_clearances_m", {}).get(lift.kind, sector["lift_ground_clearance_m"])
    base_y = terrain.height(a.x, a.y) + clearance
    top_y = terrain.height(b.x, b.y) + clearance
    # JsonSerializer.SerializeArray writes the count in lift, then enters
    # the "masts" block before serializing each local Vector3.
    masts = {}
    for i, p in enumerate(lift.masts):
        y = terrain.height(p.x, p.y) + sector["mast_ground_clearance_m"]
        masts.update(vector(f"value-{i}", p.x-a.x, y-base_y, p.y-a.y))
    obj = {
        "id": lift.kind, **vector("position", a.x, base_y, a.y),
        **vector("rotation", 0, 0, 0), **vector("scale", 1, 1, 1),
        "parameters": {"reversed": False, **params[lift.kind]},
        "lift": {
            **vector("end-position", b.x-a.x, top_y-base_y, b.y-a.y),
            "masts-count": len(lift.masts), "masts": masts,
        },
    }
    # The SDK infers parameter types from the JSON tokens: integer 12 is
    # not readable through LiftGeometry.GetFloat, while 12.0 is.
    overrides = sector.get("lift_edits", {}).get(lift.name, {}).get("parameters", {})
    for key, value in overrides.items():
        if key not in params[lift.kind]:
            raise ValueError(f"Unknown {lift.kind} parameter {key}")
        obj["parameters"][key] = float(value)
    record = {
        "name": lift.name, "osm_id": lift.osm_id, "aerialway": lift.aerialway, "object_id": lift.kind,
        "base": [a.x, base_y, a.y], "top": [b.x, top_y, b.y], "run_m": lift.line.length,
        "masts": len(lift.masts), "speed": obj["parameters"]["speed"], "clearance_m": clearance,
    }
    return obj, record


def spawn_on_piste(terrain, sector, name, line, distance):
    """Aim down the chosen piste, with the skis parallel to the local snow surface."""
    p = line.interpolate(distance)
    ahead = line.interpolate(distance + 20)
    yaw = math.atan2(ahead.x - p.x, ahead.y - p.y)
    x, z = p.x, p.y
    h = terrain.height
    gx = (h(x+2, z) - h(x-2, z)) / 4
    gz = (h(x, z+2) - h(x, z-2)) / 4
    pitch = math.atan(-gx*math.sin(yaw) - gz*math.cos(yaw))
    roll = math.atan((gx*math.cos(yaw) - gz*math.sin(yaw)) * math.cos(pitch))
    speed = 0.0
    forward_velocity = "exit_speeds_mps" in sector
    if "station_exits" in sector:
        # The SDK's ski soles are 0.95 m below the body pivot. Fit the
        # lowest point of both skis against the quantised surface.
        roll = 0.0  # MapExporter serializes the forward direction only.
        if forward_velocity:
            speed = float(sector["exit_speeds_mps"][name])
        else:
            speed = sector["station_exits"].get(name, {}).get("glide_mps", 0)
        y = -math.inf
        for lateral in (-0.185, 0.185):
            for longitudinal in np.linspace(-0.8, 1.0, 10):
                along = longitudinal*math.cos(pitch) - 0.95*math.sin(pitch)
                px = x + math.sin(yaw)*along + math.cos(yaw)*lateral
                pz = z + math.cos(yaw)*along - math.sin(yaw)*lateral
                y = max(y, h(px, pz) + 0.95*math.cos(pitch) + longitudinal*math.sin(pitch))
    else:
        y = h(x, z) + sector["spawn_height_offset_m"] * math.sqrt(1 + gx*gx + gz*gz)
    if forward_velocity and speed:
        # Jibbers takes both the initial direction and speed from this vector.
        # Pitching it with the terrain reproduces the convention of the built-in maps.
        velocity = vector("velocity", speed*math.sin(yaw)*math.cos(pitch),
                          -speed*math.sin(pitch), speed*math.cos(yaw)*math.cos(pitch))
    else:
        velocity = vector("velocity", speed*math.sin(yaw), 0, speed*math.cos(yaw)) if speed else vector("velocity", 0, 0, 0)
    return {
        "name": name if name == "Snowpark" else f"{name} top", **vector("position", x, y, z),
        **vector("rotation", math.degrees(pitch), math.degrees(yaw) % 360, math.degrees(roll)),
        **velocity,
    }
