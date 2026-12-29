# 全縣可訓練 US GCN：Queen L1 四屆已完成（＋ New England pilot）

**2026-12-18：** `fyp_us_taiwan_transfer/scripts/run_rq2_us_gcn_queen.py` 用既有 Queen 邊，跑完 TrainableGCN_L1 與 ResidualGCN_L1 的 2012／2016／2020／2024。同一批 3,111 縣的上一屆平均 MAE 是 **0.0345**。ResidualGCN 平均 **0.0563**，TrainableGCN 平均 **0.0787**。兩者都高於上一屆，不取代核心設定。2012 與舊的部分紀錄一致（0.0860、0.0721）。k-NN 與距離衰減沿用已完成的 SGC，這次沒有再訓練 GCN。

**日期：** 2026-10-30（Asia/Hong_Kong, UTC+8）  
**標籤：** `us_gcn_pilot` ≠ 全縣可訓練 GCN；**唔好**同 Core specification／全縣 RQ2 MAE 混報。  
**綜合框住：** `docs/RQ2_RQ3_RQ4_誠實框住.md` §一（空間）。

## 2026-12-18 定稿（Queen，一層）

腳本：`fyp_us_taiwan_transfer/scripts/run_rq2_us_gcn_queen.py`。邊用既有 `us_county_queen_edges.csv`（9,072 對）再加上 7 個沒有共邊的縣，節點 3,111。協議是 hidden 32、dropout 0.15、學習率 5e-3、weight decay 1e-4、最多 40 epoch、patience 10、seed 42。四屆都跑滿 40 epoch。沒有重跑 SGC，也沒有改核心 0.0345。

| 年 | 上一屆（同一批縣） | TrainableGCN_L1 | ResidualGCN_L1 |
|----|------------------:|----------------:|---------------:|
| 2012 | 0.0343 | 0.0860 | 0.0721 |
| 2016 | 0.0661 | 0.1023 | 0.0881 |
| 2020 | 0.0189 | 0.0645 | 0.0359 |
| 2024 | 0.0187 | 0.0621 | 0.0290 |
| 四屆平均 | **0.0345** | 0.0787 | 0.0563 |

2012 與舊的部分紀錄一致。舊日誌裡 2016 的 0.1039／0.0762 是未跑完的紀錄，不引用。2024 的 ResidualGCN 0.0290 仍高於上一屆 0.0187。k-NN 與距離衰減的可訓練 GCN 不在這次協議裡；那兩種圖的 SGC 已在 `rq2_us_county_mean_mae.csv`。

重跑：`python fyp_us_taiwan_transfer/scripts/run_rq2_us_gcn_queen.py`。不要為了這組數字再跑 `run_rq2_us_county_spatial.py`。

## RQ2 已有咩（夠寫主結論）

全縣 **SGC＋NonSpatial＋PreviousShare** 已齊（`docs/RQ2_美台空間.md`）：

| family | model | mean MAE |
|--------|-------|---------:|
| baseline | PreviousShare | **0.0345** |
| NonSpatial | Ridge | 0.0388 |
| NonSpatial | RF | 0.0419 |
| SGC | 最佳約 | ~0.0437 |

**結論：** 空間擴散未穩贏歷史基準；trainable 全縣 GCN 唔係 RQ2 缺口嘅唯一證據。

## 本輪 pilot（已跑）

- 腳本：`fyp_us_taiwan_transfer/scripts/run_us_gcn_pilot_ne.py`  
- 子集：**New England** 6 州 FIPS（09/23/25/33/44/50），**67** counties；Queen＋kNN；`max_epochs=25`；SEED=42  
- 產物：`results/us_gcn_pilot/`（`us_gcn_pilot_backtest.csv`、`us_gcn_pilot_mean_mae.csv`、`us_gcn_pilot_protocol.json`）  
- **同子集** mean MAE（2012–2024）：

| family | model | mean MAE |
|--------|-------|---------:|
| baseline | PreviousShare | **0.0314** |
| SGC | SGC_L1+RF knn | 0.0421 |
| NonSpatial | RF | 0.0424 |
| NonSpatial | Ridge | 0.0457 |
| trainable_gnn | ResidualGCN_L1 queen | 0.0569 |
| trainable_gnn | TrainableGCN_L1 queen | 0.0685 |

Pilot 內 GCN／SGC **未贏** PreviousShare（與全縣 SGC 方向一致）。數字**只**在 New England 子集內比較。

## 檔名

檔名仍是 `US_GCN_DEFERRED.md`，因為其他文件連到這裡。Queen 一層四屆已經完成。New England 的 0.0314 仍然只屬於那 67 個縣。
