"""
ex01_nonlinear.py — 線性指標的盲區 + Poincaré 圖 + 非線性指標對答案

對應講義：week4/handout.md 第 1、2、3、4 節

這支程式做三件事：
1. 盲區小實驗：造兩條「平均值、SDNN 完全相同」的 RR 序列，
   一條規律擺盪、一條順序打亂 → 畫出來天差地遠，
   證明平均與標準差看不出「結構」。（ex01_blindspot.png）
2. 用 Fantasia f1y01（年輕人）的真實 ECG 手作 Poincaré SD1/SD2（numpy 兩行），
   再用 nk.hrv_nonlinear() 對答案，順便印出 Sample Entropy 與 DFA α1。
3. 三張 Poincaré 圖並排：f1y01（年輕）、f1o01（年長）、MIT-BIH 119（心律不整）。
   （ex01_poincare.png）

預期產出：week4/figures/ex01_blindspot.png、week4/figures/ex01_poincare.png
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import neurokit2 as nk
import numpy as np
import wfdb

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
FIGS = HERE / "figures"
FIGS.mkdir(exist_ok=True)


# ---------------------------------------------------------------
# 第 1 部分：盲區小實驗 — 兩條 SDNN 相同的 RR 序列
# ---------------------------------------------------------------
def blindspot_experiment() -> None:
    n = 120  # 120 拍，大約 2 分鐘的心跳
    beat = np.arange(n)

    # 序列 A：規律擺盪（像呼吸帶動心跳，每 15 拍一個週期）
    rr_regular = 800 + 60 * np.sin(2 * np.pi * beat / 15)

    # 序列 B：把 A 的「同一批數值」順序打亂 → 平均、SDNN 完全一樣
    rng = np.random.default_rng(42)
    rr_shuffled = rng.permutation(rr_regular)

    print("=" * 60)
    print("第 1 部分：盲區小實驗（兩條 RR 序列，數值同一批、順序不同）")
    print("=" * 60)
    for name, rr in [("規律擺盪", rr_regular), ("順序打亂", rr_shuffled)]:
        print(f"  {name}: 平均 RR = {rr.mean():.1f} ms, SDNN = {rr.std(ddof=1):.1f} ms")
    print("  → 兩條的平均與 SDNN 一模一樣，但下面的圖長得完全不同。")
    print("  → 線性指標只看「數值分布」，看不到「排列順序（結構）」。\n")

    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), sharey=True)
    for ax, rr, title in [
        (axes[0], rr_regular, "序列 A：規律擺盪"),
        (axes[1], rr_shuffled, "序列 B：順序打亂"),
    ]:
        ax.plot(beat, rr, "-o", markersize=3, linewidth=1)
        ax.set_title(f"{title}\n平均 = {rr.mean():.0f} ms, SDNN = {rr.std(ddof=1):.1f} ms")
        ax.set_xlabel("心跳序號（第幾拍）")
    axes[0].set_ylabel("RR 間期 (ms)")
    fig.suptitle("平均與 SDNN 完全相同的兩條 RR 序列 — 線性指標的盲區", y=1.02)
    fig.tight_layout()
    out = FIGS / "ex01_blindspot.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  已存圖：{out.relative_to(HERE.parent)}\n")


# ---------------------------------------------------------------
# 工具：從 Fantasia 的 .npz 取出 RR 序列（單位 ms）
# ---------------------------------------------------------------
def rr_from_fantasia(name: str) -> np.ndarray:
    d = np.load(DATA / "fantasia" / f"{name}.npz")
    ecg, fs = d["ecg"], int(d["fs"])
    cleaned = nk.ecg_clean(ecg, sampling_rate=fs)
    _, info = nk.ecg_peaks(cleaned, sampling_rate=fs)
    peaks = info["ECG_R_Peaks"]
    return np.diff(peaks) / fs * 1000.0  # ms


# ---------------------------------------------------------------
# 工具：從 MIT-BIH 的標註檔取出 RR 序列（單位 ms）
# 心臟科醫師已經逐拍標好 R 峰位置，直接拿來用，不必自己偵測
# ---------------------------------------------------------------
BEAT_SYMBOLS = set("NLRBAaJSVrFejnE/fQ?")  # MIT-BIH 的「節拍」符號（其餘是註記，不是心跳）


def rr_from_mitdb(rec: str) -> np.ndarray:
    ann = wfdb.rdann(str(DATA / "mitdb" / rec), "atr")
    samples = np.array(
        [s for s, sym in zip(ann.sample, ann.symbol) if sym in BEAT_SYMBOLS]
    )
    return np.diff(samples) / ann.fs * 1000.0  # ms


# ---------------------------------------------------------------
# 第 2 部分：手作 SD1/SD2（numpy 兩行）→ nk.hrv_nonlinear() 對答案
# ---------------------------------------------------------------
def sd1_sd2_by_hand(rr: np.ndarray) -> tuple[float, float]:
    # 就這兩行：SD1 看「連續兩拍的差」（短期）、SD2 看整體變異扣掉短期後剩下的（長期）
    sd1 = np.std(np.diff(rr), ddof=1) / np.sqrt(2)
    sd2 = np.sqrt(2 * np.std(rr, ddof=1) ** 2 - sd1**2)
    return sd1, sd2


def compare_with_neurokit() -> None:
    print("=" * 60)
    print("第 2 部分：f1y01（年輕人）手作 SD1/SD2 vs neurokit2 對答案")
    print("=" * 60)

    d = np.load(DATA / "fantasia" / "f1y01.npz")
    ecg, fs = d["ecg"], int(d["fs"])
    cleaned = nk.ecg_clean(ecg, sampling_rate=fs)
    _, info = nk.ecg_peaks(cleaned, sampling_rate=fs)
    peaks = info["ECG_R_Peaks"]
    rr = np.diff(peaks) / fs * 1000.0
    print(f"  f1y01：{len(ecg) / fs / 60:.0f} 分鐘 ECG，偵測到 {len(peaks)} 個 R 峰")

    sd1_hand, sd2_hand = sd1_sd2_by_hand(rr)

    hrv = nk.hrv_nonlinear(peaks, sampling_rate=fs)
    sd1_nk = float(hrv["HRV_SD1"].iloc[0])
    sd2_nk = float(hrv["HRV_SD2"].iloc[0])
    sampen = float(hrv["HRV_SampEn"].iloc[0])
    dfa_a1 = float(hrv["HRV_DFA_alpha1"].iloc[0])

    print(f"  SD1（短期變異）：手作 = {sd1_hand:.2f} ms | neurokit2 = {sd1_nk:.2f} ms")
    print(f"  SD2（長期變異）：手作 = {sd2_hand:.2f} ms | neurokit2 = {sd2_nk:.2f} ms")
    print(f"  Sample Entropy（可預測性，越低越規律）= {sampen:.3f}")
    print(f"  DFA α1（碎形自相似，健康心跳約 1 上下）= {dfa_a1:.3f}\n")


# ---------------------------------------------------------------
# 第 3 部分：三張 Poincaré 圖並排 — 年輕 / 年長 / 心律不整
# ---------------------------------------------------------------
def poincare_panels() -> None:
    print("=" * 60)
    print("第 3 部分：三張 Poincaré 圖並排")
    print("=" * 60)

    datasets = [
        ("f1y01（年輕人）", rr_from_fantasia("f1y01")),
        ("f1o01（年長者）", rr_from_fantasia("f1o01")),
        ("MIT-BIH 119（心律不整）", rr_from_mitdb("119")),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.6))
    for ax, (title, rr) in zip(axes, datasets):
        sd1, sd2 = sd1_sd2_by_hand(rr)
        print(f"  {title}: {len(rr)} 個 RR 間期, SD1 = {sd1:.1f} ms, SD2 = {sd2:.1f} ms")
        ax.scatter(rr[:-1], rr[1:], s=6, alpha=0.35, edgecolors="none")
        lim_lo = min(rr.min(), 300) * 0.95
        lim_hi = rr.max() * 1.05
        ax.plot([lim_lo, lim_hi], [lim_lo, lim_hi], "--", color="gray", linewidth=1)
        ax.set_xlim(lim_lo, lim_hi)
        ax.set_ylim(lim_lo, lim_hi)
        ax.set_aspect("equal")
        ax.set_title(f"{title}\nSD1 = {sd1:.1f} ms, SD2 = {sd2:.1f} ms")
        ax.set_xlabel("這一拍 RR (ms)")
    axes[0].set_ylabel("下一拍 RR (ms)")
    fig.suptitle("Poincaré 圖：這一拍 vs 下一拍（虛線 = 兩拍相同的對角線）", y=1.02)
    fig.tight_layout()
    out = FIGS / "ex01_poincare.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  已存圖：{out.relative_to(HERE.parent)}")
    print("  → 年輕人：沿對角線拉長的彗星狀；年長者：縮成一小團；")
    print("  → 119：早期收縮（PVC）讓點炸開成扇形，一眼就看出異常。")


if __name__ == "__main__":
    blindspot_experiment()
    compare_with_neurokit()
    poincare_panels()
