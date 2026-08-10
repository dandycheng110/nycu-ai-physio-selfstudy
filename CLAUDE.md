# CLAUDE.md — AI 生理訊號分析 自學教材包

這是陽明交大微學分課「AI 生理訊號分析」的 4 週自學教材專案。
使用者（育典）非工程師背景，回應請用白話文、比喻，減少術語。

## 環境

- Python 一律用專案內 `.venv`：`source .venv/bin/activate`
- 專案路徑含空格，shell 指令中的路徑一律加雙引號
- 資料在 `data/`（由 `download_data.py` 下載），沒有就先跑它
- 環境有問題先跑 `python setup_check.py`

## 硬性規則

1. **matplotlib 畫圖含中文時**，開頭必加：
   ```python
   plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
   plt.rcParams["axes.unicode_minus"] = False
   ```
   否則中文變豆腐格。
2. 存圖用 `matplotlib.use("Agg")` + `savefig`，不要 `show()`（腳本要能無視窗執行）。
3. 練習腳本都設計成 `python exNN_*.py` 直接執行、把圖存進該週 `figures/`。
4. `data/` 與 `.venv/` 不進 git。

## 教材撰寫風格（改教材時遵守）

- 繁體中文；中文與英文/數字之間加半形空格
- 每個概念先比喻、再定義、再程式
- 講義中的示範 prompt 用「你可以這樣對 Claude Code 說」的框格式
- 心電內容須註明教學用途、非醫療診斷
