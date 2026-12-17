#!/usr/bin/env python3
"""Fetch a 128x128 TessaDEM GeoTIFF covering the configured Prado sector."""
from __future__ import annotations

import argparse
import json
import os
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.io import MemoryFile
from rasterio.warp import transform_bounds

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "tools" / "config.json"
OUTPUT_PATH = ROOT / "data" / "raw" / "tessadem-prado.tif"
API_URL = "https://tessadem.com/api/elevation"
UTM_EPSG = "EPSG:32719"
MARGIN_M = 80.0
ROWS = 128
COLUMNS = 128
MIN_ELEVATION_M = 1500.0
MAX_ELEVATION_M = 4500.0


def sector_extents(cfg):
    sector = cfg["sector"]
    west, south, east, north = sector["bbox_lonlat"]
    width, depth = sector["size_m"]
    to_utm = Transformer.from_crs("EPSG:4326", UTM_EPSG, always_xy=True)
    origin = sector.get("origin_utm")
    if origin is None:
        origin = to_utm.transform((west + east) / 2, (south + north) / 2)
    ce, cn = sector.get("center_utm", origin)
    bounds = (ce - width / 2, cn - depth / 2, ce + width / 2, cn + depth / 2)
    expanded = (
        bounds[0] - MARGIN_M, bounds[1] - MARGIN_M,
        bounds[2] + MARGIN_M, bounds[3] + MARGIN_M,
    )
    to_geo = Transformer.from_crs(UTM_EPSG, "EPSG:4326", always_xy=True)
    corners = (
        (expanded[0], expanded[1]), (expanded[0], expanded[3]),
        (expanded[2], expanded[1]), (expanded[2], expanded[3]),
    )
    lon, lat = zip(*(to_geo.transform(e, n) for e, n in corners))
    geo = (min(lon), min(lat), max(lon), max(lat))
    return bounds, expanded, geo


def load_api_key():
    key = os.environ.get("TESSADEM_API_KEY", "").strip()
    if key:
        return key
    path = Path.home() / ".config" / "tessadem" / "api_key"
    if path.is_file():
        key = path.read_text(encoding="utf-8").strip()
        if key:
            return key
    raise SystemExit(
        f"Missing TessaDEM API key: set TESSADEM_API_KEY or write it to {path}"
    )


def fetch(params, key):
    query = urllib.parse.urlencode({**params, "key": key})
    request = urllib.request.Request(
        f"{API_URL}?{query}", headers={"User-Agent": "jibbers-valle-nevado/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            error = json.loads(exc.read().decode("utf-8")).get("error", {})
            if isinstance(error, dict):
                parts = [
                    str(error.get(name, "")).strip()
                    for name in ("type", "message")
                ]
                if any(parts):
                    detail = ": " + " ".join(p for p in parts if p)
        except Exception:
            pass
        detail = detail.replace(key, "***")
        raise SystemExit(f"TessaDEM API request failed: HTTP {exc.code}{detail}") from None
    except (urllib.error.URLError, TimeoutError) as exc:
        reason = getattr(exc, "reason", exc)
        raise SystemExit(
            f"TessaDEM API request failed: {str(reason).replace(key, '***')}"
        ) from None


def validate_geotiff(data, sector_bounds):
    with MemoryFile(data) as mem, mem.open() as src:
        if src.count < 1:
            raise ValueError("GeoTIFF has no bands")
        if (src.height, src.width) != (ROWS, COLUMNS):
            raise ValueError(f"Unexpected GeoTIFF size: {src.width}x{src.height}")
        if src.crs is None:
            raise ValueError("GeoTIFF has no CRS")
        if (
            src.transform.is_identity or
            abs(src.transform.a) == 0 or abs(src.transform.e) == 0
        ):
            raise ValueError("GeoTIFF has an invalid transform")
        dem = src.read(1).astype(np.float64)
        if src.nodata is not None and not np.isnan(src.nodata):
            if np.isclose(dem, src.nodata).any():
                raise ValueError("GeoTIFF contains nodata values")
        if not np.isfinite(dem).all():
            raise ValueError("GeoTIFF contains non-finite elevations")
        lo, hi = float(dem.min()), float(dem.max())
        if lo < MIN_ELEVATION_M or hi > MAX_ELEVATION_M:
            raise ValueError(
                f"Elevations outside this sector's valid range: {lo:.1f}..{hi:.1f} m"
            )
        tile = transform_bounds(
            src.crs, UTM_EPSG,
            src.bounds.left, src.bounds.bottom, src.bounds.right, src.bounds.top,
            densify_pts=21,
        )
        e_min, n_min, e_max, n_max = sector_bounds
        eps = 1e-3
        if (
            tile[0] > e_min + eps or tile[1] > n_min + eps or
            tile[2] < e_max - eps or tile[3] < n_max - eps
        ):
            raise ValueError("GeoTIFF does not cover the mapped sector")
        return lo, hi


def save_atomic(data, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", type=Path, default=CONFIG_PATH)
    ap.add_argument(
        "--dry-run", action="store_true",
        help="print the computed extent without calling the API",
    )
    args = ap.parse_args()
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    bounds, expanded, geo = sector_extents(cfg)
    params = {
        "mode": "area", "rows": ROWS, "columns": COLUMNS,
        "format": "geotiff", "unit": "meters",
        "locations": f"{geo[1]:.8f},{geo[0]:.8f}|{geo[3]:.8f},{geo[2]:.8f}",
    }
    if (
        ROWS * COLUMNS > 16384 or
        geo[2] - geo[0] > 5 or geo[3] - geo[1] > 5
    ):
        raise ValueError("Area request exceeds TessaDEM limits")
    print(
        f"UTM {UTM_EPSG} sector: "
        f"E {bounds[0]:.2f}..{bounds[2]:.2f}, N {bounds[1]:.2f}..{bounds[3]:.2f}"
    )
    print(
        f"UTM {UTM_EPSG} +{MARGIN_M:.0f} m margin: "
        f"E {expanded[0]:.2f}..{expanded[2]:.2f}, "
        f"N {expanded[1]:.2f}..{expanded[3]:.2f}"
    )
    print(
        f"WGS84 SW {geo[0]:.8f},{geo[1]:.8f}  "
        f"NE {geo[2]:.8f},{geo[3]:.8f} (lon,lat)"
    )
    print(
        f"area: {ROWS}x{COLUMNS} geotiff meters; "
        "native source resolution ~30 m"
    )
    if args.dry_run:
        print("Dry run: no API request made.")
        return
    key = load_api_key()
    body = fetch(params, key)
    lo, hi = validate_geotiff(body, bounds)
    save_atomic(body, OUTPUT_PATH)
    print(f"Saved {OUTPUT_PATH} ({len(body)} bytes), elevations {lo:.1f}..{hi:.1f} m")


if __name__ == "__main__":
    main()
