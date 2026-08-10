"""練習 03：帶通濾波 0.5–30 Hz——把腦波以外的雜訊剪掉。

對應講義：講義 3〈EDF 與睡眠生理訊號〉第 4 節（腦波頻帶）
        講義 4〈實作手冊〉練習 03

做什麼：
    對練習 02 的同一段 60 秒 EEG 做帶通濾波（band-pass filter），
    只保留 0.5–30 Hz，並畫「濾波前 vs 濾波後」上下對照圖。

    - 高通 0.5 Hz：去掉比 0.5 Hz 還慢的緩慢飄移（汗水、電極鬆動造成基線漂移）
    - 低通 30 Hz：去掉高頻雜訊（肌肉電訊號等）；睡眠分析要看的頻帶都在 30 Hz 以下

    為什麼不做 60 Hz 市電 notch 濾波？
    因為 Nyquist（奈奎斯特）定理：取樣率 100 Hz 最多只能記到 100 / 2 = 50 Hz
    的訊號，60 Hz 根本不會出現在這份資料裡；而 50 Hz 以下的高頻雜訊
    也已經被 30 Hz 低通一起蓋掉了，所以直接低通就夠。

預期產出：figures/ex03_filter_compare.png
        （上：原始 60 秒、中：濾波後 60 秒、下：被濾掉的部分＝原始 − 濾波後）

小發現（跑完就懂）：
    這份資料濾波前後看起來幾乎一樣！因為 EDF 表頭記載，儀器在「錄的當下」
    就已經做過硬體濾波（HP:0.5Hz LP:100Hz），留給軟體濾的雜訊本來就不多。
    第三張圖把「被濾掉的部分」單獨畫出來：一條幾 µV 的緩慢飄移（高通處理掉的）
    疊著細細的高頻毛邊（低通處理掉的），兩端都有東西被剪、只是量不大。
    自己收的訊號（例如 Week 3 的 Arduino 心電）就不會這麼乾淨，濾波是必修。
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mne

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PSG_FILE = ROOT / "data" / "sleep-edf" / "SC4001E0-PSG.edf"
FIG_DIR = HERE / "figures"

T_START = 30780   # 跟練習 02 同一段：入睡後 2.5 分鐘（睡眠第 2 期）
DURATION = 60
L_FREQ, H_FREQ = 0.5, 30.0  # 帶通範圍：0.5–30 Hz


def main():
    raw = mne.io.read_raw_edf(PSG_FILE, verbose="ERROR")
    fs = raw.info["sfreq"]

    # 先裁切再載入：只把這 60 秒讀進記憶體（22 小時整段載入太浪費）
    # 前後各多留 2 秒當緩衝，避免濾波在邊緣產生的失真跑進畫面裡
    pad = 2
    segment = raw.copy().crop(tmin=T_START - pad, tmax=T_START + DURATION + pad)
    segment.load_data(verbose="ERROR")

    original = segment.get_data(picks="EEG Fpz-Cz")[0] * 1e6  # µV

    # MNE 的 filter：l_freq = 高通下限、h_freq = 低通上限，合起來就是帶通
    filtered_seg = segment.copy().filter(
        l_freq=L_FREQ, h_freq=H_FREQ, picks="EEG Fpz-Cz", verbose="ERROR"
    )
    filtered = filtered_seg.get_data(picks="EEG Fpz-Cz")[0] * 1e6

    # 把緩衝剪掉，只畫中間 60 秒
    a, b = int(pad * fs), int((pad + DURATION) * fs)
    original, filtered = original[a:b], filtered[a:b]
    t = [i / fs for i in range(len(original))]

    removed = original - filtered  # 被濾掉的部分
    rms = lambda x: float((x ** 2).mean() ** 0.5)
    print(f"濾波設定：帶通 {L_FREQ}–{H_FREQ:.0f} Hz（取樣率 {fs:.0f} Hz，"
          f"Nyquist 上限 {fs / 2:.0f} Hz）")
    print(f"濾波前振幅範圍：{original.min():7.1f} ～ {original.max():6.1f} µV"
          f"（RMS {rms(original):5.1f} µV）")
    print(f"濾波後振幅範圍：{filtered.min():7.1f} ～ {filtered.max():6.1f} µV"
          f"（RMS {rms(filtered):5.1f} µV）")
    print(f"被濾掉的部分　：RMS 僅 {rms(removed):.1f} µV"
          f" —— 這份資料在錄製時已做過硬體濾波（表頭記載 HP:0.5Hz LP:100Hz）")

    fig, axes = plt.subplots(3, 1, figsize=(12, 9))
    axes[0].plot(t, original, linewidth=0.6, color="#888888")
    axes[0].set_title("濾波前（原始訊號，60 秒）")
    axes[0].set_ylabel("振幅（µV）")
    axes[0].set_xlim(0, DURATION)
    axes[0].grid(alpha=0.3)

    axes[1].plot(t, filtered, linewidth=0.6, color="#1f77b4")
    axes[1].set_title(f"濾波後（帶通 {L_FREQ}–{H_FREQ:.0f} Hz，60 秒）")
    axes[1].set_ylabel("振幅（µV）")
    axes[1].set_xlim(0, DURATION)
    axes[1].grid(alpha=0.3)

    # 上下兩張幾乎一樣？把「被濾掉的部分」單獨畫出來，差異才現形
    axes[2].plot(t, removed, linewidth=0.6, color="#d62728")
    axes[2].set_title(f"被濾掉的部分（原始 − 濾波後）：0.5 Hz 以下的緩慢飄移 + 30 Hz 以上的毛邊，"
                      f"合計 RMS 僅 {rms(removed):.1f} µV")
    axes[2].set_xlabel("時間（秒）")
    axes[2].set_ylabel("振幅（µV）")
    axes[2].set_xlim(0, DURATION)
    axes[2].grid(alpha=0.3)

    fig.suptitle("EEG Fpz-Cz 濾波前後對照（同練習 02 的 60 秒）")
    fig.tight_layout()

    FIG_DIR.mkdir(exist_ok=True)
    out = FIG_DIR / "ex03_filter_compare.png"
    fig.savefig(out, dpi=150)
    print(f"已存圖：{out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
