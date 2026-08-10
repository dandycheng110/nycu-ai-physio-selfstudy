#!/usr/bin/env python3
"""
一鍵檢查環境：Python 版本、套件是否裝齊、能不能畫圖、資料下載了沒。

用法：
    source .venv/bin/activate
    python setup_check.py

全部通過會在專案根目錄產生 setup_check.png（一段模擬心電圖），
看到那張圖，就代表你的環境 100% 就緒。
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ok = True


def check(label: str, passed: bool, hint: str = "") -> None:
    global ok
    mark = "✅" if passed else "❌"
    print(f"  {mark} {label}")
    if not passed:
        ok = False
        if hint:
            print(f"     → {hint}")


print("=== 1. Python 版本 ===")
ver = sys.version_info
check(
    f"Python {ver.major}.{ver.minor}.{ver.micro}（需要 3.10 以上）",
    ver >= (3, 10),
    "請改用 brew 安裝的 python3：brew install python@3.12",
)
in_venv = sys.prefix != sys.base_prefix
check(
    "正在虛擬環境（.venv）中執行",
    in_venv,
    '先執行：source .venv/bin/activate（路徑有空格記得加引號）',
)

print("\n=== 2. 套件 ===")
packages = [
    ("mne", "week1 讀 EDF"),
    ("numpy", "陣列運算"),
    ("scipy", "濾波與頻譜"),
    ("pandas", "表格資料"),
    ("matplotlib", "畫圖"),
    ("sklearn", "機器學習"),
    ("wfdb", "PhysioNet 資料"),
    ("neurokit2", "HRV 對答案"),
    ("requests", "下載資料"),
]
for mod, why in packages:
    try:
        m = __import__(mod)
        version = getattr(m, "__version__", "?")
        check(f"{mod} {version}（{why}）", True)
    except ImportError:
        check(f"{mod}（{why}）", False, "執行：pip install -r requirements.txt")

print("\n=== 3. 資料 ===")
data_checks = [
    ("data/sleep-edf/SC4001E0-PSG.edf", "week1 睡眠腦波"),
    ("data/mitdb/100.dat", "week3/4 心律不整 ECG"),
    ("data/fantasia/f1y01.npz", "week3/4 年輕/年長 ECG"),
]
for rel, why in data_checks:
    check(f"{rel}（{why}）", (HERE / rel).exists(), "執行：python download_data.py")

print("\n=== 4. 畫一張圖試試 ===")
try:
    import matplotlib

    matplotlib.use("Agg")  # 不開視窗，直接存檔
    import matplotlib.pyplot as plt

    # 中文字體設定：少了這兩行，圖上的中文會變豆腐格
    plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC"]
    plt.rcParams["axes.unicode_minus"] = False
    import neurokit2 as nk

    ecg = nk.ecg_simulate(duration=10, sampling_rate=250, heart_rate=70)
    fig, ax = plt.subplots(figsize=(10, 3))
    ax.plot([i / 250 for i in range(len(ecg))], ecg, linewidth=0.8)
    ax.set_xlabel("時間（秒）")
    ax.set_ylabel("振幅")
    ax.set_title("模擬心電圖 — 看到這張圖代表環境就緒！")
    fig.tight_layout()
    out = HERE / "setup_check.png"
    fig.savefig(out, dpi=120)
    check(f"成功畫圖並存到 {out.name}", True)
except Exception as e:
    check(f"畫圖失敗：{e}", False)

print()
if ok:
    print("🎉 環境全部就緒，開始上課！打開 week1/ 吧。")
else:
    print("⚠️ 有項目沒過，照著上面的 → 提示處理後再跑一次。")
    sys.exit(1)
