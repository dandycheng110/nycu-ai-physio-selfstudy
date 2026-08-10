# 作業二：幫學弟妹選課選題的 AI 助手

> 對應教材：Week 2 講義 5-8。開始前請先把講義 8 的五個步驟全部跑通。

## 情境

系上學弟妹常問你兩類問題：「這學期該修什麼課？」「我想做某個題目，有哪些論文可以先讀？」你要交付一個 Agentic RAG 助手：兩個檢索工具（陽明交大課表、台灣博碩士論文）＋兩張 Skill 卡，讓 Claude Code 自己選工具回答——從純課表、純論文到「選課＋選題」的混合問題都能接。

## 要繳交的東西

### 1. 一個 git repo（推上 GitHub 並附網址）

先把 `week2/nycu-research-rag/` **整個資料夾複製到教材包外面**（例如 `~/Downloads/hw2-agentic-rag/`），再在複製出來的資料夾裡 `git init`、推上 GitHub（Week 1 講義 2 教過），繳交時附上 repo 網址。

為什麼要先搬出去？因為教材包本身已經是一個 git repo，repo 裡面再 init 一個 repo，外層的 git 會把它當成奇怪的空殼，兩邊紀錄都會亂——搬出去各管各的最乾淨。

內容至少包含：

- `nycu_timetable.py`：課表檢索工具，可獨立執行
- `thesis_search.py`：論文檢索工具，可獨立執行（首次自動下載國圖 open data 並快取）
- `.claude/skills/nycu-timetable/SKILL.md` 與 `.claude/skills/ndltd-search/SKILL.md`
- `.gitignore`：`data/` 與 `__pycache__/` 不進版控
- `README.md`：簡短說明這個專案是什麼、怎麼跑（給沒上過這門課的學弟妹看）

commit 紀錄要看得出開發過程（至少 3 個有意義的 commit，不要一顆「final」打天下）。

### 2. 三類問題的完整對話紀錄

在 `nycu-research-rag/` 裡啟動 Claude Code，依序測三題，把**完整對話**（含 Claude 執行了哪些指令）存成三份文字檔或截圖，放進 repo 的 `transcripts/` 資料夾。存法：在 Claude Code 裡用 `/export` 匯出對話，或直接複製終端機畫面貼進 `transcripts/` 的文字檔。

| 類型 | 測試題（可微調用字） | 驗什麼 |
|---|---|---|
| 純課表 | 「交大這學期有哪些跟睡眠或腦波有關的課？」 | 只動課表卡 |
| 純論文 | 「台灣有哪些用 EEG 做睡眠分期的碩士論文？」 | 只動論文卡 |
| 混合 | 「我想做睡眠腦波研究，該修哪門課、可以先讀哪些論文？」 | 兩張卡都動＋彙整 |

### 3. 一項自選延伸（三選一）

- **甲、`--json` 模式**：兩支工具各加 `--json` 旗標，輸出改成機器可讀的 JSON（給程式串接用；提示：`json.dumps(..., ensure_ascii=False)`）。
- **乙、包成 MCP server**：把其中一支工具包成 MCP server，讓 Claude Code 以外的 AI 也能接上（講義 5 的「標準插座」實作版；可請 Claude Code 幫你寫）。
- **丙、文獻回顧 subagent**：定義一個 subagent，接到主題後自動多關鍵字檢索論文、彙整成一頁文獻回顧摘要（講義 5 的「派分身」實作版）。

延伸也要附上能證明它動起來的執行紀錄。

## 評分點（100%）

| 項目 | 配分 | 及格線 |
|---|---|---|
| 兩工具可獨立執行 | 25% | 助教 clone 你的 repo 後，照 README 各跑一條指令就有正確輸出 |
| SKILL.md 描述品質 | 25% | 三類測試題 agent 全部選對工具（description 寫得好壞直接反映在這裡） |
| 端到端問答品質 | 20% | 三份對話紀錄的回答正確、有引用查到的資料、混合題有真的彙整兩邊 |
| 程式碼與 git | 15% | 程式可讀、註解適量；commit 訊息有意義；`.gitignore` 正確（repo 裡不該有 17 MB 的 CSV） |
| 自選延伸 | 15% | 三選一有做出來且附執行紀錄 |

## 提醒

- 課表 API 校外可能較慢或需重試，測試時保留耐心；`dept` 子指令很慢，優先用 `search`／`teacher`／`outline`。
- 論文資料是國圖 113 學年度 open data（約 5.9 萬筆），回答時註明資料年度是加分的誠實。
- 卡關就照講義 8 的排錯速查表；改完 SKILL.md 要重開 Claude Code 才會生效。
