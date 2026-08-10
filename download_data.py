#!/usr/bin/env python3
"""
一次下載 4 週課程用到的生理訊號資料（總量約 60 MB），之後練習全程離線。

用法：
    source .venv/bin/activate
    python download_data.py

下載內容：
  1. Sleep-EDF（week1）：一晚睡眠多頻道記錄 + 專家標的睡眠分期
  2. MIT-BIH Arrhythmia（week3/4）：含心律不整標記的 ECG，逐拍有醫師註記
  3. Fantasia（week3/4）：年輕人 vs 年長者的靜息 ECG，各取前 15 分鐘

資料來源都是 PhysioNet 公開資料庫，免註冊、可自由用於教學研究。
（week2 的論文資料由 thesis_search.py 自己下載，不在這裡。）

已經下載過的檔案會自動跳過，中斷了重跑一次即可。
"""

from pathlib import Path
import sys

DATA = Path(__file__).resolve().parent / "data"


def _human(n_bytes: int) -> str:
    return f"{n_bytes / 1024 / 1024:.1f} MB"


def download_sleep_edf() -> None:
    """week1：下載一位受試者的整晚睡眠記錄（PSG）與睡眠分期標記（Hypnogram）。"""
    import requests

    base = "https://physionet.org/files/sleep-edfx/1.0.0/sleep-cassette"
    files = {
        "SC4001E0-PSG.edf": 46,        # 整晚訊號，約 46 MB
        "SC4001EC-Hypnogram.edf": 1,   # 分期標記，只有幾 KB
    }
    dest_dir = DATA / "sleep-edf"
    dest_dir.mkdir(parents=True, exist_ok=True)

    for name, approx_mb in files.items():
        dest = dest_dir / name
        if dest.exists():
            print(f"  [跳過] {name} 已存在（{_human(dest.stat().st_size)}）")
            continue
        # 先下載到 .part 暫存檔，完成才改名 —— 中斷不會留下壞檔
        tmp = dest.with_suffix(dest.suffix + ".part")
        print(f"  下載 {name}（約 {approx_mb} MB）…")
        with requests.get(f"{base}/{name}?download", stream=True, timeout=60) as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length", 0))
            done = 0
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(chunk_size=1024 * 256):
                    f.write(chunk)
                    done += len(chunk)
                    if total:
                        pct = done * 100 // total
                        print(f"\r    {pct}%（{_human(done)}）", end="", flush=True)
        tmp.rename(dest)
        print(f"\r  [完成] {name}（{_human(dest.stat().st_size)}）")


def download_mitdb() -> None:
    """week3/4：下載 5 筆 MIT-BIH 心律不整記錄（每筆 30 分鐘，含逐拍註記）。"""
    import wfdb

    records = ["100", "106", "119", "208", "233"]
    dest_dir = DATA / "mitdb"

    missing = [r for r in records if not (dest_dir / f"{r}.dat").exists()]
    if not missing:
        print("  [跳過] mitdb 5 筆記錄都已存在")
        return
    print(f"  下載 mitdb 記錄：{', '.join(missing)}（每筆約 2 MB）…")
    dest_dir.mkdir(parents=True, exist_ok=True)
    wfdb.dl_database("mitdb", dl_dir=str(dest_dir), records=missing)
    print("  [完成] mitdb")


def download_fantasia() -> None:
    """week3/4：從 Fantasia 線上串流每人前 15 分鐘 ECG，存成小巧的 .npz。

    整檔是 2 小時，我們只需要 15 分鐘就夠算 HRV，
    所以用 wfdb 的線上串流功能（sampto）只抓需要的部分。
    f?y = 年輕組（21-34 歲）、f?o = 年長組（68-85 歲）。
    """
    import numpy as np
    import wfdb

    fs = 250                      # Fantasia 取樣率 250 Hz
    minutes = 15
    records = ["f1y01", "f1y02", "f1o01", "f1o02"]
    dest_dir = DATA / "fantasia"
    dest_dir.mkdir(parents=True, exist_ok=True)

    for name in records:
        dest = dest_dir / f"{name}.npz"
        if dest.exists():
            print(f"  [跳過] {name}.npz 已存在")
            continue
        print(f"  串流 {name} 前 {minutes} 分鐘…")
        rec = wfdb.rdrecord(name, pn_dir="fantasia", sampto=fs * 60 * minutes)
        # 找出 ECG 頻道（另一個頻道是呼吸）
        idx = [i for i, s in enumerate(rec.sig_name) if "ECG" in s.upper()][0]
        ecg = rec.p_signal[:, idx].astype(np.float32)
        np.savez(dest, ecg=ecg, fs=fs)
        print(f"  [完成] {name}.npz（{_human(dest.stat().st_size)}）")


def main() -> None:
    DATA.mkdir(exist_ok=True)
    steps = [
        ("Sleep-EDF 睡眠腦波（week1）", download_sleep_edf),
        ("MIT-BIH 心律不整 ECG（week3/4）", download_mitdb),
        ("Fantasia 年輕/年長 ECG（week3/4）", download_fantasia),
    ]
    failed = []
    for title, fn in steps:
        print(f"\n=== {title} ===")
        try:
            fn()
        except Exception as e:  # 網路中斷等問題：先跳過，最後提醒重跑
            print(f"  [失敗] {e}")
            failed.append(title)

    print()
    if failed:
        print("以下項目失敗，請檢查網路後重跑本程式（已完成的會自動跳過）：")
        for t in failed:
            print(f"  - {t}")
        sys.exit(1)
    print("全部資料就緒！可以開始做練習了。")


if __name__ == "__main__":
    main()
