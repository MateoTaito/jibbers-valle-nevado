#!/usr/bin/env python3
"""Build the editable Prado .jbrmap, its overview and its placement manifest."""
from __future__ import annotations

import argparse
import base64
import gzip
import io
import json
import math
from pathlib import Path

import numpy as np
import rasterio
import shapely
from PIL import Image, ImageDraw, ImageFont
from pyproj import Transformer
from rasterio.warp import Resampling, reproject
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

from sector import Terrain, make_lift, select_routes, shape_snow, spawn_on_piste, vector
from height_reference import apply_reference
from snowpark import direction, make_park, rail_frame, sculpt_park
from buildings import add_buildings_to_preview, make_buildings
from buildings_v2 import make_detailed_buildings

ROOT = Path(__file__).resolve().parents[1]
DEM_PATH = ROOT / "data" / "raw" / "Copernicus_DSM_COG_10_S34_00_W071_00_DEM.tif"
OSM_PATH = ROOT / "data" / "processed" / "osm_valle_nevado.json"
UTM_EPSG = "EPSG:32719"


def gz_b64(data: bytes) -> str:
    return base64.b64encode(gzip.compress(data, compresslevel=9, mtime=0)).decode("ascii")


def texture_data(arr: np.ndarray) -> dict:
    # South is at the top of the PNG: BasicSnowTerrain samples (u, 1-v).
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG", optimize=True)
    return {
        "format": 4, "width": arr.shape[1], "height": arr.shape[0], "encoding": "png",
        "linear": True, "mipmaps": False, "compression": 0, "data": gz_b64(buf.getvalue()),
    }


def load_config(path, osm=OSM_PATH):
    cfg = json.loads(path.read_text())
    expand_summits = "summits" in cfg["sector"]
    if "base_config" in cfg:
        base = load_config(path.parent / cfg["base_config"], osm)
        for areas in ("groomed_areas_xz", "powder_areas_xz"):
            if areas in cfg["sector"]:
                cfg["sector"][areas] = {**base["sector"].get(areas, {}), **cfg["sector"][areas]}
        style = cfg["sector"].get("building_style", {})
        if "inherit_materials_except" in style:
            style["materials"] = base["sector"]["building_style"]["materials"].copy()
            for name in style.pop("inherit_materials_except"):
                del style["materials"][name]
        for key in ("sector", "map"):
            base[key].update(cfg[key])
        cfg = base
    sector = cfg["sector"]
    edits = sector.pop("route_edits", {})
    for route in sector["pistes"]:
        route.update(edits.pop(str(route["id"]), {}))
    if edits:
        raise ValueError(f"Unknown piste IDs: {list(edits)}")
    if expand_summits:
        from valle import expand
        _, ways, project = route_inputs(sector, osm)
        expand(sector, ways, project)
    if "c_1218" in sector:
        from december import configure
        configure(sector)
    return cfg


def detailed_dem(dtm, reference, transform, res):
    """Use the 15 m DTM, blending into the regional DEM at holes outside Prado."""
    with rasterio.open(dtm) as src, rasterio.open(reference) as ref:
        heights = src.read(1, masked=True).filled(np.nan)
        fallback = np.empty_like(heights)
        reproject(rasterio.band(ref, 1), fallback, dst_transform=src.transform,
                  dst_crs=src.crs, resampling=Resampling.cubic, dst_nodata=np.nan)
        valid = np.isfinite(heights)
        # Align vertical datums before mixing. Keep all available DTM detail
        # beyond the two-cell transition; the outer crop may exceed the DEM.
        fallback += np.nanmedian(heights - fallback)
        w = np.minimum(distance_transform_edt(valid) / 3, 1)
        blended = np.where(valid, heights, fallback)
        both = valid & np.isfinite(fallback)
        blended[both] += (1 - w[both]) * (fallback[both] - heights[both])
        out = np.empty((res, res), dtype=np.float32)
        reproject(blended, out, src_transform=src.transform, src_crs=src.crs,
                  src_nodata=np.nan, dst_transform=transform, dst_crs=UTM_EPSG,
                  resampling=Resampling.cubic, dst_nodata=np.nan)
    return out


def load_terrain(path, origin, sector):
    e0, n0 = origin
    e, n = sector.get("center_utm", origin)
    width, depth = sector["size_m"]
    xmin, zmin = e - e0 - width/2, n - n0 - depth/2
    res = sector["heightmap_resolution"]
    transform = rasterio.Affine.translation(e0 + xmin, n0 + zmin + depth) * rasterio.Affine.scale(
        width / (res-1), -depth / (res-1)
    )
    if "dtm" in sector:
        # Rasterio samples pixel centres, Unity stores vertices at both edges.
        transform *= rasterio.Affine.translation(-0.5, -0.5)
        dem = detailed_dem(ROOT / "data/raw" / sector["dtm"], path, transform, res)
        dem = gaussian_filter(dem, sigma=2.5 * (res-1) / width)
    else:
        # Keep the registration and relief of the original 1.1 build.
        dem = np.empty((res, res), dtype=np.float32)
        with rasterio.open(path) as src:
            reproject(
                source=rasterio.band(src, 1), destination=dem, src_transform=src.transform,
                src_crs=src.crs, dst_transform=transform, dst_crs=UTM_EPSG,
                resampling=Resampling.bilinear, dst_nodata=np.nan,
            )
    if not np.isfinite(dem).all():
        raise ValueError("Incomplete DEM coverage for this sector")
    return Terrain(np.flipud(dem).copy(), (xmin, xmin + width, zmin, zmin + depth))


def resize(grid, size):
    return np.asarray(Image.fromarray(grid).resize((size, size), Image.Resampling.BILINEAR))


def crossfall_degrees(terrain, line, width):
    """Measure the transverse grade over the inner 64% of a piste, every metre."""
    distances = np.arange(2, line.length-2, 1.0)
    centres = shapely.get_coordinates(line.interpolate(distances))
    tangent = (shapely.get_coordinates(line.interpolate(distances+2)) -
               shapely.get_coordinates(line.interpolate(distances-2)))
    right = tangent[:, ::-1] * [1, -1] / np.linalg.norm(tangent, axis=1)[:, None]
    half = 0.32*width

    def sample(offset):
        x, z = (centres + offset*right).T
        return map_coordinates(terrain.h, [(z-terrain.zmin)/terrain.dz, (x-terrain.xmin)/terrain.dx], order=1)

    return np.degrees(np.arctan(np.abs(sample(half)-sample(-half))/(2*half)))


def snow_masks(terrain, powder, mask_w, flow_w):
    # Texture samples are at cell centres, between the four R16 vertices.
    def centres(field, size):
        cells = (field[1:, 1:] + field[1:, :-1] + field[:-1, 1:] + field[:-1, :-1]) * 0.25
        return cells if cells.shape == (size, size) else resize(cells, size)

    snow = np.zeros((mask_w, mask_w, 4), dtype=np.uint8)
    snow[..., 0] = 255
    snow[..., 3] = np.rint(255 * centres(powder, mask_w)).astype(np.uint8)
    gz, gx = np.gradient(terrain.h, terrain.dz, terrain.dx)
    # Interpolate vectors before encoding angles, to avoid seams at 0/360 degrees.
    angle = np.arctan2(-centres(gx, flow_w), -centres(gz, flow_w))
    flow = np.zeros((flow_w, flow_w, 4), dtype=np.uint8)
    flow[..., 0] = np.rint((angle / (2*math.pi) % 1) * 255).astype(np.uint8)
    flow[..., 3] = 255
    return snow, flow


def make_map(cfg, terrain, base_y, size_y, raw, snow, flow, objects, spawns,
             custom_objects=None, mesh_library=None, texture_library=None):
    first = spawns[0]
    sx, sz = cfg["sector"]["size_m"]
    custom_objects = custom_objects or []
    mesh_library = mesh_library or {}
    chunk = {
        **vector("position", terrain.xmin, base_y, terrain.zmin), **vector("size", sx, size_y, sz),
        "heightmap-resolution": terrain.h.shape[0], "terrain-data": gz_b64(raw),
        "snow-mask": texture_data(snow), "snow-mask-4channel": True, "snow-mask-2": texture_data(flow),
        "objects-count": len(objects), "objects": {f"value-{i}": obj for i, obj in enumerate(objects)},
        "custom-objects-count": len(custom_objects),
        "custom-objects": {f"value-{i}": obj for i, obj in enumerate(custom_objects)},
        "tree-prototypes-count": 0, "tree-prototypes": {},
        "repeats": 1, **vector("repeat-offset", 0, 0, 0),
    }
    meta = cfg["map"]
    return {
        "id": meta["id"], "name": meta["name"], "version": meta["version"],
        "mod-version": meta["mod_version"], "author": meta["author"],
        "remix-authors": "", "remix-ids": "", "scale": 1.0,
        **vector("cam-start-position", first["position-x"], first["position-y"]+60, first["position-z"]-20),
        "allow-background-mountains": True, "override-time": False, "day-time": 0.0, "sun-angle": 0.0,
        "chunks-count": 1, "chunks": {"value-0": chunk},
        "spawnpoints-count": len(spawns), "spawnpoints": {f"value-{i}": s for i, s in enumerate(spawns)},
        "mesh-library": mesh_library, "texture-library": texture_library or {},
    }


def preview(path, terrain, snow, pistes, records, lifts, spawns, size, station_exits=False, park=None,
            buildings=None):
    """North-up relief, including actual spawn positions and headings."""
    h = resize(terrain.h, size)
    sx = (size-1) / (terrain.dx * (terrain.h.shape[1]-1))
    sz = (size-1) / (terrain.dz * (terrain.h.shape[0]-1))
    gz, gx = np.gradient(h, 1/sz, 1/sx)
    shade = np.clip((0.76 + 0.45*gx - 0.45*gz) / np.sqrt(1+gx*gx+gz*gz), 0, 1)
    groom = 1 - resize(snow[..., 3], size) / 255.0
    rgb = (0.47 + 0.53*shade[..., None]) * np.array([231, 242, 252])
    rgb += (np.array([123, 193, 238]) - rgb) * (0.86*groom[..., None])
    img = Image.fromarray(np.flipud(rgb.astype(np.uint8)))
    draw = ImageDraw.Draw(img)

    def px(x, z):
        return (x - terrain.xmin)*sx, size - 1 - (z - terrain.zmin)*sz

    def font(n):
        try:
            return ImageFont.truetype("DejaVuSans-Bold.ttf", n)
        except OSError:
            return ImageFont.load_default(size=n)

    ink = "#152f46"
    full = len(lifts) > 7
    colors = {"novice": "#007e59", "easy": "#125ba2", "intermediate": "#b72b3f", "advanced": "#151922"}
    for (line, _), record in zip(pistes, records):
        draw.line([px(*p) for p in line.coords], colors[record["difficulty"]], width=2)
    if park:
        for spec in park["rails"]:
            frame, _, ends, _ = rail_frame(spec)
            points = spec["xz"] + ends[:, ::2]
            if spec["id"] == "c_rail_wide":
                middle = spec["xz"] + frame.apply([0, 1.65, -6.45])[::2]*spec["scale"]
                points = [points[0], middle, points[1]]
            draw.line([px(*p) for p in points], "#0846ee", width=3)
        for jump in park["jumps"]:
            right = direction(jump["yaw"]+90)
            draw.line([px(*(jump["lip_xz"] + i*right)) for i in (-4, 4)], "#f22638", width=4)
    for lift in lifts:
        draw.line([px(*p) for p in lift.line.coords], ink, width=3)
        for p in lift.masts:
            draw.circle(px(p.x, p.y), radius=2, fill="white", outline=ink)
        for p in lift.stations:
            x, y = px(p.x, p.y)
            draw.rectangle((x-4, y-4, x+4, y+4), ink, "white")
    add_buildings_to_preview(draw, px, buildings)
    # Label long runs away from the crowded lift exits.
    labels = {
        "Sol I": 0.23, "Sol II": 0.23, "Sol": 0.53, "Tap I": 0.52, "Tap II": 0.51,
        "Cuando": 0.62, "Polka": 0.5, "Cuncuna": 0.42, "Cancán": 0.45,
        "Diablada": 0.37, "Fox Trot": 0.52, "Retorno Bajo": 0.31,
    }
    if full:
        labels = {r["name"]: .5 for r in records}
        labels.update({"Lazo": .41, "Camino Alto": .29, "La Felicidad": .35, "Tango II": .69,
                       "El Beso": .73, "Momia": .28, "Diablada": .63, "Camino Bajo": .14})
    for (line, _), record in zip(pistes, records):
        name = record["name"]
        if name not in labels:
            continue
        pt = line.interpolate(labels.pop(name), normalized=True)
        x, y = px(pt.x, pt.y)
        if park and name in ("Tap I", "Tap II"):
            # Move the labels off the modules at this overview scale.
            draw.line((x, y, x-60, y), colors[record["difficulty"]], 1)
            x -= 90
        text = font(15)
        w = text.getlength(name)/2 + 7
        draw.rounded_rectangle((x-w, y-12, x+w, y+12), 5, colors[record["difficulty"]])
        draw.text((x, y-1), name, "white", text, anchor="mm")
    names = [lift.name for lift in lifts]
    if park:
        names.append("Snowpark")
    offsets = {"Prado": (-27, -19), "Vaivén": (26, 21), "Candonga": (-27, -13),
               "Bajo Cero": (19, -25), "Carrusel": (-28, 18), "Telecuerda": (9, -30),
               "Baby": (21, -22)}
    if park:
        offsets.update({"Snowpark": (-21, -31), "Candonga": (17, 25), "Carrusel": (9, -30)})
    for i, sp in enumerate(spawns, 1):
        x, y = px(sp["position-x"], sp["position-z"])
        yaw = math.radians(sp["rotation-y"])
        if station_exits:
            # Mark the exact spawn separately so its number does not hide the terminal.
            dx, dy = offsets.get(names[i-1], (22, -24))
            draw.line((x, y, x+dx, y+dy), ink, 1)
            draw.line((x, y, x + 12*math.sin(yaw), y - 12*math.cos(yaw)), ink, 2)
            draw.circle((x, y), radius=3, fill="#ffda62", outline=ink)
            x, y = x+dx, y+dy
        else:
            draw.line((x, y, x + 20*math.sin(yaw), y - 20*math.cos(yaw)), ink, 4)
        draw.circle((x, y), radius=10, fill="#ffda62", outline=ink, width=2)
        draw.text((x, y), str(i), ink, font(12), anchor="mm")
    draw.text((42, 38), "Valle Nevado", ink, font(37))
    version = "2.1" if len(lifts) == 15 else "2.0"
    draw.text((44, 88), version+"  /  PLANO DE REVISIÓN" if full else "PRADO  /  VAIVÉN  /  BAJO CERO", ink, font(16))
    draw.text((size-60, 48), "N", ink, font(20), anchor="mm")
    draw.polygon([(size-60, 65), (size-49, 95), (size-60, 88), (size-71, 95)], ink)
    draw.line((46, size-49, 46+200*sx, size-49), ink, width=4)
    draw.text((46, size-79), "200 m", ink, font(16))
    x, y = size-263, size-360-35*max(0,len(names)-7)
    draw.rounded_rectangle((x, y, size-35, size-35), 12, "#f8fbff")
    draw.text((x+22, y+18), "PUNTOS DE SALIDA", ink, font(16))
    for i, name in enumerate(names, 1):
        cy = y+31+35*i
        draw.circle((x+33, cy), radius=11, fill="#ffda62", outline=ink)
        draw.text((x+33, cy), str(i), ink, font(13), anchor="mm")
        draw.text((x+58, cy), name, ink, font(17), anchor="lm")
    img.save(path)


def route_inputs(sector, osm=OSM_PATH):
    """Shared geographic registration for generation and checking piste edges."""
    west, south, east, north = sector["bbox_lonlat"]
    to_utm = Transformer.from_crs("EPSG:4326", UTM_EPSG, always_xy=True)
    centre = to_utm.transform((west+east)/2, (south+north)/2)
    e0, n0 = sector.get("origin_utm", centre)

    def project(lon, lat):
        e, n = to_utm.transform(lon, lat)
        return e - e0, n - n0

    ways = {w["id"]: w for w in json.loads(osm.read_text())["elements"] if w["type"] == "way"}
    return (e0, n0), ways, project


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path, default=ROOT / "tools" / "config.json")
    ap.add_argument("--dem", type=Path, default=DEM_PATH)
    ap.add_argument("--osm", type=Path, default=OSM_PATH)
    ap.add_argument("--out-dir", type=Path)
    args = ap.parse_args()
    cfg = load_config(args.config, args.osm)
    sector = cfg["sector"]
    (e0, n0), ways, project = route_inputs(sector, args.osm)
    terrain = load_terrain(args.dem, (e0, n0), sector)
    pistes, records, lifts, starts = select_routes(ways, project, sector, terrain)
    if "height_reference" in sector:
        registration = apply_reference(terrain, lifts, sector["height_reference"], ROOT / "resources/Formas")
    if "grade_multiplier" in sector:
        anchor = sector["grade_anchor_m"]
        terrain.h = anchor + (terrain.h - anchor) * sector["grade_multiplier"]
    base_y = math.floor(terrain.h.min()) - 10
    size_y = math.ceil(float(terrain.h.max()) - base_y) + 10
    powder = shape_snow(terrain, sector, pistes, lifts)
    if "summits" in sector:
        from valle import downhill, launch_lanes, tow_approaches
        downhill(terrain, [pair for pair, r in zip(pistes, records)
                           if r["name"] in ("Lazo", "Camino Puntilla", "Camino Alto")])
        tow_approaches(terrain, lifts)
        launch_lanes(terrain, sector, starts)
        downhill(terrain, [pair for pair, r in zip(pistes, records)
                           if r["name"] in ("Retorno Medio", "Momia")])
    if "snowpark" in sector:
        sculpt_park(terrain, sector)
    if "c_1218" in sector:
        from december import sculpt
        changes = sculpt(terrain, powder, sector, pistes, records, lifts)
    if "summits" in sector:
        from valle import fit_soles
        fit_soles(terrain, sector, starts, base_y, size_y)
    normalized = (terrain.h - base_y) / size_y
    if normalized.min() < 0 or normalized.max() > 1:
        raise ValueError("Terrain exceeds the vertical range of the chunk")
    r16 = np.rint(normalized * 65535).astype("<u2")
    # Anchor everything to the actual encoded surface, after all terrain edits.
    terrain.h = base_y + r16.astype(np.float32) * (size_y / 65535)
    crossfalls = []
    for (line, width), record in zip(pistes, records):
        points = line.interpolate(np.linspace(0, line.length, math.ceil(line.length) + 1))
        profile = np.array([terrain.height(p.x, p.y) for p in points])
        rise = float(np.max(profile - np.minimum.accumulate(profile)))
        record["drop_m"] = round(float(profile[0] - profile[-1]), 2)
        record["max_uphill_m"] = round(rise, 2)
        if rise > 0.5:
            raise ValueError(f"{record['name']} ({record['id']}) climbs {rise:.2f} m")
        if "crossfall_reduction" in sector:
            angles = crossfall_degrees(terrain, line, width)
            crossfalls.append(angles)
            record["crossfall_p90_deg"] = round(float(np.percentile(angles, 90)), 2)
    snow, flow = snow_masks(terrain, powder, sector["mask_resolution"], sector["flow_resolution"])
    if sector.get("building_style", {}).get("generator") == 2:
        (custom_objects, mesh_library, texture_library,
         building_records, building_style) = make_detailed_buildings(
            terrain, powder, sector, pistes, lifts, starts)
    else:
        custom_objects, mesh_library, building_records, building_style = make_buildings(
            terrain, powder, sector, pistes, lifts, starts)
        texture_library = {}
    objects, lift_records = zip(*(make_lift(terrain, sector, lift) for lift in lifts))
    spawns = [spawn_on_piste(terrain, sector, l.name, *starts[l.name]) for l in lifts]
    if "snowpark" in sector:
        rails, park_spawn = make_park(terrain, sector)
        objects = [*objects, *rails]
        spawns.append(park_spawn)
    markings = None
    if "piste_markings" in sector:
        from piste_markings import make_markings
        signs, meshes, textures, markings = make_markings(
            sector, terrain, snow, pistes, records, lifts, spawns, building_records)
        custom_objects.extend(signs)
        mesh_library.update(meshes)
        texture_library.update(textures)
    if "summits" in sector:
        from range_mesh import scenery
        landscape = scenery(terrain, powder, sector, args.dem, custom_objects, mesh_library, texture_library)
        print(landscape)
    data = make_map(cfg, terrain, base_y, size_y, r16.tobytes(), snow, flow, objects, spawns,
                    custom_objects=custom_objects, mesh_library=mesh_library,
                    texture_library=texture_library)
    xmin, zmin, xmax, zmax = terrain.bounds.bounds
    info = {
        "sector": sector["name"], "map_id": data["id"], "mod_version": data["mod-version"],
        "bbox_lonlat_west_south_east_north": sector["bbox_lonlat"],
        "utm_epsg": UTM_EPSG, "utm_origin_easting_northing": [e0, n0],
        "terrain": {
            "x": [xmin, xmax], "z": [zmin, zmax], "base_y": base_y, "size_y": size_y,
            "min_elevation": float(terrain.h.min()), "max_elevation": float(terrain.h.max()),
            "heightmap_resolution": terrain.h.shape[0], "mask_resolution": len(snow),
            "flow_resolution": len(flow), "off_piste_raise_m": sector["off_piste_raise_m"],
            "piste_transition_m": sector["piste_transition_m"],
        },
        "groomed_fraction": float((snow[..., 3] < 128).mean()),
        "pistes": records, "lifts": lift_records, "spawnpoints": spawns,
        "crs": {"utm": UTM_EPSG, "origin": "local x=east, z=north relative to sector center"},
        "credits": {
            "dem": "Copernicus DEM GLO-30 Public (ESA/Copernicus)" if args.dem == DEM_PATH else args.dem.name,
            "osm": "© OpenStreetMap contributors (ODbL)", "piste_reference": "3MAPA_compressed.pdf",
        },
    }
    if "summits" in sector:
        data["allow-background-mountains"] = False
        info["landscape"] = landscape
        if "c_1218" in sector:
            info["c_1218"] = changes
        to_geo = Transformer.from_crs(UTM_EPSG, 4326, always_xy=True)
        info["bbox_lonlat_west_south_east_north"] = to_geo.transform_bounds(
            e0+xmin, n0+zmin, e0+xmax, n0+zmax)
    if "dtm" in sector:
        info["terrain"].update({k: sector[k] for k in (
            "dtm", "grade_multiplier", "grade_anchor_m", "piste_cut_m", "gondola_pad_m",
            "gondola_blend_m", "tbar_lane_half_width_m", "rope_flat_half_width_m")})
        with rasterio.open(ROOT / "data/raw" / sector["dtm"]) as dtm:
            info["credits"].update({
                "dtm": "GEM-15 v1.1.0 DTM (15 m). This dataset is produced by Google. CC BY 4.0.",
                "dtm_url": dtm.tags().get("source_url", sector["dtm_url"]), "corrections": sector["reference"],
            })
        if args.dem.name == "tessadem-prado.tif":
            info["credits"]["dem"] = "TessaDEM (https://tessadem.com/, ODbL 1.0)"
    if "height_reference" in sector:
        info["terrain"]["height_reference"] = registration
    if "snowpark" in sector:
        info["snowpark"] = sector["snowpark"]
    if building_records:
        info["buildings"] = building_records
        info["building_style"] = building_style
    if markings:
        info["piste_markings"] = markings
        print(f"{len(markings['entries'])} carteles, {markings['pole_count']} balizas de bambú.")
    if crossfalls:
        values = np.concatenate(crossfalls)
        info["terrain"]["crossfall"] = {
            "width_fraction": 0.64, "sample_interval_m": 1, "samples": len(values),
            "median_deg": round(float(np.median(values)), 2),
            "p90_deg": round(float(np.percentile(values, 90)), 2),
        }
        if np.percentile(values, 90) > 4:
            raise ValueError("Excessive crossfall on the groomed runs")
    if "station_exits" in sector:
        for lift, sp in zip(lift_records, spawns):
            lift["exit_distance_m"] = round(math.hypot(lift["top"][0]-sp["position-x"],
                                                       lift["top"][2]-sp["position-z"]), 2)
    # Each variant owns its preview and manifest as well as its map.
    out = args.out_dir or ROOT / "output" / cfg["map"].get("output_subdir", "")
    out.mkdir(parents=True, exist_ok=True)
    preview(out / "preview.png", terrain, snow, pistes, records, lifts, spawns,
            sector["preview_resolution"], "station_exits" in sector, sector.get("snowpark"),
            building_records)
    if markings:
        from piste_markings import marking_preview
        marking_preview(out / "pistas.png", terrain, snow, markings, texture_library)
    (out / "base_info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    path = out / f"{data['id']}.jbrmap"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{path} ({path.stat().st_size/1e6:.2f} MB)")
    extra = f", {len(building_records)} edificios" if building_records else ""
    print(f"{len(set(r['name'] for r in records))} pistas, {len(records)} tramos, "
          f"{len(lifts)} andariveles, {len(spawns)} spawns, {info['groomed_fraction']:.1%} pisado{extra}.")


if __name__ == "__main__":
    main()
