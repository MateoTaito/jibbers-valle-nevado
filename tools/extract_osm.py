#!/usr/bin/env python3
"""Extract ski pistes and lifts around Valle Nevado from a Geofabrik PBF extract."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import osmium

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PBF = ROOT / "data" / "raw" / "chile-latest.osm.pbf"
DEFAULT_OUT = ROOT / "data" / "processed" / "osm_valle_nevado.json"

# Broad bbox around Valle Nevado / Farellones / La Parva / El Colorado.
DEFAULT_BBOX = (-33.44, -70.34, -33.27, -70.14)  # south, west, north, east


class SkiExtractor(osmium.SimpleHandler):
    def __init__(self, bbox):
        super().__init__()
        self.s, self.w, self.n, self.e = bbox
        self.ways = []
        self.nodes = []
        self.relations = []

    def _inside(self, lon, lat):
        return self.w <= lon <= self.e and self.s <= lat <= self.n

    @staticmethod
    def _tags(tags):
        return {t.k: t.v for t in tags}

    def node(self, n):
        if not n.location.valid():
            return
        tags = self._tags(n.tags)
        if not any(k.startswith("aerialway") or k.startswith("piste") for k in tags):
            return
        if not self._inside(n.location.lon, n.location.lat):
            return
        self.nodes.append({
            "type": "node",
            "id": n.id,
            "lat": n.location.lat,
            "lon": n.location.lon,
            "tags": tags,
        })

    def way(self, w):
        tags = self._tags(w.tags)
        if not any(k == "piste:type" or k == "aerialway" for k in tags):
            return
        coords = []
        for nd in w.nodes:
            if not hasattr(nd, "location") or not nd.location.valid():
                continue
            if self._inside(nd.location.lon, nd.location.lat):
                coords.append([nd.location.lon, nd.location.lat])
        if not coords:
            return
        self.ways.append({
            "type": "way",
            "id": w.id,
            "tags": tags,
            "geometry": [{"lon": lon, "lat": lat} for lon, lat in coords],
        })

    def relation(self, r):
        tags = self._tags(r.tags)
        if not (tags.get("route") == "piste" or "piste:type" in tags):
            return
        members = []
        for m in r.members:
            if m.type == "w":
                members.append({"type": "way", "ref": m.ref, "role": m.role})
        if members:
            self.relations.append({
                "type": "relation",
                "id": r.id,
                "tags": tags,
                "members": members,
            })


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pbf", type=Path, default=DEFAULT_PBF)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--bbox", type=float, nargs=4, default=DEFAULT_BBOX)
    args = ap.parse_args()

    handler = SkiExtractor(args.bbox)
    handler.apply_file(str(args.pbf), locations=True)
    result = {
        "bbox": args.bbox,
        "source": "OpenStreetMap contributors (ODbL), Geofabrik Chile extract",
        "elements": handler.ways + handler.nodes + handler.relations,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1))
    print(f"ways={len(handler.ways)} nodes={len(handler.nodes)} relations={len(handler.relations)} -> {args.out}")

    # Human-readable summary
    lifts = [w for w in handler.ways if "aerialway" in w["tags"]]
    pistes = [w for w in handler.ways if "piste:type" in w["tags"]]
    print("Lifts:")
    for w in lifts:
        t = w["tags"]
        g = w["geometry"]
        print(f"  {w['id']:>10} {t.get('name', '(unnamed)'):<22} {t.get('aerialway', ''):<14} pts={len(g)}")
    print(f"Pistes: {len(pistes)} ways")
    from collections import Counter
    c = Counter((w["tags"].get("piste:type"), w["tags"].get("piste:difficulty")) for w in pistes)
    for k, v in sorted(c.items(), key=lambda kv: str(kv[0])):
        print(f"  {v:>3} {k}")


if __name__ == "__main__":
    main()
