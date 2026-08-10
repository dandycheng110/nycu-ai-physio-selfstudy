# 作業一：我的第一份腦波分析報告

> 對應：Week 1（Claude Code 入門 + EDF 睡眠腦波分析）
> 建議完成時間：8/13（下次上課）前
> ⚕️ 本作業為教學用途，非醫療診斷。

## 任務一句話

拿一位**你沒看過的新受試者**，把 Week 1 練習 01–04 學到的整套流程
（讀檔 → 濾波 → 分期 → 頻譜）打包成**一支一鍵執行的程式**，
自動產出一份分析報告，並用 git 記錄整個工作過程。

## 指定資料：ST7021J0（sleep-telemetry 組）

Week 1 練習用的是 SC 系列（健康人居家記錄）；作業改用同資料庫的
**ST 系列**（sleep telemetry，醫院內的遙測記錄）。下載這兩個檔
（檔名與大小已實際查核過）：

| 檔案 | 大小 | 用途 |
|---|---|---|
| `ST7021J0-PSG.edf` | 25,093,536 bytes（約 24 MB） | 訊號本體 |
| `ST7021JM-Hypnogram.edf` | 3,942 bytes（約 4 KB） | 睡眠分期標記 |

下載指令（放到 `data/sleep-telemetry/`）：

```bash
mkdir -p data/sleep-telemetry
curl -o data/sleep-telemetry/ST7021J0-PSG.edf \
  https://physionet.org/files/sleep-edfx/1.0.0/sleep-telemetry/ST7021J0-PSG.edf
curl -o data/sleep-telemetry/ST7021JM-Hypnogram.edf \
  https://physionet.org/files/sleep-edfx/1.0.0/sleep-telemetry/ST7021JM-Hypnogram.edf
```

注意：這是新資料，頻道名稱、記錄長度、有哪些睡眠分期都**可能和 SC4001E0 不同**。
別假設、用程式印出來確認——這正是本作業的第一個考點。

## 要交什麼

一個 GitHub repo（公開，或私人加老師為 collaborator）。
**直接沿用練習 00 建立的教材包 repo，不用另開新的**；
`analyze_edf.py` 放在 `week1/` 資料夾裡——這樣助教 clone 你的 repo 一次，
就能把你的作業一路跑完。repo 內含：

### 1. `analyze_edf.py` —— 一鍵完成以下四件事

```bash
python analyze_edf.py   # 不需要任何參數，跑完自動產出圖與報告
```

- **印基本資訊**：頻道名稱、各頻道取樣率、總時長（時分）。
- **濾波對照圖**：取 30 秒睡眠中的原始訊號 vs 帶通 0.5–30 Hz 濾波後，
  上下對照存成 png（有軸標籤與單位）。
- **四頻帶功率表**：從 Hypnogram 各取一段清醒（W）與深睡
  （第 3 或 4 期，哪個有就用哪個；若都太短，改用第 2 期並在報告中說明），
  印出 delta / theta / alpha / beta 功率對照表（含單位 µV²）。
- **自動輸出 `report.md`**：程式跑完自動生成，內含上述圖與功率表，
  以及**至少 3 句你自己的觀察**（例如：deep 的 delta 高清醒幾倍？
  哪個頻帶反而是清醒比較高？跟 SC4001E0 的結果像不像？）。
  觀察的「句子」可以寫死在程式裡，但內容必須對應你的實跑數字。

### 2. `README.md`

- 這個 repo 是什麼、怎麼跑（含資料下載指令）。
- **AI 協作過程紀錄**：貼出你和 Claude Code 來回中**最關鍵的 3 個以上 prompt**，
  各附一句「為什麼這樣問／它回了什麼有用的東西」。
  這是在練講義 1 的提問心法，照實貼，卡關的過程比順利的過程更有價值。

### 3. Git 紀錄

- 至少 **5 個有意義的 commit**（例：下載資料 → 讀檔 → 濾波圖 → 頻帶表 → 報告產出），
  每個 commit 訊息說得出這步做了什麼。
- `.gitignore` 排除 `data/` 與 `.venv/`——**repo 裡不可以有 EDF 檔**。

## 評分（100 分）

| 項目 | 配分 | 過關標準 |
|---|---|---|
| 一鍵執行 | 30 | clone 下來、裝好套件、下載資料後 `python analyze_edf.py` 一次跑完，不需手動改任何東西 |
| 訊號處理正確 | 25 | 濾波參數合理、清醒/深睡段真的取自 Hypnogram 標記、頻帶切分正確 |
| 圖表可讀 | 15 | 有標題、軸標籤、單位；中文不出現豆腐格 |
| Git 使用 | 15 | ≥5 個有意義 commit、.gitignore 正確、GitHub 上看得到 |
| README 與 AI 協作紀錄 | 15 | 說明能讓別人跑起來；關鍵 prompt ≥3 個且有反思 |

## 提示

- 先照講義 4 練習 00 的儀式把 repo 建好，再開始寫程式——不要最後才補 git。
- 整支程式不必一次寫完：照「基本資訊 → 濾波圖 → 頻帶表 → 報告」四步，
  每步跑通就 commit，正好湊滿有意義的紀錄。
- 卡住的標準動作：把錯誤訊息整段丟回給 Claude Code，並要求它解釋原因。

> 💬 **開工的第一句話可以這樣說：**
> 「我要分析一個新的睡眠 EDF 檔（data/sleep-telemetry/ST7021J0-PSG.edf），
> 先幫我印出它的頻道名稱、各頻道取樣率和總時長，先不要畫圖。」
