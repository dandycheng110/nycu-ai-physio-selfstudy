"""練習 01：讀取 EDF 檔，看看整晚睡眠記錄裡有什麼。

對應講義：講義 3〈EDF 與睡眠生理訊號〉第 2、3 節（EDF 格式拆解、本資料集介紹）
        講義 4〈實作手冊〉練習 01

做什麼：
1. 直接拆 EDF 檔的表頭（header），列出每個頻道「原始」的取樣率——
   EDF 允許同一個檔案裡不同頻道用不同取樣率（EEG 100 Hz、體溫 1 Hz）。
2. 再用 MNE 讀同一個檔，對照 MNE 的處理方式（把慢頻道補到跟快頻道一樣快）。

預期產出：終端機印出頻道清單（名稱、原始取樣率、單位）與總時長，不產圖。
"""

from pathlib import Path

import mne

# 路徑從這支程式的位置往上推，不寫死絕對路徑
HERE = Path(__file__).resolve().parent          # week1/lab/
ROOT = HERE.parent.parent                        # 專案根目錄
PSG_FILE = ROOT / "data" / "sleep-edf" / "SC4001E0-PSG.edf"


def read_edf_header(path):
    """直接拆 EDF 表頭，取得每個頻道的原始取樣率與單位。

    為什麼要自己拆？因為 MNE 讀進來後會把所有頻道統一成同一個取樣率，
    「各頻道原本不同」這件事就看不到了。EDF 表頭是純文字、固定寬度，
    自己讀反而最能看清楚 EDF 的長相（詳見講義 3）。
    """
    with open(path, "rb") as f:
        header = f.read(256)
        n_records = int(header[236:244].decode().strip())        # 資料切成幾段
        record_sec = float(header[244:252].decode().strip())     # 每段幾秒
        n_ch = int(header[252:256].decode().strip())             # 幾個頻道

        ch_header = f.read(n_ch * 256)
        # 表頭裡每種欄位是「所有頻道排在一起」：先 n_ch 個名稱、再 n_ch 個 transducer……
        labels = [ch_header[i * 16:(i + 1) * 16].decode().strip() for i in range(n_ch)]
        offset = n_ch * 16 + n_ch * 80                            # 跳過 transducer 欄位
        units = [ch_header[offset + i * 8:offset + (i + 1) * 8].decode().strip()
                 for i in range(n_ch)]
        # 「每段裡有幾個樣本」欄位在更後面：跳過 5 個 8-byte 欄位與 80-byte 濾波說明
        offset = n_ch * (16 + 80 + 8 + 8 + 8 + 8 + 8 + 80)
        n_samps = [int(ch_header[offset + i * 8:offset + (i + 1) * 8].decode().strip())
                   for i in range(n_ch)]

    # 取樣率 = 每段樣本數 / 每段秒數
    sfreqs = [n / record_sec for n in n_samps]
    return labels, units, sfreqs, n_records, record_sec


def main():
    print("=" * 60)
    print("Part 1：直接拆 EDF 表頭（每個頻道的原始取樣率）")
    print("=" * 60)
    labels, units, sfreqs, n_records, record_sec = read_edf_header(PSG_FILE)

    total_sec = n_records * record_sec
    hours, rest = divmod(int(total_sec), 3600)
    minutes = rest // 60
    print(f"檔案：{PSG_FILE.name}")
    print(f"資料切成 {n_records} 段，每段 {record_sec:.0f} 秒"
          f" → 總時長 {total_sec:.0f} 秒 = {hours} 小時 {minutes} 分")
    print()
    print(f"{'頻道名稱':<18}{'原始取樣率':>10}{'單位':>8}")
    print("-" * 40)
    for name, unit, sf in zip(labels, units, sfreqs):
        unit_show = unit if unit else "(無)"
        print(f"{name:<20}{sf:>8.0f} Hz{unit_show:>8}")

    print()
    print("=" * 60)
    print("Part 2：用 MNE 讀同一個檔（官方 sleep 教學的讀法）")
    print("=" * 60)
    # stim_channel 指定事件頻道、infer_types 讓 MNE 從名稱猜頻道類型（EEG/EOG/EMG…）
    raw = mne.io.read_raw_edf(
        PSG_FILE, stim_channel="Event marker", infer_types=True, verbose="ERROR"
    )
    print(f"MNE 統一後的取樣率：{raw.info['sfreq']:.0f} Hz（所有頻道）")
    print("→ MNE 把 1 Hz 的慢頻道『補點』到 100 Hz，方便所有頻道對齊同一條時間軸。")
    print(f"  分析慢頻道時要記得：它真正的資訊量仍然只有每秒 1 點。")
    print()
    print(f"頻道類型（MNE 從名稱推斷）：")
    for name in raw.ch_names:
        ch_type = raw.get_channel_types(picks=[name])[0]
        print(f"  {name:<20}→ {ch_type}")
    print()
    print(f"總時長（MNE 算的）：{raw.times[-1]:.0f} 秒 ≈ {raw.times[-1] / 3600:.1f} 小時"
          f"（跟 Part 1 對得起來）")


if __name__ == "__main__":
    main()
