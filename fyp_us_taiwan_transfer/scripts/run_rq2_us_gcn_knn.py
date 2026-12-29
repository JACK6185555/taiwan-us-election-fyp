#!/usr/bin/env python3
"""Train the same one-layer GCN on a 5-nearest-neighbour graph.

Centroids come from the public Plotly county GeoJSON. This does not rewrite
the Queen results or the core MAE.
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import torch

import run_rq2_us_gcn_queen as queen

OUT = queen.OUT
GEO = OUT / "counties.geojson"
URL = "https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json"
K = 5


def download() -> None:
    if GEO.exists() and GEO.stat().st_size > 1000:
        return
    request = urllib.request.Request(
        URL,
        headers={"User-Agent": "HKBU-FYP-election-research/1.0"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        GEO.write_bytes(response.read())


def centroids() -> dict[str, tuple[float, float]]:
    payload = json.loads(GEO.read_text(encoding="utf-8"))
    points = {}
    for feature in payload["features"]:
        props = feature["properties"]
        fips = f"{int(props['STATE']):02d}{int(props['COUNTY']):03d}"
        coords = []

        def walk(node):
            if isinstance(node, list) and node and isinstance(node[0], (int, float)):
                coords.append(node[:2])
            elif isinstance(node, list):
                for child in node:
                    walk(child)

        walk(feature["geometry"]["coordinates"])
        if coords:
            arr = np.asarray(coords, dtype=float)
            points[fips] = (float(arr[:, 0].mean()), float(arr[:, 1].mean()))
    return points


def knn_edges(names: list[str], points: dict[str, tuple[float, float]]) -> torch.Tensor:
    kept = [name for name in names if name in points]
    xy = np.array([points[name] for name in kept], dtype=float)
    # Equirectangular kilometres, good enough for neighbour rank.
    lat = np.radians(xy[:, 1])
    x = np.radians(xy[:, 0]) * np.cos(lat.mean()) * 6371
    y = lat * 6371
    loc = np.column_stack([x, y])
    index = {name: i for i, name in enumerate(names)}
    src, dst = [], []
    for i, name in enumerate(kept):
        dist = np.sum((loc - loc[i]) ** 2, axis=1)
        dist[i] = np.inf
        neighbours = np.argpartition(dist, K)[:K]
        node = index[name]
        for j in neighbours:
            other = index[kept[int(j)]]
            src.extend((node, other))
            dst.extend((other, node))
    src.extend(range(len(names)))
    dst.extend(range(len(names)))
    return torch.tensor([src, dst], dtype=torch.long)


def main() -> None:
    download()
    queen.set_seed()
    panel = pd.read_csv(queen.PANEL, dtype={"region_id": str})
    panel["region_id"] = panel["region_id"].str.zfill(5)
    edges = pd.read_csv(queen.EDGES, dtype=str)
    linked = set(edges["fips_i"]) | set(edges["fips_j"])
    sets = [set(panel.loc[panel.year == y, "region_id"]) for y in queen.TEST_YEARS]
    common = set.intersection(*sets)
    prior = set(panel.loc[panel.year < 2012, "region_id"])
    names = sorted(linked | ((common & prior) - linked))
    edge_index = knn_edges(names, centroids())
    print(f"nodes {len(names)} knn k={K}", flush=True)

    rows = []
    out_csv = OUT / "rq2_us_gcn_knn_backtest.csv"
    for test_year in queen.TEST_YEARS:
        train = panel[panel.year < test_year].dropna(subset=[queen.YCOL, *queen.FEATURES])
        test = panel[panel.year == test_year]
        ytr = train[queen.YCOL].to_numpy(float)
        from sklearn.preprocessing import StandardScaler

        x_scaler = StandardScaler().fit(train[queen.FEATURES].to_numpy(float))
        y_scaler = StandardScaler().fit(ytr.reshape(-1, 1))
        fill = np.nanmedian(train[queen.FEATURES].to_numpy(float), axis=0)
        y_fill = float(np.nanmean(ytr))

        def tensors(frame):
            aligned = frame.set_index("region_id").reindex(names)
            raw = aligned[queen.FEATURES].to_numpy(float)
            missing = np.isnan(raw)
            if missing.any():
                raw = raw.copy()
                raw[missing] = np.take(fill, np.where(missing)[1])
            y_raw = aligned[queen.YCOL].to_numpy(float)
            present = aligned[queen.FEATURES].notna().all(axis=1).to_numpy() & np.isfinite(y_raw)
            y_raw = np.where(np.isfinite(y_raw), y_raw, y_fill)
            x = torch.from_numpy(x_scaler.transform(raw).astype(np.float32))
            y = torch.from_numpy(y_scaler.transform(y_raw.reshape(-1, 1)).ravel().astype(np.float32))
            return x, y, present, y_raw

        graphs = []
        for year in sorted(train.year.unique()):
            x, y, _, _ = tensors(panel[panel.year == year])
            graphs.append((x, y, edge_index))
        x_te, _, present, y_te = tensors(test)
        anchor = test.set_index("region_id").reindex(names)[queen.ANCHOR].to_numpy(float)
        base_ok = present & np.isfinite(anchor)
        base = queen.scores(y_te[base_ok], anchor[base_ok])
        rows.append(
            {
                "test_year": test_year,
                "model": "PreviousShare",
                "family": "baseline",
                "adjacency": "knn_nodes",
                "n_test": int(base_ok.sum()),
                "epochs_ran": 0,
                "train_seconds": 0,
                **base,
            }
        )
        for name, factory in (
            ("TrainableGCN_L1", queen.GCNReg),
            ("ResidualGCN_L1", queen.ResidualGCN),
        ):
            import time

            t0 = time.time()
            queen.set_seed()
            model = factory(len(queen.FEATURES))
            best_val, epochs = queen.train_gnn(model, graphs)
            model.eval()
            with torch.no_grad():
                pred_z = model(x_te, edge_index).numpy()
            pred = y_scaler.inverse_transform(pred_z.reshape(-1, 1)).ravel()
            stat = queen.scores(y_te[present], pred[present])
            rows.append(
                {
                    "test_year": test_year,
                    "model": name,
                    "family": "trainable_gnn",
                    "adjacency": "knn",
                    "n_test": int(present.sum()),
                    "epochs_ran": epochs,
                    "best_val_mae_z": best_val,
                    "train_seconds": round(time.time() - t0, 1),
                    **stat,
                }
            )
            print(f"{name} {test_year} MAE={stat['mae']:.4f}", flush=True)
            pd.DataFrame(rows).to_csv(out_csv, index=False)
    table = pd.DataFrame(rows)
    table.to_csv(out_csv, index=False)
    mean = (
        table.groupby(["family", "model", "adjacency"], as_index=False)
        .agg(mae=("mae", "mean"), rmse=("rmse", "mean"), n_years=("test_year", "nunique"))
        .sort_values("mae")
    )
    mean.to_csv(OUT / "rq2_us_gcn_knn_mean_mae.csv", index=False)
    print(mean.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
