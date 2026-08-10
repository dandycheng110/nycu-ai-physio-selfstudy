"""練習 04：清醒 vs 深睡的腦波頻譜對決——深睡的 delta 波真的比較強嗎？

對應講義：講義 3〈EDF 與睡眠生理訊號〉第 4、5 節（腦波頻帶、睡眠分期）
        講義 4〈實作手冊〉練習 04

做什麼：
1. 讀 Hypnogram 標記檔（睡眠技師標好的睡眠分期），掛到 PSG 訊號上。
2. 從標記自動找出兩段各 5 分鐘：
   - 清醒（W）：入睡前最後 5 分鐘（躺在床上、放鬆但還醒著）
   - 深睡（第 4 期）：整晚最長的一段第 4 期睡眠的正中間 5 分鐘
3. 各算 Welch 功率頻譜密度（PSD, Power Spectral Density）疊在同一張圖，
   並印出四個頻帶（delta/theta/alpha/beta）的功率表。

預期結果：深睡的 delta（0.5–4 Hz）功率明顯高於清醒——慢波睡眠名符其實。

預期產出：figures/ex04_psd_compare.png
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mne
import numpy as np
from scipy.signal import welch

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PSG_FILE = ROOT / "data" / "sleep-edf" / "SC4001E0-PSG.edf"
HYP_FILE = ROOT / "data" / "sleep-edf" / "SC4001EC-Hypnogram.edf"
FIG_DIR = HERE / "figures"

SEG_SEC = 300  # 每段取 5 分鐘

# 四個腦波頻帶（Hz）：詳見講義 3 的白話表
BANDS = {
    "delta（深睡慢波）": (0.5, 4),
    "theta（淺睡）": (4, 8),
    "alpha（放鬆閉眼）": (8, 13),
    "beta（清醒專注）": (13, 30),
}


def pick_segments(annotations):
    """從睡眠分期標記自動挑出「清醒」與「深睡」各一段。

    清醒段：第一段長時間清醒（入睡前）的最後 SEG_SEC 秒
    深睡段：整晚最長的第 4 期睡眠、取正中間 SEG_SEC 秒
    """
    wake_t0 = deep_t0 = None
    longest_s4 = 0.0
    for onset, dur, desc in zip(annotations.onset, annotations.duration,
                                annotations.description):
        if desc == "Sleep stage W" and wake_t0 is None and dur >= SEG_SEC:
            wake_t0 = onset + dur - SEG_SEC          # 入睡前最後 5 分鐘
        if desc == "Sleep stage 4" and dur > longest_s4:
            longest_s4 = dur
            deep_t0 = onset + dur / 2 - SEG_SEC / 2  # 最長第 4 期的正中間
    return wake_t0, deep_t0, longest_s4


def main():
    raw = mne.io.read_raw_edf(PSG_FILE, verbose="ERROR")
    fs = raw.info["sfreq"]

    # 睡眠分期標記存在另一個 EDF 檔（+D 格式），用 read_annotations 讀
    annotations = mne.read_annotations(HYP_FILE)
    raw.set_annotations(annotations, emit_warning=False)
    print(f"標記檔共 {len(annotations)} 段標記，涵蓋"
          f" {annotations.onset[-1] + annotations.duration[-1]:.0f} 秒")

    wake_t0, deep_t0, longest_s4 = pick_segments(annotations)
    print(f"清醒段（W）　：第 {wake_t0:.0f}–{wake_t0 + SEG_SEC:.0f} 秒（入睡前最後 5 分鐘）")
    print(f"深睡段（第 4 期）：第 {deep_t0:.0f}–{deep_t0 + SEG_SEC:.0f} 秒"
          f"（取自整晚最長、共 {longest_s4:.0f} 秒的第 4 期）")
    print()

    def get_segment(t0):
        a, b = int(t0 * fs), int((t0 + SEG_SEC) * fs)
        return raw.get_data(picks="EEG Fpz-Cz", start=a, stop=b)[0] * 1e6  # µV

    wake = get_segment(wake_t0)
    deep = get_segment(deep_t0)

    # Welch PSD：把 5 分鐘切成很多 4 秒小窗、各算頻譜再平均，比一次算整段穩定
    nperseg = int(4 * fs)  # 4 秒窗 → 頻率解析度 0.25 Hz
    f_wake, psd_wake = welch(wake, fs=fs, nperseg=nperseg)
    f_deep, psd_deep = welch(deep, fs=fs, nperseg=nperseg)

    # 頻帶功率表：PSD 曲線在各頻帶下的面積（積分），單位 µV²
    print(f"{'頻帶':<16}{'範圍':>10}{'清醒 W':>12}{'深睡第4期':>12}{'深睡/清醒':>10}")
    print("-" * 64)
    band_powers = {}
    for name, (lo, hi) in BANDS.items():
        mask = (f_wake >= lo) & (f_wake < hi)
        p_w = np.trapezoid(psd_wake[mask], f_wake[mask])
        p_d = np.trapezoid(psd_deep[mask], f_deep[mask])
        band_powers[name] = (p_w, p_d)
        print(f"{name:<16}{lo:>4}–{hi:<4} Hz{p_w:>10.1f}{p_d:>12.1f}{p_d / p_w:>9.1f}x")
    print("（功率單位：µV²）")

    delta_w, delta_d = band_powers["delta（深睡慢波）"]
    print()
    if delta_d > delta_w * 2:
        print(f"驗證通過：深睡 delta 功率（{delta_d:.0f} µV²）明顯高於"
              f"清醒（{delta_w:.0f} µV²），相差 {delta_d / delta_w:.1f} 倍。")
    else:
        print("注意：這兩段的 delta 對比不明顯，建議換一段深睡再試。")

    # 疊圖：y 軸用對數刻度，不然 delta 一枝獨秀、其他頻帶全被壓扁看不見
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.semilogy(f_wake, psd_wake, color="#ff7f0e", linewidth=1.5,
                label=f"清醒 W（第 {wake_t0:.0f} 秒起 5 分鐘）")
    ax.semilogy(f_deep, psd_deep, color="#1f77b4", linewidth=1.5,
                label=f"深睡第 4 期（第 {deep_t0:.0f} 秒起 5 分鐘）")
    ax.axvspan(0.5, 4, alpha=0.12, color="#1f77b4")
    ax.text(2.2, ax.get_ylim()[1] * 0.5, "delta", ha="center", fontsize=11)
    ax.set_xlim(0, 35)
    ax.set_xlabel("頻率（Hz）")
    ax.set_ylabel("功率頻譜密度（µV²/Hz，對數刻度）")
    ax.set_title("清醒 vs 深睡的 EEG Fpz-Cz 功率頻譜（Welch 法）")
    ax.grid(alpha=0.3, which="both")
    ax.legend()
    fig.tight_layout()

    FIG_DIR.mkdir(exist_ok=True)
    out = FIG_DIR / "ex04_psd_compare.png"
    fig.savefig(out, dpi=150)
    print(f"已存圖：{out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
