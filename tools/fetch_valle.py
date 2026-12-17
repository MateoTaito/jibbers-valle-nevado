"""Read just the 6 km GEM-15 window around the Valle Nevado runs."""
from pathlib import Path

import rasterio

from build_base import ROOT, load_config


def main():
    cfg = load_config(Path(__file__).with_name("valle20.json"))["sector"]
    dest = ROOT / "data/raw" / cfg["dtm"]
    if dest.exists():
        print(f"Ya existe: {dest}")
        return
    dest.parent.mkdir(exist_ok=True, parents=True)
    url = cfg["dtm_url"]
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"), rasterio.open("/vsicurl/"+url) as src:
        if src.crs.to_epsg() != 32719 or src.res != (15, 15):
            raise ValueError("Check GEM-15 registration")
        window = src.window(381000, 6307500, 387000, 6313500).round_offsets().round_lengths()
        grid = src.read(1, window=window)
        if grid.shape != (400, 400):
            raise ValueError("Incomplete GEM-15 crop")
        with rasterio.open(dest, "w", driver="GTiff", width=400, height=400, count=1,
                           dtype=grid.dtype, crs=src.crs, transform=src.window_transform(window),
                           nodata=src.nodata, compress="deflate") as out:
            out.write(grid, 1)
            out.update_tags(source_url=url)
    print(dest)


if __name__ == "__main__":
    main()
