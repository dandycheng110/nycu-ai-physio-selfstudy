# 講義 5：Claude Code 進階外掛三兄弟 — Skill、Subagent、MCP

> 讀完這份講義你會：分得清 Skill、Subagent、MCP 三種擴充方式各是什麼、什麼時候該用哪個，
> 並且能看懂（甚至自己寫出）一份 SKILL.md——這正是本週專案的核心零件。

---

## 一個比喻開場：你請了一位超聰明的新助理

把 Claude Code 想成你剛請來的助理：腦袋很好、什麼都學得快，但**不了解你的工作環境**。要讓他真正上手，你有三種方法：

1. **給他一疊 SOP 卡片**——「查課表照這張卡做、找論文照那張卡做」。他遇到相關任務時，自己抽出對的卡片照著執行。這就是 **Skill**。
2. **讓他可以叫分身**——遇到大任務時，派一個分身去獨立處理子任務（分身做完只回報結論，不佔用他自己的腦容量）。這就是 **Subagent**。
3. **幫工具裝上標準插座**——把你的資料庫、API 都做成同一種規格的插頭，他（或任何別的 AI）一插就能用。這就是 **MCP**。

## 三兄弟比較表

| | Skill（技能） | Subagent（子代理） | MCP（Model Context Protocol） |
|---|---|---|---|
| 一句話 | 教 Claude 一招 | 派分身做子任務 | 把工具做成標準插座 |
| 本體是什麼 | 一個資料夾＋一份 SKILL.md 說明書 | 一份角色設定檔（獨立的對話與工具權限） | 一支照標準協定寫的伺服器程式 |
| 誰決定啟用 | Claude 看 description 自己判斷 | Claude 或你指定派出 | 設定好之後工具隨時在工具箱裡 |
| 建置成本 | 最低：寫一份 Markdown | 中：寫角色設定 | 最高：要寫程式、跑伺服器 |
| 跨工具共用 | 只有 Claude Code 系產品認得 | 只有 Claude Code 認得 | 任何支援 MCP 的 AI 都能用 |
| 本週用到 | ✅ 兩個（課表、論文） | 作業延伸選項 | 作業延伸選項 |

各名詞第一次出現，白話定義一次：

- **Skill（技能）**：一份放在 `.claude/skills/<名字>/SKILL.md` 的說明書，教 Claude「遇到某類問題時，照這個步驟做」。
- **Subagent（子代理）**：一個帶著自己的指示與工具、獨立執行子任務的 Claude 分身，做完只把結論帶回主對話。
- **MCP（Model Context Protocol）**：一個開放協定（可以想成 AI 界的 USB-C），把外部工具、資料源包成標準介面，讓不同 AI 產品都能直接接上。

## 什麼時候用哪個？

判斷順序由簡入繁，**能用便宜的就不用貴的**：

- 「我想教 Claude 一套固定做法（查某個資料庫、跑某個腳本、照某個格式輸出）」→ **Skill**。本週的兩個檢索工具就是這種。
- 「這個子任務又大又獨立（讀 30 篇論文摘要做比較、整理一大包檔案），塞進主對話會爆」→ **Subagent**。
- 「這個工具我想給 Claude Code 以外的 AI 也能用、或想給別人安裝」→ **MCP**。

一個記法：**Skill 是說明書，Subagent 是人力，MCP 是基礎建設。**

## 解剖一份活的 SKILL.md

本週專案 `week2/nycu-research-rag/.claude/skills/nycu-timetable/SKILL.md` 就是現成教材。結構長這樣：

```markdown
---
name: nycu-timetable
description: 查詢陽明交大（NYCU）115 學年度課程時間表。凡是問題涉及
  「課程、開課、某位老師開什麼課、學分、上課時間、教室、課程大綱……」就用我。
  範例問題：「這學期有哪些跟睡眠有關的課？」……
---

# NYCU 課表查詢工具

## 執行方式
（確切指令，含 python 路徑寫法）

## 子指令
（參數表）

## 輸出怎麼解讀
## 注意事項
```

逐段拆解：

### 1. Frontmatter（頭部設定）——整份檔案最重要的兩行

開頭被 `---` 夾住的區塊叫 frontmatter（YAML 格式的檔案頭），只有兩個必填欄位：

- `name`：技能名，用 kebab-case（全小寫、單字間用連字號，例：`nycu-timetable`）。
- `description`：**這是 Claude 決定「要不要抽這張卡」的唯一依據。** Claude 平常只讀 description，判斷跟眼前問題有關才會打開整份 SKILL.md 細讀。

所以 description 的寫法直接決定選卡準確率。好的 description 要回答「**什麼問題該用我**」：

- ❌ 差：「課表查詢工具」（太籠統，Claude 不知道何時抽卡）
- ✅ 好：「凡是問題涉及課程、老師、學分、課綱、教室就用我，範例問題：……」（把觸發詞和範例都列出來）

本專案兩張卡的分工就寫在 description 裡：**課程／老師／學分／課綱／教室 → 課表卡；論文／研究／文獻／指導教授 → 論文卡。**

### 2. 內文——抽卡之後的操作手冊

內文是自由格式的 Markdown，原則是「寫給第一天上班的助理看」：確切指令（含正確路徑）、參數表、輸出怎麼解讀、地雷提醒（例：`dept` 子指令會連打 API 很慢，優先用 `search`）。

> 💬 **你可以這樣對 Claude Code 說：**
> 「幫我讀 .claude/skills/nycu-timetable/SKILL.md，用一句話說明它教了你什麼，然後照著它查蔡欣融老師這學期開的課。」

## 延伸（選做）：10 分鐘做出你的第一個 subagent

Subagent 的本體其實也只是一份 Markdown——放在 `.claude/agents/` 裡的角色設定檔。在本週專案裡建一個 `.claude/agents/lit-review.md`，內容照抄這個最小範例：

```markdown
---
name: lit-review
description: 文獻整理分身。使用者想針對某個研究主題整理論文清單、
  做文獻回顧摘要時派我出馬。
tools: Read, Bash
---

你是文獻整理專員：接到主題後，用 thesis_search.py 換幾組關鍵字檢索論文，
把結果彙整成一頁摘要回報。
```

放進專案後 Claude Code 會自動認得——你只要說「派 lit-review 幫我整理睡眠腦波的論文」，它就會叫這個分身獨立去查、查完只把摘要帶回主對話。這正是作業二延伸選項丙（文獻回顧 subagent）的起手式，做出興趣了可以直接往那題發展。

## 小結

- Skill＝教 Claude 一招（一份 Markdown 說明書）；Subagent＝派分身做子任務；MCP＝把工具做成標準插座。
- 三者成本遞增：能用 Skill 解決就不必動用 Subagent 或 MCP。
- Skill 的 `description` 是 Claude 選卡的唯一依據，要寫清楚「什麼問題該用我」，最好附範例問題。
- SKILL.md＝frontmatter（name＋description）＋內文操作手冊；`name` 用 kebab-case。
- 本週專案用兩個 Skill 分別包住課表工具與論文工具，讓 Claude 自己選。

## 自我檢查

1. 朋友想讓 Claude Code「照公司規範格式寫週報」，該用 Skill、Subagent 還是 MCP？為什麼？
2. 如果把兩個 Skill 的 description 都寫成「查資料用我」，會發生什麼事？
3. 不看上文，說出 SKILL.md frontmatter 的兩個必填欄位，以及哪一個決定「Claude 會不會用這個技能」。
