"""Tap I/II snowpark: a common snow surface, shaped tabletops and native rails."""
import math

import numpy as np
import shapely
from scipy.spatial.transform import Rotation
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import substring

from sector import Terrain, bench_pistes, level_exits, smoothstep, spawn_on_piste, vector


# Local geometry of the Map Tools 0.5 catalogue, measured on the unscaled
# placeholders. Entry / exit refer to the riding surface, not the supports.
# Long axis, chord length, entry Y, exit Y, snow clearance, colour option.
RAILS = {
    "rail_short":          ("z", 11.70, 1.37, 1.37, 0.56, True),
    "shotgun_short":       ("z", 10.14, 1.15, 1.15, 0.53, True),
    "s_rail":              ("z", 11.10, 0.88, 0.88, 0.56, True),
    "rail_long2":          ("x", 7.23, 0.07, 0.07, 0.48, False),
    "street_rail_short":   ("z", 8.13, 0.53, 0.53, 0.51, False),
    "wave_rail_3":         ("z", 13.17, 1.30, 1.30, 0.71, True),
    "up_down_rail":        ("x", 7.23, 0.08, 0.08, 0.45, False),
    "nipple_rail":         ("z", 14.16, 1.63, 1.63, 0.59, True),
    "flat_down_flat_rail": ("z", 9.58, 0.24, -0.44, 0.55, True),
    "tube":                ("x", 7.75, 0.33, 0.33, 0.44, False),
    "whaletail_rail":      ("x", 9.55, 0.33, -0.26, 0.78, False),
    "street_rainbow_rail": ("x", 9.49, -0.09, -0.09, 0.44, False),
    "bike_rack_rail":      ("x", 13.76, 0.53, 0.53, 0.45, False),
    "c_rail_wide":         ("x", 19.54, 1.65, 1.65, 0.71, True),
}

# Match the long fall line between the two Tap runs. A shared grade removes
# the bank that formerly separated the two lines down the middle of the park.
GRADE = np.array([0.112, 0.315])
ENTRY_GRADE = np.array([0.185, 0.044])


def grade_park(terrain, park, runs):
    area = Polygon(park["grade_area_xz"])
    region, x, z = terrain.patch(area, 26)
    dist = shapely.distance(area, shapely.points(x, z))
    target = 3047 + GRADE[0]*(x+350) + GRADE[1]*(z-470)
    h = terrain.h[region]
    h += (target-h) * (1-smoothstep(dist/26))
    # The green arrow enters across the hill. Give that traverse a separate
    # gentle grade through the first rail, turning into the common slope.
    x0, z0 = park["spawn_xz"]
    u = np.array(park["aim_xz"]) - park["spawn_xz"]
    u = u / np.linalg.norm(u)
    along = (x-x0)*u[0] + (z-z0)*u[1]
    across = (x-x0)*u[1] - (z-z0)*u[0]
    weight = smoothstep((along+11)/9) * (1-smoothstep((along-57)/24))
    weight *= 1-smoothstep((np.abs(across+3)-10)/17)
    entry = 3090 + ENTRY_GRADE[0]*(x-x0) + ENTRY_GRADE[1]*(z-z0)
    h += weight*(entry-h)
    # Below the C rail, Tap II bends back towards Tap I. Ease out of the
    # common plane there so the turn stays level across both runs.
    tracks = [(substring(line, line.project(Point(-357, 382)), line.project(Point(-339, 275))), width)
              for line, width in runs]
    region, x, z = terrain.patch(shapely.union_all([line for line, _ in tracks]), 34)
    h = terrain.h[region]
    patch = Terrain(h.copy(), (x.min(), x.max(), z.min(), z.max()))
    bench_pistes(patch, tracks, 0.95)
    h += smoothstep((344-z)/16) * smoothstep((z-275)/15) * (patch.h-h)
    return area


def direction(yaw):
    angle = math.radians(yaw)
    return np.array([math.sin(angle), math.cos(angle)])


def shape_jump(terrain, jump):
    """Quadratic takeoff, rounded knuckle and a tapered downhill landing."""
    x0, z0 = jump["lip_xz"]
    u = direction(jump["yaw"])
    right = u[::-1] * [1, -1]
    region, x, z = terrain.patch(Point(x0, z0), 27)
    along = (x-x0)*u[0] + (z-z0)*u[1]
    across = (x-x0)*right[0] + (z-z0)*right[1]
    # Rise relative to the continuous downhill grade. Keep the transition
    # under the skis several terrain vertices wide at 1.074 m resolution.
    ramp = 3.45 * np.clip(1 + along/9, 0, 1)**2
    landing = 1 - smoothstep((along-3)/22)
    deck = 1 - smoothstep((np.abs(across)-3.1)/4.5)
    level = across * (right @ GRADE) * smoothstep((along+9)/7)
    terrain.h[region] += deck * landing * (ramp - level)


def rail_frame(spec):
    """Orient a native rail's end-to-end chord along the tangent of the snow."""
    axis, length, entry, exit_y, clearance, color = RAILS[spec["id"]]
    scale = spec["scale"]
    u = direction(spec["yaw"])
    grade = ENTRY_GRADE if spec["id"] == "rail_short" else GRADE
    forward = np.array([u[0], u @ grade, u[1]])
    forward /= np.linalg.norm(forward)
    normal = np.array([-grade[0], 1, -grade[1]])
    normal /= np.linalg.norm(normal)
    frame = Rotation.from_matrix(np.column_stack((np.cross(normal, forward), normal, forward)))
    frame *= Rotation.from_euler("x", math.atan2(exit_y-entry, length))
    if axis == "x":
        frame *= Rotation.from_euler("y", -90, degrees=True)
    k = 0 if axis == "x" else 2
    local = np.array([[0.,entry,0.], [0.,exit_y,0.]])
    local[:, k] = [-length/2, length/2]
    ends = frame.apply(local*scale)
    offset = clearance/normal[1] - np.mean(ends @ normal)/normal[1]
    return frame, offset, ends, color


def sculpt_park(terrain, sector):
    park = sector["snowpark"]
    for jump in park["jumps"]:
        shape_jump(terrain, jump)
    for spec in park["rails"]:
        # A short snow approach at each entry, with a gap to the running edge.
        _, _, ends, _ = rail_frame(spec)
        start = spec["xz"] + ends[0, ::2]
        u = direction(spec["yaw"])
        if spec["id"] == "c_rail_wide":
            u = direction(spec["yaw"]+62)
        region, x, z = terrain.patch(Point(start), 6)
        along = (x-start[0])*u[0] + (z-start[1])*u[1]
        across = (x-start[0])*u[1] - (z-start[1])*u[0]
        lip = smoothstep((along+5)/4) * (1-smoothstep((along+1.2)/1.5))
        terrain.h[region] += 0.34 * lip * (1-smoothstep((np.abs(across)-0.85)/1.75))
    level_exits(terrain, {"Snowpark": {"path_xz": [park["spawn_xz"], park["aim_xz"]]}})


def make_park(terrain, sector):
    park = sector["snowpark"]
    objects = []
    for spec in park["rails"]:
        frame, offset, _, color = rail_frame(spec)
        x, z = spec["xz"]
        y = terrain.height(x, z) + offset
        # Unity Quaternion.Euler applies Z, X, Y, in that order.
        yaw, pitch, roll = frame.as_euler("YXZ", degrees=True)
        obj = {"id": spec["id"], **vector("position", x, y, z),
               **vector("rotation", pitch, yaw % 360, roll),
               **vector("scale", *([spec["scale"]]*3))}
        if color:
            obj["parameters"] = {"color": "blue"}
        objects.append(obj)
    line = LineString([park["spawn_xz"], park["aim_xz"]])
    return objects, spawn_on_piste(terrain, sector, "Snowpark", line, 0)
