"""
ex03_rpeaks.py — 手作簡化版 Pan-Tompkins 找 R 波，然後三方對答案

對應講義：week3/handout.md 第 5 節（R-peak 偵測）

做什麼：
1. 手作簡化 Pan-Tompkins：帶通 → 微分 → 平方 → 移動平均 → find_peaks
2. 三方對答案（都用 MIT-BIH 100 全長 30 分鐘）：
   a. 自己手作的偵測
   b. neurokit2 的 nk.ecg_peaks()
   c. MIT-BIH 官方 .atr 註記（心臟科醫師人工標過的標準答案）
   三個數量應該差 < 1%
3. 畫 30 秒的 ECG 疊上紅點檢查有沒有漏抓/多抓

預期產出：figures/ex03_rpeaks.png
"""

from pathlib import Path

import numpy as np
import wfdb
import neurokit2 as nk
from scipy.signal import butter, filtfilt, find_peaks
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG_DIR = HERE / "figures"
FIG_DIR.mkdir(exist_ok=True)


def detect_rpeaks_diy(sig, fs):
    """簡化版 Pan-Tompkins：回傳 R 波的樣本位置（index 陣列）。

    四個步驟就是講義說的：
    帶通（只留 QRS 的頻段）→ 微分（找變化最快）→ 平方（放大差距）
    → 移動平均（抹掉毛邊）→ find_peaks（找峰）
    """
    # 1. 帶通 5–15 Hz：比清訊號用的 0.5–40 窄很多，
    #    因為這裡的目的不是「保留漂亮波形」，而是「只留 QRS 尖刺最突出的頻段」
    b, a = butter(3, [5 / (fs / 2), 15 / (fs / 2)], btype="band")
    filtered = filtfilt(b, a, sig)

    # 2. 微分：R 波上衝下衝是全訊號變化最快的地方，微分後它最大
    diff = np.diff(filtered)

    # 3. 平方：全部變正數，而且大的更大、小的更小，差距被拉開
    squared = diff ** 2

    # 4. 移動平均（視窗約 150 ms，QRS 的典型寬度）：把尖尖的能量抹成一座座小山
    win = int(0.15 * fs)
    mwa = np.convolve(squared, np.ones(win) / win, mode="same")

    # 5. 找峰：門檻用「能量的中位數 × 倍率」——中位數不怕少數超大峰把平均拉高；
    #    distance 限制兩峰至少隔 0.25 秒（心跳極限約 240 bpm，不可能更密）
    threshold = np.median(mwa) * 4
    peaks, _ = find_peaks(mwa, height=threshold, distance=int(0.25 * fs))

    # 6. 校正位置：mwa 的峰是「能量小山」的頂，不一定正好是 R 波尖端，
    #    在每個峰附近 ±100 ms 的原始訊號裡找最大值，把點釘回 R 波上
    r = int(0.10 * fs)
    refined = []
    for p in peaks:
        lo, hi = max(0, p - r), min(len(sig), p + r)
        refined.append(lo + np.argmax(sig[lo:hi]))
    return np.array(sorted(set(refined)))


# ---------- 讀資料 ----------
rec_path = str(ROOT / "data" / "mitdb" / "100")
record = wfdb.rdrecord(rec_path)
fs = record.fs
sig = record.p_signal[:, 0]  # MLII

# ---------- a. 手作偵測 ----------
peaks_diy = detect_rpeaks_diy(sig, fs)

# ---------- b. neurokit2 ----------
_, info = nk.ecg_peaks(sig, sampling_rate=fs)
peaks_nk = info["ECG_R_Peaks"]

# ---------- c. 官方 .atr 註記 ----------
# 注意：.atr 裡不是每個記號都是心跳！還有節律變化 '+'、雜訊段 '~' 等非心跳符號，
# 要先過濾成「節拍類」符號才能拿來比數量
ann = wfdb.rdann(rec_path, "atr")
BEAT_SYMBOLS = set("NLRBAaJSVrFejnE/fQ?")  # wfdb 定義的節拍類符號
is_beat = np.isin(ann.symbol, list(BEAT_SYMBOLS))
peaks_atr = ann.sample[is_beat]
dropped = len(ann.sample) - len(peaks_atr)

# ---------- 對答案 ----------
n_diy, n_nk, n_atr = len(peaks_diy), len(peaks_nk), len(peaks_atr)
print("=== MIT-BIH 100（30 分鐘）R 波數量三方對照 ===")
print(f"  a. 手作簡化 Pan-Tompkins：{n_diy} 個")
print(f"  b. neurokit2 ecg_peaks()：{n_nk} 個")
print(f"  c. 官方 .atr 人工註記　 ：{n_atr} 個（原始 {len(ann.sample)} 筆，"
      f"濾掉 {dropped} 筆非心跳符號）")
print(f"  手作 vs 官方 誤差：{abs(n_diy - n_atr) / n_atr * 100:.2f} %")
print(f"  nk 　 vs 官方 誤差：{abs(n_nk - n_atr) / n_atr * 100:.2f} %")
if abs(n_diy - n_atr) / n_atr < 0.01:
    print("  通過：手作偵測與人工標準答案相差不到 1%。")
else:
    print("  注意：誤差超過 1%，回頭檢查門檻或 distance 設定。")

# ---------- 畫 30 秒檢查圖 ----------
t0, sec = 60, 30           # 取第 60 秒起的 30 秒
lo, hi = t0 * fs, (t0 + sec) * fs
mask = (peaks_diy >= lo) & (peaks_diy < hi)
p_seg = peaks_diy[mask]
t = np.arange(lo, hi) / fs

fig, ax = plt.subplots(figsize=(14, 4), constrained_layout=True)
ax.plot(t, sig[lo:hi], lw=0.8, color="tab:blue", label="ECG（MLII）")
ax.plot(p_seg / fs, sig[p_seg], "o", color="red", ms=5,
        label=f"手作偵測到的 R 波（此段 {len(p_seg)} 個）")
ax.set_title(f"MIT-BIH 100 第 {t0}–{t0 + sec} 秒：手作 Pan-Tompkins 偵測結果")
ax.set_xlabel("時間 (秒)")
ax.set_ylabel("電壓 (mV)")
ax.legend(loc="upper right")

out = FIG_DIR / "ex03_rpeaks.png"
fig.savefig(out, dpi=150)
print(f"檢查圖已存：{out.relative_to(ROOT)}")
