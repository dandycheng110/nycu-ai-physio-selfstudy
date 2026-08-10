"""
ex04_hrv_time.py — 時域 HRV：手作 SDNN / RMSSD / pNN50，再跟 neurokit2 對答案

對應講義：week3/handout.md 第 6 節（HRV——心跳的「不整齊」才健康）

做什麼：
1. 對 Fantasia f1y01（年輕）與 f1o01（年長）各 15 分鐘 ECG 找 R 波
2. R 波位置 → RR interval 序列（毫秒）
3. 手作三個指標（各只要 1–3 行 numpy）：
   SDNN  = RR 序列的標準差（整體波動）
   RMSSD = 相鄰 RR 差的均方根（逐拍急促變化）
   pNN50 = 相鄰 RR 差超過 50 ms 的比例（%）
4. 用 nk.hrv_time() 算同一份 R 波清單，兩邊數字都印出來對照
5. 年輕 vs 年長 對照表 + RR 隨時間圖（tachogram）

預期產出：figures/ex04_tachogram.png
"""

from pathlib import Path

import numpy as np
import neurokit2 as nk
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG_DIR = HERE / "figures"
FIG_DIR.mkdir(exist_ok=True)


def hrv_time_diy(rr_ms):
    """手作三個時域指標。rr_ms：RR interval 序列（毫秒）。"""
    sdnn = np.std(rr_ms, ddof=1)                       # 整體波動：標準差
    diff = np.diff(rr_ms)                              # 相鄰兩拍的差
    rmssd = np.sqrt(np.mean(diff ** 2))                # 逐拍急促變化：差的均方根
    pnn50 = np.mean(np.abs(diff) > 50) * 100           # 差超過 50 ms 的比例（%）
    return sdnn, rmssd, pnn50


def analyze(name, npz_path):
    """回傳 (RR 秒序列的時間軸, RR ms, 手作三指標, nk 三指標)。"""
    npz = np.load(npz_path)
    sig, fs = npz["ecg"], int(npz["fs"])

    # 找 R 波：這裡直接用 neurokit2（ex03 已驗證過手作和它相差 <1%），
    # 重點是「同一份 R 波清單」餵給手作公式和 nk.hrv_time()，才算公平對答案
    _, info = nk.ecg_peaks(sig, sampling_rate=fs)
    peaks = info["ECG_R_Peaks"]

    rr_ms = np.diff(peaks) / fs * 1000                 # R 波位置差 → RR（毫秒）
    t_beat = peaks[1:] / fs                            # 每個 RR 對應的時間點（秒）

    sdnn, rmssd, pnn50 = hrv_time_diy(rr_ms)

    hrv = nk.hrv_time(peaks, sampling_rate=fs)
    nk_sdnn = float(hrv["HRV_SDNN"].iloc[0])
    nk_rmssd = float(hrv["HRV_RMSSD"].iloc[0])
    nk_pnn50 = float(hrv["HRV_pNN50"].iloc[0])

    mean_hr = 60000 / np.mean(rr_ms)
    print(f"--- {name}（{len(peaks)} 次心跳，平均心率 {mean_hr:.1f} bpm） ---")
    print(f"  {'指標':<8}{'手作':>10}{'neurokit2':>12}")
    for label, mine, theirs in [("SDNN", sdnn, nk_sdnn),
                                ("RMSSD", rmssd, nk_rmssd),
                                ("pNN50", pnn50, nk_pnn50)]:
        unit = "%" if label == "pNN50" else "ms"
        err = abs(mine - theirs) / theirs * 100 if theirs != 0 else 0.0
        print(f"  {label:<8}{mine:>9.2f} {unit:<2}{theirs:>9.2f} {unit:<2}（差 {err:.2f} %）")
    return t_beat, rr_ms, (sdnn, rmssd, pnn50)


print("=== 時域 HRV：手作 vs neurokit2 ===\n")
ty, rr_y, m_young = analyze("f1y01 年輕受試者", ROOT / "data" / "fantasia" / "f1y01.npz")
print()
to, rr_o, m_old = analyze("f1o01 年長受試者", ROOT / "data" / "fantasia" / "f1o01.npz")

# ---------- 年輕 vs 年長 對照表 ----------
print("\n=== 年輕 vs 年長（手作值） ===")
print(f"  {'指標':<8}{'f1y01 年輕':>12}{'f1o01 年長':>12}")
labels = ["SDNN (ms)", "RMSSD (ms)", "pNN50 (%)"]
for label, y, o in zip(labels, m_young, m_old):
    print(f"  {label:<11}{y:>10.2f}{o:>12.2f}")
print("  （通常年紀越大，三個指標越低——心跳越接近節拍器，調節彈性越小）")

# 誠實註記：f1o01 開頭有幾個異常的 RR（tachogram 上的大尖刺，
# 可能是異位搏動或偵測誤判）。RMSSD 對這種離群值特別敏感（平方會放大），
# 所以它的 RMSSD 被灌水了；pNN50 反而如實反映「絕大多數心跳像節拍器」。
# 正式的 HRV 流程會先清異常拍——這是作業三要你抽查 R 波的原因之一。
for name, rr in [("f1y01", rr_y), ("f1o01", rr_o)]:
    n_out = int(np.sum((rr < 400) | (rr > 1500)))
    print(f"  {name} 中疑似異常的 RR（<400 或 >1500 ms）：{n_out} 個")

# ---------- Tachogram：RR 隨時間 ----------
fig, axes = plt.subplots(2, 1, figsize=(12, 6), constrained_layout=True, sharey=True)

axes[0].plot(ty, rr_y, lw=0.7, color="tab:green")
axes[0].set_title(f"f1y01 年輕受試者的 RR 序列（SDNN {m_young[0]:.1f} ms — 上下起伏大）")
axes[0].set_ylabel("RR interval (ms)")

axes[1].plot(to, rr_o, lw=0.7, color="tab:purple")
axes[1].set_title(f"f1o01 年長受試者的 RR 序列（SDNN {m_old[0]:.1f} ms — 明顯平坦）")
axes[1].set_ylabel("RR interval (ms)")
axes[1].set_xlabel("時間 (秒)")

out = FIG_DIR / "ex04_tachogram.png"
fig.savefig(out, dpi=150)
print(f"\nTachogram 已存：{out.relative_to(ROOT)}")
