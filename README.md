# AI 生理訊號分析 — 4 週自學教材包

> 陽明交大 115-1 微學分課「AI 生理訊號分析」（8/6–8/27，週四 10:00–12:00）的自學版。
> 缺席也能補、上課前也能超前。每週教材＝白話講義＋可直接執行的程式＋自擬作業。
>
> GitHub：https://github.com/dandycheng110/nycu-ai-physio-selfstudy
> （作業一的程式與報告在 `week1/`，見下方〈作業一程式〉。）

## 這個資料夾為什麼在這裡？

Python 虛擬環境不接受路徑含半形冒號 `:`，所以專案放在
`~/Downloads/20260807 交大AI生理訊號分析/`，
並在 `115年講座:課程:專案:活動/` 裡留了捷徑方便歸檔查找。

⚠️ 路徑含空格：在終端機打指令時，路徑**一律加雙引號**。

## 第一次使用（只做一次）

前置條件：需已安裝 Claude Code CLI——終端機打 `claude --version` 有版本號即可；
沒有就到 https://claude.com/claude-code 安裝。

```bash
cd "/Users/dot1000110/Downloads/20260807 交大AI生理訊號分析"
source .venv/bin/activate
python setup_check.py
```

`setup_check.py` 會逐項檢查環境，全過會產生一張模擬心電圖 `setup_check.png`。
若資料還沒下載，先跑：

```bash
python download_data.py
```

（約 60 MB，下載一次之後所有練習全程離線。）

之後每次開工只需要：

```bash
cd "/Users/dot1000110/Downloads/20260807 交大AI生理訊號分析"
source .venv/bin/activate
```

## ⏱ 只有 3 小時？8/13 前的最短路徑

時間不夠把 Week 1、2 全部做完的話，照這個順序衝，剛好趕上 8/13 的課：

1. **確認環境（15 分）**：跑 `python setup_check.py`，全綠才繼續。
2. **提問心法（30 分）**：讀 week1 講義 1，重點是四個提問心法——這是之後所有練習的操作方式。
3. **Week 2 概念（60 分）**：讀 week2 講義 5、6，搞懂 Skill 是什麼、RAG 到 Agentic RAG 差在哪。
4. **動手跑通（55 分）**：照講義 8 的步驟做，跑通兩個工具＋問一題混合題，親眼看 agent 自己選對工具。

Week 1 的練習 00–04 與作業一不會不見，課後再回頭補即可。

## 作業一程式：`week1/analyze_edf.py`

**做什麼**：一鍵分析另一位受試者（ST7021J0）的整晚睡眠腦波——自動下載
PhysioNet 公開資料（約 25 MB）、印出頻道與時長等基本資訊、畫「原始 vs
帶通濾波 0.5–30 Hz」30 秒對照圖、比較清醒與深睡的四個腦波頻帶
（delta/theta/alpha/beta）功率，最後自動輸出完整報告
`week1/hw1_report/report.md`（含兩張圖與四點資料觀察）。

**如何安裝**（macOS / Linux，Python 3.10+）：

```bash
git clone https://github.com/dandycheng110/nycu-ai-physio-selfstudy.git
cd nycu-ai-physio-selfstudy
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**如何操作**：

```bash
cd week1
python analyze_edf.py
```

第一次執行會自動下載資料（之後離線）；跑完看 `week1/hw1_report/report.md`。
AI 協作過程紀錄在 `week1/AI協作紀錄.md`。

## 進度勾選清單

### Week 1（補 8/6）：Claude Code 入門 + EDF 睡眠腦波分析
- [ ] 講義 1：Claude Code 與 Agent 模式
- [ ] 講義 2：Git 與 GitHub 白話入門
- [ ] 講義 3：EDF 與睡眠生理訊號
- [ ] 講義 4（實作手冊）：練習 00–04 全數跑通，`week1/lab/figures/` 有 3 張圖
- [ ] 作業一（`assignments/hw1.md`）

### Week 2（8/13 前預習）：Agent 外掛 + Agentic RAG
- [ ] 講義 5：Skill / Subagent / MCP
- [ ] 講義 6：從 RAG 到 Agentic RAG
- [ ] 講義 7：兩個資料來源解剖
- [ ] 講義 8（實作手冊）：課表工具＋論文工具＋兩個 Skill，三類問題測試通過
- [ ] 作業二（`assignments/hw2.md`）

### Week 3（8/20 前預習）：即時訊號收集 + HRV 線性分析
- [ ] 講義（`week3/handout.md`）
- [ ] 練習 ex01–ex06 全數跑通（含即時串流回放）
- [ ] 課堂日：帶 `week3/arduino/` 的接線指南去
- [ ] 作業三（`assignments/hw3.md`）

### Week 4（8/27 前預習）：非線性分析 + 機器學習
- [ ] 講義（`week4/handout.md`）
- [ ] 練習 ex01–ex05 全數跑通
- [ ] 作業四（`assignments/hw4.md`）

## 資料夾導覽

```
├── README.md            ← 你在這裡
├── requirements.txt     套件清單
├── setup_check.py       環境一鍵檢查
├── download_data.py     資料一鍵下載
├── data/                下載的生理訊號（不進 git）
├── week1/               講義 1-4 + lab/（練習程式與產出圖）
├── week2/               講義 5-8 + nycu-research-rag/（Agentic RAG 專案）
├── week3/               講義 + ex01-06 + arduino/（課堂接線指南）
├── week4/               講義 + ex01-05
└── assignments/         作業一～四（含評分點）
```

## 資料來源與致謝

- [Sleep-EDF Expanded](https://physionet.org/content/sleep-edfx/1.0.0/)、[MIT-BIH Arrhythmia](https://physionet.org/content/mitdb/1.0.0/)、[Fantasia](https://physionet.org/content/fantasia/1.0.0/) — PhysioNet 公開資料庫，免註冊、可用於教學研究
- [臺灣博碩士論文 open data](https://data.gov.tw/dataset/14024) — 國家圖書館，政府資料開放授權
- 課表查詢工具改自自己先前寫的「國立陽明交通大學課程時間表 CLI 查詢工具」

## 免責

心電相關內容為教學用途，非醫療診斷。課堂心電貼片（AD8232）為教學器材。
