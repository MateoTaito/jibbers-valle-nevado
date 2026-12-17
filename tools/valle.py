"""Valle Nevado: combine the surveyed ways with the difficulty on the resort plan."""
import numpy as np
from scipy.optimize import isotonic_regression
from scipy.ndimage import gaussian_filter1d, map_coordinates
from scipy.spatial import cKDTree
from shapely import get_coordinates
from sector import smoothstep


def expand(s, ways, project):
    style = s["building_style"]
    for key, value in style.items():
        if isinstance(value, str):
            style[key] = value.replace("prado-18", "20")
    style["materials"]["facade_bajo_hut"] = dict(texture="FacadeBajoHut", metallic=.08, smoothness=.22)
    for name, pos in s["aid_posts"].items():
        hut = dict(name="Socorro "+name, type="bajocero_hut", center_xz=pos, yaw=0,
                   front_z=-1, size_m=[7, 4], wall_m=5.6, roof_m=1.5)
        s["building_zones"].append(dict(name=name, buildings=[hut]))
    for name, (speed, *path) in s["summits"].items():
        s["include_lifts"].append(name)
        s["station_exits"][name] = dict(path_xz=path, width_m=13)
        s["exit_speeds_mps"][name] = speed
    grades = s["piste_markings"]["grades"]
    s["station_exits"]["Vaivén"]["width_m"] = 14
    grades["advanced"] = dict(color="#191D25", symbol="diamond", runs=[])
    for spec in s["pistes"]:
        if spec["name"] in ("Sol II", "Diablada"):
            spec["start"] = 0
    for difficulty, trails in s["trails"].items():
        for name, width, *segments in trails:
            coords, ids = [], []
            for segment in segments:
                key, a, b = segment if isinstance(segment, list) else (segment, 0, None)
                ids.append(key)
                points = [project(p["lon"], p["lat"]) for p in ways[key]["geometry"][a:b]]
                gap = np.linalg.norm(np.subtract(coords[-1], points[0])) if coords else 0
                if gap > 13:
                    raise ValueError(f"Discontinuous ways on {name}")
                coords.extend(points[1:] if coords and gap < 1 else points)
            if name not in grades[difficulty]["runs"]:
                grades[difficulty]["runs"].append(name)
            s["pistes"].append(dict(name=name, width_m=width, id=ids[-1], osm_ids=ids,
                                    difficulty=difficulty, path_xz=coords))
            if name == "Camino Bajo":
                s["pistes"][-1]["segment_id"] = "294739787-A"


def downhill(t, pistes):
    """Remove local DEM humps with a monotonic fit, feathered across the banks."""
    for line, width in pistes:
        s = np.linspace(0, line.length, int(line.length)+1)
        points = get_coordinates(line.interpolate(s))
        x, z = points.T
        profile = map_coordinates(t.h, [(z-t.zmin)/t.dz, (x-t.xmin)/t.dx], order=1)
        target = isotonic_regression(profile+.035*s, increasing=False).x-.035*s
        delta = gaussian_filter1d(target-profile, 3)
        if abs(delta).max() < .08:
            continue
        region, x, z = t.patch(line, width+6)
        dist, index = cKDTree(points).query(np.stack(np.broadcast_arrays(x,z), -1),
                                           distance_upper_bound=width+6)
        valid = np.isfinite(dist)
        weight = 1-smoothstep((dist[valid]-width*.4)/(.6*width+6))
        t.h[region][valid] += delta[index[valid]]*weight


def launch_lanes(t, s, starts):
    """Give the first few metres an even pitch where a summit pad meets a run."""
    for name in s["summits"]:
        path = starts[name][0]
        a, b = path.interpolate(0), path.interpolate(25)
        region, x, z = t.patch(path, 10)
        u, v = (b.x-a.x)/25, (b.y-a.y)/25
        along = (x-a.x)*u + (z-a.y)*v
        across = (x-a.x)*v - (z-a.y)*u
        h = t.h[region]
        start = max(t.height(a.x,a.y), t.height(b.x,b.y)+1.6)
        if name == "Andes Express":
            start -= 1.8
        pitch = np.clip((start-t.height(b.x,b.y))/25, .06, .38)
        weight = (1-smoothstep((abs(across)-2.8)/6))*smoothstep((along+7)/5)
        weight *= 1-smoothstep((along-12)/17)
        h += weight*(start-along*pitch-h)


def tow_approaches(t, lifts):
    """Ease the steep break under the bullwheel, preserving the tower feet."""
    from shapely.geometry import LineString
    for lift in lifts:
        if lift.name not in ("Ballicas", "Tres Puntas", "Ancla"):
            continue
        a, b = lift.masts[-1], lift.stations[1]
        span = LineString([a, b])
        region, x, z = t.patch(span, 9)
        u, v = (b.x-a.x)/span.length, (b.y-a.y)/span.length
        along = (x-a.x)*u+(z-a.y)*v
        side = (x-a.x)*v-(z-a.y)*u
        weight = 1-smoothstep((abs(side)-2.4)/5)
        weight *= smoothstep(along/4)*smoothstep((span.length-along)/3)
        h = t.h[region]
        target = t.height(a.x,a.y)+(t.height(b.x,b.y)-t.height(a.x,a.y))*along/span.length
        h += weight*(target-h)


def fit_soles(t, s, starts, base, extent):
    """Snap each ski-length plane to Unity's signed 16-bit collider lattice."""
    from shapely.geometry import Point
    # Unity terrain stores the normalized height in [0, 32766]. Keep
    # interpolation planar after both the R16 and TerrainCollider conversions.
    unit = extent/32766
    points = [path.interpolate(0) for path, _ in starts.values()]
    points.append(Point(s["snowpark"]["spawn_xz"]))
    for p in points:
        region, x, z = t.patch(p, 5)
        h = t.h[region]
        dx, dz = (x-p.x)/t.dx, (z-p.y)/t.dz
        gx = round((t.height(p.x+2,p.y)-t.height(p.x-2,p.y))*t.dx/(4*unit))
        gz = round((t.height(p.x,p.y+2)-t.height(p.x,p.y-2))*t.dz/(4*unit))
        plane = (t.height(p.x,p.y)-base)/unit + gx*dx + gz*dz
        weight = 1-smoothstep((np.hypot(x-p.x,z-p.y)-2.95)/1.9)
        h += weight*(base+unit*np.rint(plane)-h)
