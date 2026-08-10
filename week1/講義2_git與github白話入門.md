# 講義 2：Git 與 GitHub 白話入門

> 讀完你會：用存檔點的比喻理解 Git、學會這門課唯一需要的 6 個指令、
> 設定 .gitignore 不讓大檔案進倉庫、把作業推上 GitHub 給老師看。

---

## 1. Git 是什麼？——電玩存檔點的比喻

Git（版本控制系統）就是**程式專案的電玩存檔點**。

- **commit（提交）＝存檔**。打完一個小關卡（寫好一支程式、修好一個 bug），
  就存一次檔，附一句話說明「這次存了什麼」。之後隨時可以回看、甚至回到任何一個存檔點。
- **push（推送）＝把存檔上傳雲端**。GitHub 就是那個雲端。電腦壞了、檔案誤刪，
  雲端都還有；老師也是從這裡看你的作業。

### 為什麼老師要看 commit 紀錄？

因為 commit 紀錄是你的**工作過程履歷**。一份一次上傳、只有一個 commit 的作業，
和一份「讀檔 → 畫圖 → 濾波 → 修 bug → 寫報告」五個存檔點的作業，
就算最後程式一樣，後者能證明你真的一步步做過、也遇到並解決了問題。
這門課的作業評分就包含 git 使用（見 `assignments/hw1.md`），
**至少 5 個有意義的 commit**——「有意義」是指每個存檔點對應一個完成的小步驟，
不是連按五次存檔。

## 2. 只需要 6 個指令

Git 指令有上百個，這門課你只需要 6 個。而且實務上你多半是請 Claude Code 幫你打，
你要做的是**看得懂它在做什麼**。

| 指令 | 白話 | 什麼時候用 |
|---|---|---|
| `git init` | 「這個資料夾從今天開始記錄歷史」 | 專案開工時，只做一次 |
| `git status` | 「現在有哪些檔案改了還沒存檔？」 | 隨時，想確認狀態就打 |
| `git add 檔名` | 「把這些檔案放上存檔的秤」 | commit 前；`git add .` 是全部放上去 |
| `git commit -m "說明"` | 「存檔，並寫一句話說明」 | 完成一個小步驟時 |
| `git push` | 「把存檔上傳到 GitHub」 | 一個工作段落結束時 |
| `git log --oneline` | 「列出所有存檔點」 | 想回顧歷史時 |

日常節奏就是：改東西 → `status` 看一眼 → `add` → `commit` → 告一段落 `push`。

> 💬 **你可以這樣對 Claude Code 說：**
> 「幫我把剛剛的變更 commit，訊息用中文描述這次做了什麼。」
>
> 它會自己跑 status、add、commit。你可以再用 `git log --oneline` 驗收。

## 3. .gitignore：有些東西不該進存檔

`.gitignore` 是一張**黑名單**：列在上面的檔案，Git 假裝沒看見。

為什麼需要？兩類東西不該進倉庫：

1. **大資料檔**：`data/` 裡的睡眠腦波檔就有 46 MB，GitHub 對大檔案不友善，
   而且資料公開網站都抓得到，別人 clone 你的專案再自己下載就好。
2. **虛擬環境**：`.venv/` 是幾百 MB 的套件安裝目錄，每台電腦自己建，不用上傳。

在專案根目錄建一個 `.gitignore` 檔，內容：

```gitignore
data/
.venv/
__pycache__/
.DS_Store
```

本專案根目錄已經有一份範本可以參考。**順序很重要**：最好在第一次 commit 前
就把 `.gitignore` 建好，不然大檔案一旦進了歷史，之後移除很麻煩。

## 4. 推上 GitHub

### 用網頁建倉庫（推薦路線）

1. 登入 [github.com](https://github.com) → 右上角「+」→「New repository」。
2. Repository name 取名（例如 `physio-signal-hw`），選 **Public**
   （老師才看得到；不想公開就選 Private 再把老師加成 collaborator）。
3. **不要**勾「Add a README file」——我們本地已經有東西了，勾了會打架。
4. 按「Create repository」，複製它給你的網址（長得像
   `https://github.com/你的帳號/physio-signal-hw.git`）。

回到終端機，告訴本地倉庫「你的雲端在哪」，然後推上去：

```bash
git remote add origin https://github.com/你的帳號/physio-signal-hw.git
git branch -M main
git push -u origin main
```

白話翻譯：`remote add origin` 是「把這個網址存成雲端地址、代號 origin」；
`push -u origin main` 是「把 main 這條歷史推上去，以後 `git push` 兩個字就夠」。

**第一次 push 前，先辦好通行證。** GitHub 已停用密碼驗證——push 時跳出來問帳號密碼，
打你的 GitHub 密碼是過不了的。建議做法：先裝 GitHub 官方工具 `gh`
（`brew install gh`），再跑 `gh auth login`，跟著它的問答一路選下去
（選 GitHub.com → HTTPS → 用瀏覽器登入），之後 push 就不會再被攔。
保底心法：**卡在任何登入畫面，就把終端機的訊息整段貼給 Claude Code 問怎麼辦。**

> 💬 **你可以這樣對 Claude Code 說：**
> 「我在 GitHub 建好倉庫了，網址是 https://github.com/xxx/physio-signal-hw.git，
> 幫我把本地專案連上去並推上去。」

### 進階選項：gh CLI

剛剛登入用的 `gh` 其實還能不開瀏覽器直接建倉庫：
`gh repo create physio-signal-hw --public --source=. --push` 一行搞定。
有興趣再研究，網頁路線完全夠用。

## 小結

- commit＝存檔點、push＝上傳雲端；commit 紀錄是你的工作過程履歷，也是評分項目。
- 6 個指令就夠：init / status / add / commit / push / log。
- `.gitignore` 先建再 commit：`data/` 與 `.venv/` 不進倉庫。
- 網頁建 GitHub repo → `git remote add origin 網址` → `git push -u origin main`。

## 自我檢查

1. 為什麼「一個 commit 交作業」和「五個 commit 交作業」在老師眼中不一樣？
2. `data/` 為什麼不該進 Git？如果別人 clone 了你的專案，他要怎麼拿到資料？
3. 不看上面的表，說出「改完程式到上傳 GitHub」會用到哪幾個指令、順序為何？
