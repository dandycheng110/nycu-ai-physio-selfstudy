"""
ex06_realtime_replay.py — 即時訊號：從「讀檔案」跨到「接串流」的橋

對應講義：week3/handout.md 第 8 節（即時訊號——從檔案到串流）

核心概念：
    用錄影檔慢速播放來練接球，課堂上再換成真的投手（AD8232 + Arduino）。
    stream_from_file() 把 MIT-BIH 檔案「一小塊一小塊慢慢吐出來」（time.sleep
    模擬資料慢慢流進來），stream_from_serial() 從 Arduino 的 USB 序列埠讀真資料。
    兩個 generator 的介面完全一樣——下游的 BPM 計算程式一行都不用改，
    課堂上只要把資料來源換掉就好。

下游邏輯：5 秒滑動視窗，每累積滿 1 秒新資料就重算一次 BPM。

用法：
    python ex06_realtime_replay.py            # 預設 headless：60 秒資料快速回放，
                                              # 印即時 BPM、存 3 張快照
    python ex06_realtime_replay.py --live     # 有螢幕時：matplotlib 動態圖
    python ex06_realtime_replay.py --speed 10 # 調回放倍速（1 = 真實速度）

預期產出：figures/ex06_snapshot_1.png ~ ex06_snapshot_3.png
"""

import argparse
import time
from collections import deque
from pathlib import Path

import numpy as np
from scipy.signal import butter, filtfilt, find_peaks

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG_DIR = HERE / "figures"
FIG_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------
# 資料來源一：檔案回放（自學用的「錄影檔投球機」）
# ---------------------------------------------------------------
def stream_from_file(record_path, duration_sec=60, chunk_sec=0.25, speed=30.0):
    """把 wfdb 檔案切成小塊、模擬即時串流慢慢吐出來。

    每次 yield (這一塊的起始時間（秒）, 這一塊的樣本陣列, 取樣率)。
    speed=1 是真實速度（60 秒資料要播 60 秒）；speed=30 就是 30 倍速快轉。
    """
    import wfdb

    record = wfdb.rdrecord(str(record_path))
    fs = record.fs
    sig = record.p_signal[:, 0]
    n_total = min(int(duration_sec * fs), len(sig))
    chunk = int(chunk_sec * fs)

    for start in range(0, n_total, chunk):
        time.sleep(chunk_sec / speed)          # 模擬「資料要等它慢慢進來」
        yield start / fs, sig[start : start + chunk], fs


# ---------------------------------------------------------------
# 資料來源二：Arduino 序列埠（課堂上的「真投手」）
# ---------------------------------------------------------------
def stream_from_serial(port, baud=115200, fs=250, chunk_sec=0.25):
    """從 Arduino 讀 AD8232 的即時 ECG。介面跟 stream_from_file 完全一樣。

    Arduino 端（見 week3/arduino/ad8232_read.ino）每行印一個整數（0–1023），
    貼片沒貼好時印 "!"。這裡把「每行一個數字」收集成一小塊一小塊往下送。

    課堂用法：把主程式的 stream_from_file(...) 換成
        stream_from_serial("/dev/cu.usbmodemXXXX")
    下游程式完全不用動——這就是把介面設計成一樣的好處。
    """
    import serial  # pyserial，放函式內 import：沒接硬體時其他功能照常可用

    ser = serial.Serial(port, baud, timeout=1)
    ser.reset_input_buffer()                   # 丟掉開機瞬間的舊資料
    chunk = int(chunk_sec * fs)
    buf, t = [], 0.0
    while True:
        line = ser.readline().strip()
        if line == b"!":                       # leads-off：貼片脫落警告
            print("！電極沒接好（leads off），檢查貼片")
            continue
        try:
            buf.append(int(line))
        except ValueError:                     # 序列埠偶爾會有破碎行，跳過就好
            continue
        if len(buf) >= chunk:
            yield t, np.array(buf, dtype=float), fs
            t += len(buf) / fs
            buf = []


# ---------------------------------------------------------------
# 下游：5 秒滑動視窗算 BPM（不管上游是檔案還是 Arduino 都一樣）
# ---------------------------------------------------------------
def window_bpm(window, fs):
    """對 5 秒視窗做迷你版 Pan-Tompkins，回傳 (bpm, R 波位置)。"""
    b, a = butter(3, [5 / (fs / 2), 15 / (fs / 2)], btype="band")
    filtered = filtfilt(b, a, window)
    energy = np.convolve(np.diff(filtered) ** 2,
                         np.ones(int(0.15 * fs)) / int(0.15 * fs), mode="same")
    peaks, _ = find_peaks(energy, height=np.median(energy) * 4,
                          distance=int(0.25 * fs))
    if len(peaks) < 2:
        return None, peaks
    # 把能量峰釘回原始波形的 R 波尖端（±100 ms 內找最大值），畫圖才會準
    r = int(0.10 * fs)
    peaks = np.array([max(0, p - r) + np.argmax(window[max(0, p - r):p + r])
                      for p in peaks])
    rr_sec = np.diff(peaks) / fs
    return 60 / np.mean(rr_sec), peaks


def save_snapshot(idx, t_now, window, fs, peaks, bpm, plt):
    """把目前的 5 秒視窗存成快照圖。"""
    t_axis = np.arange(len(window)) / fs + (t_now - len(window) / fs)
    fig, ax = plt.subplots(figsize=(10, 3.5), constrained_layout=True)
    ax.plot(t_axis, window, lw=0.8, color="tab:blue")
    ax.plot(t_axis[peaks], window[peaks], "o", color="red", ms=5)
    ax.set_title(f"快照 {idx}：串流進行到第 {t_now:.0f} 秒，"
                 f"目前 5 秒視窗 BPM = {bpm:.0f}")
    ax.set_xlabel("時間 (秒)")
    ax.set_ylabel("電壓 (mV)")
    out = FIG_DIR / f"ex06_snapshot_{idx}.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"  已存快照：{out.relative_to(ROOT)}")


def main():
    parser = argparse.ArgumentParser(description="ECG 即時串流回放（預設 headless）")
    parser.add_argument("--live", action="store_true",
                        help="開 matplotlib 動態圖（需要螢幕）")
    parser.add_argument("--speed", type=float, default=30.0,
                        help="回放倍速，1 = 真實速度（預設 30 倍速）")
    parser.add_argument("--duration", type=float, default=60.0,
                        help="回放的資料長度（秒），預設 60")
    args = parser.parse_args()

    # headless 模式用 Agg（無視窗也能存圖）；--live 才用預設互動後端
    import matplotlib
    if not args.live:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
    plt.rcParams["axes.unicode_minus"] = False

    # ===== 換資料來源只要改這一行（課堂：換成 stream_from_serial(port)） =====
    source = stream_from_file(ROOT / "data" / "mitdb" / "100",
                              duration_sec=args.duration, speed=args.speed)

    window_sec, recalc_sec = 5.0, 1.0
    buffer = deque()                        # (時間, 樣本) 的滑動視窗
    next_recalc = window_sec                # 攢滿第一個 5 秒視窗才開始算
    # 三個快照時間點；最後一個抓 duration-1 秒，確保回放結束前一定輪得到
    snapshot_at = [args.duration / 3, args.duration * 2 / 3, args.duration - 1]
    snap_idx = 0

    live_ax = None
    print(f"開始回放：MIT-BIH 100 前 {args.duration:.0f} 秒，"
          f"{args.speed:.0f} 倍速，5 秒視窗、每 1 秒重算 BPM\n")

    for t_chunk, samples, fs in source:
        t_axis = t_chunk + np.arange(len(samples)) / fs
        buffer.extend(zip(t_axis, samples))

        # 滑動視窗：把超過 5 秒前的舊資料丟掉（頭端出、尾端進）
        t_now = t_axis[-1]
        while buffer and buffer[0][0] < t_now - window_sec:
            buffer.popleft()

        if t_now >= next_recalc:
            next_recalc += recalc_sec
            window = np.array([v for _, v in buffer])
            bpm, peaks = window_bpm(window, fs)
            if bpm is None:
                continue
            bar = "#" * int(bpm / 2)        # 文字版長條圖，終端機也能「看」心率
            print(f"  t={t_now:5.1f}s  BPM={bpm:5.1f}  {bar}")

            # 到達預定時間點就存快照
            if snap_idx < 3 and t_now >= snapshot_at[snap_idx] - 0.5:
                snap_idx += 1
                save_snapshot(snap_idx, t_now, window, fs, peaks, bpm, plt)

            # --live：動態更新畫面
            if args.live:
                if live_ax is None:
                    plt.ion()
                    _, live_ax = plt.subplots(figsize=(10, 4))
                live_ax.clear()
                tw = np.array([t for t, _ in buffer])
                live_ax.plot(tw, window, lw=0.8, color="tab:blue")
                live_ax.plot(tw[peaks], window[peaks], "o", color="red")
                live_ax.set_title(f"即時 ECG（5 秒視窗）  BPM = {bpm:.0f}")
                live_ax.set_xlabel("時間 (秒)")
                live_ax.set_ylabel("電壓 (mV)")
                plt.pause(0.001)

    print("\n回放結束。課堂上把資料來源換成 stream_from_serial()，"
          "同一套下游程式就能顯示你自己的心跳。")
    if args.live:
        plt.ioff()
        plt.show()


if __name__ == "__main__":
    main()
