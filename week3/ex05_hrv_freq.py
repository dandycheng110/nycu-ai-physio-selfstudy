"""
ex05_hrv_freq.py — 頻域 HRV：把心跳的波動拆成低音（LF）與高音（HF）聲部

對應講義：week3/handout.md 第 7 節（頻域分析）

做什麼：
1. RR 序列是「不等距」的（每跳一下才有一筆），要先插值重取樣成等距的 4 Hz
2. scipy welch 算功率頻譜密度（PSD）
3. 對頻帶積分：LF（0.04–0.15 Hz）、HF（0.15–0.4 Hz），算 LF/HF 比
4. 用 nk.hrv_frequency() 對答案（兩邊數字都印）
5. 畫 PSD 曲線，LF、HF 區塊上色（年輕 vs 年長對照）

預期產出：figures/ex05_psd.png
"""

from pathlib import Path

import numpy as np
import neurokit2 as nk
from scipy.interpolate import interp1d
from scipy.signal import welch
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG_DIR = HERE / "figures"
FIG_DIR.mkdir(exist_ok=True)

FS_INTERP = 4                 # 插值重取樣的頻率（Hz），HRV 慣例值（Kubios 同款）
LF_BAND = (0.04, 0.15)        # 低頻帶：交感 + 副交感的混合訊號
HF_BAND = (0.15, 0.40)        # 高頻帶：主要是副交感（跟呼吸同步）


def hrv_freq_diy(peaks, fs):
    """手作頻域 HRV：插值 → welch → 頻帶積分。回傳 (LF, HF, 頻率軸, PSD)。"""
    rr_ms = np.diff(peaks) / fs * 1000
    t_rr = peaks[1:] / fs

    # --- 步驟 1：插值重取樣成等距 4 Hz ---
    # RR 序列每「跳一下」才有一筆，時間間距不固定；
    # 但 welch（FFT 家族）要求等距取樣，所以先鋪一條等距時間軸再內插
    x_new = np.arange(t_rr[0], t_rr[-1] + 1 / FS_INTERP, 1 / FS_INTERP)
    rr_interp = interp1d(t_rr, rr_ms, kind="quadratic",
                         fill_value="extrapolate")(x_new)

    # --- 步驟 2：welch 算 PSD ---
    # 視窗取整段的一半、重疊 50%（跟 neurokit2 內部同款設定，方便對答案）
    nperseg = len(rr_interp) // 2
    freq, psd = welch(rr_interp, fs=FS_INTERP, nperseg=nperseg,
                      nfft=2 * nperseg, window="hann", detrend="constant",
                      scaling="density")

    # --- 步驟 3：頻帶積分（曲線下面積 = 該頻帶的功率，單位 ms²） ---
    def band_power(lo, hi):
        m = (freq >= lo) & (freq < hi)
        return np.trapezoid(psd[m], freq[m])

    return band_power(*LF_BAND), band_power(*HF_BAND), freq, psd


def analyze(name, npz_path):
    npz = np.load(npz_path)
    sig, fs = npz["ecg"], int(npz["fs"])
    _, info = nk.ecg_peaks(sig, sampling_rate=fs)
    peaks = info["ECG_R_Peaks"]

    lf, hf, freq, psd = hrv_freq_diy(peaks, fs)

    # nk 對答案：interpolation_rate=4 跟我們一致；normalize=False 才會回傳
    # 真正的絕對功率（ms²），預設 True 會把 PSD 除以最大值、數字就對不上了
    h = nk.hrv_frequency(peaks, sampling_rate=fs,
                         interpolation_rate=FS_INTERP, normalize=False)
    nk_lf = float(h["HRV_LF"].iloc[0])
    nk_hf = float(h["HRV_HF"].iloc[0])
    nk_ratio = float(h["HRV_LFHF"].iloc[0])

    print(f"--- {name} ---")
    print(f"  {'指標':<12}{'手作':>12}{'neurokit2':>12}")
    for label, mine, theirs, unit in [("LF 功率", lf, nk_lf, "ms²"),
                                      ("HF 功率", hf, nk_hf, "ms²"),
                                      ("LF/HF 比", lf / hf, nk_ratio, "")]:
        err = abs(mine - theirs) / theirs * 100
        print(f"  {label:<12}{mine:>10.2f} {unit:<4}{theirs:>8.2f} {unit:<4}（差 {err:.2f} %）")
    return lf, hf, freq, psd


print("=== 頻域 HRV：手作 vs neurokit2 ===\n")
results = {}
for name, fname in [("f1y01 年輕受試者", "f1y01.npz"),
                    ("f1o01 年長受試者", "f1o01.npz")]:
    results[name] = analyze(name, ROOT / "data" / "fantasia" / fname)
    print()

# ---------- 畫 PSD、LF/HF 上色 ----------
fig, axes = plt.subplots(1, 2, figsize=(13, 5), constrained_layout=True, sharey=True)

for ax, (name, (lf, hf, freq, psd)) in zip(axes, results.items()):
    m = freq <= 0.5
    ax.plot(freq[m], psd[m], color="black", lw=1.2)
    lf_m = (freq >= LF_BAND[0]) & (freq < LF_BAND[1])
    hf_m = (freq >= HF_BAND[0]) & (freq < HF_BAND[1])
    ax.fill_between(freq[lf_m], psd[lf_m], color="tab:orange", alpha=0.5,
                    label=f"LF {LF_BAND[0]}–{LF_BAND[1]} Hz = {lf:.0f} ms²")
    ax.fill_between(freq[hf_m], psd[hf_m], color="tab:cyan", alpha=0.5,
                    label=f"HF {HF_BAND[0]}–{HF_BAND[1]} Hz = {hf:.0f} ms²")
    ax.set_title(f"{name}（LF/HF = {lf / hf:.2f}）")
    ax.set_xlabel("頻率 (Hz)")
    ax.legend()
axes[0].set_ylabel("功率頻譜密度 (ms²/Hz)")

out = FIG_DIR / "ex05_psd.png"
fig.savefig(out, dpi=150)
print(f"PSD 圖已存：{out.relative_to(ROOT)}")
