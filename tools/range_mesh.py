"""Non-colliding Copernicus skyline and steep, isolated GEM-15 outcrops."""
import numpy as np
import rasterio
from PIL import Image
from pyproj import Transformer
from scipy.ndimage import distance_transform_edt, label, map_coordinates, gaussian_filter
from buildings import _pack_mesh
from buildings_v2 import _pack_texture
from piste_markings import visual


def scenery(t, powder, s, dem, objects, meshes, textures):
    prefix = s["building_style"]["texture_prefix"]
    rng = np.random.default_rng(1729)
    stats = {}

    def add(name, xyz, uv, valid, distant):
        # Shared normals, including at the mesh splits imposed by 16-bit indices.
        j, i = np.where(valid)
        n = xyz.shape[1]
        a = j*n+i
        tri = np.vstack([np.stack([a, a+n, a+1], 1), np.stack([a+1, a+n, a+n+1], 1)])
        verts, coords = xyz.reshape(-1, 3), uv.reshape(-1, 2)
        normals = np.zeros_like(verts)
        v, w, q = verts[tri].transpose(1, 0, 2)
        cross = np.cross(w-v, q-v)
        for idx in tri.T:
            np.add.at(normals, idx, cross)
        normals /= np.maximum(1e-9, np.linalg.norm(normals, axis=1, keepdims=True))
        stats[name] = {"triangles": len(tri), "batches": 0}
        # Sort by geographic tile, keeping the rocks local for distance culling.
        tiles = (j//128)*n+i//128
        for tile in np.unique(tiles):
            subset = tri[np.tile(tiles == tile, 2)]
            ids, indices = np.unique(subset.ravel(), return_inverse=True)
            origin = verts[ids].mean(axis=0)
            key = prefix+name+str(tile)
            arrays = (verts[ids]-origin, normals[ids], coords[ids])
            meshes[key] = _pack_mesh(key, (*[a.astype("<f4") for a in arrays], indices.astype("<i4")))
            obj = visual(key, prefix+name, origin)
            obj["disable-distance-culling"] = distant
            objects.append(obj)
            stats[name]["batches"] += 1

    # Dense just around the boundary, then 145 m between samples.
    half = s["size_m"][0]/2
    outer = half+np.r_[12, 36, 80, np.arange(150, 12000, 145)]
    axis = np.r_[-outer[::-1], np.linspace(-half, half, 161), outer]
    x, z = np.meshgrid(axis, axis)
    radius = np.maximum(abs(x), abs(z))
    e, n = s["center_utm"]
    with rasterio.open(dem) as src:
        lon, lat = Transformer.from_crs(32719, src.crs, always_xy=True).transform(x+e, z+n)
        col, row = ~src.transform * (lon, lat)
        sky = map_coordinates(src.read(1, masked=True).filled(np.nan),
                              [row-.5, col-.5], order=1, cval=np.nan)
    if not np.isfinite(sky).all():
        raise ValueError("Missing Copernicus horizon")
    anchor = s["grade_anchor_m"]
    sky = anchor+(sky-anchor)*s["grade_multiplier"]
    edge = map_coordinates(t.h, [(z+half)/t.dz, (x+half)/t.dx], mode="nearest", order=1)
    boundary = radius == half
    sky += np.median((edge-sky)[boundary])
    sky += np.clip(1-(radius-half)/150, 0, 1)*(edge-sky)
    # Overlap and bury the inside rim to close small gaps in the sampled edge.
    sky[boundary] -= 7
    sky[radius < half] -= 35
    slope = np.hypot(*np.gradient(sky, axis, axis))
    snow = np.clip((sky-2550)/650 - .85*np.maximum(slope-.45, 0), 0, 1)
    palette = np.linspace([85, 82, 84], [240, 246, 255], 256).astype("uint8")
    textures[prefix+"Cordillera"] = _pack_texture(Image.fromarray(np.tile(palette, (32,1,1))))
    add("Cordillera", np.stack([x+half+t.xmin, sky, z+half+t.zmin], -1),
        np.stack([.01+.98*snow, np.full_like(x,.5)], -1),
        np.maximum(abs(x[:-1,:-1]+np.diff(axis)/2),
                   abs(z[:-1,:-1]+np.diff(axis)[:,None]/2)) > half-22, True)
    stats["extent_km"] = float(axis[-1]/1000)

    step = 8
    dx = t.dx*step
    h = t.h[::step,::step]
    near = "c_1218" in s
    margin = distance_transform_edt(powder[::step,::step] > .999)*dx
    far = margin > (0 if near else 58)
    grade = np.hypot(*np.gradient(gaussian_filter(h, 1.1), dx))
    ids, _ = label((grade > np.tan(np.radians(36 if near else 39))) & far)
    sizes = np.bincount(ids.ravel())
    minimum = 4 if near else 20
    steep = (ids > 0) & (sizes[ids] >= minimum)
    stats["outcrops"] = int((sizes[1:] >= minimum).sum())
    if near:
        stats["near_runs"] = int(len(np.unique(ids[steep & (margin <= 58)])))
    if not stats["outcrops"]:
        raise ValueError("No isolated cliffs")
    j, i = np.indices(h.shape)
    height = h+np.where(steep, 1.15+rng.uniform(.15, 1.9, h.shape), -.8)
    noise = rng.normal(size=(256,256))
    grain = 15*noise+48*gaussian_filter(noise, (1, 5), mode="wrap")
    rock = np.clip(grain[...,None]+[96, 89, 85], 35, 165).astype("uint8")
    textures[prefix+"Roca"] = _pack_texture(Image.fromarray(rock))
    valid = steep[1:,1:] | steep[:-1,1:] | steep[1:,:-1] | steep[:-1,:-1]
    if near:
        # Keep entire triangles off groomed snow, even across narrow links.
        from scipy.ndimage import minimum_filter
        valid &= minimum_filter(powder, size=step+1)[step//2::step,step//2::step] > .98
    add("Roca", np.stack([t.xmin+i*dx, height, t.zmin+j*dx], -1),
        np.stack([i*.19, j*.23+h*.05], -1), valid, False)
    return stats
