#!/usr/bin/env python
"""
Low ground in Jakarta from the DEMNAS elevation model (data/elevation/DEMNAS_1209-4[234]_v1.0.tif, 0.27 arc-second,
~8 m), for the home map's "Tanah rendah" layer.

Raw elevation only says "the north is low" (the coast sits near sea level). What decides whether rain water collects
is how far a place sits above the river or canal that drains it, so the layer uses a simplified HAND (Height Above
Nearest Drainage): each cell's elevation minus the water-surface elevation of the NEAREST river or canal cell
(straight-line nearest, not along the flow path; rivers and canals from OpenStreetMap, data/raw/overpass/
jakarta_waterways.json). Cells within a few metres of that level flood first when the river overtops.

Checked against two records the layer never saw: BPBD's 154 flood-prone points (frontend/src/data/floodProneZones.json)
and BPBD flood days per kelurahan 2013-2025 (frontend/src/data/areaProfiles.json). Writes
frontend/public/low-ground.png (transparent overlay) + frontend/src/data/lowGround.json (bounds, classes, the check)
and artifacts/reports/low_ground.md.

Result (2026-11-30): no shape of this DEM marks flood-prone places better than chance and all rank kelurahan the wrong
way round (see the report), so the overlay is NOT served or committed; delete the two frontend outputs after a run.

Usage (repo root): python scripts/build_low_ground.py
Needs only numpy, scipy and Pillow (no GDAL): the tiles are plain float32 GeoTIFFs.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
DEM_DIR = ROOT / "data" / "elevation"
WATERWAYS = ROOT / "data" / "raw" / "overpass" / "jakarta_waterways.json"
SHAPES = ROOT / "frontend" / "src" / "data" / "wilayahShapes.json"
PRONE = ROOT / "frontend" / "src" / "data" / "floodProneZones.json"
PROFILES = ROOT / "frontend" / "src" / "data" / "areaProfiles.json"
OUT_PNG = ROOT / "frontend" / "public" / "low-ground.png"
OUT_JSON = ROOT / "frontend" / "src" / "data" / "lowGround.json"
REPORT = ROOT / "artifacts" / "reports" / "low_ground.md"

# Mosaic: three DEMNAS tiles of 0.25 degree (the south-west one, 106.5-106.75 / -6.25 to -6.5, is not in the repo).
LON0, LAT0, SPAN = 106.5, -6.0, 0.5
STEP = 3                     # 3 x 3 DEMNAS cells -> one ~25 m cell
TILE_CELLS = 3333
CELL = 0.25 / (TILE_CELLS // STEP)
N = int(round(SPAN / CELL))
TILES = {"43": (0, 0), "44": (0, 1), "42": (1, 1)}   # name -> (row block, col block) of the 2 x 2 mosaic

# Classes of height above the nearest river or canal (m).
CLASSES = [(1.0, "Sangat rendah", (37, 99, 235, 150)), (3.0, "Rendah", (96, 165, 250, 95))]


def load_tile(name: str) -> np.ndarray:
    Image.MAX_IMAGE_PIXELS = None
    a = np.asarray(Image.open(DEM_DIR / f"DEMNAS_1209-{name}_v1.0.tif"), dtype=np.float32)
    a = a[: (a.shape[0] // STEP) * STEP, : (a.shape[1] // STEP) * STEP]
    a = a.reshape(a.shape[0] // STEP, STEP, a.shape[1] // STEP, STEP)
    with np.errstate(invalid="ignore"):
        return np.nanmean(a, axis=(1, 3))


def mosaic() -> np.ndarray:
    dem = np.full((N, N), np.nan, dtype=np.float32)
    size = TILE_CELLS // STEP
    for name, (r, c) in TILES.items():
        t = load_tile(name)
        dem[r * size:(r + 1) * size, c * size:(c + 1) * size] = t[:size, :size]
    dem[dem < -50] = np.nan   # DEMNAS voids
    return dem


def to_px(lat: float, lon: float) -> tuple[float, float]:
    return (lon - LON0) / CELL, (LAT0 - lat) / CELL


def rasterize_rivers() -> np.ndarray:
    img = Image.new("L", (N, N), 0)
    draw = ImageDraw.Draw(img)
    for el in json.loads(WATERWAYS.read_text(encoding="utf-8"))["elements"]:
        pts = [to_px(p["lat"], p["lon"]) for p in el.get("geometry", [])]
        if len(pts) > 1:
            draw.line(pts, fill=1, width=2)
    return np.asarray(img, dtype=bool)


def jakarta_mask() -> np.ndarray:
    img = Image.new("L", (N, N), 0)
    draw = ImageDraw.Draw(img)
    for rings in json.loads(SHAPES.read_text(encoding="utf-8")).values():
        polys = rings if isinstance(rings[0][0], list) else [rings]
        for ring in polys:
            draw.polygon([to_px(lat, lon) for lat, lon in ring], fill=1)
    return np.asarray(img, dtype=bool)


def hand(dem: np.ndarray, rivers: np.ndarray) -> np.ndarray:
    # Water surface: the lowest cell in a 5 x 5 window around each river cell (the drawn line can sit on a bank).
    filled = np.where(np.isnan(dem), np.inf, dem)
    surface = ndimage.minimum_filter(filled, size=5)
    river = rivers & np.isfinite(surface)
    _, (ri, ci) = ndimage.distance_transform_edt(~river, return_indices=True)
    out = dem - surface[ri, ci]
    return np.clip(out, -5, None)


def sample(grid: np.ndarray, lat: float, lon: float, radius_m: float = 0) -> float:
    x, y = to_px(lat, lon)
    i, j = int(round(y)), int(round(x))
    if not (0 <= i < N and 0 <= j < N):
        return float("nan")
    r = int(round(radius_m / (CELL * 111_000))) if radius_m else 0
    win = grid[max(0, i - r): i + r + 1, max(0, j - r): j + r + 1]
    if r:
        yy, xx = np.ogrid[-min(r, i): win.shape[0] - min(r, i), -min(r, j): win.shape[1] - min(r, j)]
        win = win[(yy ** 2 + xx ** 2) <= r * r]
    with np.errstate(invalid="ignore"):
        return float(np.nanmedian(win)) if np.isfinite(win).any() else float("nan")


def percentile_of(values: np.ndarray, pool: np.ndarray) -> np.ndarray:
    pool = np.sort(pool[np.isfinite(pool)])
    return np.searchsorted(pool, values) / len(pool)


def main() -> int:
    dem = mosaic()
    rivers = rasterize_rivers()
    inside = jakarta_mask()
    h = hand(dem, rivers)
    h[~inside | np.isnan(dem)] = np.nan
    elev = np.where(inside, dem, np.nan)
    covered = float(np.isfinite(h[inside]).mean())

    # Check 1: BPBD flood-prone points. Where does each point's HAND sit among all Jakarta cells? 0.5 = no better than random.
    prone = json.loads(PRONE.read_text(encoding="utf-8"))
    pts = prone if isinstance(prone, list) else prone.get("points") or prone.get("zones") or []
    lat_lon = [(p.get("lat"), p.get("lon") or p.get("lng")) for p in pts if isinstance(p, dict)]
    lat_lon = [(a, b) for a, b in lat_lon if a is not None and b is not None]
    ph = np.array([sample(h, a, b, 100) for a, b in lat_lon])
    pe = np.array([sample(elev, a, b, 100) for a, b in lat_lon])
    ok = np.isfinite(ph) & np.isfinite(pe)
    pct_h = float(np.mean(percentile_of(ph[ok], h[inside])))
    pct_e = float(np.mean(percentile_of(pe[ok], elev[inside])))
    rng = np.random.default_rng(7)
    boot = [float(np.mean(percentile_of(rng.choice(ph[ok], ok.sum()), h[inside]))) for _ in range(500)]

    # Check 2: kelurahan flood days 2013-2025 vs the share of low ground within 500 m of the kelurahan centre.
    rows = []
    for kec in json.loads(PROFILES.read_text(encoding="utf-8"))["kecamatan"]:
        for kel in kec.get("kelurahan", []):
            if kel.get("lat") is None:
                continue
            x, y = to_px(kel["lat"], kel["lon"])
            i, j, r = int(round(y)), int(round(x)), 20
            win_h = h[max(0, i - r): i + r + 1, max(0, j - r): j + r + 1]
            win_e = elev[max(0, i - r): i + r + 1, max(0, j - r): j + r + 1]
            if np.isfinite(win_h).sum() < 50:
                continue
            rows.append((kel["flood_days"], float(np.nanmean(win_h <= CLASSES[1][0])), float(np.nanmedian(win_e))))
    rows = np.array(rows)
    rho_h = spearmanr(rows[:, 0], rows[:, 1]).statistic
    rho_e = spearmanr(rows[:, 0], -rows[:, 2]).statistic

    share = {name: float(np.nanmean(h[inside] <= limit)) for limit, name, _ in CLASSES}

    # Overlay: RGBA, transparent outside the classes.
    rgba = np.zeros((N, N, 4), dtype=np.uint8)
    for limit, _, color in reversed(CLASSES):
        rgba[np.nan_to_num(h, nan=99) <= limit] = color
    rows_any, cols_any = np.where(rgba[..., 3] > 0)
    r0, r1, c0, c1 = rows_any.min(), rows_any.max() + 1, cols_any.min(), cols_any.max() + 1
    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba[r0:r1, c0:c1], "RGBA").save(OUT_PNG, optimize=True)
    bounds = [[LAT0 - r1 * CELL, LON0 + c0 * CELL], [LAT0 - r0 * CELL, LON0 + c1 * CELL]]

    check = {
        "prone_points": int(ok.sum()),
        "prone_mean_percentile_hand": round(pct_h, 3),
        "prone_mean_percentile_hand_ci": [round(float(np.percentile(boot, 2.5)), 3), round(float(np.percentile(boot, 97.5)), 3)],
        "prone_mean_percentile_elevation": round(pct_e, 3),
        "kelurahan": int(len(rows)),
        "kelurahan_spearman_low_share": round(float(rho_h), 3),
        "kelurahan_spearman_low_elevation": round(float(rho_e), 3),
    }
    OUT_JSON.write_text(json.dumps({
        "source": "DEMNAS (BIG) 0.27 arc-second, rivers and canals from OpenStreetMap",
        "bounds": bounds,
        "classes": [{"max_m": limit, "name": name, "color": f"rgba({c[0]},{c[1]},{c[2]},{c[3] / 255:.2f})",
                     "share_of_jakarta": round(share[name], 3)} for limit, name, c in CLASSES],
        "coverage": round(covered, 3),
        "check": check,
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    REPORT.write_text("\n".join([
        "# Low ground from DEMNAS (height above the nearest river or canal)",
        "",
        "Simplified HAND: elevation minus the water-surface elevation of the nearest river or canal cell (OSM), ~25 m cells.",
        f"Jakarta cells with elevation data: {covered:.0%} (the south-west DEMNAS tile 106.5-106.75 / -6.25 to -6.5 is missing).",
        "",
        f"- Share of Jakarta at <= 1 m above its nearest river: {share['Sangat rendah']:.0%}; <= 3 m: {share['Rendah']:.0%}.",
        f"- BPBD flood-prone points ({check['prone_points']}): mean percentile of their HAND among all Jakarta cells "
        f"{check['prone_mean_percentile_hand']} (95 % CI {check['prone_mean_percentile_hand_ci']}; 0.5 = random, lower = the points sit on lower ground); "
        f"with raw elevation {check['prone_mean_percentile_elevation']}.",
        f"- Kelurahan ({check['kelurahan']}): Spearman of BPBD flood days 2013-2025 with the share of ground <= 3 m above the river "
        f"within ~500 m: {check['kelurahan_spearman_low_share']}; with low raw elevation: {check['kelurahan_spearman_low_elevation']}.",
        "",
        "Straight-line nearest river, not the flow path; small drains are not in OSM's river/canal set; the DEM is from before",
        "recent land subsidence. Low ground is where water collects first, not a forecast.",
    ]) + "\n", encoding="utf-8")
    print(json.dumps({"share": share, "coverage": covered, "bounds": bounds, **check}, indent=1))
    print("png", OUT_PNG, OUT_PNG.stat().st_size // 1024, "KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
