"""
ex01_load_ecg.py — 讀進兩種格式的 ECG，先看看長什麼樣子

對應講義：week3/handout.md 第 1、2 節（ECG 是什麼、取樣率）

做什麼：
1. 用 wfdb 讀本地的 MIT-BIH 100 號記錄（360 Hz，醫院等級的標準測試資料）
2. 用 numpy 讀 Fantasia f1y01.npz（250 Hz，年輕受試者躺著看電影時錄的）
3. 印出兩份資料的取樣率、長度、時間長度
4. 把兩段訊號的前 10 秒畫成上下對照圖

預期產出：figures/ex01_raw.png
"""

from pathlib import Path

import numpy as np
import wfdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False

# 路徑一律從這支程式自己的位置推導，搬去哪台電腦都能跑
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG_DIR = HERE / "figures"
FIG_DIR.mkdir(exist_ok=True)

# ---------- 1. MIT-BIH 100 號記錄（wfdb 格式：.dat + .hea 成對出現） ----------
# wfdb.rdrecord 吃「不含副檔名」的路徑，它會自己找 .hea 和 .dat
record = wfdb.rdrecord(str(ROOT / "data" / "mitdb" / "100"))
mitdb_fs = record.fs                       # 取樣率（每秒幾張快照）
mitdb_sig = record.p_signal[:, 0]          # 第 0 個頻道是 MLII 導程，單位 mV
mitdb_len = len(mitdb_sig)

print("=== MIT-BIH 100 號記錄 ===")
print(f"  取樣率：{mitdb_fs} Hz（每秒 {mitdb_fs} 個點）")
print(f"  頻道：{record.sig_name}（我們用第一個 {record.sig_name[0]}）")
print(f"  長度：{mitdb_len:,} 點 = {mitdb_len / mitdb_fs / 60:.1f} 分鐘")

# ---------- 2. Fantasia f1y01（npz 格式：numpy 打包檔） ----------
npz = np.load(ROOT / "data" / "fantasia" / "f1y01.npz")
fan_fs = int(npz["fs"])
fan_sig = npz["ecg"]
fan_len = len(fan_sig)

print("=== Fantasia f1y01（年輕受試者） ===")
print(f"  取樣率：{fan_fs} Hz")
print(f"  長度：{fan_len:,} 點 = {fan_len / fan_fs / 60:.1f} 分鐘")

# ---------- 3. 前 10 秒對照圖 ----------
sec = 10
fig, axes = plt.subplots(2, 1, figsize=(12, 6), constrained_layout=True)

n1 = sec * mitdb_fs
t1 = np.arange(n1) / mitdb_fs
axes[0].plot(t1, mitdb_sig[:n1], lw=0.8, color="tab:blue")
axes[0].set_title(f"MIT-BIH 100（{mitdb_fs} Hz）前 {sec} 秒")
axes[0].set_ylabel("電壓 (mV)")

n2 = sec * fan_fs
t2 = np.arange(n2) / fan_fs
axes[1].plot(t2, fan_sig[:n2], lw=0.8, color="tab:green")
axes[1].set_title(f"Fantasia f1y01（{fan_fs} Hz）前 {sec} 秒")
axes[1].set_ylabel("電壓 (mV)")
axes[1].set_xlabel("時間 (秒)")

out = FIG_DIR / "ex01_raw.png"
fig.savefig(out, dpi=150)
print(f"對照圖已存：{out.relative_to(ROOT)}")
print("觀察：兩段都能看到一根一根往上戳的尖刺，那就是 R 波（每次心跳的打卡紀錄）。")
