"""練習 02：把入睡後 60 秒的腦波畫出來。

對應講義：講義 3〈EDF 與睡眠生理訊號〉第 4 節（腦波長什麼樣子）
        講義 4〈實作手冊〉練習 02

做什麼：
    整段記錄長達 22 小時（約 795 萬個點），全部畫出來只會是一坨黑色——
    腦波的起伏以「秒」為單位，必須先裁切（crop）一小段才看得到波形。
    這裡取入睡後不久（淺睡第 2 期）的 60 秒 EEG Fpz-Cz 來畫。

預期產出：figures/ex02_waveform.png（60 秒腦波圖，x 軸秒、y 軸 µV）
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 無視窗模式：只存檔、不彈出視窗
import matplotlib.pyplot as plt
import mne

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PSG_FILE = ROOT / "data" / "sleep-edf" / "SC4001E0-PSG.edf"
FIG_DIR = HERE / "figures"

# 這位受試者在記錄開始後約 30630 秒（8.5 小時）才入睡——
# 記錄從下午就開始戴著了。這個時間點是先偷看睡眠分期標記檔查到的，
# 練習 04 會教你怎麼用程式自己讀標記檔。
T_START = 30780  # 入睡後 2.5 分鐘，睡眠第 2 期（淺睡）
DURATION = 60    # 取 60 秒


def main():
    raw = mne.io.read_raw_edf(PSG_FILE, verbose="ERROR")
    fs = raw.info["sfreq"]  # 100 Hz

    # 只取需要的 60 秒（用樣本索引：秒 × 取樣率），不必把 22 小時全部載入記憶體
    start = int(T_START * fs)
    stop = int((T_START + DURATION) * fs)
    data = raw.get_data(picks="EEG Fpz-Cz", start=start, stop=stop)[0]
    signal_uv = data * 1e6  # MNE 內部用伏特（V），畫圖換成微伏（µV）比較好讀
    t = [i / fs for i in range(len(signal_uv))]  # 時間軸從 0 開始，單位秒

    print(f"取樣區間：第 {T_START} 秒起，共 {DURATION} 秒（睡眠第 2 期）")
    print(f"樣本數：{len(signal_uv)} 點（{DURATION} 秒 × {fs:.0f} Hz）")
    print(f"振幅範圍：{signal_uv.min():.1f} ～ {signal_uv.max():.1f} µV")

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(t, signal_uv, linewidth=0.6, color="#1f77b4")
    ax.set_xlabel("時間（秒）")
    ax.set_ylabel("振幅（µV）")
    ax.set_title(f"EEG Fpz-Cz — 入睡後的 60 秒（記錄第 {T_START} 秒起，睡眠第 2 期）")
    ax.set_xlim(0, DURATION)
    ax.grid(alpha=0.3)
    fig.tight_layout()

    FIG_DIR.mkdir(exist_ok=True)
    out = FIG_DIR / "ex02_waveform.png"
    fig.savefig(out, dpi=150)
    print(f"已存圖：{out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
