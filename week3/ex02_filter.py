"""
ex02_filter.py — 濾波：把訊號放進「篩子」，留下心跳、篩掉雜訊

對應講義：week3/handout.md 第 3、4 節（雜訊三兄弟、濾波＝訊號的篩子）

做什麼：
1. 讀 MIT-BIH 100 號記錄，挑一段基線飄移明顯的片段
2. 先示範「只做高通 0.5 Hz」：看基線飄移（呼吸造成的浪）被抹平
3. 再做完整的帶通 0.5–40 Hz：連高頻毛刺一起修掉
4. 前後疊圖對照

預期產出：figures/ex02_filter.png
"""

from pathlib import Path

import numpy as np
import wfdb
from scipy.signal import butter, filtfilt
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG_DIR = HERE / "figures"
FIG_DIR.mkdir(exist_ok=True)

# ---------- 讀資料 ----------
record = wfdb.rdrecord(str(ROOT / "data" / "mitdb" / "100"))
fs = record.fs
sig = record.p_signal[:, 0]  # MLII 導程，單位 mV

# ---------- 自動找一段基線飄移最明顯的 20 秒 ----------
# 作法：用超低頻（< 0.5 Hz）的低通抓出「基線」本身，
# 看哪一段基線上下起伏（峰對峰）最大，就挑那段來示範
b_lo, a_lo = butter(2, 0.5 / (fs / 2), btype="low")
baseline = filtfilt(b_lo, a_lo, sig)
win = 20 * fs
step = 5 * fs
best_start, best_pp = 0, 0.0
for s in range(0, len(sig) - win, step):
    pp = np.ptp(baseline[s : s + win])
    if pp > best_pp:
        best_pp, best_start = pp, s
seg = sig[best_start : best_start + win]
t = (np.arange(win)) / fs
print(f"挑到的示範片段：第 {best_start / fs:.0f} 秒起 20 秒，"
      f"基線峰對峰起伏 {best_pp:.2f} mV（飄移很明顯）")

# ---------- 濾波器 ----------
# 高通 0.5 Hz：只擋掉比呼吸還慢的成分（基線飄移），心跳波形全保留
b_hp, a_hp = butter(4, 0.5 / (fs / 2), btype="high")
seg_hp = filtfilt(b_hp, a_hp, seg)   # filtfilt = 正著濾一次、倒著再濾一次，波形不位移

# 帶通 0.5–40 Hz：下限擋基線飄移，上限擋市電與肌電毛刺
b_bp, a_bp = butter(4, [0.5 / (fs / 2), 40 / (fs / 2)], btype="band")
seg_bp = filtfilt(b_bp, a_bp, seg)

print(f"原始片段的標準差：{seg.std():.3f} mV")
print(f"帶通後的標準差：{seg_bp.std():.3f} mV（基線的慢波動被拿掉，數值變小是正常的）")

# ---------- 疊圖 ----------
fig, axes = plt.subplots(2, 1, figsize=(12, 7), constrained_layout=True, sharex=True)

axes[0].plot(t, seg, lw=0.8, color="gray", label="原始訊號")
axes[0].plot(t, seg_hp, lw=0.8, color="tab:orange", label="只做高通 0.5 Hz")
axes[0].set_title("步驟一：高通 0.5 Hz — 基線飄移（呼吸的浪）被抹平，訊號回到水平線上")
axes[0].set_ylabel("電壓 (mV)")
axes[0].legend(loc="upper right")

axes[1].plot(t, seg, lw=0.8, color="gray", label="原始訊號")
axes[1].plot(t, seg_bp, lw=0.8, color="tab:red", label="帶通 0.5–40 Hz")
axes[1].set_title("步驟二：帶通 0.5–40 Hz — 飄移和高頻毛刺一起處理，R 波完整保留")
axes[1].set_ylabel("電壓 (mV)")
axes[1].set_xlabel("時間 (秒)")
axes[1].legend(loc="upper right")

out = FIG_DIR / "ex02_filter.png"
fig.savefig(out, dpi=150)
print(f"對照圖已存：{out.relative_to(ROOT)}")
