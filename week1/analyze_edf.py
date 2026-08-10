"""作業一：我的第一份腦波分析報告——一鍵分析 ST7021J0 的整晚睡眠。

對應：assignments/hw1.md
資料：Sleep-EDF Expanded 的 sleep-telemetry 受試者 ST7021J0
     （教材練習用的是 SC4001E0，作業指定分析「另一位」受試者）

做什麼（一鍵完成）：
1. 資料不在就自動下載（PSG 約 25 MB + Hypnogram 標記檔）
2. 印出基本資訊：頻道、取樣率、總時長
3. 圖 1：同一段 30 秒 EEG 的「原始 vs 帶通濾波 0.5–30 Hz」上下對照
4. 從睡眠分期標記自動挑「清醒」與「深睡」各 5 分鐘，
   算四個頻帶（delta/theta/alpha/beta）的功率表 + 圖 2 長條圖對照
5. 自動輸出 hw1_report/report.md（含兩張圖與資料觀察）

執行：
    cd week1 && python analyze_edf.py
"""

import sys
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
ROOT = HERE.parent
DATA_DIR = ROOT / "data" / "sleep-edf"
REPORT_DIR = HERE / "hw1_report"

BASE_URL = "https://physionet.org/files/sleep-edfx/1.0.0/sleep-telemetry"
PSG_NAME = "ST7021J0-PSG.edf"        # 實測 25,093,536 bytes
HYP_NAME = "ST7021JM-Hypnogram.edf"  # 實測 3,942 bytes

SEG_SEC = 300  # 頻帶比較每段取 5 分鐘
BANDS = {
    "delta（深睡慢波）": (0.5, 4),
    "theta（淺睡）": (4, 8),
    "alpha（放鬆閉眼）": (8, 13),
    "beta（清醒專注）": (13, 30),
}


def ensure_data() -> tuple[Path, Path]:
    """資料不在就從 PhysioNet 下載（先寫 .part 再改名，中斷不留壞檔）。"""
    import requests

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in (PSG_NAME, HYP_NAME):
        dest = DATA_DIR / name
        paths.append(dest)
        if dest.exists():
            continue
        print(f"下載 {name} …")
        tmp = dest.with_suffix(dest.suffix + ".part")
        with requests.get(f"{BASE_URL}/{name}?download", stream=True, timeout=60) as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length", 0))
            done = 0
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(chunk_size=1024 * 256):
                    f.write(chunk)
                    done += len(chunk)
                    if total:
                        print(f"\r  {done * 100 // total}%", end="", flush=True)
        tmp.rename(dest)
        print(f"\r  完成（{dest.stat().st_size / 1024 / 1024:.1f} MB）")
    return paths[0], paths[1]


def pick_segments(annotations):
    """自動挑「清醒」與「深睡」段落。

    清醒：第一段長度足夠的 W 的最後 5 分鐘（入睡前）
    深睡：優先找第 4 期，沒有就退而求其次第 3 期、再不行第 2 期
        （作業的 fallback 規則——不是每個人整晚都有第 4 期）
    """
    wake_t0 = None
    for onset, dur, desc in zip(annotations.onset, annotations.duration,
                                annotations.description):
        if desc == "Sleep stage W" and dur >= SEG_SEC:
            wake_t0 = onset + dur - SEG_SEC
            break

    deep_t0, deep_label = None, None
    for stage in ("4", "3", "2"):
        longest = 0.0
        for onset, dur, desc in zip(annotations.onset, annotations.duration,
                                    annotations.description):
            if desc == f"Sleep stage {stage}" and dur > longest and dur >= SEG_SEC:
                longest = dur
                deep_t0 = onset + dur / 2 - SEG_SEC / 2
        if deep_t0 is not None:
            deep_label = f"第 {stage} 期"
            break
    return wake_t0, deep_t0, deep_label


def band_power(f, psd, lo, hi):
    mask = (f >= lo) & (f < hi)
    return np.trapezoid(psd[mask], f[mask])


def main():
    psg_path, hyp_path = ensure_data()

    # --- 1. 基本資訊 -------------------------------------------------------
    raw = mne.io.read_raw_edf(psg_path, verbose="ERROR")
    fs = raw.info["sfreq"]
    dur_s = raw.n_times / fs
    print("=== 基本資訊 ===")
    print(f"受試者記錄：{PSG_NAME}")
    print(f"頻道（{len(raw.ch_names)} 個）：{', '.join(raw.ch_names)}")
    print(f"取樣率：{fs:.0f} Hz")
    print(f"總時長：{dur_s:.0f} 秒 = {dur_s / 3600:.0f} 小時 {dur_s % 3600 / 60:.0f} 分")

    annotations = mne.read_annotations(hyp_path)
    raw.set_annotations(annotations, emit_warning=False)
    stages = sorted({str(d) for d in annotations.description})
    print(f"睡眠分期標記：{len(annotations)} 段，出現過的分期：{stages}")

    # --- 2. 圖 1：原始 vs 濾波（30 秒） ------------------------------------
    wake_t0, deep_t0, deep_label = pick_segments(annotations)
    if wake_t0 is None or deep_t0 is None:
        sys.exit("找不到合適的清醒／深睡段落，請檢查 Hypnogram。")
    print(f"\n清醒段（W）：第 {wake_t0:.0f} 秒起 5 分鐘（入睡前）")
    print(f"深睡段（{deep_label}）：第 {deep_t0:.0f} 秒起 5 分鐘")

    t0 = deep_t0  # 用深睡段開頭 30 秒示範濾波（慢波明顯、畫面好看）
    a, b = int(t0 * fs), int((t0 + 30) * fs)
    seg_raw = raw.get_data(picks="EEG Fpz-Cz", start=a, stop=b)[0] * 1e6
    raw_filt = raw.copy().load_data(verbose="ERROR").filter(
        0.5, 30, picks="eeg", verbose="ERROR")
    seg_filt = raw_filt.get_data(picks="EEG Fpz-Cz", start=a, stop=b)[0] * 1e6
    t = np.arange(len(seg_raw)) / fs

    fig, axes = plt.subplots(2, 1, figsize=(10, 5), sharex=True, sharey=True)
    axes[0].plot(t, seg_raw, linewidth=0.7, color="#555555")
    axes[0].set_title(f"原始訊號（深睡{deep_label}，第 {t0:.0f} 秒起 30 秒）")
    axes[1].plot(t, seg_filt, linewidth=0.7, color="#1f77b4")
    axes[1].set_title("帶通濾波 0.5–30 Hz 之後")
    for ax in axes:
        ax.set_ylabel("EEG Fpz-Cz（µV）")
        ax.grid(alpha=0.3)
    axes[1].set_xlabel("時間（秒）")
    fig.tight_layout()
    REPORT_DIR.mkdir(exist_ok=True)
    fig.savefig(REPORT_DIR / "fig1_filter_compare.png", dpi=150)
    print(f"已存圖：hw1_report/fig1_filter_compare.png")

    # --- 3. 四頻帶功率：清醒 vs 深睡 ---------------------------------------
    def get_segment(t_start):
        i, j = int(t_start * fs), int((t_start + SEG_SEC) * fs)
        return raw_filt.get_data(picks="EEG Fpz-Cz", start=i, stop=j)[0] * 1e6

    nperseg = int(4 * fs)
    f_w, psd_w = welch(get_segment(wake_t0), fs=fs, nperseg=nperseg)
    f_d, psd_d = welch(get_segment(deep_t0), fs=fs, nperseg=nperseg)

    print(f"\n{'頻帶':<16}{'範圍':>10}{'清醒 W':>12}{'深睡':>10}{'深睡/清醒':>10}")
    print("-" * 62)
    rows = []
    for name, (lo, hi) in BANDS.items():
        p_w = band_power(f_w, psd_w, lo, hi)
        p_d = band_power(f_d, psd_d, lo, hi)
        rows.append((name, lo, hi, p_w, p_d))
        print(f"{name:<16}{lo:>4}–{hi:<4} Hz{p_w:>10.1f}{p_d:>10.1f}{p_d / p_w:>9.1f}x")
    print("（功率單位：µV²）")

    labels = [r[0].split("（")[0] for r in rows]
    x = np.arange(len(rows))
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(x - 0.2, [r[3] for r in rows], width=0.4, label="清醒 W", color="#ff7f0e")
    ax.bar(x + 0.2, [r[4] for r in rows], width=0.4, label=f"深睡{deep_label}", color="#1f77b4")
    ax.set_yscale("log")
    ax.set_xticks(x, labels)
    ax.set_ylabel("頻帶功率（µV²，對數刻度）")
    ax.set_title(f"四頻帶功率：清醒 vs 深睡（{PSG_NAME}，各取 5 分鐘）")
    ax.legend()
    ax.grid(alpha=0.3, axis="y", which="both")
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "fig2_bands.png", dpi=150)
    print(f"已存圖：hw1_report/fig2_bands.png")

    # --- 4. 自動輸出 report.md ---------------------------------------------
    delta_ratio = rows[0][4] / rows[0][3]
    beta_ratio = rows[3][4] / rows[3][3]
    alpha_wake = rows[2][3]
    alpha_ratio = rows[2][4] / rows[2][3]
    table = "\n".join(
        f"| {name} | {lo}–{hi} Hz | {p_w:.1f} | {p_d:.1f} | {p_d / p_w:.1f}x |"
        for name, lo, hi, p_w, p_d in rows
    )
    report = f"""# 作業一：ST7021J0 整晚睡眠腦波分析報告

> 由 `analyze_edf.py` 一鍵產出。資料：Sleep-EDF Expanded（PhysioNet 公開資料）。
> 教學用途，非醫療診斷。

## 基本資訊

- 記錄：{PSG_NAME}（sleep-telemetry，整晚記錄）
- 頻道（{len(raw.ch_names)} 個）：{', '.join(raw.ch_names)}
- 取樣率：{fs:.0f} Hz；總時長：{dur_s / 3600:.0f} 小時 {dur_s % 3600 / 60:.0f} 分
- 睡眠分期標記：{len(annotations)} 段；出現過的分期：{', '.join(stages)}

## 圖 1：濾波前後（深睡{deep_label}，30 秒）

![原始 vs 濾波](fig1_filter_compare.png)

## 四頻帶功率：清醒 vs 深睡（各 5 分鐘）

| 頻帶 | 範圍 | 清醒 W（µV²） | 深睡（µV²） | 深睡/清醒 |
|---|---|---|---|---|
{table}

![頻帶對照](fig2_bands.png)

## 觀察

1. 深睡段的 delta 功率是清醒的 {delta_ratio:.1f} 倍，「慢波睡眠」名符其實——
   進入深睡後腦波變慢、變大幅。
2. beta（清醒專注波）是四個頻帶中唯一在深睡下降的（×{beta_ratio:.1f}）——
   方向與講義 3 的頻帶表一致，但降幅不大，可見單一 5 分鐘段落的比較有其極限。
3. 意外的發現：alpha 在深睡反而比清醒高（×{alpha_ratio:.1f}）。原因很可能出在
   「清醒段」的選法——本記錄開頭的清醒是睜眼狀態（alpha 要閉眼放鬆才明顯，
   實測清醒段 alpha 只有 {alpha_wake:.1f} µV²，本來就被抑制），而深睡的大慢波
   會把能量外溢到鄰近頻帶。這是「選段方式會影響結論」的活教材。
4. 這位受試者（ST7021J0）整晚出現過的分期：{', '.join(s.replace('Sleep stage ', '') for s in stages)}；
   深睡段用{deep_label}（作業 fallback 規則：第 4 期 → 第 3 期 → 第 2 期）。
   濾波前後圖（圖 1）差異不大，因為這批資料錄製時硬體已先濾波——與教材練習 03
   在 SC4001E0 上看到的現象相同。
"""
    (REPORT_DIR / "report.md").write_text(report, encoding="utf-8")
    print(f"\n已輸出報告：hw1_report/report.md")


if __name__ == "__main__":
    main()
