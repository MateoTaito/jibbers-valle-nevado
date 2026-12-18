"""Blender --background --factory-startup --python tools/relief_review.py.

Survey the serialized relief in neutral lighting, without SDK prefabs. The
blue tint denotes groomed snow. Does not save or edit an existing blend.
"""
import base64
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Vector


def unpack(obj, key, dtype="<f4"):
    return np.frombuffer(gzip.decompress(base64.b64decode(obj[key])), dtype)


def surface(scene, name, verts, faces, color):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts[:, [0, 2, 1]].tolist(), [], faces[:, ::-1].tolist())
    mesh.update()
    if "_Roca" not in name:
        mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = .9
    if color.ndim == 1:
        shader.inputs["Base Color"].default_value = (*color, 1)
    else:
        attr = mesh.color_attributes.new(name="Snow", type="FLOAT_COLOR", domain="POINT")
        attr.data.foreach_set("color", np.c_[color, np.ones(len(color))].astype("f").ravel())
        node = mat.node_tree.nodes.new("ShaderNodeVertexColor")
        node.layer_name = attr.name
        mat.node_tree.links.new(node.outputs[0], shader.inputs["Base Color"])
    mesh.materials.append(mat)


def main():
    import os
    version = os.environ.get("VN_VERSION", "2.1")
    out = Path(__file__).resolve().parents[1]/f"output/valle-{version}"
    data = json.loads((out/f"valle-nevado-{version.replace('.', '')}.jbrmap").read_text())
    scene = bpy.data.scenes.new("Relieve")
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 5
    scene.cycles.use_denoising = True
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.32, .52, .86, 1)
    scene.render.resolution_x, scene.render.resolution_y = 1920, 900
    scene.render.resolution_percentage = 100
    ch = data["chunks"]["value-0"]
    h = unpack(ch, "terrain-data", "<u2").reshape(4097,4097)[::6,::6]
    with TemporaryDirectory() as folder:
        path = Path(folder)/"mask.png"
        path.write_bytes(unpack(ch["snow-mask"], "data", "u1").tobytes())
        img = bpy.data.images.load(str(path))
        rgba = np.empty(4096*4096*4, dtype="f")
        img.pixels.foreach_get(rgba)
        snow = rgba.reshape(4096,4096,4)[::-1, :, 3][::6,::6]
    j, i = np.indices(h.shape)
    x, z = ch["position-x"]+i*5500*6/4096, ch["position-z"]+j*5500*6/4096
    y = ch["position-y"]+h.astype(float)*ch["size-y"]/65535+snow
    n = h.shape[1]
    a = (j*n+i)[:-1,:-1].ravel()
    tint = np.array([.28,.56,.78]) + snow.reshape(-1,1)*[.56,.33,.17]
    surface(scene, "GEM-15", np.stack([x,y,z],-1).reshape(-1,3), np.c_[a,a+n,a+n+1,a+1], tint)
    for obj in ch["custom-objects"].values():
        part = obj["parts"]["value-0"]
        key = part["mesh"]
        if "_Cordillera" not in key and "_Roca" not in key:
            continue
        mesh = data["mesh-library"][key]
        verts = unpack(mesh,"vertices").reshape(-1,3)+[obj["position-"+k] for k in "xyz"]
        faces = unpack(mesh,"triangles-0","<i4").reshape(-1,3)
        color = np.array([.14,.11,.095])
        if "_Cordillera" in key:
            fraction = unpack(mesh,"uvs").reshape(-1,2)[:,:1]
            color = (([85,82,84]+fraction*[155,164,171])/255)**2.2
        surface(scene, key, verts, faces, color)
    sun = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN"))
    sun.data.energy = 3
    sun.rotation_euler = Vector((.8,-.6,-.7)).to_track_quat("-Z","Y").to_euler()
    scene.collection.objects.link(sun)
    cam = bpy.data.objects.new("Vista", bpy.data.cameras.new("Vista"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.clip_end, cam.data.lens = 40000, 26
    for name, pos, target in [
        ("cordillera", (-450,2070,3740), (1150,3620,3520)),
        ("laderas", (2670,630,3750), (90,1210,3180)),
    ]:
        cam.location = pos
        cam.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath = str(out/(name+".png"))
        bpy.ops.render.render(scene=scene.name, write_still=True)


main()
