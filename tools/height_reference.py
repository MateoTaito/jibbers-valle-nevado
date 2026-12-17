"""Constrain broad Prado slopes with the user's relief image, not its labels."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

from sector import smoothstep


def decode_colors(image, legend):
    # Labels from top to bottom in Height_color_reference_gondola.png.
    levels = [3149, 3115, 3082, 3048, 3014, 2980, 2947, 2913, 2879, 2845,
              2812, 2778, 2744, 2710, 2677, 2643, 2609, 2575, 2542, 2508]
    colors = legend[8:398:20, 1, :3]
    # Interpolate through red and yellow, not across the corners of the ramp.
    levels = np.insert(levels, [4, 8], [3041, 2908])
    colors = np.insert(colors, [4, 8], [[255, 64, 64], [255, 255, 64]], axis=0)
    values = np.arange(2508, 3149.1, 0.25)
    ramp = np.stack([np.interp(values, levels[::-1], c[::-1]) for c in colors.T], axis=1)
    # The map is paler than the legend: channel 64 becomes ~140 over white.
    distance, index = cKDTree(0.60*ramp + 0.40*255).query(image[:, :, :3])
    return values[index], distance < 12


def apply_reference(terrain, lifts, settings, resources):
    image = np.asarray(Image.open(resources / settings["image"]).convert("RGB"))
    legend = np.asarray(Image.open(resources / settings["legend"]).convert("RGB"))
    if image.shape[:2] != (527, 415) or legend.shape[:2] != (419, 51):
        raise ValueError("Re-register the new height image and legend before using them")
    stations = {lift.name: (lift.survey.coords[0], lift.survey.coords[-1]) for lift in lifts}
    world, pixels = [], []
    for name, ends in settings["stations_px"].items():
        for station, uv in zip(stations[name], ends, strict=True):
            world.append([*station, 1])
            pixels.append(uv)
    matrix = np.linalg.lstsq(world, pixels, rcond=None)[0]
    error = np.linalg.norm(world @ matrix - pixels, axis=1)
    if error.max() > 2:
        raise ValueError("The reference does not match the lift stations")

    height, valid = decode_colors(image, legend)
    v, u = np.indices(height.shape)
    x, z = ((np.stack([u, v], axis=-1)-matrix[2]) @ np.linalg.inv(matrix[:2])).transpose(2, 0, 1)
    grid = [(z-terrain.zmin)/terrain.dz, (x-terrain.xmin)/terrain.dx]
    dtm = map_coordinates(terrain.h, grid, order=1)
    # Shade, transparency and the legend introduce a colour bias. Calibrate
    # the overall range to the DTM; keep the local changes of grade.
    valid &= np.abs(height - dtm) < 25
    if valid.mean() < 0.5:
        raise ValueError("Insufficient usable relief in the reference image")
    scale, offset = np.polyfit(height[valid], dtm[valid], 1)
    residual = np.clip(scale*height + offset - dtm, -10, 10)
    weights = gaussian_filter(valid.astype(float), sigma=12)
    delta = gaussian_filter(residual*valid, sigma=12) / np.maximum(weights, 0.1)
    # Fade over ~60 m into the unobserved part of the map.
    edge = np.minimum.reduce([v, u, len(v)-1-v, u.shape[1]-1-u])
    delta *= settings["weight"] * smoothstep(edge/30)
    j, i = np.ogrid[:terrain.h.shape[0], :terrain.h.shape[1]]
    xx, zz = terrain.xmin + i*terrain.dx, terrain.zmin + j*terrain.dz
    uv = [xx*a + zz*b + c for a, b, c in matrix.T]
    terrain.h += map_coordinates(delta, uv[::-1], order=1, mode="constant")
    return {
        "image": settings["image"], "legend": settings["legend"],
        "control_points": len(world), "max_error_px": round(float(error.max()), 3),
        "valid_fraction": round(float(valid.mean()), 3), "weight": settings["weight"],
        "correction_before_grade_m": [round(float(x), 2) for x in (delta.min(), delta.max())],
    }
