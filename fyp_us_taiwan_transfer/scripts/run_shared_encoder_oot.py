#!/usr/bin/env python3
"""Shared encoder with country-specific heads.

Same public features and expanding window as the joint Ridge experiment.
Does not rewrite core MAE or the existing joint CSV.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.metrics import mean_absolute_error
from sklearn.preprocessing import StandardScaler

CLEAN = Path(__file__).resolve().parents[1] / "cleaned"
OUT = Path(__file__).resolve().parents[1] / "results" / "real"
PANEL = CLEAN / "joint_real_shared_panel.csv"
FEATURES = ["prev_share_A", "log_total_votes", "z_income", "z_log_density"]
TEST_YEARS = [2012, 2016, 2020, 2024]
SEED = 42
EPOCHS = 80
BATCH = 512


class SharedEncoder(nn.Module):
    def __init__(self, shared_head: bool):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(len(FEATURES), 32),
            nn.ReLU(),
            nn.Linear(32, 16),
            nn.ReLU(),
        )
        self.shared_head = shared_head
        if shared_head:
            self.head = nn.Linear(16, 1)
        else:
            self.heads = nn.ModuleDict(
                {"US": nn.Linear(16, 1), "TW": nn.Linear(16, 1)}
            )

    def forward(self, x: torch.Tensor, is_us: torch.Tensor) -> torch.Tensor:
        hidden = self.encoder(x)
        if self.shared_head:
            return self.head(hidden).squeeze(-1)
        us = self.heads["US"](hidden).squeeze(-1)
        tw = self.heads["TW"](hidden).squeeze(-1)
        return torch.where(is_us, us, tw)


def fit_predict(train: pd.DataFrame, test: pd.DataFrame, shared_head: bool) -> np.ndarray:
    torch.manual_seed(SEED)
    np.random.seed(SEED)
    scaler_x = StandardScaler().fit(train[FEATURES].to_numpy(float))
    scaler_y = StandardScaler().fit(train["party_share_A"].to_numpy(float).reshape(-1, 1))
    x_tr = torch.tensor(scaler_x.transform(train[FEATURES].to_numpy(float)), dtype=torch.float32)
    y_tr = torch.tensor(
        scaler_y.transform(train["party_share_A"].to_numpy(float).reshape(-1, 1)).ravel(),
        dtype=torch.float32,
    )
    is_us_tr = torch.tensor(train["country"].eq("US").to_numpy(), dtype=torch.bool)
    model = SharedEncoder(shared_head)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)
    model.train()
    order = np.arange(len(train))
    for _ in range(EPOCHS):
        np.random.shuffle(order)
        for start in range(0, len(order), BATCH):
            batch = order[start : start + BATCH]
            idx = torch.tensor(batch, dtype=torch.long)
            opt.zero_grad()
            loss = nn.functional.mse_loss(model(x_tr[idx], is_us_tr[idx]), y_tr[idx])
            loss.backward()
            opt.step()
    model.eval()
    x_te = torch.tensor(scaler_x.transform(test[FEATURES].to_numpy(float)), dtype=torch.float32)
    is_us_te = torch.tensor(test["country"].eq("US").to_numpy(), dtype=torch.bool)
    with torch.no_grad():
        pred_z = model(x_te, is_us_te).numpy()
    return scaler_y.inverse_transform(pred_z.reshape(-1, 1)).ravel()


def main() -> None:
    panel = pd.read_csv(PANEL)
    rows = []
    for test_year in TEST_YEARS:
        train = panel[panel["year"] < test_year].dropna(subset=FEATURES + ["party_share_A"])
        test = panel[panel["year"] == test_year].dropna(subset=FEATURES + ["party_share_A"])
        predictions = {
            "PreviousShare": test["prev_share_A"].to_numpy(float),
            "SharedEncoder_country_heads": fit_predict(train, test, shared_head=False),
            "SharedEncoder_one_head": fit_predict(train, test, shared_head=True),
        }
        y = test["party_share_A"].to_numpy(float)
        labeled = test.copy()
        labeled["_y"] = y
        for model, pred in predictions.items():
            labeled["_pred"] = pred
            for country, group in labeled.groupby("country"):
                rows.append(
                    {
                        "model": model,
                        "country": country,
                        "test_year": test_year,
                        "n_test": int(len(group)),
                        "mae": float(mean_absolute_error(group["_y"], group["_pred"])),
                    }
                )
    detail = pd.DataFrame(rows)
    mean = (
        detail.groupby(["model", "country"], as_index=False)
        .agg(mae=("mae", "mean"), n_years=("test_year", "nunique"))
        .sort_values(["country", "mae"])
    )
    OUT.mkdir(parents=True, exist_ok=True)
    detail.to_csv(OUT / "shared_encoder_by_year.csv", index=False)
    mean.to_csv(OUT / "shared_encoder_mean_mae.csv", index=False)
    (OUT / "shared_encoder_protocol.json").write_text(
        json.dumps(
            {
                "features": FEATURES,
                "epochs": EPOCHS,
                "seed": SEED,
                "window": "train year < test year",
                "not_core_specification": True,
                "note": "Country heads share the encoder. One-head is the pooled control.",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(mean.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
