"""
ex02_build_features.py — 從 MIT-BIH 標註建立「節拍特徵表」

對應講義：week4/handout.md 第 5 節（機器學習第一課）

這支程式做的事：
1. 用 wfdb.rdann 讀 data/mitdb/106 與 119 的 .atr 標註檔
   （心臟科醫師已逐拍標好：N = 正常節拍、V = 心室早期收縮 PVC）
2. 對每個 N 或 V 節拍算 4 個 RR 特徵：
   - pre_rr：這一拍與前一拍的間隔（秒）— PVC 是「提早」跳，所以會特別短
   - post_rr：這一拍與後一拍的間隔（秒）— PVC 後常有代償性停頓，特別長
   - pre_rr_ratio：pre_rr ÷ 前 10 拍的平均間隔 — 跟「自己最近的節奏」比，去除個人差異
   - post_pre_ratio：post_rr ÷ pre_rr — 「先短後長」的形狀一個數字就抓到
3. 標籤：N = 0、V = 1，存成 week4/beats.csv
4. 畫兩類的 pre_rr 直方圖對照（ex02_hist.png）

邊界處理：最前面 11 拍（湊不齊「前 10 拍平均」）與最後 1 拍（沒有 post_rr）
直接跳過，不硬塞猜測值。

預期產出：week4/beats.csv（約 4000 列）、week4/figures/ex02_hist.png
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import wfdb

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
FIGS = HERE / "figures"
FIGS.mkdir(exist_ok=True)

# MIT-BIH 的「節拍」符號。標註檔裡還有 '+'（節律改變）、'~'（訊號品質）等
# 「註記」符號，它們不是心跳，算 RR 時要先剔除。
BEAT_SYMBOLS = set("NLRBAaJSVrFejnE/fQ?")

RECORDS = ["106", "119"]
LOCAL_N = 10  # 「局部平均」用前幾拍


def extract_beats(rec: str) -> pd.DataFrame:
    """讀一筆 record，回傳該 record 的節拍特徵表。"""
    ann = wfdb.rdann(str(DATA / "mitdb" / rec), "atr")

    # 只留節拍標註（時間點 + 符號成對保留）
    beats = [(s, sym) for s, sym in zip(ann.sample, ann.symbol) if sym in BEAT_SYMBOLS]
    times = np.array([s for s, _ in beats]) / ann.fs  # 每一拍的時間（秒）
    syms = [sym for _, sym in beats]

    rr = np.diff(times)  # rr[j] = 第 j 拍到第 j+1 拍的間隔（秒）

    rows = []
    # 邊界：i 從 LOCAL_N + 1 開始（前面要有 10 個完整 RR 當局部平均），
    #       到倒數第 2 拍結束（最後一拍沒有 post_rr）
    for i in range(LOCAL_N + 1, len(times) - 1):
        sym = syms[i]
        if sym not in ("N", "V"):  # 這兩筆 record 只有 N 和 V，其他符號保險起見跳過
            continue
        pre_rr = rr[i - 1]
        post_rr = rr[i]
        local_mean = rr[i - 1 - LOCAL_N : i - 1].mean()  # pre_rr 之前的 10 個 RR
        rows.append(
            {
                "record": rec,
                "symbol": sym,
                "label": 0 if sym == "N" else 1,
                "pre_rr": pre_rr,
                "post_rr": post_rr,
                "pre_rr_ratio": pre_rr / local_mean,
                "post_pre_ratio": post_rr / pre_rr,
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    dfs = []
    print("=" * 60)
    print("從 MIT-BIH 標註建立節拍特徵表（N = 正常、V = PVC）")
    print("=" * 60)
    for rec in RECORDS:
        df = extract_beats(rec)
        n_n = int((df["label"] == 0).sum())
        n_v = int((df["label"] == 1).sum())
        print(f"  record {rec}: 共 {len(df)} 拍（N = {n_n}, V = {n_v}）")
        dfs.append(df)

    df = pd.concat(dfs, ignore_index=True)
    out_csv = HERE / "beats.csv"
    df.to_csv(out_csv, index=False)

    n_all, v_all = int((df["label"] == 0).sum()), int((df["label"] == 1).sum())
    print(f"\n  合計 {len(df)} 拍（N = {n_all}, V = {v_all}，V 佔 {v_all / len(df):.1%}）")
    print(f"  已存特徵表：{out_csv.relative_to(HERE.parent)}")

    # 兩類的 pre_rr 平均，先給讀者一個感覺
    pre_n = df.loc[df["label"] == 0, "pre_rr"]
    pre_v = df.loc[df["label"] == 1, "pre_rr"]
    print(f"\n  pre_rr 平均：N = {pre_n.mean():.3f} 秒 | V = {pre_v.mean():.3f} 秒")
    print("  → PVC 是「提早」跳出來的，pre_rr 明顯比較短。")

    # 直方圖對照
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bins = np.linspace(0.2, 2.0, 61)
    ax.hist(pre_n, bins=bins, alpha=0.6, label=f"N 正常節拍（{n_all} 拍）")
    ax.hist(pre_v, bins=bins, alpha=0.6, label=f"V 早期收縮（{v_all} 拍）")
    ax.set_xlabel("pre_rr：與前一拍的間隔（秒）")
    ax.set_ylabel("節拍數（個）")
    ax.set_title("N vs V 的 pre_rr 分布 — PVC 提早跳，間隔明顯偏短")
    ax.legend()
    fig.tight_layout()
    out_fig = FIGS / "ex02_hist.png"
    fig.savefig(out_fig, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  已存圖：{out_fig.relative_to(HERE.parent)}")


if __name__ == "__main__":
    main()
