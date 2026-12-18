"""Cotejo de las 14 capturas con la máscara serializada de Valle Nevado 2.1."""
import base64
import gzip
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates

from december import REGISTRATION

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/valle-2.1"


def main():
    chunk = json.loads((OUT / "valle-nevado-21.jbrmap").read_text())["chunks"]["value-0"]
    info = json.loads((OUT / "base_info.json").read_text())
    data = gzip.decompress(base64.b64decode(chunk["snow-mask"]["data"]))
    alpha = np.asarray(Image.open(io.BytesIO(data)))[:, :, 3].astype("f") / 255
    sheet = Image.new("RGB", (1600, 1560), "#152f46")
    text = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans.ttf", 17)
    for i, (name, transform) in enumerate(REGISTRATION.items()):
        src = ROOT / "resources/Correcciones/c_1218" / f"Correction_{name}.png"
        im = Image.open(src).convert("RGB")
        matrix = np.reshape(transform, (2, 3))
        v, u = np.mgrid[:im.height, :im.width]
        x, z = matrix @ np.stack([u, v, np.ones_like(u)]).reshape(3, -1)
        powder = map_coordinates(alpha, [
            (z-chunk["position-z"])*len(alpha)/chunk["size-z"]-.5,
            (x-chunk["position-x"])*len(alpha)/chunk["size-x"]-.5,
        ], order=1).reshape(u.shape)
        rgb = np.asarray(im, dtype=float)
        r, g, b = rgb.transpose(2, 0, 1)
        green = (g-r > 80) & (g-b > 30)
        red = (r-g > 110) & (r-b > 110) & (abs(g-b) < 50)
        # Se mide el trazo, no el interior del polígono dibujado a mano.
        assert (powder[green] < .5).mean() > .8, name
        if red.sum() > 100:
            assert (powder[red] > .5).mean() > .7, name
        arr = np.stack([235-150*powder, 240-102*powder, 245-65*powder], -1)
        ink = green | red
        arr[ink] = .45*rgb[ink] + .55*arr[ink]
        result = Image.fromarray(arr.astype("uint8"))
        draw = ImageDraw.Draw(result)

        def px(xz):
            return tuple(np.linalg.solve(matrix[:, :2], xz-matrix[:, 2]))

        for lift in info["lifts"]:
            draw.line([px(lift[k][::2]) for k in ("base", "top")], "#f3aa1b", 3)
        for building in info["buildings"]:
            draw.polygon([px(p) for p in building["footprint_xz"]], "#734634")
        for jump in info["c_1218"]["side_jumps"]:
            draw.circle(px(jump["xz"]), 4, "#f77711")
        draw.line([px(p) for p in info["c_1218"]["halfpipe"]["axis_xz"]], "#f77711", 4)
        result.thumbnail((380, 340))
        left, top = i % 4 * 400, i // 4 * 390
        text.text((left+12, top+6), name.replace("_", " "), "white", font)
        sheet.paste(result, (left+200-result.width//2, top+34))
    text.multiline_text((850, 1250), "VALLE NEVADO 2.1   /   c_1218\n\n"
                        "Blanco: nieve pisada   ·   Azul: nieve profunda\n"
                        "Verde y rojo: trazos originales sobre la máscara final\n"
                        "Café: edificios   ·   Amarillo: andariveles\n"
                        "Naranjo: medio tubo y saltos laterales", "white", font, spacing=12)
    sheet.save(OUT / "correcciones.png")


if __name__ == "__main__":
    main()
