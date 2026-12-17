"""Geometry of the Prado sector. Horizontal coordinates are local metres (east, north)."""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
import shapely
from rasterio import Affine
from rasterio.features import rasterize
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from shapely.geometry import LineString, Point, Polygon, box


@dataclass
class Lift:
    name: str
    osm_id: int
    aerialway: str
    kind: str
    line: LineString
    masts: list[Point]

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
            "id": way["id"], "name": spec["name"], "osm_name": tags.get("name", ""),
            "difficulty": spec.get("difficulty", tags.get("piste:difficulty")),
            "type": tags["piste:type"], "width_m": width, "length_m": round(line.length, 1),
        })
        for name, anchor in spec.get("spawns", {}).items():
            starts[name] = (line, line.project(Point(anchor)))

    aerialways = {w["tags"]["name"]: w for w in ways.values()
                  if w.get("tags", {}).get("aerialway") and w["tags"].get("name")}
    types = {"chair_lift": "chairlift", "gondola": "gondola", "platter": "tbar", "rope_tow": "ropetow"}
    lifts = []
    for name in sector["include_lifts"]:
        w = aerialways[name]
        aerialway = w["tags"]["aerialway"]
        kind = types[aerialway]
        pts = points(w)
        if terrain.height(*pts[0]) > terrain.height(*pts[-1]):
            pts.reverse()
        # Rope tows have no mast template in Map Tools. Their cable goes straight across.
        line = LineString([pts[0], pts[-1]] if kind == "ropetow" else pts)
        if not terrain.bounds.contains(line.buffer(sector["station_clear_radius_m"])):
            raise ValueError(f"{name} is not entirely in the current sector")
        lifts.append(Lift(name, w["id"], aerialway, kind, line, []))

    for lift in lifts:
        if lift.kind == "ropetow":
            continue
        spacing = sector["mast_spacing_m"]
        if lift.kind == "tbar":
            spacing = min(spacing, 32)
        spans = math.ceil(lift.line.length / spacing)
        step = lift.line.length / spans
        crossings = [line for line, _ in pistes] + [other.line for other in lifts if other != lift]
        for i in range(1, spans):
            # Shift towers near crossings off the ski line, keeping spans near uniform.
            d = i * step
            if lift.kind == "tbar":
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
            if other != lift and other.kind == "ropetow" and lift.line.distance(other.line) < half_width + blend:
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
    for spec, (line, width) in zip(sector["pistes"], pistes):
        if spec.get("ease_crossfall"):
            ease_crossfall(terrain, line, width)
    clearings = [line.buffer(width/2) for line, width in pistes]
    for coords in sector.get("groomed_areas_xz", {}).values():
        clearings.append(Polygon(coords))
    exclusions = [Polygon(coords) for coords in sector.get("powder_areas_xz", {}).values()]
    if not all(g.is_valid and terrain.bounds.contains(g) for g in clearings + exclusions):
        raise ValueError("Invalid piste polygon or polygon outside the sector")
    if exclusions:
        clearings = [shapely.union_all(clearings).difference(shapely.union_all(exclusions))]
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
                clearings.append(station.buffer(radius))

    # Align the centres of rasterized pixels to the DEM vertices. Union before
    # feathering so overlapping pistes cannot form ridges or double cuts.
    dx, dz = terrain.dx, terrain.dz
    transform = Affine(dx, 0, terrain.xmin - dx/2, 0, dz, terrain.zmin - dz/2)
    core = rasterize(clearings, out_shape=terrain.h.shape, transform=transform, dtype="uint8")
    distance = distance_transform_edt(core == 0, sampling=(dz, dx)).astype(np.float32)
    powder = smoothstep((distance - min(dx, dz)/2) / sector["piste_transition_m"])
    powder = gaussian_filter(powder, sigma=(1.1/dz, 1.1/dx))
    cut = sector.get("piste_cut_m", 0)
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
            region, x, z = terrain.patch(station, radius * 2.5)
            dist = np.hypot(x - station.x, z - station.y)
            weight = 1 - smoothstep((dist - radius) / (1.5 * radius))
            h = terrain.h[region]
            level = terrain.height(station.x, station.y)
            # The DEM puts the loading area on a small lip above the Tap I run-out.
            if lift.name == "Candonga" and i == 0:
                level -= 0.9
            if lift.kind == "tbar" and i == 1 and "tbar_lane_half_width_m" in sector:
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
    for lift in lifts:
        if lift.kind == "ropetow":
            grade_rope(terrain, lift, sector, lifts)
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
    y = h(x, z) + sector["spawn_height_offset_m"] * math.sqrt(1 + gx*gx + gz*gz)
    return {
        "name": f"{name} top", **vector("position", x, y, z),
        **vector("rotation", math.degrees(pitch), math.degrees(yaw) % 360, math.degrees(roll)),
        **vector("velocity", 0, 0, 0),
    }
