#!/usr/bin/env python3
"""Finish the deferred full-county US trainable GCN.

Queen edges already exist. This run trains only TrainableGCN_L1 and
ResidualGCN_L1 for 2012/2016/2020/2024. It does not rebuild SGC and does not
rewrite the core specification MAE.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.preprocessing import StandardScaler
from torch_geometric.nn import GCNConv

TRANSFER = Path(__file__).resolve().parents[1]
PANEL = TRANSFER / "cleaned" / "us_county_presidential_panel.csv"
EDGES = TRANSFER / "rq2_us_county" / "us_county_queen_edges.csv"
OUT = TRANSFER / "rq2_us_county"

FEATURES = [
    "prev_share_A",
    "log_total_votes",
    "unemployment",
    "education_rate",
    "median_income",
    "log_density",
]
YCOL = "party_share_A"
ANCHOR = "prev_share_A"
TEST_YEARS = [2012, 2016, 2020, 2024]
HIDDEN = 32
DROPOUT = 0.15
LR = 5e-3
WEIGHT_DECAY = 1e-4
MAX_EPOCHS = 40
PATIENCE = 10
SEED = 42


def set_seed():
    np.random.seed(SEED)
    torch.manual_seed(SEED)


def scores(y, p):
    y = np.asarray(y, dtype=float)
    p = np.asarray(p, dtype=float)
    return {
        "mae": float(mean_absolute_error(y, p)),
        "rmse": float(np.sqrt(mean_squared_error(y, p))),
    }


class GCNReg(nn.Module):
    def __init__(self, in_dim):
        super().__init__()
        self.conv = GCNConv(in_dim, HIDDEN)
        self.lin = nn.Linear(HIDDEN, 1)

    def forward(self, x, edge_index):
        h = F.relu(self.conv(x, edge_index))
        h = F.dropout(h, p=DROPOUT, training=self.training)
        return self.lin(h).squeeze(-1)


class ResidualGCN(nn.Module):
    def __init__(self, in_dim):
        super().__init__()
        self.conv = GCNConv(in_dim, HIDDEN)
        self.lin = nn.Linear(HIDDEN + in_dim, 1)

    def forward(self, x, edge_index):
        h = F.relu(self.conv(x, edge_index))
        h = F.dropout(h, p=DROPOUT, training=self.training)
        return self.lin(torch.cat([h, x], dim=-1)).squeeze(-1)


def train_gnn(model, graphs):
    opt = torch.optim.Adam(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    best_state, best_val, wait, last = None, float("inf"), 0, 0
    val = graphs[-1:]
    for epoch in range(1, MAX_EPOCHS + 1):
        last = epoch
        model.train()
        for x, y, ei in graphs:
            opt.zero_grad()
            loss = F.mse_loss(model(x, ei), y)
            loss.backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            maes = []
            for x, y, ei in val:
                pred = model(x, ei).numpy()
                maes.append(mean_absolute_error(y.numpy(), pred))
            val_mae = float(np.mean(maes))
        if val_mae < best_val - 1e-6:
            best_val = val_mae
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            wait = 0
        else:
            wait += 1
            if wait >= PATIENCE:
                break
    if best_state is not None:
        model.load_state_dict(best_state)
    return best_val, last


def main():
    set_seed()
    panel = pd.read_csv(PANEL, dtype={"region_id": str})
    panel["region_id"] = panel["region_id"].str.zfill(5)
    edges = pd.read_csv(EDGES, dtype=str)
    linked = set(edges["fips_i"]) | set(edges["fips_j"])
    sets = [set(panel.loc[panel.year == y, "region_id"]) for y in TEST_YEARS]
    common = set.intersection(*sets)
    prior = set(panel.loc[panel.year < 2012, "region_id"])
    islands = sorted((common & prior) - linked)
    names = sorted(linked | set(islands))
    index = {fips: i for i, fips in enumerate(names)}
    src, dst = [], []
    for a, b in zip(edges["fips_i"], edges["fips_j"]):
        i, j = index[a], index[b]
        src.extend((i, j))
        dst.extend((j, i))
    src.extend(range(len(names)))
    dst.extend(range(len(names)))
    edge_index = torch.tensor([src, dst], dtype=torch.long)
    print(f"nodes {len(names)} queen-pairs {len(edges)} islands {len(islands)}", flush=True)

    rows = []
    out_csv = OUT / "rq2_us_gcn_queen_backtest.csv"
    for test_year in TEST_YEARS:
        train = panel[panel.year < test_year].dropna(subset=[YCOL, *FEATURES])
        test = panel[panel.year == test_year]
        ytr = train[YCOL].to_numpy(float)
        x_scaler = StandardScaler().fit(train[FEATURES].to_numpy(float))
        y_scaler = StandardScaler().fit(ytr.reshape(-1, 1))
        fill = np.nanmedian(train[FEATURES].to_numpy(float), axis=0)
        y_fill = float(np.nanmean(ytr))

        def tensors(frame):
            aligned = frame.set_index("region_id").reindex(names)
            raw = aligned[FEATURES].to_numpy(float)
            missing = np.isnan(raw)
            if missing.any():
                raw = raw.copy()
                raw[missing] = np.take(fill, np.where(missing)[1])
            y_raw = aligned[YCOL].to_numpy(float)
            present = aligned[FEATURES].notna().all(axis=1).to_numpy() & np.isfinite(y_raw)
            y_raw = np.where(np.isfinite(y_raw), y_raw, y_fill)
            x = torch.from_numpy(x_scaler.transform(raw).astype(np.float32))
            y = torch.from_numpy(y_scaler.transform(y_raw.reshape(-1, 1)).ravel().astype(np.float32))
            return x, y, present, y_raw

        graphs = []
        for year in sorted(train.year.unique()):
            x, y, _, _ = tensors(panel[panel.year == year])
            graphs.append((x, y, edge_index))
        x_te, _, present, y_te = tensors(test)
        anchor = test.set_index("region_id").reindex(names)[ANCHOR].to_numpy(float)
        base_ok = present & np.isfinite(anchor)
        base = scores(y_te[base_ok], anchor[base_ok])
        rows.append({
            "test_year": test_year,
            "model": "PreviousShare",
            "family": "baseline",
            "adjacency": "queen_nodes",
            "n_test": int(base_ok.sum()),
            "epochs_ran": 0,
            "train_seconds": 0,
            **base,
        })
        print(f"prev {test_year} MAE={base['mae']:.4f} n={int(base_ok.sum())}", flush=True)

        for name, factory in (("TrainableGCN_L1", GCNReg), ("ResidualGCN_L1", ResidualGCN)):
            t0 = time.time()
            set_seed()
            model = factory(len(FEATURES))
            best_val, epochs = train_gnn(model, graphs)
            model.eval()
            with torch.no_grad():
                pred_z = model(x_te, edge_index).numpy()
            pred = y_scaler.inverse_transform(pred_z.reshape(-1, 1)).ravel()
            stat = scores(y_te[present], pred[present])
            rows.append({
                "test_year": test_year,
                "model": name,
                "family": "trainable_gnn",
                "adjacency": "queen",
                "n_test": int(present.sum()),
                "epochs_ran": epochs,
                "best_val_mae_z": best_val,
                "train_seconds": round(time.time() - t0, 1),
                **stat,
            })
            print(
                f"{name} {test_year} MAE={stat['mae']:.4f} epochs={epochs} "
                f"({rows[-1]['train_seconds']}s)",
                flush=True,
            )
            pd.DataFrame(rows).to_csv(out_csv, index=False)

    table = pd.DataFrame(rows)
    table.to_csv(out_csv, index=False)
    mean = (
        table.groupby(["family", "model", "adjacency"], as_index=False)
        .agg(mae=("mae", "mean"), rmse=("rmse", "mean"), n_years=("test_year", "nunique"))
        .sort_values("mae")
    )
    mean.to_csv(OUT / "rq2_us_gcn_queen_mean_mae.csv", index=False)
    note = {
        "protocol": "expanding window, train year < test year, queen graph, four test years",
        "nodes": len(names),
        "islands_added": len(islands),
        "max_epochs": MAX_EPOCHS,
        "patience": PATIENCE,
        "seed": SEED,
        "not_core_specification": True,
        "core_us_previous_mae_unchanged": 0.0345,
    }
    (OUT / "rq2_us_gcn_queen_protocol.json").write_text(
        json.dumps(note, indent=2), encoding="utf-8"
    )
    print(mean.round(4).to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
